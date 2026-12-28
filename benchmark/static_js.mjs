// Read only explicitly supplied sources and TypeScript's own library declarations.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {join, dirname} from 'node:path';

const cache = process.env.FAN_STATIC_JS_CACHE || '/private/tmp/fan-static-js';
const require = createRequire(join(cache, 'package.json'));
const ts = require('typescript');
const lib = dirname(require.resolve('typescript'));
if (ts.version !== '5.9.3') throw Error('Expected TypeScript 5.9.3');

export function scan(packages, examples, {details=false}={}) {
  const options = {
    target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext,
    moduleDetection: ts.ModuleDetectionKind.Force, allowJs:true, checkJs:true,
    noEmit:true, strict:true, skipLibCheck:true, types:[], noImplicitAny:false
  };
  const files = new Map();
  const imports = new Map();
  for (const [name, {source,ext}] of Object.entries(packages)) {
    const path = '/packages/'+name+'/index'+ext;
    files.set(path, source);
    imports.set(name, {resolvedFileName:path, extension:ext, isExternalLibraryImport:false});
  }
  const paths = examples.map(({lang,text},i) => {
    const path='/examples/'+i+'.'+lang;
    files.set(path,text);
    return path;
  });
  const isLib = path => /^\/lib\/lib[.a-z0-9-]*\.d\.ts$/.test(path);
  function read(path) {
    if (isLib(path)) return readFileSync(join(lib,path.slice(5)),'utf8');
    return files.get(path);
  }
  const host = {
    getSourceFile(path,version) {
      const text=read(path);
      return text===undefined ? undefined : ts.createSourceFile(path,text,version,true);
    },
    getDefaultLibFileName: () => '/lib/lib.es2022.full.d.ts',
    fileExists: path => files.has(path) || isLib(path), readFile: read,
    getCurrentDirectory: () => '/', getCanonicalFileName: path => path,
    useCaseSensitiveFileNames: () => true, getNewLine: () => '\n',
    writeFile() { throw Error('Unexpected emit'); },
    resolveModuleNames: names => names.map(name => imports.get(name))
  };
  const program = ts.createProgram(paths,options,host);
  const globals = program.getGlobalDiagnostics();
  if (globals.length) throw Error(ts.flattenDiagnosticMessageText(globals[0].messageText,' '));
  const unresolved = new Set([2304,2307,2503,2580,2584,2591,2688,2792,7016]);
  const shape = new Set([2305,2322,2339,2345,2349,2351,2353,2488,2540,2551,2554,2561,2575,2614,2724,2769]);
  return paths.map(path => {
    const file=program.getSourceFile(path);
    const diagnostics=[...program.getSyntacticDiagnostics(file),...program.getSemanticDiagnostics(file)];
    const codes=diagnostics.map(d=>d.code);
    const linked = file.statements.some(node => ts.isImportDeclaration(node) && imports.has(node.moduleSpecifier.text));
    const hasOutput = /\/\/\s*=>/.test(file.text);
    const intentional = diagnostics.length && diagnostics.every(d => {
      const line = file.getLineAndCharacterOfPosition(d.start).line;
      const comment=file.text.split('\n')[line].split('//')[1] || '';
      return /\bError:/.test(comment) && comment.includes('('+d.code+')');
    });
    let status;
    if (!linked || codes.some(c=>unresolved.has(c)) || /@ts-(?:ignore|nocheck|expect-error)/.test(file.text)) status='unsupported';
    else if (intentional) status='expected-error';
    else if (codes.some(c=>shape.has(c))) status='issue';
    else if (codes.length) status='unsupported';
    else status='match';
    const messages = details && status==='issue' ? diagnostics.slice(0,3).map(d=>({
      line:file.getLineAndCharacterOfPosition(d.start).line+1,
      code:d.code, message:ts.flattenDiagnosticMessageText(d.messageText,' ').slice(0,320)
    })) : undefined;
    return {status,codes,messages,output:hasOutput ? 'unsupported' : null};
  });
}
