"""Check delivery order, file verification, and total resource use in saved trials."""
import json
import sys
from pathlib import Path
from statistics import median

from early_lead import FIXTURES, MODES


def normalize(path):
    return str(Path(path))


def reduce_trial(row):
    alias, number, _, _, _, account = FIXTURES[row["round"]-1]
    target = f"rules/r{number}.json"
    account_path = f"accounts/a{account}.json"
    events = row["events"]
    recipient = [e for e in events if e.get("worker") == 2]
    actions = []
    for e in recipient:
        if e.get("notes"):
            for item in e["activity"]:
                if item.get("path") == target and item.get("alias") == alias or target in item.get("update", ""):
                    actions.append("lead")
                else:
                    actions.append("other-note")
        if "tool" in e:
            tool = e["tool"]
            actions.append(normalize(e["args"].get("path", "?")) if tool == "read" else tool)
        if "readOK" in e:
            actions.append("ok:" + normalize(e["readOK"]))

    def first(key):
        return actions.index(key) if key in actions else len(actions)

    lead, verified, start = first("lead"), first("ok:" + target), first(target)
    before = actions[:start]
    lookup_actions = ("ls", "find", "grep", "registry.txt")
    searches = sum(a in lookup_actions for a in before)
    direct = (lead < start < verified < len(actions) and first("ok:" + account_path) < start
              and not searches)
    calls = [e for e in events if "purpose" in e]
    model, = row["metrics"]["models"]
    assert len(calls) == model["calls"] and not any(e["purpose"] == "planning" for e in calls)
    assert model["tokens"] == sum((e.get("usage") or {}).get("totalTokens", 0) for e in calls)
    board = [e["args"] for e in events if e.get("tool") == "team_board"]
    return {key:row[key] for key in ("backend", "round", "mode", "answer", "seconds", "workers", "warning")} | dict(
        model=model["model"], calls=len(calls), tokens=model["tokens"],
        zero_usage=sum(not (e.get("usage") or {}).get("totalTokens") for e in calls),
        cost=model["cost"] if row["backend"] == "sonnet" and not model["unpriced"] else None,
        lookups=sum("update" not in args for args in board), posts=sum(bool(args.get("update", "").strip()) for args in board),
        blank_updates=sum("update" in args and not args["update"].strip() for args in board),
        delivered=actions.count("lead"), early=lead < first("ok:" + account_path) and lead < len(actions),
        verified=verified < len(actions), direct=direct, searches=searches,
        registry_reads=actions.count("registry.txt"), all_searches=sum(a in lookup_actions for a in actions),
        actions=actions)


def summarize(rows):
    for backend in sorted({r["backend"] for r in rows}):
        modes = (*MODES, "matched") if any(r["mode"] == "matched" for r in rows) else MODES
        assert sum(r["backend"] == backend for r in rows) == 3 * len(modes)
        for mode in modes:
            group = [r for r in rows if r["mode"] == mode and r["backend"] == backend]
            assert sorted(r["round"] for r in group) == [1, 2, 3]
            assert all(sorted(set(r["missed"])) == r["missed"] and
                       all(1 <= k <= 8 for k in r["missed"]) for r in group)
            yield dict(backend=backend, mode=mode, checks=sum(8-len(r["missed"]) for r in group),
                       seconds=round(sum(r["seconds"] for r in group), 2),
                       median_seconds=median(r["seconds"] for r in group),
                       **{key:sum(r[key] for r in group) for key in
                          ("calls","tokens","zero_usage","lookups","posts","blank_updates","delivered","early",
                           "verified","direct","searches","all_searches","registry_reads")})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--reduce"]:
        results = (reduce_trial(json.loads(line)) for f in sys.argv[2:] for line in Path(f).read_text().splitlines())
    else:
        path = Path(sys.argv[1] if sys.argv[1:] else "benchmark/early_lead.jsonl")
        results = summarize(list(map(json.loads, path.read_text().splitlines())))
    for r in results:
        print(json.dumps(r))
