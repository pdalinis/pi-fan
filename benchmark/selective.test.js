import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {selectEvidence} from "./selective.js";
import {hybridBoard} from "./hybrid.js";

test("every emitted excerpt is a bounded exact slice with the correct file offset", async () => {
  const {tasks} = JSON.parse(readFileSync("benchmark/review_plan.json"));
  const cache = new Map();
  const source = hybridBoard({stage:1, number:0}, cache, () => {});
  const tool = source.wrap({execute: async (_, {path}) => ({content:[{type:"text",text:readFileSync(path,"utf8")}]})});
  for (const path of ["patches.js","test/patches.test.js"]) await tool.execute("read",{path});
  for (const [i,task] of tasks.entries()) {
    const peer = hybridBoard({...task, number:i+1},cache,()=>{},selectEvidence);
    const actions = peer.updates().flatMap(row=>row.actions);
    assert.ok(actions.length);
    for (const a of actions) {
      assert.ok(a.text.length <= 2400);
      const lines = readFileSync(a.path,"utf8").split("\n");
      assert.equal(a.text,lines.slice(a.offset-1,a.offset-1+a.limit).join("\n"));
    }
    assert.deepEqual(peer.updates(),[]);
  }
});

test("unrelated files and unmatched queries don't inject evidence", () => {
  assert.equal(selectEvidence("Review target() in a.js","function target() {}",90,"b.js"),undefined);
  assert.equal(selectEvidence("Review absent()", "function target() {}",90,"a.js"),undefined);
});

test("different read ranges can deliver the same passage only once in unique mode", async () => {
  const cache = new Map();
  const source = hybridBoard({stage:1, number:1},cache,()=>{});
  const receiver = hybridBoard({stage:1, number:2, task:"Inspect target() in a.js"},cache,()=>{},selectEvidence,true);
  const text = "function target() { return true; }";
  const tool = source.wrap({execute: async (_,args)=>({content:[{type:"text",text:args.offset ? text : "// header\n"+text}]})});
  await tool.execute("a",{path:"a.js"});
  assert.equal(receiver.updates()[0].actions[0].text,text);
  await tool.execute("b",{path:"a.js",offset:2});
  assert.deepEqual(receiver.updates(),[]);
});

for (const reuseReads of [false, true]) {
  for (const inject of [false, true]) {
    test(`cache=${reuseReads}, excerpts=${inject} control independent behaviors`, async () => {
      const cache = new Map(), events = [];
      const [first, second] = [1, 2].map(number =>
        hybridBoard({number, stage:1, task:"Check target() in a.js"}, cache,
          event => events.push(event), selectEvidence, true, {reuseReads, inject}));
      let calls = 0;
      const read = {execute: async () => {
        calls++;
        return {content:[{type:"text",text:"function target() { return true; }"}]};
      }};
      const a = await first.wrap(read).execute("a",{path:"a.js"});
      assert.equal(second.updates().length, Number(inject));
      assert.deepEqual(second.updates(),[]);
      const b = await second.wrap(read).execute("b",{path:"a.js"});
      assert.deepEqual(a,b);
      assert.equal(calls, reuseReads ? 1 : 2);
      assert.deepEqual(events.map(e=>e.reuse), ["miss",reuseReads ? "completed" : "miss"]);
      assert.deepEqual(first.updates(),[]);
    });
  }
}
