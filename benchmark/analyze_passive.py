"""Summarize cross-worker overlap and usage in the passive and evidence pilots."""
import json
import os
import sys
from collections import Counter, defaultdict


def target(action):
    kind = action["tool"]
    path = os.path.normpath(action.get("path", "."))
    return kind, path, action.get("pattern")


def summarize(run):
    targets = defaultdict(set)
    seen = defaultdict(set)
    counts = Counter()
    usage = Counter()
    for event in run["events"]:
        if "usage" in event:
            counts["calls"] += 1
            usage.update({k: v for k, v in event["usage"].items() if isinstance(v, int)})
        worker = event.get("worker")
        for peer in event.get("activity", []):
            assert peer["worker"] != worker
            counts["assignments"] += int("assignment" in peer)
            for action in peer.get("actions", []):
                counts["actions"] += 1
                if "text" in action:
                    assert run["evidence"] and action["tool"] == "read"
                    assert 0 < len(action["text"]) <= 1600
                    counts["excerpt_chars"] += len(action["text"])
                    counts["clipped"] += int(action["clipped"])
                seen[worker].add(target(action))
        if "tool" in event:
            assert worker and event["tool"] in ("read", "grep", "find", "ls")
            key = target(dict(event["args"], tool=event["tool"]))
            if key not in targets[worker] and key in seen[worker]:
                counts["after_notice_" + key[0]] += 1
            targets[worker].add(key)
            counts[key[0]] += 1
    assert usage["totalTokens"] == run["details"]["metrics"]["models"][0]["tokens"]
    shared = Counter(key[0] for key in targets[1] & targets[2])
    mode = "evidence" if run.get("evidence") else "passive" if run["passive"] else "baseline"
    print(run["case"], mode, run["seconds"], run["details"]["summary"])
    print("stage seconds", sum(t["elapsedMs"] for t in run["details"]["metrics"]["timings"])/1000)
    print(dict(counts), "shared", dict(shared), "usage", dict(usage))


if __name__ == "__main__":
    with open(sys.argv[1] if len(sys.argv) > 1 else "benchmark/passive.jsonl") as data:
        for row in data:
            summarize(json.loads(row))
