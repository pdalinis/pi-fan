"""Validate planner-only traces and report decisions separately from stage eligibility."""
import json
from pathlib import Path
from statistics import median
import sys

from auto_planner import CASES, FRESH


def coordination_metrics(rows):
    labels = {}
    bad_order = []
    repeated_ids = []
    inferred = []
    for row in rows:
        stages = row["stages"]
        if len(stages) != 2 or row["eligible"] != (stages[0] == stages[1]):
            raise ValueError("Invalid stage summary for " + row["case"])
        item = row.get("coordination")
        label = item.get("relationship") if isinstance(item, dict) else None
        labels[row["case"]] = label
        if isinstance(item, dict):
            workers = item.get("workers")
            if isinstance(workers, list) and len(workers) == 2 and workers[0] == workers[1]:
                repeated_ids.append(row["case"])
        # Diagnostic replay limited to a single pair of workers. Keep strict scoring unchanged.
        inferred_on = bool(label == "exchange" and row["eligible"]
                           and isinstance(item.get("finding"), str) and item["finding"].strip())
        if inferred_on != row["expected"]:
            inferred.append(row["case"])
        if label == "handoff" and row["decision"] is False:
            producer, consumer = item["workers"]
            if stages[producer - 1] >= stages[consumer - 1]:
                bad_order.append(row["case"])
    return dict(
        relationship_matches=sum(labels[r["case"]] == (
            "exchange" if r["expected"] else "handoff" if r["case"].startswith("serial-")
            else "independent") for r in rows),
        invalid_handoff_order=bad_order,
        repeated_worker_ids=len(repeated_ids),
        inferred_pair_matches=len(rows) - len(inferred),
        inferred_pair_errors=inferred,
        expected_exchange_staged_apart=[r["case"] for r in rows if r["expected"] and not r["eligible"]],
    )


def summarize(rows, cases=CASES):
    expected = {case: label for case, label, _ in cases}
    if len(rows) != len(expected) or {r["case"] for r in rows} != set(expected):
        raise ValueError("Expected one result per case")
    if len({r["model"] for r in rows}) != 1:
        raise ValueError("Mixed models")
    for r in rows:
        if (r["expected"] is not expected[r["case"]]
                or r["correct"] is not (r["decision"] is r["expected"])
                or r["effective"] is not (r["decision"] is True and r["eligible"])):
            raise ValueError("Inconsistent result for " + r["case"])
    extra = coordination_metrics(rows) if rows[0].get("prompt") == "structured" else {}
    return dict(**extra, model=rows[0]["model"], cases=len(rows),
                correct=sum(r["correct"] for r in rows),
                missing=[r["case"] for r in rows if r["decision"] is None],
                false_on=[r["case"] for r in rows if r["decision"] is True and not r["expected"]],
                false_off=[r["case"] for r in rows if r["decision"] is False and r["expected"]],
                board_matches=sum(r["effective"] is r["expected"] for r in rows),
                blocked_by_staging=[r["case"] for r in rows if r["decision"] and not r["eligible"]],
                missed_dependencies=[r["case"] for r in rows if r["case"].startswith("serial-") and r["eligible"]],
                calls=sum(r["calls"] for r in rows),
                total_seconds=round(sum(r["seconds"] for r in rows), 2),
                retries=[r["case"] for r in rows if r["calls"] > 1],
                total_tokens=sum(r["tokens"] for r in rows),
                median_seconds=round(median(r["seconds"] for r in rows), 3))


def report(rows):
    if len({(r["model"], r.get("prompt", "baseline")) for r in rows}) != 1:
        raise ValueError("Expected one model and prompt version per file")
    suites = {"original": CASES, "fresh": FRESH}
    index = {name: suite for suite, cases in suites.items() for name, _, _ in cases}
    groups = {}
    for row in rows:
        groups.setdefault(index[row["case"]], []).append(row)
    results = {suite: summarize(group, suites[suite]) for suite, group in groups.items()}
    if len(groups) == 2:
        results["combined"] = summarize(rows, CASES + FRESH)
    return results


if __name__ == "__main__":
    saved = [Path("benchmark") / f"auto_{model}{variant}.jsonl"
             for model in ("local", "sonnet") for variant in ("", "_revised", "_structured")]
    for filename in sys.argv[1:] or saved:
        print(filename)
        print(json.dumps(report([json.loads(line) for line in Path(filename).read_text().splitlines()]), indent=2))
