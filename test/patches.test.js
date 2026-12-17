import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { assignPatchOwners, checkPatch, combineProposals, parseProposal, proposalReads } from "../patches.js";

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
