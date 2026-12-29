"""Live smoke test of /fan --batch on a fresh inventory fixture. Uses paid inference."""
import json
from domain_cases import explicit_inventory
from domain_runs import rescore
from domain_variants import assignments
from portable_workers import MODELS, NANO, SONNET
from team_board import CASES, trial


def run(model, slots, seed=313):
    case = explicit_inventory(seed)
    tasks = assignments(case.request)["tasks"]
    CASES["batch"] = "--batch " + " ".join("--task " + t["task"] for t in tasks)

    def fixture(work):
        for path, body in case.files.items():
            (work / path).write_text(body)

    result = trial("batch", False, fixture=fixture, live_review=True, parallel=slots,
                   sharing_mode="never", model_setup=MODELS[model])
    details = result["details"]
    assert details["batch"] and "orchestrator" not in details
    assert len(details["workers"]) == len(tasks)
    body = result["answer"].removeprefix(details["question"]).strip()
    grades = rescore(case, body)
    calls = [e for e in result["events"] if "purpose" in e]
    assert calls and all(e["purpose"] in ("worker", "retry") and e["model"] == model for e in calls)
    return dict(model=model, slots=slots, seed=seed, seconds=result["seconds"],
                calls=len(calls), tokens=sum(e["usage"]["totalTokens"] for e in calls),
                correct=sum(g["correct"] for g in grades.values()),
                cited=sum(g["cited"] for g in grades.values()), answer=body)


if __name__ == "__main__":
    for model, order in [(NANO, (1, 3)), (SONNET, (3, 1))]:
        for slots in order:
            print(json.dumps(run(model, slots)), flush=True)
