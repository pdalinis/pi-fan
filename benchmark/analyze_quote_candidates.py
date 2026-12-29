"""Offline recomputation of main scores and checks for support, omissions and disagreement."""
from collections import Counter
import json
from pathlib import Path
from quote_candidates import (NANO, SONNET, CHALLENGE, FRESH, VARIANTS, dataset, reconcile, score)
from batch_quotes import extract


def validate(runs):
    expected = {(k,m,v) for k in (*FRESH, *CHALLENGE) for m in (NANO,SONNET) for v in VARIANTS}
    assert len(runs) == len(expected)
    for r in runs:
        kind, mode = r["kind"],r["mode"]
        expected.remove((kind, r["model"], mode))
        _, _, files, _ = dataset(kind)
        assert [row["file"] for row in r["rows"]] == sorted(files)
        assert all(row["inputs"] == [row["file"]] and row["task"] == i
                   for i,row in enumerate(r["rows"],1))
        assert not r["tools"] and r["slots"] == 3 and r["size"] == len(files) <= r["calls"]
        assert all(r[k] > 0 for k in ("cost","seconds","tokens"))
        assert score(kind,r["rows"],mode) == r["scores"]
    assert not expected


def summarize(runs):
    out = Counter()
    for r in runs:
        out.update(r["scores"])
        out.update({k:r[k] for k in ("calls","size","seconds","tokens","cost")})
        _, keys, files, truth = dataset(r["kind"])
        for row in r["rows"]:
            name, data = row["file"], row["data"]
            if r["mode"] == "list":
                answers, errors = reconcile(data, keys, files[name])
                for issue in errors:
                    out["failed_"+issue] += 1
            else:
                answers = extract(data, keys, r["mode"]=="quote")
            for field, gold in truth[name].items():
                if gold == "-":
                    out["disputed"] += 1
                    if answers is not None and answers[field] is None:
                        out["disputed_null"] += 1
                        if r["mode"] == "list" and len({pair["value"] for pair in data[field]}) >= 2:
                            out["disputed_multiple"] += 1
    return out


if __name__ == "__main__":
    records = list(map(json.loads,Path(__file__).with_name("quote_candidates.jsonl").read_text().splitlines()))
    validate(records)
    for provider in (NANO,SONNET):
        for method in VARIANTS:
            stats = summarize([r for r in records if r["model"] == provider and r["mode"] == method])
            print(provider,method,dict(stats))
    print("Totals", {k:sum(r[k] for r in records) for k in ("calls","tokens","cost")})
