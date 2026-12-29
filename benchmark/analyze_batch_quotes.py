"""Offline scoring of independent fresh calls and selective replacement strategies."""
import json
from collections import Counter
from pathlib import Path

from batch_quotes import (CHALLENGE, DEVELOPMENT, HOLDOUT, NANO, SONNET, SETS,
                          dataset, grade)
from quote_recheck import selected
from quote_scope import select

ARCHIVE = Path(__file__).with_name("batch_quotes.jsonl")
METRICS = ("calls", "tokens", "seconds", "cost")


def load(path=ARCHIVE):
    trials = {}
    for r in map(json.loads, path.read_text().splitlines()):
        key = r["kind"], r["model"], r["mode"]
        assert key not in trials
        trials[key] = r
    return trials


def summary(trials, kinds, model, mode):
    totals = Counter()
    for kind in kinds:
        quoted = mode != "flat"
        primary = trials[kind, model, "quote" if quoted else "flat"]
        rows = primary["rows"]
        totals.update({k: primary[k] for k in METRICS})
        totals.update(files=len(rows))
        if mode in ("retry","scoped"):
            names = (select if mode == "scoped" else selected)(primary)
            if names:
                other = NANO if model == SONNET else SONNET
                rerun = trials[kind, other, mode]
                assert names == [r["file"] for r in rerun["rows"]]
                totals.update({k: rerun[k] for k in METRICS})
                totals.update(rechecked=len(names))
                prior = grade(kind, [r for r in rows if r["file"] in names], True)
                totals.update(false_alarms=prior["exact"])
                totals.update(grade(kind, rerun["rows"], False))
                rows = [r for r in rows if r["file"] not in names]
        totals.update(grade(kind, rows, quoted))
    return totals


def verify(trials):
    expected = set()
    for kind in SETS:
        _, _, files, _ = dataset(kind)
        for model in (NANO, SONNET):
            other = SONNET if model == NANO else NANO
            for mode in ("flat", "quote"):
                expected.add((kind, model, mode))
                r = trials[kind, model, mode]
                assert sorted(files) == [row["file"] for row in r["rows"]]
            primary = trials[kind, model, "quote"]
            if selected(primary):
                expected.add((kind, other, "retry"))
            if model == NANO and kind not in DEVELOPMENT and select(primary):
                expected.add((kind, other, "scoped"))
    assert set(trials) == expected
    for (kind, _, mode), r in trials.items():
        assert len(r["rows"]) == r["size"] <= r["calls"]
        assert r["slots"] == 3 and all(r[k]>0 for k in METRICS)
        for i, row in enumerate(r["rows"], 1):
            assert row["task"] == i and row["inputs"] == [row["file"]]
            assert (row["error"] is None) == (row["data"] is not None)
        assert r["scores"] == grade(kind, r["rows"], mode == "quote")


if __name__ == "__main__":
    runs = load()
    verify(runs)
    for label, group in (("pilot",DEVELOPMENT), ("holdout",HOLDOUT), ("challenge",CHALLENGE), ("all",SETS)):
        for provider in (NANO, SONNET):
            modes = ["flat","quote","retry"]
            if provider == NANO and label in ("holdout", "challenge"):
                modes.append("scoped")
            for method in modes:
                stats = summary(runs, group, provider, method)
                print(label, provider, method, json.dumps(dict(stats)))
    print("Paid totals", {k:sum(r[k] for r in runs.values()) for k in METRICS})
