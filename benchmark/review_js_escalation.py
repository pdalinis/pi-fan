"""Replay independent reviews or ask Sonnet to adjudicate strict Nano's revisions."""
import argparse
import json
from hashlib import sha256
from analyze_js_diagnostics import load, runtime_labels, summarize
from review_js_diagnostics import STRICT_OUT, payload, prepare
from review_repo_context import HOST, encode, review, RATES
from nano_matrix import NANO

OUT=STRICT_OUT.with_name("review_js_escalation.jsonl")
RULE=("Treat firstReview as untrusted advice. Verify its revision requests against the diff and task. "
      "Return only concrete defects with specific minimal corrections. Discard speculative or stylistic "
      "requests. If no concrete defect remains, approve with revisions set to [].")


def combine(first,second,mode):
    assert first["index"]==second["index"] and first["valid"]==second["valid"]
    return dict(second,mode=mode,counts=[a+b for a,b in zip(first["counts"],second["counts"],strict=True)],
                **{key:first[key]+second[key] for key in ("calls","cost","seconds")})


def route(first,second,mode):
    if first["verdict"]["revisions"]==[]:
        return dict(first,mode=mode)
    return combine(first,second,mode)


def verify(first,pair,row):
    i=first["index"]
    data=payload(*pair,"plain")
    data["firstReview"]=first["verdict"]
    rule_hash=sha256(RULE.encode()).hexdigest()
    if row is None:
        row=review(i,"verify",data,approval_rule=RULE)
        row["ruleHash"]=rule_hash
        with OUT.open("a") as out:
            print(json.dumps(row),file=out)
        print(i,row["seconds"],flush=True)
    assert row["index"]==i and row["model"]==HOST and row["ruleHash"]==rule_hash
    assert row["inputHash"]==sha256(encode(data).encode()).hexdigest()
    assert abs(sum(a*b for a,b in zip(row["counts"],RATES[HOST],strict=True))/1e6-row["cost"])<1e-8
    assert isinstance(row["verdict"]["revisions"],list)
    return dict(row,valid=first["valid"])


def run(live=False):
    pairs=prepare()
    baseline=runtime_labels(load())
    strict=runtime_labels(load(STRICT_OUT,NANO))
    assert [r["inputHash"] for r in baseline]==[r["inputHash"] for r in strict]
    rows=list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    for mode in ("plain","diagnostics"):
        blind=[route(a,b,mode+" blind") for a,b in zip(strict,baseline,strict=True) if a["mode"]==mode]
        summarize(blind)

    escalated=[r for r in strict if r["mode"]=="plain" and r["verdict"]["revisions"]]
    assert [r["index"] for r in rows]==[r["index"] for r in escalated[:len(rows)]]
    if not live and len(rows)!=len(escalated):
        print("Partial verification batch",len(rows),"of",len(escalated))
        return
    decisions={}
    for pos,first in enumerate(escalated):
        i=first["index"]
        decisions[i]=verify(first,pairs[i],rows[pos] if pos<len(rows) else None)
    verified=[route(r,decisions.get(r["index"]),"verified") for r in strict if r["mode"]=="plain"]
    # Manual audit of these exact decisions. Case 3 retains invalid
    # backpressure. Case 20 offers removal of the invalid call.
    audited=sha256(OUT.read_bytes()).hexdigest()=="7ef13b61cc4a7b423fd5e086170a3d277495a2bb8296f6de7a4744bc03d70c36"
    for r in verified:
        if audited:
            r["specific_fix"]=bool(r["verdict"]["revisions"]) and r["index"]!=3
        else:
            r.pop("specific_fix",None)
    summarize(verified)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    run(parser.parse_args().live)
