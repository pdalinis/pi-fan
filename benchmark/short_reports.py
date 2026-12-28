"""Collect a fresh isolated cohort with reports intended for direct assembly."""
import json
from isolation import BACKGROUND
from team_board import trial

GUIDANCE = ("Your report goes directly to the reader under its own numbered heading. "
            "Answer ONLY the assigned question in one plain sentence of at most 30 words. "
            "Include a function or file name. No heading, introduction or extras. "
            "Flag any unverified part explicitly.")


if __name__ == "__main__":
    result = trial("patch_review", False, fixed=True, parallel=3, report_guidance=GUIDANCE,
                   worker_background=BACKGROUND, collect_reports=True)
    print(json.dumps(result))
