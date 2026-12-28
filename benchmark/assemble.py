"""Benchmark-only direct assembly and conditional selection for numbered reviews."""
import json
from pathlib import Path
import re
from time import perf_counter

from synthesis import archive, CASES_SAVED

MULTI = re.compile(r"(?m)^\s*[*# ]*([1-6])[.)]")
FLAG = re.compile(r"\b(?:unresolved conflict|contradictory findings|unable to verify|unanswered|unfinished)\b", re.I)


def direct(results):
    sections = []
    for i, item in enumerate(results, 1):
        answer = item.get("answer") or "Incomplete. No finished report for this question."
        sections.append(f"### {i}. {item['task']}\n\n{answer}")
    return "\n\n".join(sections)


def route(results, enforce_length=False):
    for r in results:
        text = r.get("answer", "")
        if r.get("error") or not text.strip():
            return "missing"
        if FLAG.search(text):
            return "flagged"
        if len(set(MULTI.findall(text))) == 6:
            return "overlap"
    if enforce_length and len(direct(results).split()) >= 250:
        return "length"
    return "direct"


def replay(case, concise):
    results = archive(case)
    start = perf_counter()
    body = direct(results)
    seconds = perf_counter()-start
    yield dict(bundle=case, method="direct", answer=body, seconds=seconds, calls=0, tokens=0)
    start = perf_counter()
    choice = route(results)
    if choice=="direct":
        answer = direct(results)
        calls = tokens = model_seconds = 0
    else:
        answer = concise["answer"].removeprefix(concise["details"]["question"]).strip()
        calls = len(concise["events"])
        tokens = sum(e["usage"]["totalTokens"] for e in concise["events"])
        model_seconds = concise["seconds"]
    elapsed = perf_counter()-start
    yield dict(bundle=case, method="conditional", route=choice, length_aware=route(results, True),
               answer=answer, seconds=elapsed+model_seconds, calls=calls, tokens=tokens)


if __name__ == "__main__":
    runs = {r["bundle"]:r for r in map(json.loads,Path("benchmark/synthesis.jsonl").read_text().splitlines())
            if r["method"]=="concise"}
    for name in CASES_SAVED:
        for row in replay(name, runs[name]):
            print(json.dumps(row))
