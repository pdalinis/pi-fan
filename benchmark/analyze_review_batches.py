"""Offline exact-match scoring, including before/after outcomes for every review."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from batch_review.cases import dataset
from routing.score import equal

ARCHIVE = Path(__file__).with_name("batch_review")


def load(name):
    return [json.loads(line) for line in (ARCHIVE / (name + ".jsonl")).read_text().splitlines()]


def analyze(batches):
    totals = defaultdict(Counter)
    for b in batches:
        _, _, files, gold = dataset(b["group"])
        scores = totals[b["method"]]
        scores.update(seconds=b["seconds"])
        assert [r["file"] for r in b["rows"]] == sorted(files)
        audit = Counter()
        for i, row in enumerate(b["rows"]):
            assert row["task"] == i + 1 and row["inputs"] == [row["file"]]
            review = row.get("review", {})
            status = review.get("status")
            if status:
                audit[status] += 1
                assert ("original" in review) == (status == "corrected")
                assert status in ("corrected", "confirmed", "flagged", "failed", "skipped")
            expected = gold[row["file"]]
            before = equal(review.get("original", row["data"]), expected)
            after = equal(row["data"], expected)
            scores.update(
                rows=1,
                first=before,
                exact=after,
                fixed=after and not before,
                harmed=before and not after,
                missed=not after and not status,
                exposed=not before and bool(status),
                rejected=bool(row["error"]),
            )
        review_calls = 0
        for usage in b["usage"]:
            scores.update({k: usage[k] for k in ("tokens", "calls", "cost")})
            review_calls += usage["purposes"].get("review", {}).get("calls", 0)
        if b["review"] is not None:
            assert b["review"]["selected"] == sum(audit.values())
            assert b["review"]["calls"] == review_calls
            assert all(b["review"][k] == v for k, v in audit.items())
            scores.update(audit)
        else:
            assert not audit and not review_calls
        scores.update(reviews=review_calls)
    return totals


def report(batches):
    fields = "rows first exact fixed harmed missed exposed rejected reviews corrected confirmed flagged failed calls tokens"
    print("method", fields, "seconds USD")
    for key, s in sorted(analyze(batches).items()):
        print(key, *(s[k] for k in fields.split()), round(s["seconds"], 2), round(s["cost"], 5))


if __name__ == "__main__":
    for trial in ("pilot", "reminder", "holdout"):
        print(trial)
        report(load(trial))
    print("combined reminder and holdout")
    report(load("reminder") + load("holdout"))
    from review_controls import cases

    _, truth, _ = cases()
    for run in load("paired"):
        print(
            run["method"],
            sum(equal(r["data"], truth[r["file"]]) for r in run["rows"]),
            "exact",
            sum(m["calls"] for m in run["usage"]),
            "new calls",
        )
