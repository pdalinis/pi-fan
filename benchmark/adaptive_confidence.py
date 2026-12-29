"""One model-neutral alternative to writing a separate consistency check for each task."""

import argparse
import copy
import json

from adaptive.inputs import groups, materialize
from routing.live import NANO, measure


def confidence(label, samples):
    prompt, schema, files, truth = materialize(label, samples)
    prompt += (
        " Also return needs_review, a boolean. Set true if you are uncertain about any field,"
        " a second reader could plausibly disagree with your interpretation, or you could not check your answer."
        " Otherwise set false. Still provide your best answer."
    )
    schema = copy.deepcopy(schema)
    schema["properties"]["needs_review"] = {"type": "boolean"}
    schema["required"].append("needs_review")
    r = measure(label, NANO, "I", inputs=(prompt, schema, files, truth))
    for row, (sha, (ref, _, key)) in zip(r["rows"], samples, strict=True):
        assert key == truth[row["file"]]
        flagged = row["data"] is None or row["data"].pop("needs_review")
        row.update(sha=sha, ref=ref, gold=key, flagged=flagged)
    print(json.dumps(r), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("labels", nargs="+")
    args = p.parse_args()
    bank = dict(groups(include_semantic=True))
    for label in args.labels:
        confidence(label, bank[label])
