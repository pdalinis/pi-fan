"""Six-worker comparison using the existing fixed rubric, three slots and live plans."""
import json
import sys
from collections import Counter
from pathlib import Path

from focused_review import focused
from mixed import SONNET, check_models
from sonnet import setup
from team_board import trial
from transfer import SETS

ID = "gpt-5.4-nano"
NANO = "nano/" + ID
PAIRS = {"A": (NANO,NANO), "B": (NANO,SONNET), "C": (SONNET,NANO), "D": (SONNET,SONNET)}


def nano():
    _, _, provider, env = setup()
    model = dict(id=ID, name=ID, reasoning=True, input=["text"], contextWindow=32768, maxTokens=4096,
                 cost=dict(input=0.20, cacheRead=0.02, cacheWrite=0.20, output=1.25),
                 compat=dict(supportsStore=False, supportsReasoningEffort=True))
    return "nano", ID, {**provider, "models":[model]}, env


def run(case, key, protocol, *, transform=None, parallel=3, fixture=None):
    p, w = PAIRS[key]
    providers={NANO:nano, SONNET:setup}
    assert case in (*SETS, "patch_review") and (transform or protocol in ("focused","release"))
    row = trial(case, False, parallel=parallel, live_review=True, fixture=fixture, transform=focused if protocol=="focused" else transform,
                model_setup=providers[p], worker_setup=providers[w] if p!=w else None)
    check_models(row, (p,w))
    calls=[e for e in row["events"] if "purpose" in e]
    d=row["details"]
    models=d["metrics"]["models"]
    assert Counter(e["model"] for e in calls)=={m["model"]:m["calls"] for m in models}
    totals={}
    for m in models:
        usage=[e["usage"] for e in calls if e["model"]==m["model"]]
        t={k:sum(u[k] for u in usage) for k in ("input","cacheRead","cacheWrite","output","totalTokens")}
        assert t["totalTokens"]==m["tokens"]
        if m["model"]==NANO:
            m["cost"]=((t["input"]+t["cacheWrite"])*.20+t["cacheRead"]*.02+t["output"]*1.25)/1e6
        totals[m["model"]]={**t,"cost":m["cost"],"calls":m["calls"]}
    answer=row["answer"].removeprefix(d["question"]).split("**Worker recovery**")[0].strip()
    result=dict(case=case,pair=key,protocol=protocol,parallel=parallel,
                prefetched=sum(len(e["prefetch"]) for e in row["events"] if "prefetch" in e),
                capped=sum("capped" in e for e in row["events"]),
                seconds=row["seconds"],usage=totals,
                calls=len(calls),tokens=sum(m["tokens"] for m in models),cost=round(sum(m["cost"] for m in models),8),
                tools=sum("tool" in e for e in row["events"]),phases=Counter(e["purpose"] for e in calls),
                stops=Counter(e["stopReason"] for e in calls),warning=d["warning"],workers=[w["status"] for w in d["workers"]],
                words=len(answer.split()),answer=answer)
    print(case,key,result["seconds"],result["calls"],result["tokens"],result["cost"],result["warning"],result["stops"],flush=True)
    return result


if __name__=="__main__":
    protocol=sys.argv[1]
    path=Path(f"benchmark/nano_{protocol}.jsonl")
    order=[(case,k) for case,keys in (("usage","ABCD"),("proposals","DCBA")) for k in keys]
    done=[json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    assert [(r["case"],r["pair"]) for r in done]==order[:len(done)]
    with path.open("a") as out:
        for case,key in order[len(done):]:
            row=run(case,key,protocol)
            print(json.dumps(row),file=out,flush=True)
            if row["warning"] and not any(s=="Done" for s in row["workers"]):
                break
