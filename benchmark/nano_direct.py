"""Route each risky line directly to an independent Sonnet answer."""
import json
import re
from pathlib import Path
from nano_escalate import SONNET, audit, drafts

DIRECT = Path("benchmark/nano_direct.jsonl")


def risky(answer):
    # Exploratory rule inspired by the development drafts. No access to the answer key.
    return bool(re.search(r"===|!==|&&|\|\||\b(?:unknown|unresolved|unclear)\b|"
                          r"\bgit\s+(?:\.\.\.|…|--|with\b)", answer, re.I))


def numbers(answer):
    lines = re.split(r"(?m)^(?=[1-6][.)] )", answer.strip())
    return [line[0] for line in lines if line and risky(line)]


if __name__ == "__main__":
    done = {r["id"] for r in map(json.loads, DIRECT.read_text().splitlines())} if DIRECT.exists() else set()
    with DIRECT.open("a") as out:
        for key, row in drafts():
            requested = numbers(row["answer"])
            if key not in done and requested:
                reply = audit(row, SONNET, requested)
                print(json.dumps(dict(id=key, **reply)), file=out, flush=True)
                print(key, requested, reply["fixes"], flush=True)
