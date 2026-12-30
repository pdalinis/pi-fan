import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, symlinkSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  chunks,
  chunkSize,
  compareRecords,
  parseChunk,
  readRecords,
  recordSources,
  processRecords
} from "../batch-records.js";
import { exportText } from "../batch-output.js";
import { batchObject } from "../patches.js";

function fixture(t) {
  const cwd = mkdtempSync(join(tmpdir(), "fan-records-"));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  function read(name, contents, key, baseline) {
    writeFileSync(join(cwd, name), contents);
    return readRecords(cwd, name, key, baseline);
  }
  return { cwd, read };
}

test("CSV retains quoted delimiters, leading zeros, empty cells, escaped quotes and newlines", t => {
  const { read } = fixture(t);
  const rows = read(
    "data.csv",
    '\uFEFFid,name,other\r\n001,"O""Keefe, Jane",\r\n\r\n002,"multi\r\nline",""',
    "id"
  );
  assert.deepEqual(
    [...rows],
    [
      ["001", { id: "001", name: 'O"Keefe, Jane', other: "" }],
      ["002", { id: "002", name: "multi\r\nline", other: "" }]
    ]
  );
  for (const text of ["a,a\nx,y", "a,\nx,y", "a,b\n1", 'a\n"x', 'a\n""junk', 'a\nq"z', "a\n"])
    assert.throws(() => read("d.csv", text));
});

test("invalid records and unsafe inputs fail before dispatch", t => {
  const { read, cwd } = fixture(t);
  const rows = read("d.jsonl", '{"id":0,"nested":{"v":[true,null]}}\n\n{"id":"003"}\n', "id");
  assert.deepEqual([...rows.keys()], ["0", "003"]);
  assert.deepEqual(rows.get("0").nested.v, [true, null]);
  for (const text of [
    "[]",
    "42",
    "null",
    "{}",
    "{",
    "",
    '{"id":false}',
    '{"id":"  "}',
    '{"id":9007199254740992}',
    '{"id":1}\n{"id":"1"}',
    '{"id":"a","v":1e999}'
  ])
    assert.throws(() => read("bad.jsonl", text, "id"));
  assert.throws(() => read("big.jsonl", '{"x":"' + "a".repeat(16384) + '"}'), /16 KiB/);
  assert.throws(() => read("wide.csv", "x\n" + "y".repeat(33000)), /16 KiB/);
  assert.throws(() => read("many.csv", "x\n" + "1\n".repeat(5001)), /5,000/);
  assert.throws(() => read("data.jsonl", '{"key":"1"}', "key", "id"));
  assert.throws(() => readRecords(cwd, "../other.csv"));
  symlinkSync(join(cwd, "d.jsonl"), join(cwd, "alias.jsonl"));
  assert.throws(() => readRecords(cwd, "alias.jsonl"));
  assert.throws(() => read("bad.csv", Buffer.from([0xff])));
});

const workers = n =>
  Array.from({ length: n }, (_, i) => ({
    number: i + 1,
    model: { provider: "pi", id: "demo" },
    record: JSON.stringify({ id: i }),
    task: "Extract value",
    queuedAt: Date.now()
  }));
const validate = (_, text) => batchObject(text);

test("manual and automatic chunking respect byte, count and model limits", () => {
  const items = workers(51);
  assert.deepEqual(
    chunks(items, chunkSize("25")).map(g => g.length),
    [25, 25, 1]
  );
  assert.equal(chunks(items, chunkSize("auto"), 8192, 400, 100)[0].length, 2);
  assert.equal(chunks(items, "auto", 512, 8192, 250).length, 51);
  for (const n of ["0", "2.5", "26", "-5", "unknown"]) assert.throws(() => chunkSize(n));
  items[0].record = "x".repeat(12000);
  items[1].record = "y".repeat(8000);
  assert.equal(chunks(items, 25)[0].length, 1);
});

test("reply ids preserve order, reject unknown ids and isolate duplicates, omissions and invalid objects", () => {
  const items = workers(5);
  const parse = results => parseChunk(JSON.stringify({ results }), items, validate);
  const result = parse([
    { id: 4, data: { a: "d" } },
    { id: 2, data: {} },
    { id: 2, data: {} },
    { id: 1, data: { a: "a" } },
    { id: 5, data: 0 }
  ]);
  assert.deepEqual(
    result.map(r => r.data?.a),
    ["a", undefined, undefined, "d", undefined]
  );
  assert.match(result[1].error, /Duplicate/);
  assert.match(result[2].error, /Missing/);
  assert.match(result[4].error, /object/);
  for (const id of ["1", 6, 0, -1, 1.5, null]) assert.throws(() => parse([{ id, data: {} }]), /Unexpected/);
});

test("row checkpoints and retry calls cover only failed members of a chunk", async () => {
  const group = workers(4);
  const calls = [],
    saved = [];
  const prepared = new Map(group.map(w => [w, { refresh: false }]));
  await processRecords([group], {
    prepared,
    checkpoint: { save: (key, data) => saved.push(data) },
    parallel: 2,
    signal: new AbortController().signal,
    validate,
    retryModel: "same",
    onUpdate() {},
    async ask(worker, model, input, retry) {
      const items = JSON.parse(input.split("\n")[1]);
      calls.push(items.map(i => i.record.id));
      return JSON.stringify({
        results: items
          .filter(i => retry || i.id % 2)
          .map(i => ({ id: i.id, data: i.record }))
          .reverse()
      });
    }
  });
  assert.deepEqual(calls, [
    [0, 1, 2, 3],
    [1, 3]
  ]);
  assert.deepEqual(
    group.map(w => w.data.id),
    [0, 1, 2, 3]
  );
  assert.equal(saved.length, 4);
  assert.deepEqual(
    group.map(w => !!w.retry),
    [false, true, false, true]
  );
});

test("keyed comparison ignores result order and object member order, preserves failed records and removals", () => {
  const previous = new Map([
    ["01", { data: { a: 1, b: 2 } }],
    ["2", { data: { a: 2 } }],
    ["4", { data: {} }]
  ]);
  const rows = [
    { key: "2", data: { a: "2" } },
    { key: "01", data: { b: 2, a: 1 } },
    { key: "3", data: {} },
    { key: "5", error: "failed" }
  ];
  assert.deepEqual(compareRecords(rows, previous), {
    added: 1,
    changed: 1,
    unchanged: 1,
    failed: 1,
    removed: 1
  });
  assert.deepEqual(
    rows.map(r => r.change),
    ["changed", "unchanged", "added", "failed", "removed"]
  );
  assert.equal(rows.at(-1).key, "4");
  assert.equal(exportText([], false), "");
  assert.match(exportText(rows, true), /"key","change"/);
});

test("literal matches use scalar values, including escaped quotes and line breaks", () => {
  const obj = { label: 'Jane "J"\nSmith', nested: [0, false, null, { other: "yes" }] };
  assert.deepEqual(recordSources(JSON.stringify(obj)), [obj.label, "0", "false", "yes"]);
});

test("a spare call retries temporary provider failures on the original model without exposing errors", async () => {
  const group = workers(2);
  const calls = [];
  await processRecords([group], {
    parallel: 1,
    signal: new AbortController().signal,
    validate,
    onUpdate() {},
    retryModel: { id: "alternate" },
    async ask(first, model, input, retry) {
      calls.push([model.id, input]);
      if (!retry) throw Object.assign(new Error("429 busy"), { transport: true });
      return '{"results":[{"id":1,"data":{}},{"id":2,"data":{}}]}';
    }
  });
  assert.equal(calls.length, 2);
  assert.deepEqual(calls[0], calls[1]);
  assert.ok(group.every(w => w.retry.succeeded));
});

test("a failed row cannot consume calls reserved for another chunk", async () => {
  const group = workers(3);
  const calls = [];
  await processRecords([group.slice(0, 2), group.slice(2)], {
    parallel: 1,
    signal: new AbortController().signal,
    validate,
    onUpdate() {},
    retryModel: "same",
    budget: { spare: 0 },
    async ask(first) {
      calls.push(first.number);
      return '{"results":[{"id":1,"data":{}}]}';
    }
  });
  assert.deepEqual(calls, [1, 3]);
  assert.match(group[1].error, /No spare/);
  assert.equal(group[2].activity, "Done");
});

test("cancelling after the first chunk preserves only completed checkpoints", async () => {
  const controller = new AbortController();
  const rows = workers(6);
  const saved = [];
  const calls = [];
  await processRecords(chunks(rows, 2), {
    parallel: 1,
    signal: controller.signal,
    validate,
    onUpdate() {},
    prepared: new Map(rows.map(w => [w, {}])),
    checkpoint: {
      save(_, value) {
        saved.push(value);
      }
    },
    async ask(first) {
      calls.push(first.number);
      if (first.number === 3) controller.abort();
      return '{"results":[{"id":1,"data":{"v":1}},{"id":2,"data":{"v":2}}]}';
    }
  });
  assert.deepEqual(calls, [1, 3]);
  assert.deepEqual(saved, ['{"v":1}', '{"v":2}']);
  assert.equal(rows[2].activity, "Interrupted");
  assert.equal(rows[4].start, undefined);
});

test("refresh invalidation errors leave neighboring chunks usable", async () => {
  const rows = workers(3);
  const calls = [];
  await processRecords(chunks(rows, 2), {
    parallel: 2,
    signal: new AbortController().signal,
    validate,
    onUpdate() {},
    prepared: new Map(rows.map(w => [w, { refresh: w.number === 1 }])),
    checkpoint: {
      forget() {
        throw new Error("locked");
      },
      save() {}
    },
    onSaveError(error) {
      assert.match(error.message, /locked/);
    },
    async ask(first) {
      calls.push(first.number);
      return '{"results":[{"id":1,"data":{}}]}';
    }
  });
  assert.deepEqual(calls, [3]);
  assert.deepEqual(
    rows.map(w => w.activity),
    ["Failed", "Failed", "Done"]
  );
});
