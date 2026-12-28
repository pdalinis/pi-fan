"""Print run totals and per-worker read counts from benchmark/hybrid.jsonl."""
from collections import Counter
import json
import sys
from pathlib import Path


def summarize(run):
    details = run["details"]
    workers = details["workers"]
    assert len(workers) == 6 and run["parallel"] == 3
    metrics = details["metrics"]
    counts, tokens, reads, delivered, tools = (Counter() for _ in range(5))
    paths = set()
    excerpts = set()
    for event in run["events"]:
        worker = event.get("worker")
        if "usage" in event:
            counts["calls"] += 1
            for key in ["input", "output", "cacheRead", "totalTokens"]:
                tokens[key] += event["usage"][key]
            if not event["usage"]["totalTokens"]:
                counts["unreported"] += 1
        if "tool" in event:
            tools[event["tool"]] += 1
            if event["tool"] == "read":
                reads[worker] += 1
                paths.add((worker, event["args"]["path"].removeprefix("./")))
        if "reuse" in event:
            counts[event["reuse"]] += 1
            if event["reuse"] != "miss":
                counts["same_worker" if worker == event["owner"] else "peer"] += 1
        for peer in event.get("activity", []):
            assert peer["worker"] != worker
            for item in peer["actions"]:
                if run.get("fixed"):
                    key = (worker, item["path"], item["offset"], item["text"])
                    if key in excerpts:
                        counts["duplicates"] += 1
                        counts["duplicate_chars"] += len(item["text"])
                    excerpts.add(key)
                    if run.get("selective"):
                        assert item["path"] in ("patches.js", "test/patches.test.js")
                        lines = Path(item["path"]).read_text().split("\n")
                        start = item["offset"] - 1
                        assert item["text"] == "\n".join(lines[start:start+item["limit"]])
                counts["excerpts"] += 1
                counts["clipped"] += int(item["clipped"])
                delivered[worker] += len(item["text"])
    assert max(delivered.values(), default=0) <= 16000 * len(metrics["timings"])
    assert tokens["totalTokens"] == sum(m["tokens"] for m in metrics["models"])
    if run["hybrid"]:
        assert tools["read"] == sum(counts[k] for k in ["miss","completed","inflight"])
    if run.get("fixed"):
        expected = json.loads(Path("benchmark/review_plan.json").read_text())["tasks"]
        assert [w["task"] for w in workers] == [t["task"] for t in expected]
        assert not any(e.get("purpose") == "planning" for e in run["events"])
    mode = "unique" if run.get("deduplicate") else "selective" if run.get("selective") else "full" if run["hybrid"] else "baseline"
    print(mode, run["seconds"], details["summary"], "chars delivered", sum(delivered.values()))
    print(metrics["timings"], dict(counts), dict(tokens), dict(tools), "worker/path pairs", len(paths))
    for i, w in enumerate(workers, 1):
        print(i, w["label"], w["status"], "queue ms", w["queueMs"], "reads", reads[i],
              "received chars", delivered[i], "tokens", w["tokens"])


if __name__ == "__main__":
    runs = list(map(json.loads, Path(sys.argv[1] if len(sys.argv) > 1 else "benchmark/hybrid.jsonl").read_text().splitlines()))
    assert len({r["details"]["question"] for r in runs}) == 1
    for run in runs:
        summarize(run)
