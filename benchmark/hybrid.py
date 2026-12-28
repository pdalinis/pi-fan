"""Run from repo root with python3 -B benchmark/hybrid.py > benchmark/hybrid.jsonl."""
import json
import sys
from team_board import trial

if __name__ == "__main__":
    for mode in sys.argv[1:] or ["baseline", "hybrid"]:
        assert mode in ("baseline", "hybrid")
        result = trial("patch_review", False, hybrid=mode == "hybrid", parallel=3)
        print(json.dumps(result), flush=True)
