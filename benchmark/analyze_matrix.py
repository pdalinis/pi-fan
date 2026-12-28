"""Reconcile Pi usage and compare live runs separately from the controlled replays."""
from collections import Counter
import json
from pathlib import Path

from analyze_integrated import summarize
from mixed import SONNET, check_models
from review_matrix import PAIRS
from transfer import SETS


def verify(run, key):
    check_models(run, PAIRS[key])
    calls = [e for e in run["events"] if "usage" in e]
    counts = Counter(e["model"] for e in calls)
    models = run["details"]["metrics"]["models"]
    assert counts == {m["model"]:m["calls"] for m in models if m["calls"]}
    for m in models:
        usage = [e["usage"] for e in calls if e["model"] == m["model"]]
        assert sum(u["totalTokens"] for u in usage) == m["tokens"]
        assert abs(sum(u["cost"]["total"] for u in usage) - m["cost"]) < 1e-6
    workers = run["details"]["workers"]
    requests = {i:w["recovery"] for i,w in enumerate(workers,1) if (w.get("recovery") or {}).get("followup")}
    return dict(estimated_usd=round(sum(m["cost"] for m in models if m["model"] == SONNET), 6),
                requested=requests, recalled=len(requests), model_calls=dict(counts))


def measure(case, key):
    mode = "matrix_" + key
    run = json.loads(Path(f"benchmark/live_{case}_{mode}.jsonl").read_text())
    result = summarize(case, mode, *PAIRS[key])
    result.update(verify(run,key))
    return result


def check(key, condition):
    run = json.loads(Path(f"benchmark/check_{key}_{condition}.jsonl").read_text())
    assert run["fixed"] and run["mode"] == condition
    assert all(e.get("purpose") not in ("planning","worker") for e in run["events"])
    result = verify(run,key)
    result.update(answer=run["answer"].removeprefix(run["details"]["question"]).strip(),
                  seconds=run["seconds"], expected=[6] if condition == "missing" else [])
    result["review_stops"] = [e["stopReason"] for e in run["events"] if e.get("purpose") == "synthesis"]
    result["delivered"] = bool(result["answer"]) and not run["details"]["warning"]
    result["words"] = len(result["answer"].split()) if result["delivered"] else 0
    result["correct_selection"] = sorted(result["requested"]) == result["expected"]
    return result


def analyze():
    tasks = {case:{key:measure(case,key) for key in PAIRS} for case in SETS}
    totals = {k:{f:round(sum(t[k][f] for t in tasks.values()),6)
                 for f in ("seconds","calls","tools","recalled","retries","estimated_usd",
                           "input","output","cacheRead","totalTokens")} for k in PAIRS}
    checks = {k:{c:check(k,c) for c in ("complete","missing")} for k in ("B","D")}
    return dict(tasks=tasks, totals=totals, checks=checks)


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
