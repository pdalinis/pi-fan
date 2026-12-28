"""MiniCPM plans by default, Sonnet reviews and optionally handles retries or code. Use the same tasks as review_live."""
from collections import Counter
from pathlib import Path
import json
import sys
from review_live import TASKS, GUIDE, original, instrument
from sharing_runner import MODEL, MODEL_ID, trial, local_setup, sonnet_setup

OUT = Path("benchmark/review_mixed_live.jsonl")
LOCAL = "local/" + MODEL
HOST = "litellm/" + MODEL_ID


def trace(src):
    src = instrument(src)
    marker = "if (verdict.formatError) {"
    assert src.count(marker) == 1
    return src.replace(marker, r'appendFileSync(process.env.TRACE, JSON.stringify({verdict})+"\n");' + marker)


def run(name, *, escalate=False, pin_code=False, planner=LOCAL, model_setup=local_setup,
        tasks=TASKS, source=original, project=None):
    if project:
        request, fixture = project(name)
    else:
        def fixture(work):
            (work/name).write_text(source(name))
            (work/'GUIDE.md').write_text(GUIDE)
        request = (f"--review-source Prepare a patch with two parallel workers in a single stage. One edits only {name}, "
                   "one edits only GUIDE.md to document the requested behavior in a short paragraph. "
                   "No other files or tests. " + tasks[name])
    row = trial(request, fixture=fixture, model_setup=model_setup, reviewer_setup=None if planner == HOST else sonnet_setup,
                transform=trace,
                escalate=escalate, pin_code=pin_code)
    d = row["details"]
    calls = [e for e in row["events"] if "purpose" in e]
    assert calls and d["orchestrator"] == planner
    routes = [{key:w.get(key) for key in ("label","category","model","fromModel","routeReason","workerMs")} for w in d["workers"]]
    assert len(routes) == 2
    for w in routes:
        if pin_code and w["category"] == "code":
            assert w["model"] == HOST and not w["fromModel"]
        elif w["fromModel"]:
            assert escalate and w["model"] == HOST and w["fromModel"] == planner
        else:
            assert w["model"] == planner
    assert all(e["model"] in (HOST, planner) for e in calls)
    assert all(e["model"] == HOST for e in calls if e["purpose"]=="patch review")
    assert all(e["model"] == planner for e in calls if e["purpose"]=="planning")
    if not pin_code and not any(w["fromModel"] for w in routes):
        assert all(e["model"] == (HOST if e["purpose"] == "patch review" else planner) for e in calls)
    assert d.get("patchReviewer") in (None,HOST)
    usage = {}
    for model in dict.fromkeys((planner, HOST)):
        subset = [e for e in calls if e["model"]==model]
        counts = [sum(e["usage"][k] for e in subset) for k in ("input","cacheRead","cacheWrite","output")]
        assert sum(counts) == sum(e["usage"]["totalTokens"] for e in subset)
        usage[model] = dict(phases=Counter(e["purpose"] for e in subset),calls=len(subset),counts=counts,stops=Counter(e["stopReason"] for e in subset))
    return dict(case=name,seconds=row["seconds"],calls=len(calls),phases=Counter(e["purpose"] for e in calls),
                planner=planner,usage=usage,routes=routes,workers=[w["status"] for w in d["workers"]],warning=d["warning"],
                files=[e["files"] for e in row["events"] if "files" in e],
                verdicts=[e["verdict"] for e in row["events"] if "verdict" in e],
                diff=next((e["approved"] for e in row["events"] if "approved" in e),None),
                summary=row["answer"].split("```diff")[0][-480:])


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    for flag in ("escalate", "pin-code", "check-escalation", "check-pin-code", "combined", "check-combined"):
        group.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    if args.escalate or args.check_escalation:
        OUT = Path("benchmark/review_mixed_escalate.jsonl")
    if args.pin_code or args.check_pin_code:
        OUT = Path("benchmark/review_mixed_pin_code.jsonl")
    if args.combined or args.check_combined:
        OUT = Path("benchmark/review_mixed_combined.jsonl")
    if args.check_escalation or args.check_pin_code or args.check_combined:
        from check_nano_patch import check
        rows = list(map(json.loads, OUT.read_text().splitlines()))
        assert [r["case"] for r in rows] == list(TASKS)
        results = []
        for row in rows:
            name = row["case"]
            baseline = original(name)
            control = check(name, baseline=baseline)
            assert not control["passed"] and "AssertionError" in control["log"]
            result = (check(name, row["diff"], baseline=baseline) if row["diff"]
                      else dict(passed=False, docs=False, log="No approved preview"))
            results.append(dict(case=name, **result))
            print(name, result)
        OUT.with_name(OUT.stem + "_checks.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in results))
        sys.exit(0 if all(r["passed"] and r["docs"] for r in results) else 1)
    done = list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    assert [r["case"] for r in done] == list(TASKS)[:len(done)]
    with OUT.open("a") as out:
        for name in list(TASKS)[len(done):]:
            result=run(name, escalate=args.escalate or args.combined, pin_code=args.pin_code or args.combined)
            print(json.dumps(result),file=out,flush=True)
            print(name,result["seconds"],result["files"],bool(result["diff"]),flush=True)
