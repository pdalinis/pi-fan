import test from "node:test";
import assert from "node:assert/strict";
import { registryLead, leadBoard } from "./early_lead.js";

test("only the complete fixture mapping yields a lead", () => {
  assert.deepEqual(registryLead("registry.txt", "oak -> rules/r17.json\n"), {alias:"oak", path:"rules/r17.json"});
  for (const bad of ["oak -> ../rules/r1.json", "oak -> rules/r1.json\nmore", "oak", ""]) {
    assert.equal(registryLead("registry.txt", bad), null);
  }
  assert.equal(registryLead("other.txt", "oak -> rules/r17.json"), null);
});

test("only a peer gets the first mapping once in this batch", () => {
  const peers = [{number:1}, {number:2}];
  const entries = new Map();
  const [a,b] = peers.map(w => leadBoard(peers,w,entries));
  assert.deepEqual(b.updates(), []);
  a.publish("./registry.txt", "oak -> rules/r17.json");
  a.publish("registry.txt", "ash -> rules/r99.json");
  assert.deepEqual(a.updates(), []);
  assert.deepEqual(b.updates(), [{worker:1, alias:"oak", path:"rules/r17.json"}]);
  assert.deepEqual(b.updates(), []);
  assert.deepEqual(leadBoard(peers,peers[1],new Map()).updates(), []);
});

import { matchedBoard } from "./early_lead.js";

test("waits for a successfully parsed account match and does not block a turn", () => {
  const peers = [{number:1}, {number:2}];
  const entries = new Map();
  const [a,b] = peers.map(w => matchedBoard(peers,w,entries));
  a.publish("registry.txt", "oak -> rules/r17.json");
  assert.deepEqual(b.updates(), []);
  b.publish("accounts/a1.json", "{");
  assert.deepEqual(b.updates(), []);
  b.publish("accounts/a1.json", '{"policy":"oak"}');
  assert.deepEqual(b.updates(), [{worker:1,alias:"oak",path:"rules/r17.json"}]);
  assert.deepEqual(b.updates(), []);
});

test("a different account alias receives no mapping", () => {
  const peers = [{number:1}, {number:2}];
  const entries = new Map();
  const [a,b] = peers.map(w => matchedBoard(peers,w,entries));
  b.publish("accounts/a2.json", '{"policy":"ash"}');
  a.publish("registry.txt", "oak -> rules/r17.json");
  assert.deepEqual(b.updates(), []);
});
