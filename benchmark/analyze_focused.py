"""Reconcile both configuration C variants with the raw Pi traces."""
import json
from pathlib import Path

from analyze_mixed import mixed_result


def measure(case, mode):
    result = mixed_result(case, mode)
    d = json.loads(Path(f"benchmark/live_{case}_{mode}.jsonl").read_text())["details"]
    result["followups"] = [w["recovery"] for w in d["workers"] if (w.get("recovery") or {}).get("followup")]
    if mode == "focused":
        assert all(item["reason"] in ("missing_fact", "conflict") for item in result["followups"])
    result["followup_seconds"] = sum(t["elapsedMs"] for t in d["metrics"]["timings"]
                                      if t["label"] == "Follow-up") / 1000
    result["workers_recalled"] = len(result["followups"])
    return result


if __name__ == "__main__":
    modes = ("sonnet_parent", "focused")
    tasks = {case: {m: measure(case, m) for m in modes} for case in ("usage", "proposals")}
    totals = {m: {key: round(sum(t[m][key] for t in tasks.values()), 6)
                  for key in ("seconds", "calls", "tools", "totalTokens", "estimated_usd", "workers_recalled",
                              "input", "output", "cacheRead", "followup_seconds")} for m in modes}
    print(json.dumps(dict(tasks=tasks, totals=totals), indent=2))
