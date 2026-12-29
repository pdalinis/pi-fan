import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { assignPatchOwners, batchFiles, batchObject, batchSources, checkPatch, combineProposals, parseProposal, proposalReads } from "../patches.js";

async function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), "fan-test-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const file = join(root, "a file.txt");
  writeFileSync(file, "local change\nfirst\nsecond\n", "utf8");
  const { operations, hashes } = proposalReads(root);
  await operations.readFile(file);
  const replace = (oldText, newText) => ({ op: "replace", path: "a file.txt", oldText, newText });
  const proposal = (...edits) => ({ hashes, edits });
  return { root, file, replace, proposal };
}

test("combines same-file proposals and a new file without modifying sources during preview", async t => {
  const { root, file, replace, proposal } = await fixture(t);
  const preview = combineProposals(root, [
    proposal(replace("first", "one")), proposal(replace("second", "two"), { op: "create", path: "sub/docs.md", newText: "docs\n" })
  ]);
  checkPatch(preview);
  assert.match(preview.diff, /\+one/);
  assert.match(readFileSync(file, "utf8"), /first/);
  checkPatch(preview, true);
  assert.equal(readFileSync(file, "utf8"), "local change\none\ntwo\n");
  assert.equal(readFileSync(join(root, "sub/docs.md"), "utf8"), "docs\n");
  assert.throws(() => checkPatch(preview, true), /changed since preview/);
});

test("stale preview blocks every edit, even when another target is still applicable", async t => {
  const { root, file, replace, proposal } = await fixture(t);
  const preview = combineProposals(root, [proposal({ op: "create", path: "new", newText: "ours" }, replace("first", "one"))]);
  writeFileSync(join(root, "new"), "user change");
  assert.throws(() => checkPatch(preview, true), /changed since preview/);
  assert.equal(readFileSync(join(root, "new"), "utf8"), "user change");
  assert.match(readFileSync(file, "utf8"), /first/);
  assert.throws(() => combineProposals(root, [proposal(replace("first", "one")), proposal(replace("first", "two"))]), e => e.revisions.has(1) && /Overlapping/.test(e.message));
  assert.throws(() => combineProposals(root, [proposal(replace("\n", "x"))]), /matches multiple locations/);
  assert.throws(() => combineProposals(root, [proposal(replace("missing", "one"))]), error =>
    error.anchorPaths.get(0).has("a file.txt") && /was not found/.test(error.message) && error.message.includes("local change"));
  writeFileSync(file, "new baseline\nfirst\n");
  assert.throws(() => combineProposals(root, [proposal(replace("first", "one"))]), /Read the current version/);
});

test("rejects path traversal, symlinks, and malformed edits", async t => {
  const { root, file, proposal } = await fixture(t);
  symlinkSync(file, join(root, "link"));
  for (const path of ["../escape", ".git/config", "link"]) {
    assert.throws(() => combineProposals(root, [proposal({ op: "create", path, newText: "x" })]));
  }
  assert.throws(() => parseProposal('{"rationale":"why","edits":[{"op":"delete","path":"x"}]}'));
});

test("directs CLI and test workers back to their files in the same review", async t => {
  const { root, proposal } = await fixture(t);
  const create = (path, newText) => ({ op: "create", path, newText });
  const paths = [["count-lines.js"], ["count-lines.test.js"], ["README.md"]];
  const owned = paths.map(([path]) => create(path, path));
  const proposals = [
    proposal(owned[0], create("README.md", "extra docs")),
    proposal(owned[1], create("count-lines.js", "extra code")),
    proposal(owned[2])
  ];
  assert.throws(() => combineProposals(root, proposals, paths), error => {
    assert.deepEqual([...error.revisions.keys()], [0, 1]);
    assert.match(error.revisions.get(0), /README.md, assigned to worker 3/);
    assert.match(error.revisions.get(1), /count-lines.js, assigned to worker 1/);
    return true;
  });
  const preview = combineProposals(root, owned.map(edit => proposal(edit)), paths);
  checkPatch(preview);
  assert.equal(preview.base.size, 3);
});

test("keeps the configured team while assigning linked files to one author", () => {
  const plan = [
    { task: "Implement --json", editPaths: ["count-lines.js"] },
    { task: "Document the example", editPaths: ["README.md"] },
    { task: "Update help and its example", editPaths: ["./count-lines.js", "README.md"] },
    { task: "Cover empty input", editPaths: ["count-lines.test.js"] },
    { task: "Check the baseline", deliverable: "findings", editPaths: ["count-lines.test.js"] }
  ];
  const [owner, docs, help, tests, reviewer] = assignPatchOwners(plan);
  assert.deepEqual(new Set(owner.editPaths), new Set(["count-lines.js", "README.md"]));
  for (const { task } of plan.slice(0, 3)) assert.ok(owner.task.includes(task));
  for (const worker of [docs, help, reviewer]) {
    assert.equal(worker.deliverable, "findings");
    assert.deepEqual(worker.editPaths, []);
  }
  assert.deepEqual(tests, plan[3]);
});

test("review source is opt-in, reflects all edits and skips newly created files", async t => {
  const { root, file, replace, proposal } = await fixture(t);
  const original = readFileSync(file, "utf8");
  const edits = [proposal(replace("first", "updated"), replace("second", "last"),
    { op: "create", path: "new.txt", newText: "new file" })];
  const preview = combineProposals(root, edits);
  assert.equal(preview.proposedSource, undefined);
  const expected = { "a file.txt": "local change\nupdated\nlast\n" };
  const bytes = Buffer.byteLength(JSON.stringify(expected));
  assert.equal(combineProposals(root, edits, [], bytes - 1).proposedSource, undefined);
  const withSource = combineProposals(root, edits, [], bytes);
  assert.deepEqual({ ...withSource.proposedSource }, expected);
  assert.equal(withSource.diff, preview.diff);
  assert.equal(readFileSync(file, "utf8"), original);
  writeFileSync(file, "changed");
  assert.throws(() => checkPatch(withSource), /changed since preview/);
});

test("review source bounds escaped UTF-8 across files and safely handles unusual names", async t => {
  const { root } = await fixture(t);
  const names = ["large", "__proto__", "same", "last"];
  const texts = ["a".repeat(4097), '😀"\t', "unchanged", "é"];
  const { operations, hashes } = proposalReads(root);
  const edits = [];
  for (const [i, path] of names.entries()) {
    const file = join(root, path);
    writeFileSync(file, "unchanged");
    await operations.readFile(file);
    edits.push({ op: "replace", path, oldText: "unchanged", newText: texts[i] });
  }
  const sources = budget => combineProposals(root, [{ hashes, edits }], [], budget).proposedSource;
  const expected = { ["__proto__"]: texts[1], last: texts[3] };
  const size = Buffer.byteLength(JSON.stringify(expected));
  assert.deepEqual({ ...sources(9000) }, expected);
  assert.deepEqual({ ...sources(size) }, expected);
  assert.deepEqual(Object.keys(sources(size - 1)), ["__proto__"]);
});

test("batch inputs are bounded project text snapshots, reused only within one cache", async t => {
  const { root, file } = await fixture(t);
  const cache = new Map();
  const load = paths => JSON.parse(batchSources(root, paths, cache));
  const name = "a file.txt";
  const first = load([name, name]);
  assert.deepEqual(first, { [name]: readFileSync(file, "utf8") });
  writeFileSync(file, "updated");
  assert.deepEqual(load([name]), first);
  assert.equal(JSON.parse(batchSources(root, [name], new Map()))[name], "updated");
  for (const bad of ["/outside", "../outside", ".git/config", "no-such-file", "a/../b"]) {
    assert.throws(() => load([bad]));
  }
  symlinkSync(file, join(root, "link"));
  assert.throws(() => load(["link"]), /Symlink/);
  writeFileSync(join(root, "binary"), Buffer.from([0, 255]));
  assert.throws(() => load(["binary"]), /UTF-8/);
  writeFileSync(join(root, "big"), "é".repeat(8192));
  assert.equal(load(["big"]).big.length, 8192);
  assert.throws(() => load(["big", name]), /16 KiB/);
  writeFileSync(join(root, "larger"), "x".repeat(16385));
  assert.throws(() => load(["larger"]), /16 KiB/);
  writeFileSync(join(root, "__proto__"), "special");
  assert.equal(load(["__proto__"]).__proto__, "special");
});

test("file batches stay in one directory and sort visible regular files", async t => {
  const { root, file } = await fixture(t);
  writeFileSync(join(root, "z.txt"), "");
  writeFileSync(join(root, ".hidden.txt"), "");
  symlinkSync(file, join(root, "alias.txt"));
  symlinkSync(root, join(root, "link"));
  assert.deepEqual(batchFiles(root, "*.txt"), ["a file.txt", "z.txt"]);
  for (const pattern of ["../*.txt", "link/*.txt", ".git/*.txt", "/*.txt", "*.csv", "**/*.txt", "*", "a*.txt"])
    assert.throws(() => batchFiles(root, pattern));
  for (let i = 0; i < 48; i++) writeFileSync(join(root, i + ".txt"), "");
  assert.equal(batchFiles(root, "*.txt").length, 50);
  writeFileSync(join(root, "extra.txt"), "");
  assert.throws(() => batchFiles(root, "*.txt"), /50/);
});

test("structured answers require one JSON object", () => {
  assert.deepEqual(batchObject('{"a":null}'), { a: null });
  assert.deepEqual(batchObject('```json\n{"a":1}\n```'), { a: 1 });
  for (const input of ["", "[]", "null", "false", "42", "{} {}", "~~~json {} ~~~"])
    assert.throws(() => batchObject(input), /JSON object/);
});
