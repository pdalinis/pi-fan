"""Recompute trial groups and verify inputs, ordering and the selective recheck policy."""
from collections import Counter
import json
from pathlib import Path
from batch_quotes import NANO, SONNET, dataset, grade, extract
from files_only_cases import FRESH

TOOLS = ("museum", "roster", "pass", "trial")
METRICS = ("seconds","calls","tokens","cost")


def total(records):
    stats = Counter()
    for r in records:
        stats.update(r["scores"])
        stats.update({key:r[key] for key in METRICS})
        stats.update(files=r["size"], tools=len(r["tools"]))
    return stats


def read(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def group(label, records):
    for model in (NANO, SONNET):
        for mode in sorted({r["mode"] for r in records}):
            for slots, limited in ((3,False),(3,True),(1,True)):
                rows = [r for r in records if (r["model"],r["mode"],r["slots"],r["restricted"]) ==
                        (model,mode,slots,limited) and not r.get("retry")]
                if rows:
                    yield (label, model.split("/")[0], mode, slots, limited), total(rows)


def validate(records, fresh):
    index = {}
    for r in records:
        kind, model, mode = r["kind"],r["model"],r["mode"]
        key = (kind, model, mode, r["slots"], r["restricted"], r.get("retry", False))
        assert key not in index, key
        index[key] = r
        assert len(r["rows"]) == r["size"] <= r["calls"]
        assert all(r[k] > 0 for k in METRICS)
        assert not r["restricted"] or not r["tools"]
        assert r["scores"] == grade(kind, r["rows"], mode=="quote")
        _, _, files, _ = dataset(kind)
        if not r.get("retry"):
            assert [row["file"] for row in r["rows"]] == sorted(files)
        for i,row in enumerate(r["rows"], 1):
            assert row["task"] == i and row["inputs"] == [row["file"]]
            assert (row["error"] is None) == (row["data"] is not None)
    expected = set()
    for kind in FRESH if fresh else TOOLS:
        for model, other in ((NANO,SONNET),(SONNET,NANO)):
            for mode in (("flat",) if fresh else ("flat","quote")):
                for limited in (True,False):
                    expected.add((kind,model,mode,3,limited,False))
            if fresh:
                expected.add((kind,model,"flat",1,True,False))
                _, keys, _, _ = dataset(kind)
                trial = index[kind,model,"flat",3,True,False]
                failed = [row["file"] for row in trial["rows"] if extract(row["data"],keys,False) is None]
                if failed:
                    key = (kind,other,"flat",3,True,True)
                    expected.add(key)
                    assert failed == [row["file"] for row in index[key]["rows"]]
    assert set(index) == expected


if __name__ == "__main__":
    for name in ("quote_tools","files_only"):
        records = read(Path(__file__).with_name(name+".jsonl"))
        validate(records, name == "files_only")
        for key, stats in group(name, records):
            print(*key, dict(stats))
        for r in records:
            if r.get("retry"):
                print("Recheck", r["model"],r["kind"],dict(total([r])))
        print("Paid totals", {k:sum(r[k] for r in records) for k in METRICS})
