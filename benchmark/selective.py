"""Compare fixed-plan review with no sharing, full reads and selected excerpts."""
import json
import sys
from team_board import trial

if __name__ == "__main__":
    for mode in sys.argv[1:] or ["baseline", "selective", "full", "unique"]:
        assert mode in ("baseline", "selective", "full", "unique")
        run = trial("patch_review", False, hybrid=mode != "baseline",
                    parallel=3, fixed=True, selective=mode in ("selective", "unique"), deduplicate=mode == "unique")
        print(json.dumps(run), flush=True)
