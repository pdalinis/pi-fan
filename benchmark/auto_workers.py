"""Run three rotated rounds with the production extension, in fresh Pi profiles."""
import argparse
import json
from pathlib import Path

from sharing_runner import CASES, SUFFIX, trial, local_setup

MODES = ("never", "always", "auto")


def schedule():
    for i in range(3):
        for case, order in (("independent", MODES), ("overlap", MODES[::-1])):
            for mode in order[i:] + order[:i]:
                yield i + 1, case, mode


def run(model, output):
    setup = local_setup
    if model == "sonnet":
        from sharing_runner import sonnet_setup as setup
    previous = []
    if output.exists():
        previous = [json.loads(line) for line in output.read_text().splitlines()]
    planned = list(schedule())
    assert [(r["round"], r["case"], r["mode"]) for r in previous] == planned[:len(previous)]
    assert all(r["backend"] == model for r in previous)
    with output.open("a") as out:
        for n, case, mode in planned[len(previous):]:
            result = trial(CASES[case] + SUFFIX, sharing_mode=mode, model_setup=setup)
            data = result["details"]
            assert data["sharing"]["mode"] == mode
            row = dict(backend=model, round=n, case=case, mode=mode, enabled=data["sharing"]["enabled"],
                       seconds=result["seconds"], answer=result["answer"].removeprefix(data["question"]).strip(),
                       warning=data["warning"], metrics=data["metrics"],
                       workers=[w["status"] for w in data["workers"]], events=result["events"])
            print(json.dumps(row), file=out, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=("local", "sonnet"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.model, args.output)
