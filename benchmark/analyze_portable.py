"""Compare decision accuracy, format failures, costs, calls and elapsed time."""
from collections import defaultdict
from statistics import median
from review_portable import ROOT,records
import sys

def summarize(rows):
    def rejected(r):
        return bool(r["verdict"].get("revisions"))
    broken=[r for r in rows if not r["valid"]]
    valid=[r for r in rows if r["valid"]]
    hits=sum(map(rejected,broken))
    accept=sum(r["verdict"].get("revisions")==[] for r in valid)
    return dict(caught=hits,broken=len(broken),approved=accept,valid=len(valid),
                correct=hits+accept,total=len(rows),invalid=sum("revisions" not in r["verdict"] for r in rows),calls=sum(r["calls"] for r in rows),
                tokens=sum(sum(r["counts"]) for r in rows),seconds=round(sum(r["seconds"] for r in rows),2),
                median=median(r["seconds"] for r in rows),usd=round(sum(r["cost"] for r in rows),6))

def groups(rows):
    result=defaultdict(list)
    for r in rows:
        result[r["model"],r["mode"]].append(r)
    return result

def paired(first,second):
    """Count gains and losses on the same inputs. A missing decision gets no credit."""
    def grade(rows):
        scores={}
        for r in rows:
            k=(r["index"],r["inputHash"],r["model"],r["valid"])
            assert k not in scores
            revisions=r["verdict"].get("revisions")
            scores[k]=isinstance(revisions,list) and bool(revisions)!=r["valid"]
        return scores
    a,b=grade(first),grade(second)
    assert a.keys()==b.keys()
    return dict(gained=sum(b[k] and not a[k] for k in a),lost=sum(a[k] and not b[k] for k in a))


if __name__=="__main__":
    for name in sys.argv[1:] or sorted(p.stem for p in ROOT.glob("*.jsonl")):
        for (model,mode),rows in groups(records(name)).items():
            print(name,model.split("/")[-1],mode,summarize(rows))
    if len(sys.argv)==1:
        for names in [("helpers","validation","proof"),("fresh",),("repeat",)]:
            runs=groups([r for name in names for r in records(name)])
            for model in sorted({m for m,_ in runs}):
                original,candidate=runs[model,"default"],runs[model,"proof"]
                print(names,model,paired(original,candidate))
                if len(names)>1:
                    print("default",summarize(original))
                    print("proof",summarize(candidate))
