"""Recompute document exactness, prices, routing decisions and recovery outcomes offline."""
import json
from collections import Counter
from pathlib import Path
from routing.cases import dataset, PILOT, HELD, FINAL, TRANSFER
from route_recovery import recovery
from routing.live import NANO, SONNET, other
from routing.paired import paired
from routing.policies import review, route, budgeted
from routing.score import evaluate, valid

ARCHIVE = Path(__file__).with_name("routing")
METRICS = ("calls", "cost", "tokens", "seconds")


def load(path):
    return list(map(json.loads, Path(path).read_text().splitlines()))


def totals(records):
    return Counter({key:sum(r[key] for r in records) for key in METRICS})


def summary(records, model, method):
    usable = [r for r in records if r["model"]==model and r["method"]==method]
    out = totals(usable)
    for r in usable:
        out.update(evaluate(r["kind"],r["rows"]))
        out["sonnet"] += sum(row["model"]==SONNET for row in r["rows"]) if r.get("usage") else len(r["rows"])*int(model==SONNET)
        retried = [row for row in r["rows"] if "retry" in row]
        out["retried"] += len(retried)
        out["fixed"] += evaluate(r["kind"],retried)["exact"]
    return out


def reviewed(records, selector=review):
    primaries = [r for r in records if r["model"]==NANO and r["method"]=="schema"]
    reviews = {r["kind"]:r for r in records if r["method"]=="review"}
    out = totals(primaries+list(reviews.values()))
    for base in primaries:
        kind = base["kind"]
        prompt, schema, files, _ = dataset(kind)
        rows = base["rows"]
        selected = [row for row in rows if selector(prompt,schema,files[row["file"]],row["data"])]
        replacements = reviews.get(kind,{}).get("rows",[])
        assert [row["file"] for row in selected] == [row["file"] for row in replacements]
        merged = {row["file"]:row for row in rows}
        for row in replacements:
            prior = merged[row["file"]]
            right = evaluate(kind,[prior])["exact"]
            now = evaluate(kind,[row])["exact"]
            out["sonnet"] += 1
            out["false_escalations"] += right
            out["fixed"] += int(not right and now)
            out["regressions"] += int(right and not now)
            merged[row["file"]] = row
        out.update(evaluate(kind,merged.values()))
    return out


def verify_record(r):
    kind, model, method = r["kind"],r["model"],r["method"]
    prompt, schema, files, truth = dataset(kind)
    assert all(valid(schema, v) for v in truth.values())
    assert model in (NANO,SONNET) and r["slots"] in (1,3)
    assert r["calls"] >= len(r["rows"]) and all(r[k]>0 for k in METRICS)
    assert not r.get("tools")
    if method!="review":
        assert [row["file"] for row in r["rows"]] == sorted(files)
    if "usage" in r:
        for key in ("calls","tokens","cost"):
            assert abs(sum(m[key] for m in r["usage"])-r[key]) < 1e-8
        assert all(m["unpriced"]==0 for m in r["usage"])
    for index,row in enumerate(r["rows"],1):
        name = row["file"]
        assert row["task"]==index and row["inputs"]==[name]
        assert (row["data"] is None)==bool(row["error"])
        if row["data"] is not None and method!="plain":
            assert valid(schema,row["data"])
        expected=model
        if ((method=="mixed" and route(prompt,schema,files[name]))
            or (method=="budget" and name in budgeted(prompt,schema,files))
            or (method=="switch" and "retry" in row)):
            expected = other(model)
        assert row.get("model",model)==expected


def verify(records,kinds):
    expected=set()
    for kind in kinds:
        for model in (NANO, SONNET):
            for method in ("plain","schema") if kind in PILOT else ("plain","schema","switch"):
                expected.add((kind,model,method))
        expected.add((kind,NANO,"mixed"))
        if any(r["kind"]==kind and r["method"]=="review" for r in records):
            expected.add((kind,SONNET,"review"))
    for r in records:
        expected.remove((r["kind"],r["model"],r["method"]))
        assert not r.get("faults") and r["slots"]==3
        verify_record(r)
    assert not expected
    reviewed(records)


def verify_faults(records):
    expected = {(m,v) for m in (NANO,SONNET) for v in ("same","switch")}
    for r in records:
        expected.remove((r["model"],r["method"]))
        assert r["faults"] and r["kind"]=="kiln" and r["calls"]==13
        verify_record(r)
        assert [row["task"] for row in r["rows"] if "retry" in row]==[1,2,3]
        assert [row["first"] for row in r["rows"][:3]]==["not JSON","{}",'{"batch":12,"pieces":"six","cooled":false}']
        assert sum(u["purposes"].get("retry",{}).get("calls",0) for u in r["usage"])==3
    assert not expected


def check_trials(records, kinds, conditions):
    expected = Counter((kind,m,method,slots) for kind in kinds for m,method,slots in conditions)
    assert Counter((r["kind"],r["model"],r["method"],r["slots"]) for r in records)==expected
    for r in records:
        verify_record(r)
        assert not r.get("faults")
        assert r["calls"] == len(r["rows"]) + sum("retry" in row for row in r["rows"])


SELECTIONS = [(NANO,"schema",3),(SONNET,"schema",3),(NANO,"check",3),(NANO,"budget",3)]
FIRST = SELECTIONS + [(NANO,"mixed",3),(NANO,"switch",3),(SONNET,"switch",3)]


def additional():
    guidance = load(ARCHIVE/"guidance.jsonl")
    check_trials(guidance,(*PILOT,*HELD),[(NANO,k,3) for k in ("control","short","check")])
    first = load(ARCHIVE/"final.jsonl")
    check_trials(first,FINAL,FIRST)
    repeats = load(ARCHIVE/"repeat.jsonl")
    block = len(FINAL)*len(SELECTIONS)
    for offset in (0,block):
        check_trials(repeats[offset:offset+block],FINAL,SELECTIONS)
    serial = repeats[2*block:]
    check_trials(serial,["concert"],[(m,"serial-control",s) for m in (NANO,SONNET) for s in (1,3)])
    return guidance, first, repeats[:2*block], serial


def aggregate():
    batches = []
    for phase,kinds in (("pilot",PILOT),("held",HELD)):
        records=load(ARCHIVE/(phase+".jsonl"))
        verify(records,kinds)
        batches.extend(records)
        for method in ("plain","schema","switch","mixed"):
            for model in (NANO,SONNET):
                stats=summary(records,model,method)
                if stats["calls"]:
                    print(phase,method,model,dict(stats))
        print(phase,"selective review",dict(reviewed(records)))
    faults=load(ARCHIVE/"faults.jsonl")
    verify_faults(faults)
    guidance, first, repeats, serial = additional()
    for method in ("control","short","check"):
        print("guidance",method,dict(summary(guidance,NANO,method)))
    for model,method,_ in FIRST:
        print("final",model,method,dict(summary(first,model,method)))
    for model,method,_ in SELECTIONS:
        print("pooled",model,method,dict(summary(first+repeats,model,method)))
    print("paired",paired([first,repeats[:16],repeats[16:]]))
    for r in serial:
        print("serial-control",r["model"],r["slots"],dict(summary([r],r["model"],r["method"])))
    lookup = load(ARCHIVE/"recovery.jsonl")
    for method in ("same","switch"):
        print("recovery",method,dict(recovery(lookup,method)))
    transfer = load(ARCHIVE/"transfer.jsonl")
    conditions = [(NANO,"schema",3),(SONNET,"schema",3),(NANO,"budget",3)]
    check_trials(transfer,TRANSFER,conditions)
    for model,method,_ in conditions:
        print("transfer",model,method,dict(summary(transfer,model,method)))
    print("transfer replay",paired([transfer],TRANSFER))
    clarified = load(ARCHIVE/"clarified.jsonl")
    check_trials(clarified,["clarified"],conditions)
    for kind in (*TRANSFER,"clarified"):
        subset = [r for r in transfer+clarified if r["kind"]==kind]
        print(kind, [(model,method,summary(subset,model,method)["exact"]) for model,method,_ in conditions])
    batches.extend(faults+guidance+first+repeats+serial+lookup+transfer+clarified)
    print(len(batches),"paid runs",dict(totals(batches)))


if __name__ == "__main__":
    aggregate()
