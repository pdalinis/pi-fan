"""Paired static checks using source archives and an isolated TypeScript compiler host."""
from collections import Counter
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
from urllib.request import urlopen

ROOT=Path(os.environ.get("FAN_STATIC_JS_CACHE","/private/tmp/fan-static-js"))
OUT=Path("benchmark/static_js_results.json")
REPOS={
    "yocto-queue":("sindresorhus/yocto-queue","v1.2.1","4a1fea0e7ee908c58be62468634fc6c9185cacd55d2958250477f87b0f3a8ecb"),
    "p-map":("sindresorhus/p-map","v7.0.3","d1038c61760949dc5a6031c1dc7efba1b863aadb80c7f64f88e0386d2b95a350"),
    "camelcase":("sindresorhus/camelcase","v8.0.0","ebf371e7e6f83f415454f9c1419b98184c92e7f3341662f0781580d2cf9e6dba"),
    "mitt":("developit/mitt","3.0.1","2df928a965821270f55723b7728669d21af70a7ee56bf38e6d6353853749e9cd"),
    "tiny-invariant":("alexreardon/tiny-invariant","v1.3.3","e3326910ef90909d7bb065d8a9358965d9a5055a5cee45ecf383ad5e4662d167"),
}


def fetch(name):
    repo,tag,digest=REPOS[name]
    path=ROOT/(name+".tgz")
    if path.exists():
        data=path.read_bytes()
    else:
        with urlopen(f"https://codeload.github.com/{repo}/tar.gz/refs/tags/{tag}",timeout=30) as response:
            data=response.read()
    if sha256(data).hexdigest()!=digest:
        raise ValueError("Unexpected source archive for "+name)
    if not path.exists():
        ROOT.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    wanted={"readme.md":"docs","index.js":".js","index.d.ts":".d.ts","src/index.ts":".ts","src/tiny-invariant.ts":".ts"}
    parts={}
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for f in archive:
            key=f.name.partition("/")[2].lower()
            if f.isfile() and key in wanted:
                parts[wanted[key]]=archive.extractfile(f).read().decode()
    return parts


PREFIX={
    "yocto-queue":"import Q from 'yocto-queue'; const q=new Q();",
    "camelcase":"import camel from 'camelcase';",
    "p-map":"import map, {pMapIterable as iter} from 'p-map'; const f = x => x;",
    "mitt":"import mitt from 'mitt'; const bus=mitt<{ping: string}>();",
    "tiny-invariant":"import invariant from 'tiny-invariant';",
}
PAIRS={
    "yocto-queue":[("q.enqueue(1)","q.enque(1)"),("q.peek()","q.peek(1)"),
                   ("q.clear()","q.size()"),("q.enqueue('a')","q.enqueue()")],
    "p-map":[("map([1],f)","map([1])"),("map([1],f,{concurrency:2})","map([1],f,{concurreny:2})"),
             ("iter([1],f,{backpressure:3})","iter([1],f,{backpressure:'3'})"),
             ("map([1],f,{stopOnError:true})","map([1],f,{stopOnError:1})")],
    "camelcase":[("camel('hello')","camel()"),("camel(['foo','bar'])","camel(123)"),
                 ("camel('a',{pascalCase:true})","camel('a',{pascal:true})"),
                 ("camel('a',{locale:false})","camel('a',{locale:true})")],
    "mitt":[("bus.emit('ping','ok')","bus.emit('ping',42)"),("bus.on('ping',()=>{})","bus.on('ping')"),
            ("bus.off('ping')","bus.off('pong')"),("bus.all.clear()","bus.clear()")],
    "tiny-invariant":[("invariant(true)","invariant()"),("invariant(false,'bad')","invariant(false,42)"),
                      ("invariant(true,()=> 'ok')","invariant(true,()=> true)"),
                      ("invariant(1,'ok')","invariant(1,'ok',2)")],
}


# Separate mutation pass on complete README blocks, including unresolved dependencies.
MUTATIONS={
    ("yocto-queue",17):("queue.dequeue()", "queue.deque()"),
    ("camelcase",100):("locale: 'en-US'", "locale: 123"),
    ("camelcase",118):("locale: false", "local: false"),
    ("mitt",58):("emitter.all.clear()", "emitter.all.reset()"),
    ("mitt",102):("mitt<Events>()", "mitt<Events>(42)"),
    ("p-map",17):("concurrency: 2", "concurrency: 'fast'"),
    ("tiny-invariant",15):("truthyValue, 'This should not throw!'", "truthyValue, 123"),
    ("camelcase",17):("pascalCase: true", "pascalCase: 123"),
}


def build():
    packages={}
    cases=[]
    for name in REPOS:
        entry=fetch(name)
        docs=entry.pop("docs")
        packages[name]=entry
        lang="ts" if ".ts" in entry else "js"
        for pair,values in enumerate(PAIRS[name]):
            for j,expr in enumerate(values):
                cases.append(dict(name=name,kind="paired",pair=pair,valid=j==0,lang=lang,text=PREFIX[name]+"\n"+expr))
        for m in re.finditer(r"(?ms)^```(js|ts|javascript|typescript) *\n(.*?)^``` *$",docs):
            cases.append(dict(name=name,kind="native",line=docs.count("\n",0,m.start())+1,
                              lang="js" if m[1].startswith("j") else "ts",text=m[2]))
    for (name,line),(old,new) in MUTATIONS.items():
        original=next(c for c in cases if c["name"]==name and c.get("line")==line and c["kind"]=="native")
        assert old in original["text"]
        cases.append(dict(original,kind="mutated",valid=False,text=original["text"].replace(old,new,1)))
    for name,expr,good,bad in [
        ("camelcase","camel('foo-bar')","'fooBar'","'foo-bar'"),
        ("yocto-queue","q.enqueue(1); q.size","1","2"),
    ]:
        for j,claim in enumerate((good,bad)):
            cases.append(dict(name=name,kind="output",lang="js",valid=j==0,text=PREFIX[name]+"\n"+expr+"; //=> "+claim))
    return packages,cases


if __name__=="__main__":
    packages,cases=build()
    data=dict(packages=packages,examples=[dict(lang=c["lang"],text=c["text"]) for c in cases])
    runs=json.loads(subprocess.check_output(["node","benchmark/bench_static_js.mjs"],input=json.dumps(data),text=True,timeout=60))
    for c in cases:
        c.pop("text")
    for run in runs:
        for c,r in zip(cases,run["rows"],strict=True):
            if c["kind"]=="output":
                assert r["output"]=="unsupported" and r["status"]=="match"
                r["status"]=r["output"]
        print(run["mode"],round(run["ms"]),Counter((c["kind"],c.get("valid"),r["status"]) for c,r in zip(cases,run["rows"])))
    assert runs[0]["rows"]==runs[3]["rows"] and runs[1]["rows"]==runs[2]["rows"]
    OUT.write_text(json.dumps(dict(cases=cases,runs=runs),separators=(",",":"))+"\n")
