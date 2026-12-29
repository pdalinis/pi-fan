"""Recheck only flagged documents with a different model, without showing prior answers."""
import argparse
import json
from pathlib import Path

from batch_quotes import NANO, SONNET, dataset, flags, measure


def selected(r):
    _, keys, files, _ = dataset(r["kind"])
    return [row["file"] for row in r["rows"] if flags(row["data"], keys, files[row["file"]])]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    for trial in map(json.loads, args.archive.read_text().splitlines()):
        if trial["model"] == SONNET and trial["mode"] == "quote":
            names = selected(trial)
            if names:
                measure(trial["kind"], NANO, "retry", names)
