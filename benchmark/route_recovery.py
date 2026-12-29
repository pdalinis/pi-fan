"""Paid test for natural worker failures. Reuses previously difficult quotation tasks with lookups on."""
import json
from collections import Counter

from batch_quotes import NANO, SONNET, QUOTE, dataset, grade
from portable_workers import MODELS
from team_board import CASES, trial

LOOKUP_TASKS = ("museum", "roster", "pass", "trial")


def natural(kind, fallback):
    prompt, _, files, _ = dataset(kind)

    def fixture(work):
        for name,text in files.items():
            (work/name).write_text(text)

    option = "--retry-model " + (NANO if fallback == "switch" else "same")
    CASES["natural"] = f"--batch --each *.txt --format json {option} " + prompt + QUOTE
    result = trial("natural",False,fixture=fixture,live_review=True,parallel=3,sharing_mode="never",
                   model_setup=MODELS[NANO],worker_setup=MODELS[SONNET])
    rows = json.loads(result["answer"])
    assert [r["file"] for r in rows]==sorted(files)
    for row,w in zip(rows,result["details"]["workers"],strict=True):
        row["model"]=w["model"]
        info = w.get("retry") or {}
        if info.get("started"):
            row["retry"]=info["error"]
            row["format_retry"]=info.get("guidance","").startswith("Return a fresh JSON object.")
    usage=result["details"]["metrics"]["models"]
    return dict(kind=kind,method=fallback,rows=rows,seconds=result["seconds"],
                usage=usage,tools=dict(Counter(e["tool"] for e in result["events"] if "tool" in e)),
                calls=sum(m["calls"] for m in usage), tokens=sum(m["tokens"] for m in usage),
                cost=sum(m["cost"] for m in usage),scores=grade(kind,rows,True))


def recovery(records,method):
    out=Counter()
    for r in records:
        if r["method"] != method:
            continue
        rows=r["rows"]
        out.update(grade(r["kind"],rows,True))
        out.update({k:r[k] for k in ("seconds","calls","cost","tokens")})
        repairs=[row for row in rows if row.get("format_retry")]
        out["retries"]+=len(repairs)
        out["objects"]+=sum(row["data"] is not None for row in repairs)
        out["exact_repairs"]+=grade(r["kind"],repairs,True).get("exact",0)
        for m in r["usage"]:
            retry=m["purposes"].get("retry",{})
            out["retry_calls"] += retry.get("calls",0)
            out["retry_cost"] += retry.get("cost",0)
    return out


if __name__ == "__main__":
    for i,k in enumerate(LOOKUP_TASKS):
        for fallback in (("same","switch") if i%2==0 else ("switch","same")):
            print(json.dumps(natural(k,fallback)),flush=True)
