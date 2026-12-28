"""Reconcile live RPC measurements against Pi usage and final delivery."""
from collections import Counter
import json
from pathlib import Path

from team_board import CASES, MODEL
from transfer import SETS


def summarize(case, mode, model=MODEL, worker_model=None):
    run = json.loads(Path(f"benchmark/live_{case}_{mode}.jsonl").read_text())
    assert run["case"] == case and run["mode"] == mode
    assert not run["fixed"] and not run["share"] and run["parallel"] == 3
    d = run["details"]
    assert d["question"] == CASES[case]
    assert d["orchestrator"].endswith(model)
    assert all(w["model"].endswith(worker_model or model) for w in d["workers"])
    events = run["events"]
    calls = [e for e in events if "usage" in e]
    phases = Counter(e["purpose"] for e in calls)
    assert phases["planning"]
    totals = {k: sum(e["usage"][k] for e in calls)
              for k in ("input", "output", "cacheRead", "cacheWrite", "totalTokens")}
    assert totals["totalTokens"] == sum(m["tokens"] for m in d["metrics"]["models"])
    assert totals["totalTokens"] == sum(v for k, v in totals.items() if k != "totalTokens")
    routes = [e["route"] for e in events if "route" in e]
    assert len(routes) <= 1
    route = routes[0] if routes else ("baseline" if mode == "baseline" else "failed")
    body = run["answer"].removeprefix(d["question"]).split("**Worker recovery**")[0].strip()
    schema = [e for e in events if e.get("schema")]
    assert all(e["paths"] for e in schema)
    if route == "direct":
        assert not phases["synthesis"] and len(body.split()) < 250
        reports = {e["worker"]: json.loads(e["report"]) for e in events if "report" in e}
        assert len(reports) == 6
        for n, line in enumerate(body.splitlines(), 1):
            assert all(reports[n][k] in line for k in ("first", "second", "source"))
    phase_tokens = Counter()
    for e in calls:
        phase_tokens[e["purpose"]] += e["usage"]["totalTokens"]
    reports = []
    for event in events:
        if "report" in event:
            try:
                data = json.loads(event["report"])
            except ValueError:
                data = None
            reports.append(data if isinstance(data, dict) else {})
    return dict(phase_tokens=dict(phase_tokens), reads=sum(e.get("tool") == "read" for e in events),
                report_count=len(reports), blocked=sum("blocked" in e for e in events),
                gaps=sum(r.get("gap") is True for r in reports),
                case=case, mode=mode, seconds=run["seconds"], calls=len(calls),
                phases=dict(phases), schema_calls=len(schema), route=route, **totals,
                tools=sum("tool" in e for e in events), words=len(body.split()),
                done=sum(w["status"] == "Done" for w in d["workers"]),
                retries=sum(bool(w.get("retry")) for w in d["workers"]),
                warning=d["warning"], answer=body)


if __name__ == "__main__":
    print(json.dumps([summarize(case, mode) for case in SETS for mode in ("baseline","combined","bounded")], indent=2))
