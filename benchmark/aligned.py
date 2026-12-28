"""Collect isolated reports and replay parent review on the same aligned assignments."""
import json
from pathlib import Path
import re
import sys

from analyze_structured import SOURCES
from isolation import BACKGROUND
from synthesis import load_reports
from team_board import CASES, trial

GUIDANCE = ('Return ONLY a JSON object with exactly these fields: '
            '{"source":"project-relative file path","first":"first finding","second":"second finding","gap":false}. '
            'Use source alone for citation. No inline citations, line numbers, headings or numbering. '
            'Answer both parts precisely in plain text. Aim for 15 words per finding. Preserve important '
            'conditions and exceptions. Set gap true if either part is unresolved.')


PLAIN = GUIDANCE + (' Describe behavior directly. Omit code snippets, quoted error messages and '
                    'repeated function names. Keep necessary literal values and exceptions.')


def plan():
    result = json.loads(Path("benchmark/review_plan.json").read_text())
    questions = re.findall(r"\d+\. ([^?]+\?)", CASES["patch_review"])
    assert len(questions) == len(SOURCES) == len(result["tasks"])
    for task, question, source in zip(result["tasks"], questions, SOURCES):
        task["task"] = f"Inspect {source}. {question} Put {source} in the source field."
    return result


if __name__ == "__main__":
    assignments = plan()
    args = sys.argv[1:]
    plain = args[:1] == ["plain"]
    if plain:
        args = args[1:]
    if args == ["review"]:
        reports = load_reports("plain_reports" if plain else "aligned_reports", fixed_plan=assignments)
        options = dict(replay=(reports, "current"))
    elif not args:
        options = dict(report_guidance=PLAIN if plain else GUIDANCE, worker_background=BACKGROUND, collect_reports=True)
    else:
        raise SystemExit("usage: aligned.py [plain] [review]")
    print(json.dumps(trial("patch_review", False, fixed=True, parallel=3,
                           fixed_plan=assignments, **options)))
