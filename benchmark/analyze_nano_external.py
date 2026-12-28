"""Validate the paired external-repository trial and summarize measured usage offline."""
import json
from analyze_nano_escalate import merge
from analyze_nano_matrix import FIELDS, RATES
from nano_direct import numbers
from nano_external import OUT, ORDER
from nano_external_review import REVIEWS
from nano_matrix import NANO, SONNET


def validate():
    rows = list(map(json.loads, OUT.read_text().splitlines()))
    assert [(r["case"], r["protocol"]) for r in rows] == ORDER
    reviews = list(map(json.loads, REVIEWS.read_text().splitlines()))
    assert [r["index"] for r in reviews] == [i for i, r in enumerate(rows) if r["selected"]]
    lookup = {r["index"]: r for r in reviews}
    for i, row in enumerate(rows):
        assert row["workers"] == ["Done"] * 6 and not row["warning"]
        assert row["parallel"] == 3 and set(row["usage"]) == {NANO}
        usage = row["usage"][NANO]
        assert row["calls"] == usage["calls"] == sum(row["phases"].values())
        assert sum(usage[k] for k in FIELDS) == row["tokens"]
        assert abs(sum(usage[k]*rate for k,rate in zip(FIELDS,RATES[NANO]))/1e6-row["cost"]) < 1e-7
        assert numbers(row["answer"]) == row["selected"]
        extra = lookup.get(i)
        if extra:
            assert extra["model"] == SONNET and SONNET.endswith("/"+extra["served"])
            assert sum(extra["counts"]) == extra["tokens"]
            assert abs(sum(a*b for a,b in zip(extra["counts"],RATES[SONNET]))/1e6-extra["cost"]) < 1e-7
            assert set(extra["fixes"]) == set(row["selected"])
        answer = merge(row["answer"], extra["fixes"]) if extra else row["answer"]
        print(i, row["case"], row["protocol"], row["selected"], row["words"], len(answer.split()))
    for label, extra in (("draft", []), ("selective", reviews)):
        print(label, sum(r["calls"] for r in rows) + len(extra),
              {f: round(sum(r[f] for r in rows+extra), 7) for f in ("tokens", "cost", "seconds")})


if __name__ == "__main__":
    validate()
