"""Paid trials on synthetic shipping manifests. Run from repository root."""
import json
import random
import sys
from portable_workers import MODELS, NANO, SONNET
from team_board import CASES, trial

PROMPT = ("Report the current shipment id as id, and the total number of units in released rows "
          "as units (integer). Multiply cases by units per case. Ignore void rows and superseded versions.")

def manifests(n, holdout=False):
    files, expected = {}, {}
    for i in range(n):
        rng = random.Random((19231 if holdout else 8054)+i)
        name = f"ship-{i:02}.csv"
        code = f"R{rng.randrange(10000,99999)}"
        rows = ["id,version,status,cases,units per case"]
        total = 0
        for j in range(12+i%6 if holdout else 5+i%5):
            version = "superseded" if j%5 == 1 else "current"
            status = "void" if j%4 == 0 else "released"
            cases, size = rng.randint(1,29), rng.randint(2,24)
            rows.append(f"{code if version=='current' else 'X'+code},{version},{status},{cases},{size}")
            if version == "current" and status == "released":
                total += cases*size
        files[name] = "\n".join(rows)
        expected[name] = dict(id=code, units=total)
    return files, expected

def run(model, n, slots, files, prompt=PROMPT, *, pattern="*.csv", transform=None, files_only=False):
    option = " --files-only" if files_only else ""
    CASES["each"] = f"--batch{option} --each {pattern} --format json "+prompt
    def fixture(work):
        for name, text in files.items():
            (work/name).write_text(text)
    r = trial("each", False, fixture=fixture, live_review=True, parallel=slots,
              sharing_mode="never", model_setup=MODELS[model], transform=transform)
    rows = json.loads(r["answer"])
    assert [row["file"] for row in rows] == sorted(files)
    calls = [e for e in r["events"] if "purpose" in e]
    return dict(model=model, size=n, slots=slots, seconds=r["seconds"], calls=len(calls),
                tools=[e["tool"] for e in r["events"] if "tool" in e],
                cost=sum(m["cost"] for m in r["details"]["metrics"]["models"]),
                tokens=sum(c["usage"]["totalTokens"] for c in calls), rows=rows)

if __name__ == "__main__":
    for size in map(int, sys.argv[1:]):
        files, expected = manifests(size)
        for model in (NANO, SONNET):
            for slots in ([1,3] if size==3 else [3]):
                result = run(model, size, slots, files)
                result["correct"] = sum(row["data"]==expected[row["file"]] for row in result["rows"])
                print(json.dumps(result), flush=True)
