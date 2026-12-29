"""Paid routing experiments, with review selections derived only from primary rows."""
import argparse
import json
from pathlib import Path
from routing.live import NANO, SONNET, emit
from routing.cases import dataset, PILOT
from routing.policies import review, route


def strategies(kinds, primary):
    for kind in kinds:
        prompt, schema, files, _ = dataset(kind)
        source = next(r for r in primary if r["kind"]==kind and r["model"]==NANO and r["method"]=="schema")
        names = [row["file"] for row in source["rows"]
                 if review(prompt,schema,files[row["file"]],row["data"])]
        if names:
            emit(kind,SONNET,"review",selection=names)
        routed = [n for n,body in files.items() if route(prompt,schema,body)]
        emit(kind,NANO,"mixed",routed=routed)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("primary",type=Path)
    p.add_argument("kinds",nargs="*",default=list(PILOT))
    args=p.parse_args()
    strategies(args.kinds,list(map(json.loads,args.primary.read_text().splitlines())))
