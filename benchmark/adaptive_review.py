"""Confirm the review decision on fresh files and compare two reviewers on identical flags."""

import argparse
import json

from adaptive.inputs import groups, materialize
from adaptive.policies import suspicious
from adaptive_study import reminder, run
from routing.live import NANO, SONNET, measure

GUIDANCE = {
    "code": "Recount each explicit statement line by line, including early exits. For exceptions require an actual constructor call with parentheses, not a bare class.",
    "docs": "Count setup statements even without output. Only count continuation prompts that immediately follow a primary prompt. Ignore traceback ellipses. If there are none, use 0.",
    "packages": "Track the object depth for each key. Ignore types inside exports. Missing strings must be JSON null, never a quoted string.",
}


def review(label, samples, base, method):
    prompt, schema, files, truth = materialize(label, samples)
    names = (
        list(files)
        if base is None
        else [x["file"] for x in base["rows"] if suspicious(files[x["file"]], x["data"])]
    )
    model = NANO if method in "GJ" else SONNET
    if names:
        prompt += " " + GUIDANCE[label.split("-")[0]]
        r = measure(
            label, model, method, inputs=(prompt, schema, files, truth), selection=names, transform=reminder
        )
        for row in r["rows"]:
            name = row["file"]
            sha, (ref, _, key) = samples[list(files).index(name)]
            row.update(sha=sha, ref=ref, gold=key, risk=suspicious(files[name], row["data"]))
    else:
        r = {
            "kind": label,
            "model": model,
            "method": method,
            "slots": 3,
            "rows": [],
            "usage": [],
            "calls": 0,
            "tokens": 0,
            "seconds": 0,
            "cost": 0,
        }
    print(json.dumps(r), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("labels", nargs="+")
    p.add_argument("--upfront", action="store_true")
    args = p.parse_args()
    bank = dict(groups())
    for i, label in enumerate(args.labels):
        if args.upfront:
            primaries = {}
            order = "AJBK"
            for method in order[i % 4 :] + order[: i % 4]:
                if method in "AB":
                    primaries[method] = run(label, bank[label], method)
                else:
                    review(label, bank[label], None, method)
            review(label, bank[label], primaries["A"], "G")
            continue
        primaries = {k: run(label, bank[label], k) for k in ("AB" if i % 2 == 0 else "BA")}
        order = "CGHF"
        n = i % len(order)
        for method in order[n:] + order[:n]:
            if method in "CF":
                run(label, bank[label], method, base=primaries["A"])
            else:
                review(label, bank[label], primaries["A"], method)
