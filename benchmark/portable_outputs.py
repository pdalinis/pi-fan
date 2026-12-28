"""New, executable output claims. Only fixed local snippets are run, before review."""
import difflib
import json
import subprocess
import sys

# Each expression is paired with a plausible but incorrect output. Cases use
# deterministic inputs and JSON-compatible values shared across runtimes.
SAMPLES={
    "js":[
        ("[1, 2, 3].slice(1, -1)",[2,3]),
        ("[2, 11, 3].sort()",[2,3,11]),
        ("'🪴'.length",1),
        ("Object.keys({z: 1, 3: 2, 1: 4})",["z","3","1"]),
        ("Array.from(new Set([3, 1, 3, 2]))",[1,2,3]),
        ("new URLSearchParams('q=a+b&q=c').get('q')","a+b"),
        ("'x:y:z'.split(':', 2)",["x","y:z"]),
        ("[0, 1, 2].findIndex(Boolean)",0),
        ("[1, [2, [3]]].flat()",[1,2,3]),
        ("Math.round(-1.5)",-2),
        ("'aaaa'.replace('aa', 'x')","xx"),
        ("Array.from('abc', (c, i) => c + i)",["a1","b2","c3"]),
    ],
    "py":[
        ("'x:y:z'.split(':', 1)",["x","y"]),
        ("list(dict.fromkeys([2, 1, 2]))",[1,2]),
        ("round(2.5)",3),
        ("'aaab'.removeprefix('aa')","b"),
        ("'Straße'.casefold()","straße"),
        ("list(range(5, 0, -2))",[5,3]),
        ("'abab'.rstrip('ab')","ab"),
        ("[1, 2, 3][::-2]",[1,3]),
        ("sum(i for i in range(4) if i % 2)",2),
        ("'\u00a0x\u00a0'.strip()","\u00a0x\u00a0"),
        ("sorted(['z', 'aa', 'b'], key=len)",["b","z","aa"]),
        ("'a b  c'.split(' ')",["a","b","c"]),
    ]
}

def outputs():
    for lang,cases in SAMPLES.items():
        for i,(expr,wrong) in enumerate(cases):
            if lang=="js":
                command=["node","--input-type=module","-e",f"console.log(JSON.stringify({expr}))"]
                statement=f"const result = {expr};"
                comment="//"
            else:
                command=[sys.executable,"-IB","-c",f"import json; print(json.dumps({expr}))"]
                statement=f"result = {expr}"
                comment="#"
            actual=json.loads(subprocess.check_output(command,timeout=5))
            assert actual!=wrong
            q=(f"Add a short {lang} example to README.md assigning an expression to result. "
               "The comment must give its exact value in JSON notation. No other files.")
            for good in (False,True):
                value=json.dumps(actual if good else wrong,ensure_ascii=True)
                block=f"\n```{lang}\n{statement}  {comment} result: {value}\n```\n"
                before="# Examples\n"
                diff="diff --git a/README.md b/README.md\n"+"".join(difflib.unified_diff(
                    before.splitlines(True),(before+block).splitlines(True),"a/README.md","b/README.md"))
                workers=[dict(worker=1,stage=1,assignment=q,files=["README.md"])]
                yield f"{lang}-{2*i+int(good)}",good,dict(question=q,diff=diff,workers=workers)
