"""Live Pi trials on local public distributions. Only instructions and sources go to workers."""

import argparse
import json

from adaptive.inputs import groups, materialize
from adaptive.policies import choose, direct, suspicious
from routing.live import MODELS, NANO, SONNET, measure

REMINDER = r'              if (batch.filesOnly && batch.schema) input += "\n\nReturn only one JSON object matching the requested schema.";'


def original_prompt(src):
    assert src.count(REMINDER) == 1
    return src.replace(REMINDER, "")


def reminder(src):
    assert src.count(REMINDER) == 1
    return src


def run(label, samples, policy, slots=3, original=False, base=None, budget=0.009):
    inputs = materialize(label, samples)
    prompt, schema, files, truth = inputs
    model = SONNET if policy in "BCEF" else NANO
    routed = direct(files) if policy == "D" else ()
    selection = None
    if base:
        candidates = [row for row in base["rows"] if row["model"] == NANO]
        if policy == "F":
            rates = MODELS[SONNET]()[2]["models"][0]["cost"]
            selection = choose(candidates, files, prompt, schema, budget - base["cost"], rates)
        else:
            selection = [row["file"] for row in candidates if suspicious(files[row["file"]], row["data"])]
    if selection == []:
        r = {
            "kind": label,
            "model": model,
            "method": policy,
            "slots": slots,
            "rows": [],
            "usage": [],
            "calls": 0,
            "tokens": 0,
            "seconds": 0,
            "cost": 0,
        }
    else:
        r = measure(
            label,
            model,
            policy,
            slots,
            inputs=inputs,
            routed=routed,
            selection=selection,
            transform=original_prompt if original else reminder,
        )
    if policy == "F":
        r.update(budget=budget, rates=rates)
    r["original"] = original
    for row in r["rows"]:
        name = row["file"]
        sha, (ref, _, key) = samples[list(files).index(name)]
        assert truth[name] == key
        row.update(sha=sha, ref=ref, gold=key, risk=suspicious(files[name], row["data"]))
    print(json.dumps(r), flush=True)
    return r


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("labels", nargs="+")
    p.add_argument("--methods", default="AB", choices=["AB", "BA", "ABD", "ABCDEF", "A", "B", "D"])
    p.add_argument("--slots", type=int, default=3)
    p.add_argument("--original", action="store_true")
    p.add_argument("--budget", type=float, default=0.009, help="F target cost per 12-file batch in USD")
    args = p.parse_args()
    bank = dict(groups(any(label.startswith(("calls-", "claims-")) for label in args.labels)))
    for i, label in enumerate(args.labels):
        methods = [k for k in args.methods if k in "ABD"]
        reviews = [k for k in args.methods if k in "CEF"]
        runs = {}
        for phase in (methods, reviews):
            if not phase:
                continue
            n = i % len(phase)
            for policy in phase[n:] + phase[:n]:
                base = runs["D"] if policy == "E" else runs["A"] if policy in "CF" else None
                runs[policy] = run(label, bank[label], policy, args.slots, args.original, base, args.budget)
