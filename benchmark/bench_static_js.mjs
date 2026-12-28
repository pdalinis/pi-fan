import {readFileSync} from 'node:fs';
import {scan} from './static_js.mjs';

const {packages,examples,details=false}=JSON.parse(readFileSync(0,'utf8'));
const results=[];
for (const mode of (details ? ['types'] : ['types','implementation','implementation','types'])) {
  const inputs={};
  for (const [name,entry] of Object.entries(packages)) {
    const ext = entry['.ts'] ? '.ts' : mode==='types' ? '.d.ts' : '.js';
    inputs[name]={ext,source:entry[ext]};
  }
  const start=performance.now();
  const rows=scan(inputs,examples,{details});
  results.push({mode,ms:performance.now()-start,rows});
}
console.log(JSON.stringify(results));
