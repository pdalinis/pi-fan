"""Compare single-sample review and direct routing on the held-out questions."""
import json
from analyze_aligned import analyze
from transfer import SETS, background, plan


def summarize():
    runs = [analyze(case, case=case, assignments=plan(case), background=background(case),
                    sources=[s for s, _, _ in items]) for case, items in SETS.items()]
    for r in runs:
        assert r["review_answer"] and not r["review_answer"].startswith("Empty model response")
        for mode in ("always_review", "routed"):
            review = mode == "always_review" or r["route"] == "review"
            total = {k: r["workers"][k] + (r["review"][k] if review else 0)
                     for k in ("seconds", "calls", "tokens")}
            if mode == "routed":
                total["seconds"] += r["validation_seconds"]
            r[mode] = total
    return runs


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
