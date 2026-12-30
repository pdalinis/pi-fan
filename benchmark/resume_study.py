"""Live, isolated Pi RPC runs. Every command starts in a fresh process."""

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from pathlib import Path

from portable_workers import MODELS, NANO, SONNET
from routing.spec import spec

SCHEMA = spec(tag="string", units="integer", packed="boolean")
PROMPT = (
    "Extract the current tag, units and packed status. Preserve leading zeros. Ignore the previous shipment."
)
FILES = "--files-only --each *.txt --schema schema.json --retry-model same"


def data(i, revision):
    return {
        "tag": f"{revision:02}{i:03}",
        "units": (i * 7 + revision) % 51,
        "packed": (i + revision) % 2 == 0,
    }


def write_inputs(work, versions):
    inputs = {}
    for i, revision in enumerate(versions):
        val = data(i, revision)
        name = f"parcel-{i:02}.txt"
        body = (
            f"Previous shipment tag 01999 had 62 units. Current shipment tag {val['tag']}, "
            f"{val['units']} units. Packed: {'yes' if val['packed'] else 'no'}."
        )
        path = work / name
        if not path.exists() or path.read_text() != body:
            path.write_text(body)
        inputs[name] = val
    return inputs


def call(root, model, env, command, stop=0, serial=False, export=False, transform=None):
    src = Path("index.js").read_text()
    if stop:
        marker = "checkpoint.save(key, answer, Boolean(worker.fromModel));"
        assert src.count(marker) == 1
        src = src.replace(marker, marker + f"\n if (++committed === {stop}) process.exit(73);")
        src = "let committed = 0;\n" + src
    (root / "index.js").write_text(transform(src) if transform else src)
    args = [
        "pi",
        "--offline",
        "--no-session",
        "--mode",
        "rpc",
        "-ne",
        "-e",
        str(root / "index.js"),
        "--tools",
        "read,write" if export else "read",
        "--model",
        model,
    ]
    with subprocess.Popen(
        args, cwd=root / "work", env=env, stdout=subprocess.PIPE, stdin=subprocess.PIPE, text=True
    ) as proc:

        def rpc(cmd, **fields):
            print(json.dumps(dict(type=cmd, **fields)), file=proc.stdin, flush=True)
            for line in proc.stdout:
                event = json.loads(line)
                if event.get("command") == cmd:
                    assert event["success"], cmd
                    return event.get("data")
                if event.get("notifyType") == "error":
                    raise ValueError(event.get("message"))
            if stop and proc.wait() == 73:
                return
            raise RuntimeError("Pi closed unexpectedly")

        try:
            assert any(c["name"] == "fan" for c in rpc("get_commands")["commands"])
            if serial:
                rpc("prompt", message="/fan-parallel 1")
            start = time.monotonic()
            rpc("prompt", message=command)
            elapsed = round(time.monotonic() - start, 4)
            if stop:
                assert proc.wait(timeout=3) == 73
                return elapsed, None
            return elapsed, rpc("get_messages")["messages"][-1]
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)


def trial(model, n, interruptions=True, serial=False, contracts=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        profile = root / "profile"
        work = root / "work"
        profile.mkdir()
        work.mkdir()
        name, _, provider, credentials = MODELS[model]()
        (profile / "models.json").write_text(json.dumps({"providers": {name: provider}}))
        env = dict(
            PATH=os.environ["PATH"], HOME=tmp, PI_CODING_AGENT_DIR=str(profile), PI_OFFLINE="1", **credentials
        )
        for f in ("patches.js", "batch-schema.js", "batch-resume.js", "batch-output.js", "batch-review.js", "batch-records.js"):
            shutil.copy(f, root)
        (root / "package.json").write_text('{"type":"module"}')
        (work / "schema.json").write_text(json.dumps(SCHEMA))
        dbpath = profile / "pi-fan/checkpoints/batches.sqlite"
        versions = [0] * n
        previous = {}

        def execute(phase, scope, changed, stop=0):
            expected = write_inputs(work, versions)
            flag = " --resume " + scope if scope else ""
            command = f"/fan --batch {FILES}{flag} {PROMPT}"
            before = 0
            if stop and dbpath.exists():
                with closing(sqlite3.connect(dbpath)) as db:
                    before = db.execute("select count(*) from results").fetchone()[0]
            elapsed, msg = call(root, model, env, command, stop, serial)
            result = {"model": model, "n": n, "phase": phase, "versions": versions.copy(), "seconds": elapsed}
            if stop:
                with closing(sqlite3.connect(dbpath)) as db:
                    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
                    saved = db.execute("select count(*) from results").fetchone()[0] - before
                    assert saved == stop
                print(json.dumps(dict(result, saved=saved)), flush=True)
                return
            rows = json.loads(msg["content"])
            workers = msg["details"]["workers"]
            assert [row["file"] for row in rows] == list(expected)
            assert all(w["model"] == model for w in workers)
            reused = [i for i, w in enumerate(workers) if w.get("reused")]
            for i in reused:
                if scope == "current":
                    assert previous[i] == rows[i]
            if scope == "current":
                previous.update(enumerate(rows))
            usage = msg["details"]["metrics"]["models"]
            result.update({k: sum(m[k] for m in usage) for k in ("calls", "tokens", "cost")})
            result.update(
                reused=reused,
                answers=[r["data"] for r in rows],
                exact=sum(r["data"] == expected[r["file"]] for r in rows),
                retries=sum(bool((w.get("retry") or {}).get("started")) for w in workers),
            )
            print(json.dumps(result), flush=True)
            assert n - len(reused) == changed, (phase, changed, len(reused))
            assert result["calls"] == changed + result["retries"]

        if contracts:
            for pct in (5, 20, 50):
                for i in range((pct * n + 50) // 100):
                    versions[i] += 1
            strict = {
                **SCHEMA,
                "properties": {k: {"type": v["type"][0]} for k, v in SCHEMA["properties"].items()},
            }
            variants = [("nullable", SCHEMA), ("strict", strict)]
            if model == SONNET:
                variants.reverse()
            for label, schema in variants:
                (work / "schema.json").write_text(json.dumps(schema))
                execute(label, "current", n)
                failed = sum(row["data"] is None for row in previous.values())
                execute(label + "-repeat", "current", failed)
            return
        if serial:
            execute("serial", "", n)
            return
        pair = [("ordinary", ""), ("cold", "current")]
        if (model == NANO) == (n == 25):
            pair.reverse()
        for phase, scope in pair:
            execute(phase, scope, n)
        execute("warm", "current", 0)
        for pct in (5, 20, 50):
            count = (pct * n + 50) // 100
            for i in range(count):
                versions[i] += 1
            execute(f"edit-{pct}", "current", count)
        if interruptions:
            for pct in (25, 50, 90):
                stop = (pct * n + 50) // 100
                scope = f"stop-{pct}"
                execute(scope, scope, n, stop)
                execute(f"restart-{pct}", scope, n - stop)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", type=int, nargs="+", default=[10, 25, 50])
    parser.add_argument("--models", nargs="+", choices=["nano", "sonnet"], default=["nano", "sonnet"])
    parser.add_argument("--skip-interruptions", action="store_true")
    parser.add_argument("--serial", action="store_true")
    parser.add_argument("--contracts", action="store_true")
    args = parser.parse_args()
    for size in args.sizes:
        for alias in args.models:
            trial(
                NANO if alias == "nano" else SONNET,
                size,
                not args.skip_interruptions,
                args.serial,
                args.contracts,
            )
