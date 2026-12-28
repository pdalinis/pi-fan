"""Nano planner and workers, Sonnet for final review only."""
import json
from nano_patch import OUT, TASKS, measure

OUTPUT = OUT.with_name("nano_patch_review_only.jsonl")
if __name__ == "__main__":
    rows = list(map(json.loads, OUTPUT.read_text().splitlines())) if OUTPUT.exists() else []
    complete = [r["case"] for r in rows if '"code":"429"' not in r["summary"]]
    assert complete == list(TASKS)[:len(complete)]
    with OUTPUT.open("a") as f:
        for name in list(TASKS)[len(complete):]:
            row = measure(name, "E")
            print(json.dumps(row), file=f, flush=True)
            print(name,row["seconds"],row["phases"],row["reviewer"],bool(row["diff"]),row["summary"][-180:],flush=True)
            if '"code":"429"' in row["summary"]:
                break
