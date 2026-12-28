"""Run python3 -B benchmark/reports.py > benchmark/reports.jsonl from repo root."""
import json
import sys
from team_board import trial

BRIEF = ("Answer only your assigned question. The full request is context. "
         "Do not answer other workers' questions. Limit your entire report to 150 words. "
         "Cite precise file paths and line numbers for your findings.")
GUIDANCE = {
    "baseline": "",
    "brief": BRIEF,
    "structured": BRIEF + (
        " Use this format: Answer: numbered answer in one or two sentences. "
        "Evidence: one bullet per fact with path:start-end and a short verbatim code fragment "
        "from those lines. Gaps: remaining uncertainty, or none. Never guess line numbers."
    )
}
ORDER = list(GUIDANCE) + list(reversed(GUIDANCE))


if __name__ == "__main__":
    for style in sys.argv[1:] or ORDER:
        run = trial("patch_review", False, fixed=True, parallel=3, report_guidance=GUIDANCE[style])
        run["style"] = style
        print(json.dumps(run), flush=True)
