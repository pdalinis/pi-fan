"""Verify executable controls and paired Sonnet review trials offline."""
import json
from pathlib import Path

from review_context import fixture, order
from review_candidate import SUITES
import review_holdout
from review_release import BLOCKS

RATES = (2, .2, 2.5, 10)  # input, cached, written, output per million


def summarize(rows):
    rejected = [r for r in rows if r["verdict"]["revisions"]]
    return dict(caught=sum(not r["valid"] for r in rejected),
                false_alarms=sum(r["valid"] for r in rejected),
                seconds=round(sum(r["seconds"] for r in rows), 2),
                tokens=sum(sum(r["counts"]) for r in rows),
                calls=sum(r["calls"] for r in rows),
                usd=round(sum(sum(a*b for a,b in zip(r["counts"], RATES)) for r in rows)/1e6, 7))


def gate(baseline, candidate):
    return (candidate["caught"] >= baseline["caught"] + 2
            and candidate["false_alarms"] <= baseline["false_alarms"]
            and candidate["usd"] <= 1.25 * baseline["usd"])


def load(prefix, variant):
    path = Path(f"benchmark/{prefix}_{variant}.jsonl")
    rows = list(map(json.loads, path.read_text().splitlines()))
    expected = list(order(variant)) if isinstance(variant,int) else [k for k in order(0) if k[2]]
    assert [(r["case"],r["valid"],r["source"]) for r in rows] == expected, path
    for r in rows:
        assert isinstance(r["verdict"]["revisions"], list) and r["calls"] in (1, 2)
        assert all(v["worker"] == 1 and v["instruction"].strip() for v in r["verdict"]["revisions"])
        assert len(r["counts"]) == 4 and all(n >= 0 for n in r["counts"])
        assert r["seconds"] > 0
    return rows


def report(label, rows):
    baseline, candidate = [summarize([r for r in rows if r["source"] == mode]) for mode in (False, True)]
    passed = gate(baseline, candidate)
    print(label, "diff", baseline, "source", candidate, "gate", passed)
    return passed


def main():
    for prefix, cases in {**SUITES,"review_holdout":review_holdout.CASES}.items():
        for i in range(len(cases)):
            same = fixture(i, True, cases)[3] == fixture(i, False, cases)[3]
            assert same == (prefix not in ("review_context","review_holdout") or i not in (3,7))
    for block in BLOCKS.values():
        for i in range(len(block)):
            for valid in (True,False):
                fixture(i, valid, block)
    for repeat in (0, 1):
        full = []
        for prefix in SUITES:
            rows = load(prefix, repeat)
            report(f"{prefix} {repeat}", rows)
            full.extend(rows)
        report(f"helpers and callers {repeat}", full[:64])
        report(f"all exploratory {repeat}", full)
        report(f"original holdout {repeat}", load("review_holdout", repeat))
        validation = [r for key in BLOCKS for r in load(f"review_release_{key}", repeat)]
        if not report(f"proposed holdout {repeat}", validation):
            raise ValueError("Saved release evidence failed the review criteria")
    controls = [r for p in SUITES for r in load(p, 0) if not r["source"]]
    for prompt in ("candidate","trace","proposed"):
        rows = [r for p in SUITES for r in load(p, prompt)]
        report(prompt, controls + rows)


if __name__ == "__main__":
    main()
