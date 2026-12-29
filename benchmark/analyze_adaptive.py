"""Rescore live trials without credentials, inputs or network access."""

import json
from collections import Counter
from pathlib import Path

from adaptive.inputs import TASKS
from routing.live import NANO, SONNET
from routing.score import equal, valid

ARCHIVE = Path(__file__).with_name("adaptive") / "results"
BASE = {"C": "A", "E": "D", "F": "A", "G": "A", "H": "A"}
METRICS = ("calls", "tokens", "seconds", "cost")


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def exact(row):
    return int(equal(row["data"], row["gold"]))


def summarize(records, guard=False):
    result = {}
    index = {(r["kind"], r["method"]): r for r in records}
    assert len(index) == len(records)
    for (kind, method), r in index.items():
        totals = result.setdefault(method, Counter())
        parent = index[kind, BASE[method]] if method in BASE else None
        for run in [parent, r] if parent else [r]:
            totals.update({key: run[key] for key in METRICS})
            totals["premium"] += sum(m["calls"] for m in run["usage"] if m["model"] == SONNET)
        rows = {row["file"]: row for row in (parent or r)["rows"]}
        if parent:
            for row in r["rows"]:
                old = rows[row["file"]]
                assert old["model"] == NANO and row["model"] == (NANO if method == "G" else SONNET)
                assert old["sha"] == row["sha"] and old["gold"] == row["gold"]
                totals["reviewed"] += 1
                totals["false"] += exact(old)
                if guard and row["risk"] >= old["risk"]:
                    totals["rejected"] += 1
                    continue
                totals["fixed"] += int(not exact(old) and exact(row))
                totals["broken"] += int(exact(old) and not exact(row))
                rows[row["file"]] = row
        if method == "F":
            totals["over"] += int(r["cost"] + parent["cost"] > r["budget"])
        for row in rows.values():
            totals["files"] += 1
            totals["exact"] += exact(row)
            totals["invalid"] += row["data"] is None
            totals["fields"] += (
                sum(equal(row["data"][k], v) for k, v in row["gold"].items()) if row["data"] else 0
            )
    return result


def verify(records):
    for r in records:
        method = r["method"]
        assert r["slots"] in (1, 3) and not r.get("faults")
        assert r["calls"] == len(r["rows"])
        assert all(abs(sum(m[k] for m in r["usage"]) - r[k]) < 1e-8 for k in ("cost", "tokens", "calls"))
        assert all(not m["unpriced"] for m in r["usage"])
        assert [row["task"] for row in r["rows"]] == list(range(1, len(r["rows"]) + 1))
        assert len({row["sha"] for row in r["rows"]}) == len(r["rows"])
        assert [x["file"] for x in r["rows"]] == sorted(x["file"] for x in r["rows"])
        if method not in BASE:
            assert len(r["rows"]) == 12
        schema = TASKS[r["kind"].split("-")[0]][1]
        for row in r["rows"]:
            assert valid(schema, row["gold"])
            assert bool(row["error"]) == (row["data"] is None)
            assert row["data"] is None or valid(schema, row["data"])
            assert row["inputs"] == [row["file"]]
            if method != "D":
                assert row["model"] == (NANO if method in "AGIJ" else SONNET)
        if method == "D":
            assert sum(row["model"] == SONNET for row in r["rows"]) == 3
        if method in BASE:
            (parent,) = [b for b in records if b["method"] == BASE[method] and b["kind"] == r["kind"]]
            flags = [x["file"] for x in parent["rows"] if x["model"] == NANO and x["risk"]]
            selected = [x["file"] for x in r["rows"]]
            if method == "F":
                assert set(selected) <= set(flags)
            else:
                assert selected == flags


def replay(records):
    """Compare the same saved A/B answers under the actual D selections and random triples."""
    from itertools import combinations

    dist = Counter({0: 1})
    selected_gain = 0
    for batch in records:
        if batch["method"] != "D":
            continue

        def scores(method, kind=batch["kind"]):
            (run,) = [r for r in records if r["kind"] == kind and r["method"] == method]
            return {row["sha"]: exact(row) for row in run["rows"]}

        a, b = scores("A"), scores("B")
        deltas = {key: b[key] - a[key] for key in a}
        selected_gain += sum(deltas[row["sha"]] for row in batch["rows"] if row["model"] == SONNET)
        choices = Counter(sum(triple) for triple in combinations(deltas.values(), 3))
        updated = Counter()
        for gain, n in dist.items():
            for delta, k in choices.items():
                updated[gain + delta] += n * k
        dist = updated
    total = sum(dist.values())
    return {
        "gain": selected_gain,
        "random_mean": sum(d * n for d, n in dist.items()) / total,
        "fraction_matching": sum(n for d, n in dist.items() if d >= selected_gain) / total,
    }


def report(records):
    verify(records)
    if any(r["method"] == "D" for r in records):
        print("D replay", replay(records))
    if any(r["method"] == "I" for r in records):
        counts = Counter((row["flagged"], exact(row)) for r in records for row in r["rows"])
        print("Confidence (flagged, correct)", dict(counts))
    for method, stats in sorted(summarize(records).items()):
        print(method, " ".join(f"{k}={round(v, 6)}" for k, v in stats.items()))

    for method, stats in sorted(summarize(records, guard=True).items()):
        if method in BASE:
            print(
                method,
                "guarded",
                stats["exact"],
                "fixed",
                stats["fixed"],
                "broken",
                stats["broken"],
                "rejected",
                stats["rejected"],
            )


def verify_sources(records, bank):
    """Optional local audit of the inputs, keys, risk checks and model selections."""
    from adaptive.inputs import materialize
    from adaptive.policies import choose, direct, suspicious

    for run in records:
        kind = run["kind"]
        samples = bank[kind]
        prompt, schema, files, truth = materialize(kind, samples)
        for row in run["rows"]:
            name = row["file"]
            sha, (ref, _, _) = samples[list(files).index(name)]
            assert (row["sha"], row["ref"], row["gold"]) == (sha, ref, truth[name]), ref
            if "risk" in row:
                assert row["risk"] == suspicious(files[name], row["data"])
        if run["method"] == "D":
            assert sorted(direct(files)) == [x["file"] for x in run["rows"] if x["model"] == SONNET]
        if run["method"] == "F":
            (base,) = [r for r in records if r["kind"] == kind and r["method"] == "A"]
            assert choose(
                base["rows"], files, prompt, schema, run["budget"] - base["cost"], run["rates"]
            ) == [x["file"] for x in run["rows"]]


if __name__ == "__main__":
    import argparse

    from adaptive.inputs import groups

    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--check-inputs", action="store_true")
    args = parser.parse_args()
    paths = args.paths or sorted(ARCHIVE.glob("*.jsonl"))
    if args.check_inputs:
        bank = dict(groups(include_semantic=True))
    paid = Counter()
    for path in paths:
        rows = load(path)
        if args.check_inputs:
            verify_sources(rows, bank)
        print(Path(path).stem)
        if Path(path).stem == "prompts":
            for original in (True, False):
                print("original" if original else "reminder")
                report([r for r in rows if r["original"] == original])
        else:
            report(rows)
        for r in rows:
            paid.update({key: r[key] for key in METRICS})
    print("Actual totals", dict(paid))
