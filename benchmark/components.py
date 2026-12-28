"""Run python3 -B benchmark/components.py > benchmark/components.jsonl from repo root."""
import json
import sys
from team_board import trial

MODES = {"baseline": (False, False), "cache": (True, False),
         "excerpts": (False, True), "combined": (True, True)}
ORDER = list(MODES) + list(reversed(MODES))


if __name__ == "__main__":
    for mode in sys.argv[1:] or ORDER:
        reuse, inject = MODES[mode]
        run = trial("patch_review", False, hybrid=True, parallel=3, fixed=True,
                    selective=inject, deduplicate=inject, reuse_reads=reuse, inject=inject)
        run.update(mode=mode, reuse_reads=reuse, inject=inject)
        print(json.dumps(run), flush=True)
