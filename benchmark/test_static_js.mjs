import test from 'node:test';
import assert from 'node:assert/strict';
import {scan} from './static_js.mjs';

const packages = {demo:{ext:'.ts',source:`
  throw new Error('Never execute package code');
  export default function example(x: string): string { return x; }
`}};
const run = (...texts) => scan(packages,texts.map(text => ({
  text:"import f from 'demo';\n"+text,lang:"ts"
})));

test('source and example code are parsed without execution',()=>{
  const [row]=run("f('ok'); throw new Error('Never execute examples');");
  assert.equal(row.status,'match');
});

test('wrong arguments, misspelled methods and non-callable values',()=>{
  for (const row of run("f(42)", "f('a').uppper()", "f('a').length()")) {
    assert.equal(row.status,'issue');
  }
});

test('missing context and suppressed errors are inconclusive',()=>{
  for (const row of run("import x from 'unavailable'; f(x)", "f(externalValue)", "// @ts-ignore\nf(42)")) {
    assert.equal(row.status,'unsupported');
  }
});

test('intentional diagnostic must match the documented code',()=>{
  const [yes,no]=run("f(42); // Error: wrong type (2345)","f(42); // Error: wrong type (2554)");
  assert.equal(yes.status,'expected-error');
  assert.equal(no.status,'issue');
});

test('matching types do not verify documented outputs',()=>{
  const [row]=run("f('input'); //=> wrong");
  assert.equal(row.output,'unsupported');
});
