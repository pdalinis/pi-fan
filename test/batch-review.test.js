import test from "node:test";
import assert from "node:assert/strict";
import { batchVerification, applyBatchProfile } from "../batch-schema.js";
import { reviewOptions, reviewPlan, reviewDecision, reviewRows, signals } from "../batch-review.js";
import { exportText } from "../batch-output.js";

const row = (task, data) => ({ task, data, inputs: [], error: null });
const check = value => batchVerification(JSON.stringify(value));

test("cross-record checks flag both sides, ignore failed tasks and recompute after corrections", () => {
  const rule = check({unique:["id"], consistent:[{by:"group",field:"rate"}]});
  const rows = [row(1,{id:"1",group:"a",rate:3}),row(2,{id:"1",group:"b",rate:3}),
    row(3,{id:1,group:"a",rate:4}),row(4,null),row(5,{id:"5",group:"a",rate:3})];
  const issues = rule.conflicts(rows);
  assert.deepEqual(issues.get(1),[
    {type:"duplicate",field:"id",tasks:[1,2]},
    {type:"inconsistent",by:"group",field:"rate",tasks:[1,3,5]}]);
  assert.equal(issues.get(3).length,1);
  assert.equal(issues.has(4),false);
  rows[0].data.id = "new";
  rows[2].data.rate = 3;
  assert.equal(rule.conflicts(rows).size,0);
  for (const id of [null,{},[],undefined," "])
    assert.throws(()=>rule.validate({id,group:"g",rate:3}), /nonblank scalar/);
  for (const r of [{unique:"id"},{unique:["id","id"]},{consistent:[{by:"a",field:"a"}]},
    {consistent:[{by:"field"}]}, {consistent:[{by:"a",field:"b",typo:1}]}])
    assert.throws(()=>check(r),/Invalid batch/);
});

test("profile settings cannot add attachments, enable writes or relax explicit caps", () => {
  const input = {text:"",maxCalls:0,reviewLimit:1};
  applyBatchProfile(input, JSON.stringify({instructions:"Run",maxCalls:20,reviewLimit:8,schema:"s.json",review:"all"}));
  assert.deepEqual(input,{text:"Run",maxCalls:0,reviewLimit:1,schemaPath:"s.json",review:"all"});
  for (const profile of [null,{},[],{overwrite:true},{output:"x.csv"},{each:"*.txt"},{files:["a"]},
      {resume:"x"},{share:true},{maxCalls:"1"},{reviewLimit:-1},{instructions:false},{constructor:"x"}])
    assert.throws(()=>applyBatchProfile({},JSON.stringify(profile)));
});

test("selection uses evidence, stable sampling with resume, and conflict priority", () => {
  const rows = Array.from({length:11},(_,i)=>row(i+1,{tag:"X"}));
  rows[4].data = {tag:"Y"};
  rows[7].data = {tag:null};
  rows[10].data = null;
  const select = mode => reviewPlan(rows, reviewOptions(mode), () => ["X"], new Map([[3,[]]]),"checkpoint").map(x=>x.row.task);
  assert.deepEqual(select("uncertain"),[3,5,8]);
  assert.equal(select("all").length,10);
  assert.equal(select("sample:10").length,1);
  assert.deepEqual(select("sample:25"),select("sample:25"));
  assert.equal(new Set(select("sample:25")).size,3);
  assert.deepEqual(signals({key:["ok",false,5]},["ok 5"]),[]);
  assert.deepEqual(signals({key:[4,[]]},["ok 5"]),["empty","derived number"]);
  for (const mode of ["sample:0","sample:101","sample:10.5","typo"]) assert.throws(()=>reviewOptions(mode));
  assert.throws(()=>reviewOptions(undefined,undefined,2));
});

test("review decisions require the right contract and pass through local validation", () => {
  const data={id:"001",amount:4};
  const parse = value => reviewDecision(JSON.stringify(value),data,JSON.parse);
  assert.deepEqual(parse({decision:"confirm"}),{status:"confirmed"});
  assert.deepEqual(parse({decision:"correct",data:{amount:4,id:"001"}}),{status:"confirmed"});
  assert.equal(parse({decision:"flag",reason:"unclear"}).status,"flagged");
  for (const v of [{decision:"confirm",data},{decision:"correct",data:{amount:3}},{decision:"flag",reason:" "},data])
    assert.throws(()=>parse(v));
  assert.throws(()=>reviewDecision(JSON.stringify({decision:"correct",data}),data,()=>{throw new Error("denied");}),/denied/);
});

test("bad reviews keep original values, successful reviews are isolated and limits count new calls", async () => {
  const plan = [1,2,3,4,5].map(task=>({row:row(task,{key:task}),id:"test",request:{key:task}}));
  const saved = new Map([[1,{answer:'{"decision":"confirm"}'}]]);
  const calls = await reviewRows(plan,{limit:3,accept:true},{parallel:3,signal:new AbortController().signal,
    checkpoint:{load:key=>saved.get(key),save:(key,answer)=>saved.set(key,{answer})},
    execute:async ({row})=> {
      if (row.task===2) throw new Error("busy");
      return JSON.stringify({decision:"correct",data:{key:row.task+10}});
    },
    validate:(row,text)=>{if(row.task===3)throw new Error("rule"); return JSON.parse(text);}
  });
  assert.equal(calls,3);
  assert.deepEqual(plan.map(p=>p.row.review.status),["confirmed","failed","failed","corrected","skipped"]);
  assert.deepEqual(plan.map(p=>p.row.data.key),[1,2,3,14,5]);
  assert.deepEqual(plan[3].row.review.original,{key:4});
  assert.deepEqual([...saved.keys()],[1,4]);
  const csv=exportText(plan.map(p=>p.row),true);
  assert.match(csv,/"review"/);
  assert.match(csv,/corrected/);
});

test("spare review capacity is reserved before parallel provider calls begin", async () => {
  const plan = [1,2,3].map(task => ({row:row(task,{key:task}),id:"test",request:{key:task}}));
  const budget = {spare:1};
  const requests = [];
  const calls = await reviewRows(plan,{},{
    parallel:3,signal:new AbortController().signal,budget,
    async execute(item) {
      await Promise.resolve();
      requests.push(item.row.task);
      budget.spare--;
      return '{"decision":"confirm"}';
    }
  });
  assert.equal(calls,1);
  assert.deepEqual(requests,[1]);
  assert.equal(plan[1].row.review.reason,"--max-calls");
  assert.equal(plan[2].row.review.status,"skipped");
});

test("cancellation prevents saving or applying a review that returns after abort", async () => {
  const controller = new AbortController();
  const original = row(1,{score:2});
  let saved = false;
  await assert.rejects(reviewRows([{row:original,request:{key:"a"}}],{accept:true},{
    signal:controller.signal,parallel:1,
    checkpoint:{load(){},save(){saved=true;}},
    async execute() {
      controller.abort();
      return '{"decision":"correct","data":{"score":5}}';
    },
    validate:(_,text)=>JSON.parse(text)
  }),{name:"AbortError"});
  assert.equal(saved,false);
  assert.equal(original.data.score,2);
});
