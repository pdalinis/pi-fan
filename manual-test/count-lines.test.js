import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import test from "node:test";

const cli = fileURLToPath(new URL("./count-lines.js", import.meta.url));

function run(args, input = "") {
  return spawnSync(process.execPath, [cli, ...args], { input, encoding: "utf8" });
}

test("counts blank lines and a final line without a newline", () => {
  const result = run([], "alpha\n\nbeta");
  assert.equal(result.status, 0);
  assert.equal(result.stdout, "3\n");
});

test("a trailing newline ends the last line", () => {
  assert.equal(run([], "alpha\nbeta\n").stdout, "2\n");
});

test("empty input contains zero lines", () => {
  assert.equal(run([], "").stdout, "0\n");
});

test("help shows usage and unknown options fail", () => {
  assert.match(run(["--help"]).stdout, /Usage: count-lines/);
  const unknown = run(["--bogus"]);
  assert.equal(unknown.status, 1);
  assert.match(unknown.stderr, /Unknown argument/);
});
