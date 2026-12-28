"""Summarize model calls and deterministic routes on identical evidence."""
import json
from pathlib import Path
from statistics import mean

from assemble import CASES_SAVED, archive, replay
from team_board import CASES


def compare():
    trials = list(map(json.loads,Path("benchmark/synthesis.jsonl").read_text().splitlines()))
    assert len(trials) == len(CASES_SAVED)*2
    for case in CASES_SAVED:
        runs = {r["method"]:r for r in trials if r["bundle"]==case}
        assert set(runs)=={"current","concise"}
        for method, r in runs.items():
            assert r["details"]["question"] == CASES["patch_review"]
            assert all(e.get("purpose")=="synthesis" for e in r["events"])
            assert [w["label"] for w in r["details"]["workers"]]==[w["task"] for w in archive(case)]
            tokens = sum(e["usage"]["totalTokens"] for e in r["events"])
            assert tokens == sum(m["tokens"] for m in r["details"]["metrics"]["models"])
            yield dict(bundle=case,method=method,answer=r["answer"].removeprefix(r["details"]["question"]).strip(),
                       seconds=r["seconds"],calls=len(r["events"]),tokens=tokens)
        direct,conditional = replay(case,runs["concise"])
        yield direct
        yield conditional


if __name__ == "__main__":
    rows = list(compare())
    print("bundle method route seconds calls tokens words")
    for row in rows:
        row["words"] = (0 if row["answer"].startswith("Empty model response") else len(row["answer"].split()))
        print(row["bundle"],row["method"],row.get("route","-"), round(row["seconds"],4),
              row["calls"],row["tokens"],row["words"])
    for method in ("current","concise","direct","conditional"):
        group = [r for r in rows if r["method"] == method]
        print(method,*(round(mean(r[k] for r in group),3) for k in ("seconds","calls","tokens","words")),
              "under 250",sum(0 < r["words"] < 250 for r in group))
