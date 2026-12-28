"""Run python3 benchmark/passive.py > benchmark/passive.jsonl from the repo root."""
import json
from team_board import trial

if __name__ == "__main__":
    for case, order in [("overlap", (True, False)), ("independent", (False, True))]:
        for passive in order:
            print(json.dumps(trial(case, False, passive=passive)), flush=True)
