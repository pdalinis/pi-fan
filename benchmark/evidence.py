"""Run python3 -B benchmark/evidence.py > benchmark/evidence.jsonl from the repo root."""
import json
import sys
from team_board import trial

if __name__ == "__main__":
    pairs = [("overlap", (True, False)), ("independent", (False, True))]
    if sys.argv[1:] == ["--queued"]:
        pairs = [("overlap", (False, True))]
    for case, order in pairs:
        for enabled in order:
            print(json.dumps(trial(case, False, evidence=enabled, parallel=1 if "--queued" in sys.argv else 2)), flush=True)
