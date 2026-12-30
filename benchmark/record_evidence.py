"""Replay archived event answers through the actual JS verifier. No provider access."""

import json
import subprocess
from collections import Counter

from analyze_records import ROOT, load
from record_study import event
from routing.score import equal

SCRIPT = """
import { batchVerification } from './batch-schema.js';
import { recordSources } from './batch-records.js';
import { readFileSync } from 'node:fs';
const rules = batchVerification(JSON.stringify({ fields: { room: { source: true, allowNull: true } } }));
const cases = JSON.parse(readFileSync(0, 'utf8'));
console.log(JSON.stringify(cases.map(({data,record}) => {
  try { rules.validate(data, recordSources(JSON.stringify(record))); return true; }
  catch (error) {
    if (!error.message.includes("must be copied literally")) throw error;
    return false;
  }
})));
"""


def replay():
    trials = []
    for r in load(ROOT / "events.jsonl"):
        for i, row in enumerate(r["rows"]):
            source, answer = event(i)
            trials.append({"record": source, "data": row["data"], "correct": equal(answer, row["data"])})
    results = {}
    for mode in ("full", "notice"):
        if mode == "notice":
            for trial in trials:
                trial["record"] = {"notice": trial["record"]["notice"]}
        valid = json.loads(
            subprocess.check_output(
                ["node", "--input-type=module", "-e", SCRIPT], input=json.dumps(trials), text=True
            )
        )
        assert len(valid) == len(trials)
        results[mode] = Counter(
            ("correct" if t["correct"] else "wrong", "accepted" if passed else "rejected")
            for t, passed in zip(trials, valid)
        )
    return results


if __name__ == "__main__":
    print(replay())
