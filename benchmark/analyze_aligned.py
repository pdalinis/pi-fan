"""Compare lossless assembly with parent review using the saved aligned reports."""
import json
from pathlib import Path
import re
from time import perf_counter

from aligned import plan
from analyze_structured import SOURCES, assemble, cost, parse
from isolation import BACKGROUND
from synthesis import load_reports
from team_board import CASES

LINE_NUMBER = re.compile(r"\b(?:lines?\s+\d+|L\d+\b)", re.I)


def decide(reports, sources=SOURCES):
    body, errors = assemble(reports, "total", diagnostic=True, sources=sources)
    if errors:
        return None, errors
    names = sorted({Path(source).name for source in sources})
    citation = re.compile(r"\b(?:" + "|".join(map(re.escape, names)) + r")\b", re.I)
    for i, line in enumerate(body.splitlines(), 1):
        findings = line.split("` ", 1)[1]
        if LINE_NUMBER.search(findings) or citation.search(findings):
            errors.append(f"Q{i} inline citation")
    return (None if errors else body), errors


def worker_cost(run):
    events = run["events"]
    usage = [e["usage"] for e in events if "usage" in e]
    return dict(**cost(run), tools=sum("tool" in e for e in events),
                output=sum(u["output"] for u in usage),
                cached=sum(u["cacheRead"] for u in usage))


def analyze(style, *, case="patch_review", assignments=None, background=BACKGROUND, sources=SOURCES):
    workers = json.loads(Path(f"benchmark/{style}_reports.jsonl").read_text())
    review = json.loads(Path(f"benchmark/{style}_review.jsonl").read_text())
    assignments = assignments or plan()
    reports = load_reports(f"{style}_reports", fixed_plan=assignments, case=case)
    expected = {i: dict(request=background, assignment=t["task"])
                for i, t in enumerate(assignments["tasks"], 1)}
    seen = {e["worker"]: json.loads(e["workerInput"]) for e in workers["events"]
            if "workerInput" in e and e["purpose"] == "worker"}
    assert seen == expected
    assert not any(e.get("purpose") == "synthesis" for e in workers["events"])
    assert review["details"]["question"] == CASES[case]
    assert [w["task"] for w in review["details"]["workers"]] == [v["assignment"] for v in expected.values()]
    assert all(e["purpose"] == "synthesis" for e in review["events"])
    answer = review["answer"].removeprefix(CASES[case]).strip()
    start = perf_counter()
    body, errors = decide(reports, sources)
    elapsed = perf_counter() - start
    candidate, _ = assemble(reports, "total", diagnostic=True, sources=sources)
    if body:
        for report, source, line in zip(reports, sources, body.splitlines(), strict=True):
            assert all(fact in line for fact in parse(report, source))
    return dict(style=style, workers=worker_cost(workers), review=cost(review), review_answer=answer,
                          review_words=len(answer.split()), candidate=candidate,
                          candidate_words=len(candidate.split()), validation_seconds=elapsed,
                          errors=errors, route="review" if errors else "direct")


if __name__ == "__main__":
    print(json.dumps([analyze(style) for style in ("aligned", "plain")], indent=2))
