"""Run the same focused protocol on all four parent/worker pairs."""
import json
from pathlib import Path
import sys

from focused_review import focused
from mixed import LOCAL, SONNET, check_models
from sonnet import setup
from team_board import local_setup, trial
from transfer import SETS

PAIRS = {"A":(LOCAL, LOCAL), "B":(LOCAL, SONNET), "C":(SONNET, LOCAL), "D":(SONNET, SONNET)}
ORDER = ["usage/D", "usage/B", "usage/A", "usage/C",
         "proposals/C", "proposals/A", "proposals/B", "proposals/D"]


def config(key):
    parent, worker = PAIRS[key]
    settings = {LOCAL: local_setup, SONNET: setup}
    return dict(model_setup=settings[parent], worker_setup=settings[worker] if parent != worker else None)


def run_live(case, key):
    assert case in SETS
    row = trial(case, False, parallel=3, live_review=True, transform=focused, **config(key))
    row["mode"] = "matrix_" + key
    print(case, key, row["seconds"], row["details"]["summary"], flush=True)
    Path(f'benchmark/live_{case}_matrix_{key}.jsonl').write_text(json.dumps(row) + "\n")
    check_models(row, PAIRS[key])


if __name__ == "__main__":
    for pair in sys.argv[1:] or ORDER:
        run_live(*pair.split("/"))
