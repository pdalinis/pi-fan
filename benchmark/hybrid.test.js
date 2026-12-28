import { test } from "node:test";
import assert from "node:assert/strict";
import { hybridBoard } from "./hybrid.js";

function fixture() {
  const cache = new Map(), events = [];
  const workers = [1, 2, 3].map(number => hybridBoard({number, stage: 1}, cache, e => events.push(e)));
  return {workers, events};
}

const data = text => ({content: [{type:"text", text}]});
const args = {path:"example.js"};

test("concurrent requests join one execution, later requests reuse it, and ranges stay separate", async () => {
  const {workers, events} = fixture();
  let calls = 0;
  const [a,b,c] = workers.map(worker => worker.wrap({execute: async () => data(String(++calls))}));
  const [x,y] = await Promise.all([a.execute("a",args),b.execute("b",args)]);
  assert.deepEqual(x,y);
  x.content[0].text = "changed";
  assert.deepEqual(await c.execute("c",args),data("1"));
  assert.deepEqual(await b.execute("d",{...args,offset:2}),data("2"));
  assert.deepEqual(events.map(e=>e.reuse),["miss","inflight","completed","miss"]);
  assert.equal(calls,2);
});

test("failed reads are evicted and only successful excerpts go to peers once", async () => {
  const {workers:[a,b]} = fixture();
  await assert.rejects(a.wrap({execute: async () => {throw Error("failed");}}).execute("a",args));
  assert.deepEqual(b.updates(),[]);
  await a.wrap({execute:async()=>data("x".repeat(17000))}).execute("b",args);
  assert.deepEqual(a.updates(),[]);
  const action = b.updates()[0].actions[0];
  assert.equal(action.text.length,16000);
  assert.equal(action.clipped,true);
  assert.deepEqual(b.updates(),[]);
});
