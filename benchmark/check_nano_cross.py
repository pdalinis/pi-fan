"""Check inspected patches against pristine controls outside the worker directories."""
import json
from check_nano_patch import check
from review_nano_cross import OUT, TASKS, order, source


def verify(rows):
    assert [(r["case"],r["planner"]) for r in rows] == order
    sources = {name:source(name) for name in TASKS}
    for name,src in sources.items():
        control = check(name,baseline=src)
        assert not control["passed"] and ("AssertionError" if name=="keys.py" else "Resize undefined") in control["log"], control
    results = []
    for i,r in enumerate(rows):
        name = r["case"]
        result = (check(name,r["diff"],baseline=sources[name]) if r["diff"]
                  else dict(passed=False,docs=False,log="No approved preview"))
        results.append(dict(index=i,case=name,planner=r["planner"],**result))
        print(i,name,result)
    OUT.with_name(OUT.stem+"_checks.jsonl").write_text("".join(json.dumps(r)+"\n" for r in results))
    return int(not all(r["passed"] and r["docs"] for r in results))
