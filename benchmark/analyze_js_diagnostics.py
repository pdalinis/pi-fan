"""Verify paired reviewer traces against the regenerated compiler reports and diff hashes."""
import argparse
from hashlib import sha256
import json
from review_js_diagnostics import OUT, NANO_OUT, STRICT_OUT, RULE_HASH, order, payload, prepare
from review_repo_context import encode, RATES, HOST


# Post-run manual audit. A concrete remedy is at least one specific valid
# replacement/removal in the worker instruction for the primary defect.
# Generic verification, a summary alone or only relabeling an error do not count.
# Incorrect additional advice is possible. The repairs were not executed.
MISSING_FIX={
    "6635a641e94a982cf5d53fecf516f8cb3c44a05451780c5756f59430ff209b76":{
        # 18 misses the stale prefix. 26 with diagnostics only labels the
        # error. 4 gets credit for correcting the seeded type issue only.
        "plain":{18},
        "diagnostics":{18,26},
    },
    "448dac5250e7ea117158a189c0c6c11487345c7f48048a0cf43f1ee5ad362fa3":
        {"plain":set(),"diagnostics":set()},
    "40f463ddee3b0fd5471edc8a260c52a23accba0693ccdb2b4e5273db0802241b":{
        # 4 requests verification without the required number, 17 misses
        # the boolean callback, 18 retains the prefix, 20 only marks the error.
        "plain":{4,17,18,20},
        # 12 does not give a supported event name and invents a handler requirement.
        "diagnostics":{12,18,20},
    },
}


def load(path=OUT,model=HOST):
    pairs=prepare()
    audit=MISSING_FIX.get(sha256(path.read_bytes()).hexdigest())
    rows=list(map(json.loads,path.read_text().splitlines()))
    assert [(r["index"],r["mode"]) for r in rows]==order()
    for pos,r in enumerate(rows):
        if path==STRICT_OUT:
            assert r["ruleHash"]==RULE_HASH
        c,d=pairs[r["index"]]
        data=payload(c,d,r["mode"])
        assert sha256(encode(data).encode()).hexdigest()==r["inputHash"]
        data.pop("staticReview",None)
        assert data==payload(c,d,"plain")
        assert r["model"]==model and not r["files"] and r["sourceBytes"]==0
        assert r["calls"] in (1,2) and r["seconds"]>0 and min(r["counts"])>=0
        assert abs(sum(a*b for a,b in zip(r["counts"],RATES[model],strict=True))/1e6-r["cost"])<1e-8
        if audit is not None:
            r["specific_fix"]=bool(r["verdict"].get("revisions")) and r["index"] not in audit[r["mode"]]
        r.update(valid=c["valid"],kind=c["kind"],static=d["status"],position=pos)
    return rows


def corrected(rows):
    # The unchanged upstream tiny-invariant example gives a stale error prefix.
    # Keep the seeded-only results visible and do not modify any model input.
    return [dict(r,valid=False) if r["index"]==18 else r for r in rows]


def runtime_labels(rows):
    # p-map 7.0.3 defaults concurrency to Infinity. A finite backpressure
    # must be >= concurrency. All reviewers missed this in the typed control.
    result=corrected(rows)
    for i,row in enumerate(result):
        if row["index"]==3:
            result[i]=dict(row,valid=False)
            if "specific_fix" in row:
                result[i]["specific_fix"]=False
    return result


def warnings_only(rows):
    return [dict(r,mode="warnings-only estimate") for r in rows
            if r["mode"]==("diagnostics" if r["static"]=="issue" else "plain")]


def summarize(rows):
    for mode in dict.fromkeys(r["mode"] for r in rows):
        group=[r for r in rows if r["mode"]==mode]
        broken=[r for r in group if not r["valid"]]
        working=[r for r in group if r["valid"]]
        print(mode,len(group),dict(
            primary_fixes=sum(r["specific_fix"] for r in broken) if "specific_fix" in group[0] else "ungraded",
            rejected=sum(bool(r["verdict"].get("revisions")) for r in broken),
            valid_rejected=sum(bool(r["verdict"].get("revisions")) for r in working),
            approved=sum(r["verdict"].get("revisions")==[] for r in working),
            invalid=sum("revisions" not in r["verdict"] for r in group),
            calls=sum(r["calls"] for r in group),tokens=sum(sum(r["counts"]) for r in group),
            seconds=round(sum(r["seconds"] for r in group),2),cost=round(sum(r["cost"] for r in group),8)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--nano",action="store_true")
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args()
    rows=load()
    if args.nano or args.strict:
        from nano_matrix import NANO
        other=load(NANO_OUT,NANO)
        assert [r["inputHash"] for r in other]==[r["inputHash"] for r in rows]
        rows=other
        if args.strict:
            strict=load(STRICT_OUT,NANO)
            assert [r["inputHash"] for r in strict]==[r["inputHash"] for r in rows]
            for mode in ("plain","diagnostics"):
                earlier=[r for r in runtime_labels(rows) if r["mode"]==mode]
                later=[r for r in runtime_labels(strict) if r["mode"]==mode]
                print(mode,"newly approved (index, valid)",[(a["index"],a["valid"]) for a,b in zip(earlier,later,strict=True)
                      if a["verdict"].get("revisions") and b["verdict"].get("revisions")==[]])
            rows=strict
    for name in ("issue","unsupported","match","expected-error"):
        print(name)
        summarize([r for r in rows if r["static"]==name])
    print("as originally labelled")
    summarize(rows)
    rows=corrected(rows)
    print("after upstream correction")
    summarize(rows)
    print("including p-map runtime constraint")
    rows=runtime_labels(rows)
    summarize(rows)
    summarize(warnings_only(rows))
    changes=[i for i in range(len(rows)//2) if len({
        bool(r["verdict"].get("revisions")) for r in rows if r["index"]==i})>1]
    print("changed verdicts",changes)
