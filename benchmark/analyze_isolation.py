"""Validate worker prompts and compare the four fixed-plan context conditions."""
import json
from pathlib import Path
import re
from statistics import mean
import sys

from analyze_reports import measure
from isolation import BACKGROUND, MODES, ORDER
from team_board import CASES


def summarize(run):
    row = measure(run)
    isolated, _ = MODES[run["style"]]
    question = run["details"]["question"]
    assert question == CASES["patch_review"]
    expected = BACKGROUND if isolated else question
    workers = run["details"]["workers"]
    seen = set()
    row.update(all_six=0, worker_output=0, done=sum(w["status"]=="Done" for w in workers))
    for e in run["events"]:
        if "workerInput" in e:
            if isolated:
                assert question not in e["workerInput"]
            if e["purpose"] == "worker":
                worker = e["worker"]
                assert json.loads(e["workerInput"]) == dict(request=expected, assignment=workers[worker-1]["task"])
                seen.add(worker)
        if "report" in e and not e["followup"]:
            # Six subheadings about one assignment are not six distinct answers.
            numbered = dict(re.findall(r"(?m)^\s*[*# ]*([1-6])[.)](.*)$", e["report"]))
            row["all_six"] += int(set(numbered) == set("123456")
                                  and re.search(r"target|traversal", numbered["1"], re.I) is not None
                                  and re.search(r"checkPatch|executable", numbered["3"], re.I) is not None)
        if "usage" in e and e["purpose"] in ("worker","retry","follow-up"):
            row["worker_output"] += e["usage"]["output"]
    assert seen == set(range(1,7))
    return row


if __name__ == "__main__":
    runs = list(map(json.loads, Path("benchmark/isolation.jsonl").read_text().splitlines()))
    assert [r["style"] for r in runs] == ORDER[:len(runs)]
    rows = list(map(summarize, runs))
    if rows:
        print("style", *rows[0])
    for mode, row in zip(ORDER,rows):
        print(mode, *row.values())
    if len(rows)==len(ORDER):
        for style in MODES:
            pair = [r for mode,r in zip(ORDER,rows) if mode==style]
            print(style+"-avg", *(round(mean(r[k] for r in pair),2) for k in rows[0]))
    elif "--partial" not in sys.argv:
        raise SystemExit("Eight completed runs required")
