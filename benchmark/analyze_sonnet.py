"""Compare Sonnet and the archived MiniCPM runs on the same bounded benchmark."""
import json
from pathlib import Path

from analyze_integrated import summarize
from sonnet import MODEL_ID
from team_board import MODEL


def compare(case):
    before = summarize(case, "bounded")
    after = summarize(case, "sonnet", MODEL_ID)
    data = json.loads(Path(f"benchmark/live_{case}_sonnet.jsonl").read_text())
    assert data["details"]["orchestrator"] == "litellm/" + MODEL_ID
    costs = [e["usage"]["cost"] for e in data["events"] if "usage" in e]
    after["estimated_usd"] = round(sum(c["total"] for c in costs), 6)
    after["provider_billed_cost"] = all(c.get("totalFromProvider") for c in costs)
    parsed = []
    for event in data["events"]:
        if "report" in event:
            try:
                value = json.loads(event["report"])
            except ValueError:
                continue
            if isinstance(value, dict) and set(value) == {"source","first","second","gap"}:
                parsed.append(event["worker"])
    after["structured_workers"] = sorted(set(parsed))
    return {MODEL: before, MODEL_ID: after}


if __name__ == "__main__":
    print(json.dumps({case:compare(case) for case in ("usage", "proposals")}, indent=2))
