"""Check fixed assignments, count file-tool calls and summarize two paired blocks."""
from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

from components import MODES, ORDER


def measure(run):
    mode = run["mode"]
    assert (run["reuse_reads"], run["inject"]) == MODES[mode]
    assert run["fixed"] and run["parallel"] == 3
    details = run["details"]
    workers = details["workers"]
    plan = json.loads(Path("benchmark/review_plan.json").read_text())
    assert [w["task"] for w in workers] == [t["task"] for t in plan["tasks"]]
    counts = Counter()
    counts["seconds"] = run["seconds"]
    counts["stage"] = sum(t["elapsedMs"] for t in details["metrics"]["timings"]) / 1000
    counts["tool_ms"] = sum(w["toolMs"] for w in workers)
    counts["retries"] = sum(bool(w.get("retry")) for w in workers)
    counts["done"] = sum(w["status"] == "Done" for w in workers)
    for event in run["events"]:
        if "usage" in event:
            assert event["purpose"] != "planning"
            counts["calls"] += 1
            for k in ("input", "output", "cacheRead", "totalTokens"):
                counts[k] += event["usage"][k]
            if not event["usage"]["totalTokens"]:
                counts["no_usage"] += 1
        if event.get("tool") == "read":
            counts["reads"] += 1
        if "reuse" in event:
            counts[event["reuse"]] += 1
            if event["reuse"] != "miss":
                assert run["reuse_reads"]
                counts["peer" if event["worker"] != event["owner"] else "self"] += 1
        for peer in event.get("activity", []):
            assert run["inject"] and event["worker"] != peer["worker"]
            for action in peer["actions"]:
                counts["excerpts"] += 1
                counts["chars"] += len(action["text"])
                assert len(action["text"]) <= 2400
                assert action["path"] in ("patches.js", "test/patches.test.js")
                lines = Path(action["path"]).read_text().split("\n")
                start = action["offset"] - 1
                assert action["text"] == "\n".join(lines[start:start + action["limit"]])
    assert counts["reads"] == counts["miss"] + counts["completed"] + counts["inflight"]
    assert counts["totalTokens"] == sum(m["tokens"] for m in details["metrics"]["models"])
    return counts


if __name__ == "__main__":
    runs = list(map(json.loads, Path("benchmark/components.jsonl").read_text().splitlines()))
    assert len({r["details"]["question"] for r in runs}) <= 1
    fields = "seconds stage calls totalTokens input output cacheRead reads miss peer self inflight excerpts chars retries done tool_ms no_usage".split()
    print("mode", *fields)
    rows = []
    for i, r in enumerate(runs):
        assert r["mode"] == ORDER[i]
        row = measure(r)
        rows.append(row)
        print(r["mode"], *(row[k] for k in fields))
    if len(rows) == len(ORDER):
        for mode in MODES:
            pair = [r for m,r in zip(ORDER, rows) if m == mode]
            print(mode+"-avg", *(round(mean(r[k] for r in pair), 2) for k in fields))
    elif "--partial" not in sys.argv:
        raise SystemExit("Eight completed trials required")
