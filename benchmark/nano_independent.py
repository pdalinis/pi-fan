"""Re-answer only the questions flagged by the Nano review, hiding the draft."""
import json
from pathlib import Path
from nano_escalate import OUT, NANO, SONNET, audit, drafts

REPLIES = Path("benchmark/nano_independent.jsonl")

if __name__ == "__main__":
    inputs = dict(drafts())
    done = {r["id"] for r in map(json.loads, REPLIES.read_text().splitlines())} if REPLIES.exists() else set()
    with REPLIES.open("a") as out:
        for r in map(json.loads, OUT.read_text().splitlines()):
            if r["id"] in done or r["model"] != NANO or not r["fixes"]:
                continue
            reply = audit(inputs[r["id"]], SONNET, sorted(r["fixes"]))
            print(json.dumps(dict(id=r["id"], **reply)), file=out, flush=True)
            print(r["id"], reply["seconds"], reply["fixes"], flush=True)
