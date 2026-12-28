"""Validate paired calls, distinguish valid JSON from faithful reporting."""
import json
from pathlib import Path
import re

from analyze_aligned import decide
from analyze_structured import cost, parse, SOURCES, unique_fields
from fallback import BUNDLES, inputs
from team_board import CASES


def review_rows():
    rows = list(map(json.loads, Path("benchmark/fallback.jsonl").read_text().splitlines()))
    assert [r["bundle"] for r in rows] == list(BUNDLES)
    for r in rows:
        name = r["bundle"]
        case, plan, _ = inputs(name)
        prior = json.loads(Path(f"benchmark/{name}_review.jsonl").read_text())
        for mode, run in (("current", prior), ("brief", r)):
            assert run["details"]["question"] == CASES[case]
            assert [w["task"] for w in run["details"]["workers"]] == [t["task"] for t in plan["tasks"]]
            assert all(e["purpose"] == "synthesis" for e in run["events"])
            text = run["answer"].removeprefix(CASES[case]).strip()
            words = 0 if text.startswith("Empty model response") else len(text.split())
            numbered = re.findall(r"(?m)^\s*\**([1-6])[.)]", text)
            yield dict(bundle=name, mode=mode, words=words, under_limit=0 < words < 250,
                       numbered=numbered == list("123456"), **cost(run))


def inspect(row):
    i = row["question"]
    try:
        json.loads(row["answer"], object_pairs_hook=unique_fields)
        raw_json = True
    except ValueError:
        raw_json = False
    try:
        facts = parse(row, SOURCES[i-1] if i <= 6 else SOURCES[0])
    except ValueError as error:
        return dict(raw_json=raw_json, error=str(error))
    result = dict(raw_json=raw_json, error=None)
    if i == 7:
        result["exact_literal"] = any(r"/[\[\]]/" in f for f in facts)
    return result


def worker_rows():
    rows = list(map(json.loads, Path("benchmark/schema_reports.jsonl").read_text().splitlines()))
    assert len(rows) == 14
    for mode in ("prompt", "schema"):
        group = [r for r in rows if r["mode"] == mode]
        assert [r["question"] for r in group] == list(range(1, 8))
        answer, errors = decide(group[:6])
        yield dict(mode=mode, checks=[inspect(r) for r in group], errors=errors,
                   words=len(answer.split()) if answer else None,
                   seconds=round(sum(r["seconds"] for r in group), 3),
                   tokens=sum(r["usage"]["total_tokens"] for r in group))


if __name__ == "__main__":
    print(json.dumps(dict(review=list(review_rows()), workers=list(worker_rows())), indent=2))
