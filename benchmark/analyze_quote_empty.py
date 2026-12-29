"""Compare three system instructions on the same requested encodings."""
import json
from pathlib import Path

from analyze_quote_candidates import summarize
from quote_empty import KINDS, NANO, SONNET, dataset, score


def verify_empty(records):
    expected = {(k,m,v,b) for k in KINDS for m in (NANO,SONNET)
                for v in ("list","flat") for b in ("original","revised","literal")}
    for r in records:
        expected.remove((r["kind"],r["model"],r["mode"],r["variant"]))
        _, _, files, _ = dataset(r["kind"])
        assert r["slots"] == 3 and r["size"] == len(files) <= r["calls"]
        assert not r["tools"] and all(r[k]>0 for k in ("seconds","tokens","cost"))
        assert [row["file"] for row in r["rows"]] == sorted(files)
        assert all(row["inputs"] == [row["file"]] and row["task"]==i
                   for i,row in enumerate(r["rows"],1))
        assert score(r["kind"],r["rows"],r["mode"]) == r["scores"]
    assert not expected


def summaries(records):
    for model in (NANO,SONNET):
        for mode in ("list","flat"):
            for variant in ("original","revised","literal"):
                group = [r for r in records if (r["mode"],r["model"],r["variant"]) == (mode,model,variant)]
                stats = summarize(group)
                for r in group:
                    truth = dataset(r["kind"])[3]
                    for row in r["rows"]:
                        if mode == "flat" and row["data"]:
                            stats["string_nulls"] += sum(v == "null" for v in row["data"].values())
                        if set(truth[row["file"]].values()) == {None}:
                            stats["empty"] += 1
                            stats["empty_ok"] += score(r["kind"],[row],mode)["exact"]
                yield (model,mode,variant), stats


if __name__ == "__main__":
    archive = Path(__file__).with_name("quote_empty.jsonl")
    records = list(map(json.loads,archive.read_text().splitlines()))
    verify_empty(records)
    for key, stats in summaries(records):
        print(*key,dict(stats))
