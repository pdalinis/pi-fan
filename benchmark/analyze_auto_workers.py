"""Reduce instrumented worker trials to per-run measurements and rubric scores."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from auto_workers import schedule, MODES


def reduce_run(row):
    events = row["events"]
    calls = [e for e in events if "purpose" in e]
    models = row["metrics"]["models"]
    assert len(models) == 1 and len(calls) == models[0]["calls"]
    usage = [e.get("usage") or {} for e in calls]
    tokens = sum(u.get("totalTokens", 0) for u in usage)
    assert tokens == models[0]["tokens"]
    tools = [e for e in events if "tool" in e]
    board = [e["args"] for e in tools if e["tool"] == "team_board"]
    deliveries = sum(e.get("notes", 0) for e in events)
    assert row["enabled"] or not (board or deliveries)
    assert row["mode"] != "never" or not row["enabled"]
    reads = [Path(e["args"]["path"]).name for e in tools if e["tool"] == "read" and e["args"].get("path")]
    assert len(row["workers"]) == 2
    return dict((k, row[k]) for k in ("backend", "round", "case", "mode", "enabled",
                                      "seconds", "workers", "warning", "answer")) | dict(
        model=models[0]["model"], tokens=tokens, calls=len(calls),
        purposes=dict(Counter(e["purpose"] for e in calls)),
        **{key: sum(u.get(key, 0) for u in usage) for key in ("input", "output", "cacheRead", "cacheWrite")},
        zero_usage=sum(not u.get("totalTokens") for u in usage),
        cost_usd=round(models[0]["cost"], 6) if row["backend"] == "sonnet" and not models[0]["unpriced"] else None,
        tools=len(tools), reads=len(reads), repeated_reads=len(reads)-len(set(reads)),
        lookups=sum("update" not in args for args in board),
        posts=sum("update" in args for args in board), deliveries=deliveries)


def load_runs(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def validate(rows):
    for model in ("local", "sonnet"):
        group = [r for r in rows if r["backend"] == model]
        if group:
            assert len({r["model"] for r in group}) == 1
            assert [(r["round"], r["case"], r["mode"]) for r in group] == list(schedule())
    assert rows and all(r["backend"] in ("local", "sonnet") for r in rows)
    for r in rows:
        missed = r["missed"]
        assert sorted(set(missed)) == missed and all(1 <= n <= 8 for n in missed)


def summarize(rows):
    validate(rows)
    for backend in sorted({r["backend"] for r in rows}):
        for case in ("independent", "overlap", "both"):
            for mode in MODES:
                group = [r for r in rows if r["backend"] == backend and r["mode"] == mode
                         and (case == "both" or case == r["case"])]
                sums = {k: sum(r[k] for r in group) for k in
                        ("enabled", "tokens", "calls", "input", "output", "cacheRead", "cacheWrite",
                         "zero_usage", "tools", "reads", "repeated_reads", "lookups", "posts", "deliveries", "warning")}
                yield dict(backend=backend, case=case, mode=mode, runs=len(group),
                           checks=sum(8-len(r["missed"]) for r in group),
                           median_seconds=median(r["seconds"] for r in group),
                           seconds=round(sum(r["seconds"] for r in group), 2),
                           cost_usd=round(sum(r["cost_usd"] for r in group), 6)
                           if all(r["cost_usd"] is not None for r in group) else None, **sums)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", default=["benchmark/auto_workers.jsonl"])
    parser.add_argument("--reduce", action="store_true", help="Read instrumented trials before grading")
    args = parser.parse_args()
    rows = [r for f in args.files for r in load_runs(f)]
    for result in (map(reduce_run, rows) if args.reduce else summarize(rows)):
        print(json.dumps(result))
