"""Run the opt-in reviewer prompt on the same 48 examples."""
import json
from pathlib import Path
import sys

import review_context
import review_callers
import review_paths

SUITES = {s.__name__:s.CASES for s in (review_context,review_callers,review_paths)}


def run(suite, version):
    assert version in ("candidate","trace","proposed")
    path = Path(f"benchmark/{suite}_{version}.jsonl")
    existing = list(map(json.loads,path.read_text().splitlines())) if path.exists() else []
    queue = [(i,v) for i,v,s in review_context.order(0) if s]
    assert [(r["case"],r["valid"]) for r in existing]==queue[:len(existing)]
    with path.open("a") as out:
        for i,valid in queue[len(existing):]:
            result = review_context.review(i,valid,True,SUITES[suite],candidate=True,proposed=version=="proposed",initial_prompt=version=="candidate")
            print(json.dumps(result),file=out,flush=True)

if __name__=="__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "trace")
