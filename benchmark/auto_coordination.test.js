import test from "node:test";
import assert from "node:assert/strict";
import { coordinationDecision as decide } from "./auto_coordination.js";

const exchange = { relationship: "exchange", workers: [1, 2], finding: "Queue delay units" };

test("only a named exchange between two distinct workers requests a board", () => {
  assert.equal(decide(exchange), true);
  assert.equal(decide({ ...exchange, workers: [2, 1] }), true);
  assert.equal(decide({ ...exchange, relationship: "handoff" }), false);
  assert.equal(decide({ relationship: "independent", workers: [], finding: "" }), false);
});

test("missing, contradictory or invalid fields count as misses and leave sharing off", () => {
  for (const change of [
    { relationship: "unknown" }, { relationship: "independent" },
    { workers: [1, 1] }, { workers: [1, 3] }, { workers: ["1", "2"] },
    { workers: [1, 2, 3] }, { workers: null }, { finding: " " }, { finding: 1 }
  ]) assert.equal(decide({ ...exchange, ...change }), null);
  assert.equal(decide(undefined), null);
});
