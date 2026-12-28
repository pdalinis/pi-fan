"""Run python3 -B benchmark/isolation.py > benchmark/isolation.jsonl from repo root."""
import json
import sys
from reports import BRIEF
from team_board import trial

BACKGROUND = "Research pi-fan patch handling in patches.js and test/patches.test.js. No edits."
MODES = {"baseline": (False, ""), "isolated": (True, ""),
         "brief": (False, BRIEF), "isolated_brief": (True, BRIEF)}
ORDER = list(MODES) + list(reversed(MODES))


if __name__ == "__main__":
    for style in sys.argv[1:] or ORDER:
        isolated, guidance = MODES[style]
        run = trial("patch_review", False, fixed=True, parallel=3, report_guidance=guidance,
                    worker_background=BACKGROUND if isolated else None)
        run["style"] = style
        print(json.dumps(run), flush=True)
