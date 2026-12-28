"""Summarize timing, worker reports, and coverage of predefined source lines."""
import json
from pathlib import Path
import re
from statistics import mean
import sys

from reports import ORDER, GUIDANCE

ANCHORS = [(9, 16), (153, 162), (209,), (28,), (148, 144), (37, 40)]
CITATION = re.compile(
    r"(?<![\w/])(?:\./)?(test/patches\.test\.js|patches\.js)[`*]*"
    r"(?:\s*[:#]\s*|[ ,(]+(?:at )?(?:lines?\s+|L))"
    r"[`~L]*(\d+)(?:\s*(?:-|–|—|to)\s*L?(\d+))?", re.I)


def anchors(worker, report):
    path = "test/patches.test.js" if worker == 6 else "patches.js"
    cited = set()
    for file, start, end in CITATION.findall(report):
        low, high = int(start), int(end or start)
        if file == path and 0 < low <= high <= len(Path(file).read_text().splitlines()) and high-low < 60:
            cited.update(range(low, high+1))
    return sum(line in cited for line in ANCHORS[worker-1])


def measure(run):
    workers = run["details"]["workers"]
    expected = json.loads(Path("benchmark/review_plan.json").read_text())["tasks"]
    assert [w["task"] for w in workers] == [w["task"] for w in expected]
    assert run["parallel"] == 3 and run["fixed"] and not run["hybrid"]
    events = run["events"]
    usages = [e["usage"] for e in events if "usage" in e]
    assert not any(e.get("purpose") == "planning" for e in events)
    synth = [e["usage"] for e in events if e.get("purpose") == "synthesis"]
    reports = {e["worker"]:e["report"] for e in events if "report" in e and not e["followup"]}
    words = [len(text.split()) for text in reports.values()]
    stage = sum(t["elapsedMs"] for t in run["details"]["metrics"]["timings"])/1000
    total = sum(u["totalTokens"] for u in usages)
    assert total == sum(m["tokens"] for m in run["details"]["metrics"]["models"])
    answer = run["answer"][len(run["details"]["question"]):].split("**Worker recovery**")[0]
    return dict(seconds=run["seconds"], stage=stage, calls=len(usages), tokens=total,
                uncached=sum(u["input"] for u in usages), cached=sum(u["cacheRead"] for u in usages),
                output=sum(u["output"] for u in usages), reads=sum(e.get("tool")=="read" for e in events),
                reports=len(reports), words=sum(words), short=sum(w<=150 for w in words),
                anchors=sum(anchors(i,text) for i,text in reports.items()),
                synth_input=sum(u["input"]+u["cacheRead"]+u["cacheWrite"] for u in synth),
                synth_output=sum(u["output"] for u in synth), final_words=len(answer.split()),
                retries=sum(bool(w.get("retry")) for w in workers))


if __name__ == "__main__":
    runs = list(map(json.loads, Path("benchmark/reports.jsonl").read_text().splitlines()))
    assert [r["style"] for r in runs] == ORDER[:len(runs)]
    assert len({r["details"]["question"] for r in runs}) <= 1
    rows = list(map(measure, runs))
    if rows:
        print("style", *rows[0])
    for run, row in zip(runs,rows):
        print(run["style"], *row.values())
    if len(rows)==len(ORDER):
        for style in GUIDANCE:
            pair = [r for mode,r in zip(ORDER,rows) if mode==style]
            print(style+"-avg", *(round(mean(r[k] for r in pair),2) for k in rows[0]))
    elif "--partial" not in sys.argv:
        raise SystemExit("Six completed runs required")
