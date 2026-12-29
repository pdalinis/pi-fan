"""Paid trials. Run from repository root. Only synthetic documents reach providers."""
import argparse
import json
from batch_each import NANO, SONNET, run
from routing.cases import dataset, PILOT


def baseline(kinds):
    for i, kind in enumerate(kinds):
        prompt, _, files, _ = dataset(kind)
        for model in ((NANO,SONNET) if i%2==0 else (SONNET,NANO)):
            r = run(model,len(files),3,files,prompt,pattern="*.txt",files_only=True)
            assert not r["tools"]
            print(json.dumps(dict(r,kind=kind,method="plain")),flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--schema",action="store_true")
    if parser.parse_args().schema:
        from routing.live import emit
        for i,kind in enumerate(PILOT):
            for model in ((SONNET,NANO) if i%2==0 else (NANO,SONNET)):
                emit(kind,model,"schema")
    else:
        baseline(PILOT)
