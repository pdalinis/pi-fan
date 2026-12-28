"""Compare the recorded local review decisions with the same held-out Sonnet cases."""
from collections import Counter
import json
from pathlib import Path

from analyze_review_context import load
from review_context import order, fixture
from review_release import BLOCKS
from sharing_runner import MODEL


def local_rows(block, repeat):
    path = Path(f"benchmark/review_minicpm_{block}_{repeat}.jsonl")
    rows = list(map(json.loads,path.read_text().splitlines()))
    assert [(r["case"],r["valid"],r["source"]) for r in rows] == list(order(repeat))
    for r in rows:
        assert r["model"] == "local/" + MODEL
        assert r["calls"] == len(r["replies"]) and r["calls"] in (1,2)
        assert len(r["counts"])==4 and all(n>=0 for n in r["counts"])
        assert r["seconds"]>0
        if "formatError" in r["verdict"]:
            assert r["calls"]==2
        else:
            revisions = r["verdict"]["revisions"]
            assert all(v["worker"]==1 and v["instruction"].strip() for v in revisions)
    return rows


def score(rows):
    decisions = Counter()
    for r in rows:
        changes = r["verdict"].get("revisions")
        if changes is None:
            decisions["invalid"] += 1
        elif r["valid"]:
            decisions["false_alarm" if changes else "accepted"] += 1
        else:
            decisions["caught" if changes else "missed"] += 1
    result = {k:decisions[k] for k in ("caught","missed","accepted","false_alarm","invalid")}
    result.update(seconds=round(sum(r["seconds"] for r in rows),2),
                  calls=sum(r["calls"] for r in rows),
                  tokens=sum(sum(r["counts"]) for r in rows))
    if "replies" in rows[0]:
        result["tool_verdicts"] = sum(r["replies"][-1]["tools"] == ["submit_patch_review"]
                                      and "revisions" in r["verdict"] for r in rows)
    return result


def main():
    for cases in BLOCKS.values():
        for i in range(len(cases)):
            for valid in (False,True):
                fixture(i,valid,cases)
    for name, fetch in (("MiniCPM",local_rows),("Sonnet",lambda b,n:load("review_release_"+b,n))):
        rounds = [[r for block in BLOCKS for r in fetch(block,n)] for n in (0,1)]
        for source in (False,True):
            groups = [[r for r in rows if r["source"]==source] for rows in rounds]
            for tag, group in enumerate(groups + [groups[0]+groups[1]]):
                print(name,"source" if source else "diff",("first","second","total")[tag],score(group))


if __name__=="__main__":
    main()
