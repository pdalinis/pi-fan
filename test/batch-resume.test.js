import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, rmSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { callBudget, openResume, resumeKey } from "../batch-resume.js";

function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), "fan-resume-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const project = join(root, "project");
  const second = join(root, "second");
  mkdirSync(project);
  mkdirSync(second);
  const dir = join(root, "pi-fan", "checkpoints");
  return { root, project, second, dir, db: join(dir, "batches.sqlite") };
}

test("resuming across connections isolates project and named scopes", t => {
  const { root, project, second, dir } = fixture(t);
  const a = openResume(root, project, "people-2");
  const b = openResume(root, project, "people-2");
  const other = openResume(root, second, "people-2");
  const different = openResume(root, project, "people");
  try {
    if (process.platform !== "win32") assert.equal(statSync(dir).mode & 0o077, 0);
    a.save("key", "one", true);
    assert.deepEqual(b.load("key"), { answer: "one", fallback: true });
    assert.equal(other.load("key"), undefined);
    assert.equal(different.load("key"), undefined);
    other.save("key", "two", false);
    different.save("key", "three", false);
    assert.equal(b.clear(), 1);
    assert.equal(a.load("key"), undefined);
    assert.equal(other.load("key").answer, "two");
    assert.equal(different.load("key").answer, "three");
  } finally {
    for (const store of [a, b, other, different]) store.close();
  }
});

test("fingerprints cover prompts, input and model settings without storing the inputs", t => {
  const { root, project, db } = fixture(t);
  const model = { provider: "fixture", id: "reader", baseUrl: "fixture-endpoint", maxTokens: 50 };
  const args = ["schema-private", "source-private", model, "same"];
  const key = resumeKey(...args);
  assert.equal(resumeKey(...structuredClone(args)), key);
  for (const [i, value] of [[0, "other"], [1, "edited"], [2, {...model, id: "new"}],
    [2, {...model, baseUrl: "other"}], [2, {...model, maxTokens: 51}], [3, undefined], [3, model]]) {
    const variant = [...args];
    variant[i] = value;
    assert.notEqual(resumeKey(...variant), key);
  }
  const store = openResume(root, project, "case-name");
  store.save(key, "answer", false);
  store.close();
  const raw = readFileSync(db);
  for (const word of ["schema-private", "source-private", "fixture-endpoint", "case-name"])
    assert.equal(raw.includes(word), false);
  const reopened = openResume(root, project, "case-name");
  try {
    assert.equal(reopened.load(key).answer, "answer");
  } finally { reopened.close(); }
});

test("invalid names cannot escape the agent directory and damaged rows are misses", t => {
  const { root, project, db } = fixture(t);
  for (const name of ["", "../abc", "/path", "a b", "a".repeat(65)])
    assert.throws(() => openResume(root, project, name), /checkpoint name/);
  const store = openResume(root, project, "job");
  try {
    store.save("a", "original", false);
    store.save("b", "unaffected", false);
    const conn = new DatabaseSync(db);
    try {
      conn.exec("UPDATE results SET payload = 'wrong' WHERE request = 'a'");
    } finally { conn.close(); }
    assert.equal(store.load("a"), undefined);
    assert.equal(store.load("b").answer, "unaffected");
  } finally { store.close(); }
});

test("read-only preview never initializes or changes a checkpoint", t => {
  const { root, project, db, dir } = fixture(t);
  const empty = openResume(root, project, "preview", true);
  assert.equal(empty.load("a"), undefined);
  empty.close();
  assert.equal(statSync(dir, { throwIfNoEntry: false }), undefined);
  const store = openResume(root, project, "preview");
  store.save("a", "special", false);
  store.close();
  const before = readFileSync(db);
  const view = openResume(root, project, "preview", true);
  try {
    assert.equal(view.load("a").answer, "special");
    assert.throws(() => view.forget("a"));
    assert.throws(() => view.clear());
  } finally { view.close(); }
  assert.deepEqual(readFileSync(db), before);
});

test("concurrent attempts cannot consume a later assignment's reserved first call", () => {
  assert.throws(() => callBudget(1, [2,3]));
  const budget = callBudget(4, [1,2,4]);
  assert.equal(budget.spare, 1);
  budget.take(2);
  budget.take(1);
  budget.take(1);
  assert.equal(budget.spare, 0);
  assert.throws(() => budget.take(2), /max-calls/);
  budget.take(4);
  assert.equal(budget.used, 4);
  assert.throws(() => budget.take(4), /max-calls/);
  assert.throws(() => callBudget(0, []).take(1), /max-calls/);
});
