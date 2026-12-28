"""Three-slot Opus parent trials. Keep the original portable archive unchanged."""
import argparse
import json
from pathlib import Path
from portable_workers import NANO, SONNET, MODELS, RATES, SETS, setup, run
from analyze_portable_workers import load, group

OUT=Path("benchmark/opus_workers.jsonl")
ID="claude-opus-5.5"
# Pi's trial profile registers each provider separately, even for the same proxy.
OPUS="opus/"+ID
PAIRS={"E":(OPUS,NANO),"F":(OPUS,SONNET)}
PRICES={**RATES,OPUS:(4,.2,5,20)}

def opus():
    config=setup(ID,"opus")
    costs=config[2]["models"][0]["cost"]
    assert tuple(round(costs[k],6) for k in ("input","cacheRead","cacheWrite","output"))==PRICES[OPUS]
    return config

def order():
    for key in PAIRS:
        for pos,case in enumerate(SETS):
            for style in (("default","concise") if pos%2==0 else ("concise","default")):
                yield case,key,3,style

def live():
    saved=list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    queue=list(order())
    assert [(r["case"],r["pair"],r["slots"],r["style"]) for r in saved]==queue[:len(saved)]
    for job in queue[len(saved):]:
        row=run(*job,pairs=PAIRS,models={**MODELS,OPUS:opus},rates=PRICES)
        with OUT.open("a") as out:
            print(json.dumps(row),file=out)
        print(job,row["seconds"],row["calls"],row["cost"],flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    if parser.parse_args().live:
        live()
    rows=load(OUT,order,PAIRS,PRICES)
    baseline=[r for r in load() if r["slots"]==3 and r["pair"] in ("C","D")]
    for key in ("C","D","E","F"):
        subset=[r for r in baseline+rows if r["pair"]==key]
        print(key,"attributed values",sum(r["score"][1] for r in subset),
              "mean USD",round(sum(r["cost"] for r in subset)/len(subset),5))
    print("pair runs exact lines median_s total_s calls tokens estimated_usd")
    group(baseline+rows,("pair",))
    group(baseline+rows,("pair","style"))
