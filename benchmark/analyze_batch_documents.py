"""Recompute exact scores and a separate trailing-period sensitivity check offline."""
import json
from collections import Counter
from pathlib import Path
from batch_documents import NANO, SONNET, dataset, grade


def summarize(runs):
    totals = Counter()
    for r in runs:
        _, truth, _, _ = dataset(r["kind"])
        scores = grade(r["kind"], r["rows"])
        assert scores == r["scores"]
        totals.update(scores)
        totals.update({key: r[key] for key in ("calls", "tokens", "seconds", "cost")})
        for row in r["rows"]:
            for field, value in truth[row["file"]].items():
                if (row["data"] or {}).get(field) == value + ".":
                    totals["extra_period"] += 1
    return totals


if __name__ == "__main__":
    runs = [json.loads(line) for line in Path(__file__).with_name("batch_documents.jsonl").read_text().splitlines()]
    for model in (NANO, SONNET):
        for slots, check in ((1, False), (3, False), (3, True)):
            group = [r for r in runs if (r["model"], r["slots"], r["check"]) == (model, slots, check)]
            print(model, slots, check, dict(summarize(group)))
