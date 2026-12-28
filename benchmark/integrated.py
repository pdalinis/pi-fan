"""Live comparison with planning and final delivery included."""
import json
from pathlib import Path
import sys

import transfer
from team_board import trial


def run(case, mode):
    transform = None
    if mode == "combined":
        from integrated_patch import instrument
        transform = instrument
    elif mode == "bounded":
        from integrated_patch import bounded
        transform = bounded
    elif mode != "baseline":
        raise ValueError(mode)
    row = trial(case, False, parallel=3, live_review=True, transform=transform)
    row["mode"] = mode
    Path(f"benchmark/live_{case}_{mode}.jsonl").write_text(json.dumps(row) + "\n")
    print(case, mode, row["seconds"], row["details"]["summary"], flush=True)


if __name__ == "__main__":
    order = ["usage/baseline", "usage/combined", "proposals/combined", "proposals/baseline",
             "usage/bounded", "proposals/bounded"]
    for key in sys.argv[1:] or order:
        run(*key.split("/"))
