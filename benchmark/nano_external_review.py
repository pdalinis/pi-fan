"""Use the prior blinded Sonnet prompt for frozen-rule selections."""
import json
from pathlib import Path
from nano_external import OUT, ORDER, source
from nano_escalate import SONNET, request_review
from nano_direct import numbers

REVIEWS = Path("benchmark/nano_external_review.jsonl")


def review():
    done = list(map(json.loads, REVIEWS.read_text().splitlines())) if REVIEWS.exists() else []
    rows = list(map(json.loads, OUT.read_text().splitlines()))
    assert [(r["case"], r["protocol"]) for r in rows] == ORDER[:len(rows)]
    assert [r["index"] for r in done] == [i for i,r in enumerate(rows) if r["selected"]][:len(done)]
    with REVIEWS.open("a") as out:
        for i, row in enumerate(rows):
            selected = numbers(row["answer"])
            assert row["selected"] == selected
            if not selected or i in {item["index"] for item in done}:
                continue
            name = row["case"]
            data = dict(question=row["question"], draft=row["answer"], files={name: source(name)})
            result = request_review(data, SONNET, selected)
            print(json.dumps(dict(index=i, **result)), file=out, flush=True)
            print(i, name, selected, result["fixes"], flush=True)


if __name__ == "__main__":
    review()
