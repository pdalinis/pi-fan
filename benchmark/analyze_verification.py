"""Replay worker answers through the local validators, independently score against the fixtures."""

import json
import subprocess
from collections import Counter, defaultdict
from math import isclose
from pathlib import Path

from routing.score import equal
from verification.cases import RULES, catalog_rules, dataset, schema
from verification.settlements import RULES as SUM_RULES
from verification.settlements import settlement_schema, settlements

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "benchmark" / "verification"

REPLAY = """
import {readFileSync} from 'node:fs';
import {batchObject} from './patches.js';
import {batchSchema,batchVerification} from './batch-schema.js';
const result=JSON.parse(readFileSync(0,'utf8')).map(([contract,rules,source,answers])=>{
 const schema=batchSchema(JSON.stringify(contract));
 const check=rules && batchVerification(JSON.stringify(rules),schema);
 return answers.map(answer=>{
   let value=null;
   try {
     value=batchObject(answer);
     schema.validate(value);
     check?.validate(value,[source]);
     return [value,null];
   } catch(e){ return [value,e.message]; }
 });
});
console.log(JSON.stringify(result));
"""


def fixtures(batch):
    edited = batch["method"] == "edit"
    strong = batch["method"] not in ("baseline", "serial")
    verify = batch["method"] in ("same", "alternate", "warm", "edit", "catalog", "guided")
    if batch["kind"] == "settlements":
        _, files, gold = settlements(edited)
        contract = settlement_schema(strong)
        rules = SUM_RULES
    else:
        _, files, gold = dataset(batch["kind"], edited)
        contract = schema(strong)
        rules = catalog_rules(batch["kind"]) if batch["method"] in ("catalog", "guided") else RULES
    return files, gold, contract, rules if verify else None


def analyze(batches, faults=False):
    requests = []
    for b in batches:
        files, gold, contract, rules = fixtures(b)
        assert [r["file"] for r in b["rows"]] == sorted(files)
        for row in b["rows"]:
            name = row["file"]
            requests.append([contract, rules, files[name], [json.dumps(gold[name]), *row["attempts"]]])
    results = iter(
        json.loads(
            subprocess.run(
                ["node", "--input-type=module", "-e", REPLAY],
                cwd=ROOT,
                input=json.dumps(requests),
                capture_output=True,
                check=True,
                text=True,
            ).stdout
        )
    )
    stats = defaultdict(Counter)
    previous = {}
    for b in batches:
        files, gold, _, rules = fixtures(b)
        method = b["method"]
        model = b["primary"]
        assert b["output"] == (
            "results.csv" if method in ("enhanced", "alternate", "warm", "keys") else "results.jsonl"
        )
        for k in ("calls", "tokens", "cost"):
            assert isclose(b[k], sum(entry[k] for entry in b["usage"]))
        assert b["calls"] == sum(len(row["attempts"]) for row in b["rows"])
        measures = stats[(model.split("/")[0], method)]
        measures.update({k: b[k] for k in ("calls", "tokens", "cost", "seconds")})
        for i, row in enumerate(b["rows"]):
            name = row["file"]
            assert row["task"] == i + 1 and row["inputs"] == [name]
            assert ("original" in row) == (faults and i < 6)
            assert row["reused"] == (not row["attempts"])
            key = (model, b["kind"], name)
            expected = gold[name]
            (answer, err), *attempts = next(results)
            assert err is None and equal(answer, expected)
            right = equal(row["data"], expected)
            measures.update(
                files=1,
                exact=right,
                reused=row["reused"],
                invalid=bool(row["error"]),
                wrong=not right and not row["error"],
            )
            if method in ("warm", "edit"):
                text, data = previous[key]
                assert row["reused"] == (data is not None and text == files[name])
                if row["reused"]:
                    assert equal(data, row["data"]) and not row["error"] and not row["reason"]
            else:
                assert not row["reused"]
            if method in ("same", "warm"):
                previous[key] = files[name], row["data"]
            if not attempts:
                continue
            first, problem = attempts[0]
            # Historical guidance omitted the source-specific retry hint.
            if method == "catalog" and problem:
                problem = problem.split(". Copy only")[0]
            retry = bool(problem and rules)
            assert len(attempts) == 1 + retry and row["reason"] == (problem if retry else None)
            assert (row["model"] != model) == (retry and method == "alternate")
            final, error = attempts[-1]
            if method == "catalog" and error:
                error = error.split(". Copy only")[0]
            assert row["error"] == error and equal(row["data"], None if error else final)
            measures.update(
                first=equal(first, expected),
                false_reject=bool(problem and equal(first, expected)),
                retries=retry,
                repairs=retry and right,
                checks=bool(problem and problem.startswith("Batch verification")),
            )
    return stats


def archive(name):
    return [json.loads(line) for line in (ARCHIVE / (name + ".jsonl")).read_text().splitlines()]


if __name__ == "__main__":
    for group in (
        ["trials", "settlements"],
        ["faults"],
        ["serial"],
        ["keys"],
        ["holdout"],
        ["catalog"],
        ["guided"],
    ):
        print(*group)
        counts = analyze([b for name in group for b in archive(name)], group == ["faults"])
        metrics = "files exact invalid wrong reused first false_reject retries repairs checks calls tokens"
        print("provider mode", metrics, "seconds cost")
        for key, v in sorted(counts.items()):
            print(*key, *(v[k] for k in metrics.split()), round(v["seconds"], 2), round(v["cost"], 6))
