"""Offline accounting for resume experiments. In-flight requests at process exit are not metered."""

import json
from collections import Counter
from pathlib import Path

from resume_study import NANO, SONNET, data
from routing.score import equal

ROOT = Path(__file__).with_name("resume")
METRICS = ("calls", "tokens", "cost", "seconds")
MODELS = (NANO, SONNET)
SIZES = (10, 25, 50)
EDITS = (5, 20, 50)
STOPS = (25, 50, 90)


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def totals(records):
    out = Counter()
    for r in records:
        if "saved" in r:
            continue
        out.update({k: r[k] for k in METRICS})
        out.update(files=r["n"], exact=r["exact"], reused=len(r["reused"]))
    return dict(out)


def verify(records):
    index = {(r["model"], r["n"], r["phase"]): r for r in records}
    assert len(index) == len(records)
    for model in MODELS:
        for n in SIZES:
            phases = ["ordinary", "cold", "warm", *(f"edit-{pct}" for pct in EDITS)]
            for pct in STOPS:
                phases.extend([f"stop-{pct}", f"restart-{pct}"])
            if n == 10:
                phases.append("serial")
            versions = [0] * n
            before = []
            for phase in phases:
                r = index.pop((model, n, phase))
                assert r["seconds"] > 0
                if phase == "serial":
                    versions = [0] * n
                if phase == "warm":
                    needed = 0
                elif phase.startswith("edit-"):
                    needed = (n * int(phase.split("-")[1]) + 50) // 100
                    for i in range(needed):
                        versions[i] += 1
                elif phase.startswith("restart-"):
                    needed = n - (n * int(phase.split("-")[1]) + 50) // 100
                else:
                    needed = n
                assert r["versions"] == versions
                if phase.startswith("stop-"):
                    saved = (n * int(phase.split("-")[1]) + 50) // 100
                    assert r["saved"] == saved
                    continue
                answers = r["answers"]
                assert len(answers) == n
                assert r["exact"] == sum(
                    equal(answer, data(i, versions[i])) for i, answer in enumerate(answers)
                )
                assert r["calls"] == needed + r["retries"]
                assert (r["tokens"] > 0) == (r["cost"] > 0) == bool(needed)
                assert sorted(set(r["reused"])) == r["reused"]
                assert set(r["reused"]) <= set(range(n)) and len(r["reused"]) == n - needed
                if phase == "cold":
                    before = answers
                if phase == "warm" or phase.startswith("edit-"):
                    assert r["reused"] == list(range(needed, n))
                    assert all(equal(before[i], answers[i]) for i in r["reused"])
                    before = answers
    assert not index


def verify_changes(records):
    phases = [
        "start",
        "unchanged",
        "refresh",
        "after-refresh",
        "switch",
        "same-provider-again",
        "switch-back",
        "new-prompt",
        "new-retry",
        "shared-edit",
        "schema-edit",
        "rename",
        "removed",
        "repeat",
    ]
    assert [r["phase"] for r in records] == phases
    names = [f"parcel-{i:02}.txt" for i in range(6)]
    for r in records:
        phase = r["phase"]
        if phase == "rename":
            names.remove("parcel-05.txt")
            names.insert(0, "first.txt")
        if phase == "removed":
            names.remove("parcel-00.txt")
        assert r["files"] == names
        assert r["model"] == (SONNET if phase in ("switch", "same-provider-again") else NANO)
        if phase in ("start", "switch", "new-prompt", "new-retry", "shared-edit", "schema-edit"):
            expected = names
        elif phase == "refresh":
            expected = ["parcel-04.txt"]
        elif phase == "rename":
            expected = ["first.txt"]
        else:
            expected = []
        assert r["processed"] == expected and r["calls"] == len(expected)
        assert bool(r["cost"]) == bool(r["tokens"]) == bool(expected)


def verify_contracts(records):
    index = {(r["model"], r["phase"]): r for r in records}
    assert len(index) == len(records) == 8
    for model in MODELS:
        for label in ("strict", "nullable"):
            first = index[model, label]
            assert not first["reused"]
            repeat = index[model, label + "-repeat"]
            assert repeat["reused"] == [i for i, x in enumerate(first["answers"]) if x is not None]
            for i in repeat["reused"]:
                assert equal(first["answers"][i], repeat["answers"][i])
            for r in (first, repeat):
                assert r["n"] == len(r["answers"]) == 50
                assert r["versions"] == [3] * 3 + [2] * 7 + [1] * 15 + [0] * 25
                assert r["exact"] == sum(
                    equal(answer, data(i, r["versions"][i])) for i, answer in enumerate(r["answers"])
                )
                assert r["calls"] == 50 - len(r["reused"]) + r["retries"]
                if label == "strict":
                    assert all(x is None or None not in x.values() for x in r["answers"])


def report(records):
    for phase in sorted({r["phase"] for r in records}):
        selected = [r for r in records if r["phase"] == phase]
        if "saved" in selected[0]:
            print(phase, "saved", sum(r["saved"] for r in selected))
        else:
            print(phase, totals(selected))
    print("all completed commands", totals(records))


if __name__ == "__main__":
    runs = load(ROOT / "trials.jsonl")
    changes = load(ROOT / "changes.jsonl")
    contracts = load(ROOT / "contracts.jsonl")
    verify_contracts(contracts)
    verify(runs)
    verify_changes(changes)
    report(runs)
    report(contracts)
    print("invalidation checks", {k: sum(r[k] for r in changes) for k in METRICS})
