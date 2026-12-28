"""Compare saved mixed and single-model live trials, checking model attribution."""
import argparse
import json
from pathlib import Path

from analyze_integrated import summarize
from analyze_sonnet import compare
from mixed import SONNET, check_models, roles
from sonnet import MODEL_ID
from team_board import MODEL


def mixed_result(case, mode):
    parent, worker = roles(mode)
    run = json.loads(Path(f"benchmark/live_{case}_{mode}.jsonl").read_text())
    check_models(run)
    result = summarize(case, mode, parent, worker)
    assert not result["warning"]
    models = {m["model"]: m for m in run["details"]["metrics"]["models"]}
    assert set(models) == {parent, worker}
    for name, model in models.items():
        calls = [e for e in run["events"] if e.get("model") == name and "usage" in e]
        assert model["calls"] == len(calls)
        assert model["tokens"] == sum(e["usage"]["totalTokens"] for e in calls)
        assert abs(model["cost"] - sum(e["usage"]["cost"]["total"] for e in calls)) < 1e-6
    result["estimated_usd"] = round(models[SONNET]["cost"], 6)
    result["models"] = models
    return result


def measure(case, include_c=False):
    previous = compare(case)
    rows = {"A": previous[MODEL], "B": mixed_result(case, "mixed")}
    if include_c:
        rows["C"] = mixed_result(case, "sonnet_parent")
    rows["D"] = previous[MODEL_ID]
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="Include Sonnet parent with local workers")
    args = parser.parse_args()
    rows = {case: measure(case, args.all) for case in ("usage", "proposals")}
    totals = {mode: {k: round(sum(v[mode].get(k, 0) for v in rows.values()), 6)
                     for k in ("seconds","calls","tools","input","output","cacheRead",
                               "totalTokens","estimated_usd","reads","retries")}
              for mode in rows["usage"]}
    print(json.dumps(dict(tasks=rows, totals=totals), indent=2))
