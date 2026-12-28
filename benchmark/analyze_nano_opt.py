"""Validate usage, worker routing and completeness for Nano tuning runs."""
import json
from pathlib import Path
from collections import defaultdict
from analyze_nano_matrix import FIELDS, RATES


def load(name):
    path = Path("benchmark/nano_opt_" + name + ".jsonl")
    rows = list(map(json.loads,path.read_text().splitlines()))
    for r in rows:
        assert r["workers"] == ["Done"] * 6
        assert set(r["usage"]) == (set(RATES) if r["pair"] == "C" else {"nano/gpt-5.4-nano"})
        assert r["calls"] == sum(r["phases"].values()) == sum(m["calls"] for m in r["usage"].values())
        assert r["tokens"] == sum(m["totalTokens"] for m in r["usage"].values())
        expected=0
        for model,m in r["usage"].items():
            assert sum(m[f] for f in FIELDS)==m["totalTokens"]
            cost=sum(m[k]*rate for k,rate in zip(FIELDS,RATES[model]))/1e6
            assert abs(cost-m["cost"])<1e-6
            expected+=cost
        assert abs(expected-r["cost"])<1e-6
    return rows


def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r["protocol"],r["pair"],r["parallel"]].append(r)
    for k,g in sorted(groups.items()):
        yield (*k,len(g),*[round(sum(r[m] for r in g),6) for m in
            ("seconds","tokens","cost","calls","tools","prefetched","capped","warning")],
            [r["words"] for r in g])


if __name__=="__main__":
    print("protocol pair slots runs seconds tokens USD calls tools preloaded capped warnings words")
    for p in sorted(Path("benchmark").glob("nano_opt_*.jsonl")):
        print(p)
        for summary in summarize(load(p.stem.removeprefix("nano_opt_"))):
            print(*summary)
