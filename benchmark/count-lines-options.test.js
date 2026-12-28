import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { resolve } from "node:path";
import test from "node:test";

// Run against the applied fixture in the current directory.
test("--json with an unknown option", async t => {
  const result = spawnSync(process.execPath, [resolve("count-lines.js"), "--json", "--bogus"], {
    input: "alpha\nbeta\n",
    encoding: "utf8",
    timeout: 5000
  });
  if (result.error) throw result.error;

  await t.test("exits with status 1", () => assert.equal(result.status, 1));
  await t.test("names --bogus as the unknown argument on stderr", () => {
    assert.match(result.stderr, /^Unknown argument:\s*--bogus\s*$/m);
  });
});
