"""Paid, counterbalanced Nano check of shared instructions first vs last."""
import json
from batch_validation import NANO, run


if __name__ == "__main__":
    for task_first in (True, False, False, True):
        row = run("localzones", NANO, "parallel", task_first=task_first)
        print(json.dumps(row), flush=True)
