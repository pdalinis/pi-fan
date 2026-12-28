"""Check role assignments and costs, then regrade all worker answers."""
from collections import defaultdict
from statistics import median
from decimal import Decimal, ROUND_HALF_UP
import json
import re
from portable_workers import order,score,OUT,RATES,PAIRS,SETS

def numbered(r):
    lines=[line.strip() for line in r["answer"].splitlines() if line.strip()]
    correct=0
    for i,(line,(path,_,_,expected,_)) in enumerate(zip(lines,SETS[r["case"]]),1):
        # Ignore Markdown punctuation, quote style and separators.
        if re.findall(r"[A-Za-z0-9]+",line)==[str(i),*path.split("."),*expected]:
            correct+=1
    return correct

def clean(r):
    return numbered(r)==3 and len([s for s in r["answer"].splitlines() if s.strip()])==3

def median_seconds(rows):
    return median(Decimal(str(r["seconds"])) for r in rows).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)

def latency(rows):
    elapsed={(r["case"],r["pair"],r["style"],r["slots"]):r["seconds"] for r in rows}
    ratios=[s/elapsed[a,b,c,3] for (a,b,c,i),s in elapsed.items() if i==1]
    return dict(serial=median(r["seconds"] for r in rows if r["slots"]==1),
                parallel=median(r["seconds"] for r in rows if r["slots"]==3),
                faster=sum(x>1 for x in ratios),paired_speedup=median(ratios))

def load(path=OUT,queue=order,pairs=PAIRS,rates=RATES):
    rows=list(map(json.loads,path.read_text().splitlines()))
    for job,r in zip(queue(),rows,strict=True):
        assert (r["case"],r["pair"],r["slots"],r["style"])==job
        assert list(score(r["case"],r["answer"]))==r["score"]
        assert r["calls"]==len(r["usage"])
        assert r["tokens"]==sum(sum(e["counts"]) for e in r["usage"])
        assert abs(r["cost"]-sum(e["cost"] for e in r["usage"]))<1e-7
        parent,worker=pairs[r["pair"]]
        for e in r["usage"]:
            assert e["model"]==(worker if e["purpose"] in ("worker","follow-up","retry") else parent)
            assert abs(e["cost"]-sum(a*b for a,b in zip(e["counts"],rates[e["model"]],strict=True))/1e6)<1e-7
    return rows

def group(rows,fields):
    groups=defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in fields)].append(r)
    for key,rs in sorted(groups.items()):
        print(*key,len(rs),sum(map(clean,rs)),sum(map(numbered,rs)),median_seconds(rs),
              *(round(sum(r[k] for r in rs),6) for k in ("seconds","calls","tokens","cost")))

if __name__=="__main__":
    rows=load()
    print(latency(rows))
    for key in PAIRS:
        print(key,latency([r for r in rows if r["pair"]==key]))
    slowest=max(rows,key=lambda r:r["seconds"])
    print("Exclude slowest pair",latency([r for r in rows if any(
        r[k]!=slowest[k] for k in ("case","pair","style"))]))
    for fields in (("pair","slots","style"),("slots",),("style",),("pair",),("pair","slots")):
        print(*fields,"runs exact lines median_s total_s calls tokens estimated_usd")
        group(rows,fields)
