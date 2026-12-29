"""Recompute all grades from local fixtures, answer text and usage. No live inference."""
from collections import defaultdict
from hashlib import sha256
import json
from statistics import median
import sys
from domain_variants import EVIDENCE
from domain_runs import ROOT,BUILDERS,MODELS_BY_KEY,RATES,grade,rescore

def load(name):
    rows=list(map(json.loads,(ROOT/(name+".jsonl")).read_text().splitlines()))
    seen=set()
    for r in rows:
        key=tuple(r[k] for k in ("domain","seed","roles","mode"))
        assert key not in seen
        seen.add(key)
        case=BUILDERS[r["domain"]](r["seed"])
        if r["mode"]=="pirefs":case.request+=" "+EVIDENCE
        assert sha256(json.dumps([case.files,case.request],sort_keys=True).encode()).hexdigest()==r["inputHash"]
        expected=rescore(case,r["answer"])
        original=expected if r.get("grader")==3 else grade(case,r["answer"],legacy="grader" not in r)
        assert r["grades"]==original
        r["grades"]=expected
        assert r["calls"]==len(r["usage"])
        assert r["tokens"]==sum(sum(e["counts"]) for e in r["usage"])
        assert r["seconds"]>0
        if r["roles"] in ("N","S"):
            assert not r["workers"] and all(e["purpose"]=="pi" for e in r["usage"])
        else:
            assert len(r["workers"])==3
        assert r["boardCalls"]>=r["posts"]
        assert r["board"] or not (r["boardCalls"] or r["deliveries"])
        for e in r["usage"]:
            role=r["roles"][-1] if e["purpose"] in ("worker","retry","follow-up") else r["roles"][0]
            assert e["model"]==MODELS_BY_KEY[role]
            if r["mode"] in ("direct","separate","sourced"):
                assert e["purpose"] in ("worker","retry")
            assert len(e["counts"])==4 and min(e["counts"])>=0
            assert abs(sum(a*b for a,b in zip(e["counts"],RATES[e["model"]],strict=True))/1e6-e["cost"])<1e-8
        assert abs(sum(e["cost"] for e in r["usage"])-r["cost"])<1e-7
    return rows

def stats(rows):
    grades=[g for r in rows for g in r["grades"].values()]
    result=dict(runs=len(rows),items=len(grades))
    for field in ("correct","cited","wrong","missing"):
        result[field]=sum(g[field] for g in grades)
    result["median"]=round(median(r["seconds"] for r in rows),2)
    for k in ("calls","tokens","cost","board","posts","deliveries","reads","repeats"):
        result[k]=round(sum(r[k] for r in rows),5)
    return result

def groups(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r["roles"]+"-"+r["mode"]].append(r)
    return groups

def report(rows):
    print("config",*stats(rows))
    for k,rs in sorted(groups(rows).items()):
        print(k,*stats(rs).values())

if __name__=="__main__":
    for name in sys.argv[1:] or sorted(p.stem for p in ROOT.glob("*.jsonl")):
        print(name)
        report(load(name))


def confirmed_choices(rows):
    """Supplemental score for ambiguous short IDs, only with an exact winning file citation."""
    import re
    counts=defaultdict(int)
    for r in rows:
        assert r["domain"] in ("shortlist","named_bids")
        case=BUILDERS[r["domain"]](r["seed"])
        for k,(label,_,_) in case.answers.items():
            if not k.endswith("BID"):
                continue
            counts["choices"]+=1
            if r["grades"][k]["correct"]:
                counts["full"]+=1
                continue
            matched=[]
            for line in r["answer"].splitlines():
                parts=line.strip().strip("|").split("|")
                if len(parts)>=3 and parts[0].strip(" *`").upper()==k:
                    matched.append(parts)
            if len(matched)==1:
                fields=matched[0]
                if fields[1].strip(" *`")==label.split("-")[1] and label+".md" in re.findall(
                        r"[A-Za-z0-9-]+\.md"," ".join(fields[2:])):
                    counts["short_with_source"]+=1
    return dict(counts)
