"""Configurations B and C with opposite parent and worker assignments."""
import json
from pathlib import Path
import sys

from integrated_patch import bounded
from sonnet import MODEL_ID, setup
from team_board import MODEL, local_setup, trial
from transfer import SETS

LOCAL = "local/" + MODEL
SONNET = "litellm/" + MODEL_ID


def roles(mode):
    if mode == "mixed":
        return LOCAL, SONNET
    if mode in ("sonnet_parent", "focused"):
        return SONNET, LOCAL
    raise ValueError(mode)


def check_models(run, expected_roles=None):
    parent, worker = expected_roles or roles(run["mode"])
    d = run["details"]
    assert d["orchestrator"] == parent
    assert len(d["workers"]) == 6 and all(w["model"] == worker for w in d["workers"])
    for event in run["events"]:
        if "usage" in event:
            expected = parent if event["purpose"] in ("planning", "synthesis", "diagnosis", "handoff") else worker
            assert event["model"] == expected, (event["purpose"], event["model"])


if __name__ == "__main__":
    args = sys.argv[1:]
    mode = "sonnet_parent" if args[:1] == ["--sonnet-parent"] else "mixed"
    if mode == "sonnet_parent":
        args = args[1:]
    transform = bounded
    if mode == "sonnet_parent" and args[:1] == ["--focused"]:
        from focused_review import focused
        mode, transform, args = "focused", focused, args[1:]
    parent_setup, worker_setup = (setup, local_setup) if roles(mode)[0] == SONNET else (local_setup, setup)
    for case in args or ["usage", "proposals"]:
        assert case in SETS
        run = trial(case, False, parallel=3, live_review=True, transform=transform, model_setup=parent_setup, worker_setup=worker_setup)
        run["mode"] = mode
        print(case, run["seconds"], run["details"]["summary"], flush=True)
        check_models(run)
        Path(f"benchmark/live_{case}_{mode}.jsonl").write_text(json.dumps(run) + "\n")
