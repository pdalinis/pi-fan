"""Validate worker generation limits and summarize fixed-plan trials."""
from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

from analyze_isolation import summarize
from budgets import CAPS, ORDER


def measure(run):
    assert run["style"] == "isolated_brief"
    row = summarize(run)
    events = run["events"]
    requests = [e for e in events if "limit" in e]
    stops = [e for e in events if "stop" in e]
    assert {e["limit"] for e in requests} == {run["cap"]}
    assert {e["worker"] for e in requests} == set(range(1, 7))
    assert Counter((e["worker"],e["purpose"]) for e in requests) == Counter(
        (e["worker"],e["purpose"]) for e in stops)
    assert all(0 <= e["generated"] <= run["cap"] for e in stops)
    assert sum(e["generated"] for e in stops) == row["worker_output"]
    limited = [e for e in stops if e["stop"] == "length"]
    row.update(worker_calls=len(stops), truncated=len(limited),
               affected=len({e["worker"] for e in limited}),
               followups=sum(e.get("purpose") == "follow-up" and "workerInput" in e for e in events),
               parent_limit=sum(e.get("purpose") == "synthesis" and e.get("stopReason") == "length" for e in events))
    return row


if __name__ == "__main__":
    runs = list(map(json.loads, Path("benchmark/budgets.jsonl").read_text().splitlines()))
    assert [r["cap"] for r in runs] == ORDER[:len(runs)]
    rows = list(map(measure,runs))
    keys = ("seconds stage calls tokens uncached cached worker_output worker_calls truncated "
            "affected retries followups done anchors short final_words parent_limit").split()
    print("cap", *keys)
    for cap,row in zip(ORDER,rows):
        print(cap, *(row[k] for k in keys))
    if len(rows) == len(ORDER):
        for cap in CAPS:
            pair = [r for c,r in zip(ORDER,rows) if c == cap]
            print(f"{cap}-avg", *(round(mean(r[k] for r in pair),2) for k in keys))
    elif "--partial" not in sys.argv:
        raise SystemExit("Eight completed trials required")
