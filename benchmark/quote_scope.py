"""Opt-in evidence requirements supplied with each task, without using answer keys."""
import json
import re
import sys
from pathlib import Path
from batch_quotes import NANO, SONNET, dataset, flags, measure

# Literal fragments the caller requires in a non-null field's supporting passage.
# Match the required tokens in any order.
ANCHORS = {
    "museum": ("L-31", "signed"),
    "result": ("junior", "final", "certified"),
    "dispatch": ("V2", "Tuesday", "approved"),
    "roster": ("Prism", "English", "print", "final"),
    "pass": ("A-70", "evening", "issued"),
    "trial": ("trial 3", "B4", "verified"),
}
EMPTY = {"tbd", "unknown", "unassigned", "pending", "undecided", "not recorded", "withheld"}


def scoped(data, keys, source, anchors):
    issues = flags(data, keys, source)
    if issues:
        return issues
    for k in keys:
        value, quote = data[k]["value"], data[k]["quote"]
        if value is None:
            continue
        if value.strip().casefold() in EMPTY:
            issues.append("placeholder")
        if not all(re.search(r"(?<!\w)" + re.escape(token) + r"(?!\w)", quote, re.I)
                   for token in anchors):
            issues.append("scope")
    return issues


def select(result):
    kind = result["kind"]
    _, keys, files, _ = dataset(kind)
    return [row["file"] for row in result["rows"]
            if scoped(row["data"], keys, files[row["file"]], ANCHORS[kind])]


if __name__ == "__main__":
    for r in map(json.loads, Path(sys.argv[1]).read_text().splitlines()):
        if r["model"] != NANO or r["mode"] != "quote" or r["kind"] not in ANCHORS:
            continue
        names = select(r)
        if names:
            measure(r["kind"], SONNET, "scoped", names)
