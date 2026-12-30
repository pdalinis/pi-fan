"""Regrade archived Pi replies and reconcile ordered keys, chunk coverage and billed requests."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from record_changes import check
from record_study import event, fixture, holdout
from routing.score import equal

ROOT = Path(__file__).with_name("records")


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def score(run):
    n = run["n"]
    generate = {"events": event, "holdout": holdout}.get(run.get("variant"), fixture)
    expected = [generate(i) for i in range(n)]
    rows = run["rows"]
    assert [r["key"] for r in rows] == [r["id"] for r, _ in expected]
    assert [r["task"] for r in rows] == list(range(1, n + 1))
    chunks = run["chunks"]
    assert len(chunks) == n and sorted(set(chunks)) == list(range(1, max(chunks) + 1))
    assert chunks == sorted(chunks)
    bound = 10 if run["size"] == "auto" else int(run["size"])
    assert max(Counter(chunks).values()) <= bound
    assert len(set(run["retry"])) == len(run["retry"])
    retries = len({chunks[i] for i in run["retry"]})
    meters = run["usage"]
    calls = sum(m["calls"] for m in meters)
    assert all(not m["unpriced"] for m in meters)

    def purpose(name):
        return sum(m["purposes"].get(name, {}).get("calls", 0) for m in meters)

    assert purpose("worker") == max(chunks)
    assert purpose("retry") == retries
    assert calls == max(chunks) + retries + purpose("review")
    signatures = defaultdict(set)
    for chunk, (_, answer) in zip(chunks, expected):
        for key, val in answer.items():
            if val is not None and type(val) is not bool:
                signatures[chunk, key].add(val)
    exact = failed = blank = cross = 0
    for row, chunk, (_, answer) in zip(rows, chunks, expected):
        actual = row["data"]
        if row["error"] or actual is None:
            failed += 1
        elif equal(actual, answer):
            exact += 1
        else:
            blank += int(all(v is None for v in actual.values()))
            cross += int(
                any(not equal(val, answer[k]) and val in signatures[chunk, k] for k, val in actual.items())
            )
    return {
        "exact": exact,
        "failed": failed,
        "blank": blank,
        "cross": cross,
        "calls": calls,
        "retries": retries,
        "tokens": sum(m["tokens"] for m in meters),
        "cost": round(sum(m["cost"] for m in meters), 6),
        "seconds": run["seconds"],
    }


if __name__ == "__main__":
    for path in sorted(ROOT.glob("*.jsonl")):
        if path.stem == "changes":
            changes = load(path)
            for group in (changes[:3], changes[3:]):
                check(group)
                for r in group:
                    print(r["model"], r["stage"], r["reused"], "reused", r["seconds"], "seconds")
            continue
        print(path.stem, "model size exact failed all-null possible-cross calls retries tokens USD seconds")
        for run in load(path):
            print(run["model"].split("/")[0], run["size"], *score(run).values())
