import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync, symlinkSync, linkSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { batchOutput, exportText } from "../batch-output.js";

function project(t) {
  const root = mkdtempSync(join(tmpdir(), "fan-output-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  return root;
}

const rows = [
  {task:1, file:"=sum(A1).txt", inputs:["a.txt"], data:{code:"0001",note:'a, "b"\nc',total:-3, ok:false}, error:null},
  {task:2, inputs:[], data:null, error:" +formula"},
  {task:3, file:"b.txt", inputs:["b.txt"], data:{code:"@user",nested:{tags:[1,false]}}, error:null}
];

test("CSV preserves row order and quotes, mitigates formula strings and keeps nested JSON", () => {
  assert.equal(exportText(rows,true,["missing","code"]),
    '"task","file","inputs","error","data.missing","data.code","data.note","data.total","data.ok","data.nested"\r\n'+
    '"1","\'=sum(A1).txt","[""a.txt""]","","","0001","a, ""b""\nc","-3","false",""\r\n'+
    '"2","","[]","\' +formula","","","","","",""\r\n'+
    '"3","b.txt","[""b.txt""]","","","\'@user","","","","{""tags"":[1,false]}"\r\n');
  for (const prefix of ["-", "\t", "=", "\n+", "@", "＝"])
    assert.ok(exportText([{task:1,data:{text:prefix+"value"}}],true).includes('"\''+prefix));
});

test("JSONL round-trips full rows and the file is only replaced on request", t => {
  const root=project(t);
  const out=batchOutput(root,"results.jsonl",false,[]);
  assert.deepEqual(readdirSync(root),[]);
  out.write(rows);
  const file=join(root,"results.jsonl");
  assert.deepEqual(readFileSync(file,"utf8").trim().split("\n").map(JSON.parse),rows);
  assert.throws(() => out.write([]),/already exists/);
  const again=batchOutput(root,"results.jsonl",true,[]);
  again.write(rows.slice(0,1));
  assert.equal(readFileSync(file,"utf8"),JSON.stringify(rows[0])+"\n");
  assert.deepEqual(readdirSync(root),["results.jsonl"]);
});

test("rejects unsafe paths, input aliases, overlapping patterns and changes during inference", t => {
  const root=project(t);
  const file=join(root,"in.csv");
  writeFileSync(file,"unchanged");
  symlinkSync(file,join(root,"alias.csv"));
  linkSync(file,join(root,"hard.csv"));
  mkdirSync(join(root,"folder.csv"));
  for (const name of ["alias.csv","hard.csv","in.csv","../out.csv",".git/out.csv","folder.csv","/abs.csv","out.md","missing/file.csv"])
    assert.throws(() => batchOutput(root,name,true,["in.csv"]));
  assert.throws(() => batchOutput(root,"also.csv",false,[],"*.csv"),/pattern/);
  const out=batchOutput(root,"in.csv",true,[]);
  writeFileSync(file,"changed during inference");
  assert.throws(() => out.write(rows),/changed/);
  assert.equal(readFileSync(file,"utf8"),"changed during inference");
  const late=batchOutput(root,"late.csv",true,[]);
  writeFileSync(join(root,"late.csv"),"third party");
  assert.throws(() => late.write(rows));
  assert.equal(readFileSync(join(root,"late.csv"),"utf8"),"third party");
});
