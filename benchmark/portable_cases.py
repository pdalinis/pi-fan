"""Generate blind review inputs. Keep labels, execution tests and pair IDs outside the prompt."""
import re
from bench_static_js import fetch
from review_js_diagnostics import prepare, payload
from review_context import fixture, CASES
import review_callers
import review_paths
import review_holdout
from review_release import BLOCKS

SUITES=dict(context=CASES,callers=review_callers.CASES,paths=review_paths.CASES,
            holdout=review_holdout.CASES,**BLOCKS)

def code(*suites):
    for suite in suites:
        cases=SUITES[suite]
        for i,(_,_,old,new,_,fix) in enumerate(cases):
            for good in (True,False):
                question,name,before,diff=fixture(i,good,cases)
                after=before.replace(old,new.replace(*fix) if good else new)
                assert old in before
                workers=[dict(worker=1,stage=1,assignment=question,files=[name])]
                yield f"{suite}-{2*i+int(good)}",good,dict(question=question,workers=workers,
                    diff=diff,proposedSource={name:after})

def api(kind):
    for i,(case,diag) in enumerate(prepare()):
        files=fetch(case["name"])
        key=".d.ts" if ".d.ts" in files else ".ts"
        data=payload(case,diag,"plain")
        if kind=="contract":
            data["referenceSource"]={"index"+key:files[key]}
        elif kind=="combined":
            # For these pinned sources remove standalone documentation blocks
            # from declarations. Retain the implementation and its comments.
            data["referenceSource"]={"index"+ext:re.sub(r"/\*\*.*?\*/","",text,flags=re.S)
                                     if ext==".d.ts" else text
                                     for ext,text in files.items() if ext!="docs"}
        elif kind=="implementation":
            key=".js" if ".js" in files else ".ts"
            data["referenceSource"]={"index"+key:files[key]}
        elif kind!="plain":
            raise ValueError(kind)
        yield str(i),case["valid"] and i not in (3,18),data
