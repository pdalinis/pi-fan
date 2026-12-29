"""Controlled offline-profile search comparison. Only --live makes paid calls."""
import argparse
import json
from pathlib import Path
import shutil
from statistics import median
from batch_validation import CASES, COMMON, MODELS, NANO, SONNET, ROOT, Task, digest, fixture, trial
from domain_runs import FIELDS, RATES, rescore
from search_tools import search_binary

ARCHIVE = ROOT / "lookup.jsonl"
ARMS = ("missing", "installed", "hint")
def case_for(name):
    if name == "exhibits":
        return fixture(name)
    configs = {
        "venues": ("venue", "hall", "organizer", "txt", [
            ("Birch", "J81", None), ("Elm", "Q13", "Singh"), ("Oak", "L22", "Gupta")]),
        "parcels": ("shipment", "depot", "carrier", "csv", [
            ("Cedar", "Z65", "Ibis"), ("Pine", "W17", "Swan"), ("Fir", "Y04", None)]),
    }
    kind, field, lookup, ext, records = configs[name]
    files, tasks, answers = {}, [], {}
    for label, code, value in records:
        index, linked = label + ".md", label + "." + ext
        files[index] = f"Approved {kind}. Current {field}: {code}. For {lookup} consult {linked} only.\n"
        files[label + "-old.md"] = f"Withdrawn {field}: X99. {lookup}: Fox.\n"
        if value:
            files[linked] = f"{lookup}\n{value}\n"
        key = label.upper()
        tasks.append(f"Use {index} to find {key}ID ({field} code) and {key}NAME ({lookup} via linked record).")
        answers[key+"ID"] = (code, {index}, set())
        answers[key+"NAME"] = (value or "UNKNOWN", {index, linked} if value else {index}, set())
    return Task(files, COMMON + " " + " ".join(tasks), answers), tasks


def instrument(src, arm):
    anchor = "const args = call?.args ?? event.args ?? {};"
    assert src.count(anchor) == 1
    src = src.replace(anchor, anchor + r'''
        appendFileSync(process.env.TRACE, JSON.stringify({
          lookup:ctx.workerNumber, method:event.toolName, failed:event.isError,
          unavailable:event.isError && event.result?.content?.some(c=>c.text?.includes("fd is not available"))
        })+"\n");''')
    if arm != "hint":
        marker = "if (ctx.directBatch) {"
        assert src.count(marker) == 1
        src = src.replace(marker, "if (false) {")
    return src


def run(name, model, arm):
    case, tasks = case_for(name)
    def write(work):
        for path, body in case.files.items():
            (work/path).write_text(body)
    CASES["lookup"] = "--batch " + COMMON + " --task " + " --task ".join(tasks)
    result = trial("lookup", False, fixture=write, live_review=True, parallel=3, sharing_mode="never",
                   model_setup=MODELS[model], restore_search=arm == "installed",
                   transform=lambda src: instrument(src, arm))
    details = result["details"]
    assert details["batch"] and len(details["workers"]) == 3
    calls = [e for e in result["events"] if "purpose" in e]
    assert calls and all(e["model"] == model and e["purpose"] in ("worker", "retry") for e in calls)
    counts = [sum(e["usage"][key] for e in calls) for key in FIELDS]
    assert sum(counts) == sum(e["usage"]["totalTokens"] for e in calls)
    return dict(case=name, model=model, arm=arm, digest=digest(case,tasks),
                seconds=result["seconds"], counts=counts, calls=len(calls),
                tools=[e for e in result["events"] if "lookup" in e],
                answer=result["answer"].removeprefix(details["question"]).strip())


def score(row):
    case, tasks = case_for(row["case"])
    assert row["digest"] == digest(case,tasks)
    grades = rescore(case,row["answer"])
    missing = [k for k,v in case.answers.items() if v[0]=="UNKNOWN"]
    linked = [k for k,v in case.answers.items() if len(v[1])==2]
    assert len(missing)==1 and len(linked)==2
    return [sum(g["correct"] for g in grades.values()), sum(g["cited"] for g in grades.values()),
            sum(grades[k]["correct"] for k in linked), int(grades[missing[0]]["correct"]),
            sum(e["method"]=="find" for e in row["tools"]), sum(bool(e["unavailable"]) for e in row["tools"]),
            row["seconds"],row["calls"],sum(row["counts"]),
            sum(x*y for x,y in zip(RATES[row["model"]],row["counts"],strict=True))/1e6]


def jobs():
    for i, name in enumerate(("exhibits","venues","parcels")):
        for j, model in enumerate((SONNET,NANO)):
            offset = (i+j) % len(ARMS)
            for arm in ARMS[offset:]+ARMS[:offset]:
                yield name, model, arm


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.live and (args.out.resolve().parent == ROOT.resolve() or shutil.which("fd")):
        parser.error("Use --out outside batch_data with fd installed in Pi's profile only, absent from PATH.")
    if args.live and (not search_binary("fd") or not shutil.which("rg")):
        parser.error("The controlled comparison requires fd in the Pi profile and rg on PATH.")
    rows = list(map(json.loads,args.out.read_text().splitlines())) if args.out.exists() else []
    queue = list(jobs())
    assert [(r["case"],r["model"],r["arm"]) for r in rows] == queue[:len(rows)]
    if args.live:
        for job in queue[len(rows):]:
            row = run(*job)
            with args.out.open("a") as out:
                print(json.dumps(row),file=out)
            rows.append(row)
            print(job, score(row),flush=True)
    assert len(rows)==len(queue)
    print("model arm correct cited linked missing find unavailable median_s calls tokens USD")
    for model in (SONNET,NANO):
        for arm in ARMS:
            group = [score(r) for r in rows if (r["model"],r["arm"])==(model,arm)]
            print(model,arm,*[round((median if i==6 else sum)(v),6) for i,v in enumerate(zip(*group))])
