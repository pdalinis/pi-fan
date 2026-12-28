"""Paired review-only trials. Keep prompts independent of example test labels."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from review_repo_context import payload, review, size

OUT=Path("benchmark/review_example_prompt.jsonl")
EXTRA=("For each new or changed documentation example, trace it step by step through the implementation. "
       "Verify that the referenced methods, receiver types, parameters and CLI options exist and are used correctly. "
       "Predict the output or state and compare it with the documented result. "
       "For a concrete mismatch, tell the documentation author which step fails and how to correct it. "
       "Do not assume an unchanged API is missing just because the diff omits it.")
MODES=("current","trace")
FIRST=[(i,mode) for i in range(16) for mode in (MODES if i%2==0 else MODES[::-1])]
ORDER=FIRST+FIRST[::-1]


def options():
    parser=argparse.ArgumentParser()
    parser.add_argument("--budget",choices=("4k","16k"),default="4k")
    budget=parser.parse_args().budget
    return budget, OUT if budget=="4k" else OUT.with_stem(OUT.stem+"_16k")


def data_for(i,budget="4k"):
    assert budget in ("4k","16k")
    if i<8:
        data=payload(i,budget)
    else:
        from review_fresh_examples import fixture
        data=fixture(i,budget)
    source=data.get("proposedSource",{})
    if budget=="16k":
        assert list(source)==data["workers"][0]["files"]
        assert size(source)<=16384 and size(data)+4096<=32768
    else:
        assert not source
    return data


def main():
    budget,path=options()
    rows=list(map(json.loads,path.read_text().splitlines())) if path.exists() else []
    assert [(r["index"],r["mode"]) for r in rows]==ORDER[:len(rows)]
    with path.open("a") as out:
        for i,mode in ORDER[len(rows):]:
            data=data_for(i,budget)
            extra=EXTRA if mode=="trace" else ""
            row=review(i,mode,data,extra)
            row["extraHash"]=sha256(extra.encode()).hexdigest()
            print(json.dumps(row),file=out,flush=True)
            print(i,mode,row["seconds"],len(row["verdict"].get("revisions",[])),flush=True)


if __name__=="__main__":
    main()
