"""Blind final-review comparison on MiniCPM's earlier patch and one minimal fix."""
from pathlib import Path
import json
from review_regressions import run

OUT = Path("benchmark/review_mixed_replay.jsonl")


def variants():
    row = next(r for r in map(json.loads,Path("benchmark/review_minicpm_live.jsonl").read_text().splitlines()) if r["case"]=="retry.js")
    indent = "\t"*6
    line = " " + indent + "reject(error);"
    assert row["diff"].count(line)==1
    fixed = row["diff"].replace(line,"-"+indent+"reject(error);\n+"+indent+"return reject(error);")
    return {"original":row, "fixed":dict(row,diff=fixed)}


if __name__ == "__main__":
    import sys
    mixed = "--routed" in sys.argv
    if mixed:
        OUT = Path("benchmark/review_mixed_routed.jsonl")
    cases = variants()
    order = ["original","fixed","fixed","original"]
    done = list(map(json.loads, OUT.read_text().splitlines())) if OUT.exists() else []
    assert [r["variant"] for r in done] == order[:len(done)]
    with OUT.open("a") as out:
        for key in order[len(done):]:
            result = run(cases[key],proposed=True,mixed=mixed)
            print(json.dumps(dict(variant=key,**result)),file=out,flush=True)
            print(key,result["verdict"]["revisions"],flush=True)
