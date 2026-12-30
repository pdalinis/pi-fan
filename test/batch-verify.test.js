import assert from "node:assert/strict";
import test from "node:test";
import { batchVerification } from "../batch-schema.js";
import { resumeKey } from "../batch-resume.js";

const parse = rules => batchVerification(JSON.stringify(rules));

test("literal evidence belongs to a single supplied body and never interpolates the answer into guidance", () => {
  const rules=parse({fields:{label:{source:true}}});
  assert.ok(rules.needsSource);
  rules.validate({label:"001-A"},["Tag 001-A."]);
  assert.throws(()=>rules.validate({label:"001-A"},["001","-A"]), /literally/);
  assert.throws(()=>rules.validate({label:"secret"},["Not present"]), e => !e.message.includes("secret"));
  for (const label of [null,{},true,0,"", " "])
    assert.throws(()=>rules.validate({label},[" "]), /verification failed/);
});

test("nonempty values accept false and zero, require own fields, and enforce enum and range", () => {
  const rules=parse({fields:{a:{nonempty:true},score:{minimum:0,maximum:100},b:{enum:[false,"yes"]}}});
  rules.validate({a:false,score:0,b:false});
  rules.validate({a:0,score:100,b:"yes"});
  for (const a of ["", " \n ", [],{},null,undefined])
    assert.throws(()=>rules.validate({a,score:1,b:false}), /nonempty/);
  for (const score of [101,-1,"0",null,false])
    assert.throws(()=>rules.validate({a:1,score,b:false}), /verification failed/);
  assert.throws(()=>rules.validate({a:1,score:5,b:"false"}), /allowed/);
  assert.throws(()=>parse({fields:{constructor:{nonempty:true}}}).validate({}),/nonempty/);
});

test("cross-field ordering is numeric, equality is strict, and sums require safe integers", () => {
  const rules=parse({compare:[{left:"net",op:"<=",right:"total"},{left:"tag",op:"==",right:"copy"}],
    sums:[{fields:["net","tax"],total:"total"}]});
  const data={net:100,tax:20,total:120,tag:"00",copy:"00"};
  rules.validate(data);
  for (const patch of [{net:130,tax:-10},{tax:21},{total:null},{net:100.5,tax:19.5},{copy:0},
                       {net:2**53,total:2**53,tax:0}])
    assert.throws(()=>rules.validate({...data,...patch}), /verification failed/);
  for (const op of ["<",">","<=",">="])
    assert.throws(()=>parse({compare:[{left:"x",op,right:"y"}]}).validate({x:"1",y:"2"}),/failed/);
});

test("bad rules fail before inference, and changed rules affect reuse", () => {
  for (const r of [{},null,{fields:{a:{}}},{fields:{a:{nonempty:false}}},{fields:{a:{minimum:9,maximum:1}}},
    {fields:{a:{enum:[{}]}}},{fields:{a:{source:"true"}}},{fields:{a:{typo:1}}},{compare:[{}]},
    {compare:[{left:"a",op:"constructor",right:"b"}]},{sums:[{fields:["a","a"],total:"b"}]},
    {sums:[{fields:["a","b"],total:"a"}]}])
    assert.throws(()=>parse(r),/Invalid batch verification/);
  assert.throws(()=>batchVerification('{"fields":{"a":{"nonempty":true}}}',{fields:["b"]}),/declared/);
  const key = rules => resumeKey("instructions","file","model","same",rules?.fingerprint);
  const a = parse({fields:{x:{minimum:1}}});
  assert.notEqual(key(a),key());
  assert.notEqual(key(a),key(parse({fields:{x:{minimum:2}}})));
});

test("source enum guidance omits the entire private catalog and the failed answer", () => {
  const rules = parse({fields: {label: {source: true, enum: ["AA-1", "private-ID"]}}});
  rules.validate({label: "AA-1"}, ["code AA-1"]);
  assert.throws(() => rules.validate({label: "code AA-1"}, ["code AA-1"]), error =>
    error.message.includes("Copy only") && !/AA-1|private-ID/.test(error.message));
});

test("allowNull permits explicit null while keeping source checks for supplied values", () => {
  const rules = parse({ fields: { room: { source: true, allowNull: true } } });
  rules.validate({ room: null }, []);
  rules.validate({ room: "R-02" }, ["Use R-02"]);
  assert.throws(() => rules.validate({}, ["R-02"]));
  assert.throws(() => rules.validate({ room: "R-01" }, ["Use R-02"]));
  assert.throws(() => parse({ fields: { room: { allowNull: true } } }));
  assert.throws(() => parse({ fields: { room: { allowNull: true, nonempty: true } } }));
  assert.throws(() => parse({ fields: { room: { allowNull: false, source: true } } }));
});
