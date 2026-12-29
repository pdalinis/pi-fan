"""Counterbalance prompt order over independent groups. The baselines here are reused for review."""

import argparse

from adaptive.inputs import groups
from adaptive_study import run

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("labels", nargs="+")
    args = p.parse_args()
    bank = dict(groups())
    conditions = [("A", False), ("B", True), ("B", False), ("A", True)]
    for i, label in enumerate(args.labels):
        n = i % 4
        for policy, original in conditions[n:] + conditions[:n]:
            run(label, bank[label], policy, original=original)
