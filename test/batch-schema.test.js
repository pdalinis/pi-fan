import assert from "node:assert/strict";
import test from "node:test";
import { batchSchema } from "../batch-schema.js";

const compile = rule => batchSchema(JSON.stringify(rule));
const base = { type: "object", properties: {
  code: {type:"string"}, open: {type:["boolean","null"]},
  count: {type:"integer"}, color:{type:"string",enum:["red","blue"]},
  tags: {type:"array",items:{type:"string"}},
  box: {type:["object","null"],required:["x"],properties:{x:{type:"number"}}}
}, required:["code","count","open"], additionalProperties:false };

test("validation accepts exact values and reports paths without leaking worker data", () => {
  const {validate, prompt} = compile(base);
  assert.deepEqual(JSON.parse(prompt),base);
  const ok = {code:"003",count:0,open:false};
  validate(ok);
  validate({...ok, open:null, box:{x:0.5}, tags:[],color:"blue"});
  for (const item of [{count:true},{count:1.2},{code:3},{open:"null"},{tags:[1]},{box:{x:"4"}},{color:"pink"},{extra:"raw"}]) {
    assert.throws(() => validate({...ok,...item}), /Batch schema mismatch/);
  }
  assert.throws(() => validate({...ok,tags:["a",false]}), /tags.*\[1\]/);
  assert.throws(() => validate({}), /missing "code"/);
  assert.throws(() => validate({...ok,privateString:true}), e => !e.message.includes("privateString"));
});

test("schemas reject unsupported rules and malformed input before dispatch", () => {
  for (const rule of [null,{},[],{type:"number"},{type:"object"}, {...base,required:["x"]},
    {...base,required:["code","code"]},{...base,additionalProperties:{}},{...base,$ref:"./other.json"}])
    assert.throws(() => compile(rule), /Invalid batch schema/);
  for (const field of [{type:"array"},{type:"string",pattern:"x"},{type:"constructor"},
    {type:"boolean",enum:[1]},{type:["integer","integer"]},{type:"null",enum:[]}])
    assert.throws(() => compile({type:"object",properties:{field}}), /Invalid batch schema/);
  let nested = {type:"string"};
  for (let i=0;i<10;i++) nested = {type:"array",items:nested};
  assert.throws(() => compile({type:"object",properties:{nested}}), /depth/);
  assert.throws(() => batchSchema("{"), /valid JSON/);
});

test("only own fields satisfy a schema", () => {
  const schema = batchSchema('{"type":"object","required":["__proto__","constructor"],"properties":{"__proto__":{"type":"null"},"constructor":{"type":"string"}}}');
  assert.throws(() => schema.validate({}), /missing/);
  schema.validate(JSON.parse('{"__proto__":null,"constructor":"x"}'));
});
