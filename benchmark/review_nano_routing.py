"""Matched coding trials with Nano or Sonnet planning and Sonnet implementing and reviewing."""
import json
from pathlib import Path
import sys
from analyze_nano_matrix import RATES
from nano_matrix import nano, NANO
from review_mixed import HOST, run, sonnet_setup, TASKS, original

OUT = Path("benchmark/review_nano_routing.jsonl")
first = [("limit.js", NANO), ("limit.js", HOST), ("retry.js", HOST), ("retry.js", NANO)]
order = first + first[::-1]


def measure(name, planner, *, tasks=TASKS, source=original, project=None):
    r = run(name, planner=planner, model_setup=nano if planner == NANO else sonnet_setup,
            pin_code=planner == NANO, tasks=tasks, source=source, project=project)
    r["tokens"] = sum(sum(u["counts"]) for u in r["usage"].values())
    r["cost"] = round(sum(n * rate for model,u in r["usage"].items()
                          for n,rate in zip(u["counts"],RATES[model],strict=True))/1e6, 8)
    r["routed"] = sorted((w["category"],w["model"]) for w in r["routes"]) == [
        ("code",HOST),("docs",planner)]
    return r


def main():
    rows = list(map(json.loads, OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r["case"],r["planner"]) for r in rows] == order[:len(rows)]
    if sys.argv[1:] == ["--check"]:
        from check_nano_patch import check
        assert len(rows)==len(order)
        sources = {name:original(name) for name in TASKS}
        for name,source in sources.items():
            control = check(name, baseline=source)
            assert not control["passed"] and "AssertionError" in control["log"]
        results = []
        for i,r in enumerate(rows):
            name = r["case"]
            result = (check(name,r["diff"],baseline=sources[name]) if r["diff"]
                      else dict(passed=False,docs=False,log="No approved preview"))
            results.append(dict(index=i,case=name,planner=r["planner"],**result))
            print(i,name,result)
        OUT.with_name(OUT.stem+"_checks.jsonl").write_text("".join(json.dumps(r)+"\n" for r in results))
        return int(not all(r["passed"] and r["docs"] for r in results))
    if sys.argv[1:]:
        raise SystemExit("Use --check after inspecting the saved diffs")
    with OUT.open("a") as out:
        for name,planner in order[len(rows):]:
            r=measure(name,planner)
            print(json.dumps(r),file=out,flush=True)
            print(name,planner,r["seconds"],r["cost"],r["routed"],bool(r["diff"]),flush=True)


if __name__=="__main__":
    sys.exit(main())
