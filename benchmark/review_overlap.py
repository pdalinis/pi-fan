"""Offline exploration of longer values that contain a shorter peer's field."""

from collections import Counter, defaultdict

from analyze_review_batches import load
from batch_review.cases import dataset
from routing.score import equal


def overlaps(records, repeat=False):
    candidates = defaultdict(list)
    for name, data in records.items():
        if not data:
            continue
        for k, v in data.items():
            if not isinstance(v, str):
                continue
            for other in records.values():
                short = (other or {}).get(k)
                if not short or not isinstance(short, str):
                    continue
                if v.startswith(short + " "):
                    candidates[k, "after", v[len(short) :]].append((name, short))
                if v.endswith(" " + short):
                    candidates[k, "before", v[: -len(short)]].append((name, short))
    return {
        name
        for matches in candidates.values()
        if not repeat or len({s for _, s in matches}) >= 2
        for name, _ in matches
    }


def score(batches, repeat):
    counts = Counter()
    for b in batches:
        answers = {r["file"]: r.get("review", {}).get("original", r["data"]) for r in b["rows"]}
        gold = dataset(b["group"])[3]
        candidates = overlaps(answers, repeat)
        for name, data in answers.items():
            wrong = not equal(data, gold[name])
            counts.update(
                rows=1, wrong=wrong, flagged=name in candidates, caught=wrong and name in candidates
            )
    return counts


def stress():
    # Every value is valid. Shared product suffixes and place names are intentional.
    names = [
        "Oak",
        "Old Oak",
        "York",
        "New York",
        "East",
        "East Bay",
        "Lake",
        "Lake Bay",
        "Test kit",
        "Test kit Plus",
        "Meter",
        "Meter Plus",
        "Valley",
        "New Valley",
    ]
    return {i: {"name": name} for i, name in enumerate(names)}


if __name__ == "__main__":
    for repeat in (False, True):
        print("require repeated context", repeat)
        for name in ("reminder", "holdout"):
            print(name, score(load(name), repeat))
        print("legitimate overlaps flagged", len(overlaps(stress(), repeat)), "of", len(stress()))
