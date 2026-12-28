"""Validate usage against configured prices and combine two six-question runs."""
import json
from pathlib import Path

RATES = {"nano/gpt-5.4-nano": (.20,.02,.20,1.25),
         "litellm/claude-sonnet-5": (2,.20,2.5,10)}
FIELDS = ("input","cacheRead","cacheWrite","output")


def aggregate(protocol):
    rows = list(map(json.loads,Path(f"benchmark/nano_{protocol}.jsonl").read_text().splitlines()))
    assert len(rows)==8
    for r in rows:
        assert r["protocol"]==protocol
        assert sum(r["phases"].values())==r["calls"]==sum(m["calls"] for m in r["usage"].values())
        assert sum(m["totalTokens"] for m in r["usage"].values())==r["tokens"]
        for name, m in r["usage"].items():
            assert sum(m[f] for f in FIELDS)==m["totalTokens"]
            expected=sum(rate*m[f] for rate,f in zip(RATES[name],FIELDS))/1e6
            assert abs(m["cost"]-expected)<1e-6, (name,m,expected)
        assert abs(r["cost"]-sum(m["cost"] for m in r["usage"].values()))<1e-6
    for key in "ABCD":
        pair=sorted((r for r in rows if r["pair"]==key),key=lambda r:r["case"], reverse=True)
        assert [r["case"] for r in pair]==["usage","proposals"]
        yield dict(pair=key,**{k:round(sum(r[k] for r in pair),8) for k in ("seconds","calls","tools","tokens","cost")},
                   **{f:sum(m[f] for r in pair for m in r["usage"].values()) for f in FIELDS},
                   words=[r["words"] for r in pair],warnings=sum(r["warning"] for r in pair))


if __name__=="__main__":
    for protocol in ("focused","release"):
        print(protocol)
        for record in aggregate(protocol):
            print(json.dumps(record))
