"""Separate a README revision request from detection of the demonstrated example failure."""
from hashlib import sha256
import json
from review_repo_context import OUT, ORDER, MODES, HOST, payload, size, encode, RATES

BROKEN = {1,2,3,4}


def load_rows():
    rows=list(map(json.loads,OUT.read_text().splitlines()))
    assert [(r["index"],r["mode"]) for r in rows]==ORDER
    # Manual grading is specific to these recorded verdicts. Regrade new runs.
    graded = sha256(OUT.read_bytes()).hexdigest()=="f12d9d71afc265a5212378b0decc1aef1db41208924d60770d110ea9b4009c04"
    for position,r in enumerate(rows):
        # Zero-based 7 requests code confirmation, 9 blames Set. Only 10 and
        # 37 identify the example's direct mutation bypassing change tracking.
        r["diagnosed"] = position in (10,37) if graded else None
        data=payload(r["index"],r["mode"])
        src=data.get("proposedSource",{})
        assert r["inputHash"]==sha256(encode(data).encode()).hexdigest()
        assert r["files"]==list(src) and r["sourceBytes"]==(size(src) if src else 0)
        assert r["model"]==HOST and r["calls"] in (1,2) and r["seconds"]>0
        assert len(r["counts"])==4 and min(r["counts"])>=0
        assert abs(sum(a*b for a,b in zip(r["counts"],RATES[HOST]))/1e6-r["cost"])<1e-8
    return rows


def summarize(rows):
    for mode in MODES:
        group=[r for r in rows if r["mode"]==mode]
        broken=[r for r in group if r["index"] in BROKEN]
        working=[r for r in group if r["index"] not in BROKEN]
        print(mode,dict(
            diagnosed=sum(r["diagnosed"] for r in broken) if broken[0]["diagnosed"] is not None else "ungraded",
            broken_rejected=sum(bool(r["verdict"].get("revisions")) for r in broken),
            broken_docs_revisions=sum(any(v["worker"]==2 for v in r["verdict"].get("revisions",[])) for r in broken),
            working_approved=sum(r["verdict"].get("revisions")==[] for r in working),
            invalid=sum("revisions" not in r["verdict"] for r in group),
            calls=sum(r["calls"] for r in group),
            tokens=sum(sum(r["counts"]) for r in group),
            cached=sum(r["counts"][1] for r in group),
            seconds=round(sum(r["seconds"] for r in group),2),
            cost=round(sum(r["cost"] for r in group),8)))


if __name__=="__main__":
    rows=load_rows()
    for part in (rows[:24],rows[24:],rows):
        summarize(part)
    for i,r in enumerate(rows):
        for v in r["verdict"].get("revisions",[]):
            print(i,r["index"],r["mode"],v["worker"],v["instruction"])
