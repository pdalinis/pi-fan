"""Collect six structured worker reports without a parent model call."""
import json
import sys
from isolation import BACKGROUND
from synthesis import load_reports
from team_board import trial

GUIDANCE = ('For your FINAL report override all assignment formatting, numbering and line citation instructions. '
            'Return only one JSON object without fences, headings or commentary. '
            'Use exactly {"source":"file path","first":"first finding","second":"second finding","gap":false}. '
            'Use the exact project-relative path of your primary source. Give one precise fact per field, '
            'at most 15 words each, covering both parts of your question. Include conditions and outcomes. '
            'Use plain text without line numbers. Set gap to true if incomplete or uncertain.')

if __name__ == "__main__":
    if sys.argv[1:] == ["review"]:
        options = dict(replay=(load_reports("structured_reports"), "current"))
    elif not sys.argv[1:]:
        options = dict(report_guidance=GUIDANCE, worker_background=BACKGROUND, collect_reports=True)
    else:
        raise SystemExit("usage: structured_reports.py [review]")
    print(json.dumps(trial("patch_review", False, fixed=True, parallel=3, **options)))
