"""Live trials. Temporary trace records synthetic first attempts before local validation."""

import argparse
import csv
import json
import os
import shutil
import tempfile
from pathlib import Path

from resume_study import MODELS, NANO, SONNET, call
from verification.cases import CASES, RULES, catalog_rules, dataset, schema
from verification.settlements import RULES as SUM_RULES
from verification.settlements import settlement_schema, settlements


def trace(src):
    anchor = "            if (batch?.format) {"
    assert src.count(anchor) == 1
    return 'import {appendFileSync} from "node:fs";\n' + src.replace(
        anchor,
        anchor
        + """
              appendFileSync(process.env.TRACE,JSON.stringify([worker.file,response])+"\\n");""",
    )


def read_export(path, rows, keys):
    if path.suffix == ".jsonl":
        assert [json.loads(s) for s in path.read_text().splitlines()] == rows
    else:
        with path.open(newline="") as f:
            parsed = list(csv.DictReader(f))
        for item, row in zip(parsed, rows, strict=True):
            assert int(item["task"]) == row["task"] and item["file"] == row["file"]
            assert json.loads(item["inputs"]) == row["inputs"] and item["error"] == (row["error"] or "")
            assert set(item) == {"task", "file", "inputs", "error", *("data." + k for k in keys)}
            for k in keys:
                value = (row["data"] or {}).get(k)
                assert item["data." + k] == ("" if value is None else str(value))


def remind(src):
    anchor = 'Return only one JSON object matching the requested schema.";'
    assert src.count(anchor) == 1
    return trace(
        src.replace(
            anchor,
            'Return only one JSON object matching the requested schema. Required keys: " + JSON.stringify(JSON.parse(batch.schema.prompt).required ?? []);',
        )
    )


def inject(src):
    anchor = "            if (batch?.format) {"
    src = trace(src).replace(
        "const response = await ask(workerContext,", "let response = await ask(workerContext,"
    )
    return src.replace(
        anchor,
        anchor
        + """
              const n=Number(worker.file.slice(8,10));
              if(!worker.retry && n<6){
                appendFileSync(process.env.TRACE,JSON.stringify([worker.file+"#before",response])+"\\n");
                const label=n===0?"XXXXX":n===3?"     ":String(n).padStart(4,"0")+"X";
                const net=n===2?5:n===4?-1:100;
                response=JSON.stringify({label,net,tax:10,gross:n===1?100:net+10,status:"paid"});
              }""",
    )


def study(kind, model, order, serial=False, faults=False, keys=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        profile = root / "profile"
        work = root / "work"
        profile.mkdir()
        work.mkdir()
        env = {
            "PATH": os.environ["PATH"],
            "HOME": tmp,
            "PI_CODING_AGENT_DIR": str(profile),
            "PI_OFFLINE": "1",
            "TRACE": str(root / "trace"),
        }
        providers = {}
        for setup in MODELS.values():
            name, _, provider, credentials = setup()
            providers[name] = provider
            env.update(credentials)
        (profile / "models.json").write_text(json.dumps({"providers": providers}))
        for f in ("patches.js", "batch-schema.js", "batch-resume.js", "batch-output.js", "batch-review.js", "batch-records.js"):
            shutil.copy(f, root)
        if order == ["catalog"]:
            validator = root / "batch-schema.js"
            src = validator.read_text()
            assert src.count(" + hint);") == 1
            validator.write_text(src.replace(" + hint);", ");"))
        (root / "package.json").write_text('{"type":"module"}')
        sums = kind == "settlements"
        alt = SONNET if model == NANO else NANO
        for method in order:
            checks = catalog_rules(kind) if method in ("catalog", "guided") else SUM_RULES if sums else RULES
            (work / "rules.json").write_text(json.dumps(checks))
            prompt, files, _ = settlements(method == "edit") if sums else dataset(kind, method == "edit")
            for name, body in files.items():
                (work / name).write_text(body)
            contract = (settlement_schema if sums else schema)(method != "baseline")
            (work / "schema.json").write_text(json.dumps(contract))
            path = work / ("results.csv" if method in ("enhanced", "alternate", "warm") else "results.jsonl")
            cmd = (
                "/fan --batch --files-only --each *.txt --schema schema.json --overwrite --output "
                + path.name
            )
            if method not in ("baseline", "enhanced"):
                cmd += " --verify rules.json"
            if method in ("same", "warm", "edit", "catalog", "guided"):
                cmd += " --resume job --retry-model same"
            if method == "alternate":
                cmd += " --retry-model " + alt
            (root / "trace").write_text("")
            seconds, msg = call(
                root,
                model,
                env,
                cmd + " " + prompt,
                serial=serial,
                export=True,
                transform=inject if faults else remind if keys else trace,
            )
            info = msg["details"]
            rows = json.loads(msg["content"])
            assert [r["file"] for r in rows] == sorted(files)
            assert info["output"] == path.name
            read_export(path, rows, contract["required"])
            attempts = {name: [] for name in files}
            for name, answer in map(json.loads, (root / "trace").read_text().splitlines()):
                attempts.setdefault(name, []).append(answer)
            for row, worker in zip(rows, info["workers"], strict=True):
                answers = attempts[row["file"]]
                if row["file"] + "#before" in attempts:
                    row["original"] = attempts[row["file"] + "#before"][0]
                row.update(
                    reused=bool(worker.get("reused")),
                    model=worker["model"],
                    attempts=answers,
                    reason=(worker.get("retry") or {}).get("error"),
                )
            usage = info["metrics"]["models"]
            stats = {k: sum(m[k] for m in usage) for k in ("calls", "cost", "tokens")}
            print(
                json.dumps(
                    dict(
                        kind=kind,
                        method="serial" if serial else "keys" if keys else method,
                        primary=model,
                        seconds=seconds,
                        output=path.name,
                        rows=rows,
                        usage=usage,
                        **stats,
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kinds", nargs="*", default=list(CASES))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--guided", action="store_true")
    mode.add_argument("--catalog", action="store_true")
    mode.add_argument("--holdout", action="store_true")
    mode.add_argument("--keys", action="store_true")
    mode.add_argument("--serial", action="store_true")
    mode.add_argument("--faults", action="store_true")
    args = parser.parse_args()
    if args.holdout:
        args.kinds = ["museum", "flights"]
    if args.faults:
        args.kinds = ["settlements"]
    for i, kind in enumerate(args.kinds):
        for j, model in enumerate((NANO, SONNET) if i % 2 == 0 else (SONNET, NANO)):
            methods = ["baseline", "enhanced", "same", "alternate"]
            offset = (2 * i + j) % 4
            if args.guided:
                study(kind, model, ["guided"])
            elif args.catalog:
                study(kind, model, ["catalog"])
            elif args.holdout:
                for keys in [False, True] if j == 0 else [True, False]:
                    study(kind, model, ["enhanced"], keys=keys)
            elif args.keys:
                study(kind, model, ["enhanced"], keys=True)
            elif args.serial:
                study(kind, model, ["baseline"], serial=True)
            elif args.faults:
                study(kind, model, ["same", "alternate"], faults=True)
            else:
                study(kind, model, methods[offset:] + methods[:offset] + ["warm", "edit"])
