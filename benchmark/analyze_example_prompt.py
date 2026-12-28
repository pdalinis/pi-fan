"""Audit paired inputs and separate verdict accuracy from specific diagnostic quality."""
from hashlib import sha256
import json
from review_example_prompt import OUT, EXTRA, ORDER, MODES, data_for, options
from review_repo_context import HOST, RATES, encode, size

BROKEN={1,2,3,4,8,11,13,14}


def load(budget="4k",path=OUT):
    rows=list(map(json.loads,path.read_text().splitlines()))
    assert [(r["index"],r["mode"]) for r in rows]==ORDER
    # Manual assessment of the saved summary and correction for the README author.
    # Regrade new outputs. Positions are zero-based JSONL rows.
    diagnosed={
        "5738b7d85eff54dd5de0922ab58765b5bb622e973bef15776204fb17cf07b94b":
            {16,17,22,23,26,34,36,37,40,41,46,47,56},
        "311d1c31e11efcfc145f9b469e67a17f6d54a56392b4e1fb9bf8249f27e983ac":
            {7,17,26,29,34,35,36,37,47,57},
    }.get(sha256(path.read_bytes()).hexdigest())
    for pos,r in enumerate(rows):
        if diagnosed is not None:
            r["diagnosed"]=pos in diagnosed
            revisions=r["verdict"].get("revisions",[])
            if r["diagnosed"]:
                assert r["index"] in BROKEN and any(v["worker"]==2 for v in revisions)
            r["docs_only"]=r["diagnosed"] and all(v["worker"]==2 for v in revisions)
        i=r["index"]
        data=data_for(i,budget)
        source=data.get("proposedSource",{})
        assert r["inputHash"]==sha256(encode(data).encode()).hexdigest()
        assert {k:v for k,v in data.items() if k!="proposedSource"}==data_for(i)
        assert r["sourceBytes"]==(size(source) if source else 0) and r["files"]==list(source)
        assert r["extraHash"]==sha256((EXTRA if r["mode"]=="trace" else "").encode()).hexdigest()
        assert r["model"]==HOST
        assert r["calls"] in (1,2) and r["seconds"]>0 and min(r["counts"])>=0
        assert abs(sum(a*b for a,b in zip(r["counts"],RATES[HOST],strict=True))/1e6-r["cost"])<1e-8
        r["position"]=pos
    return rows


def summarize(rows):
    for mode in MODES:
        group=[r for r in rows if r["mode"]==mode]
        broken=[r for r in group if r["index"] in BROKEN]
        working=[r for r in group if r["index"] not in BROKEN]
        print(mode,len(group),dict(
            diagnosed=sum(r["diagnosed"] for r in broken) if "diagnosed" in group[0] else "ungraded",
            docs_only=sum(r["docs_only"] for r in broken) if "docs_only" in group[0] else "ungraded",
            doc_flags=sum(any(v["worker"]==2 for v in r["verdict"].get("revisions",[])) for r in broken),
            rejected=sum(bool(r["verdict"].get("revisions")) for r in broken),
            approved=sum(r["verdict"].get("revisions")==[] for r in working),
            invalid=sum("revisions" not in r["verdict"] for r in group),
            calls=sum(r["calls"] for r in group),tokens=sum(sum(r["counts"]) for r in group),
            seconds=round(sum(r["seconds"] for r in group),2),cost=round(sum(r["cost"] for r in group),8)))


if __name__=="__main__":
    rows=load(*options())
    for label,group in (("original",[r for r in rows if r["index"]<8]),
                        ("fresh",[r for r in rows if r["index"]>=8]),
                        ("first",rows[:32]),("second",rows[32:]),("total",rows)):
        print(label)
        summarize(group)
