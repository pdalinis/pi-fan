"""Live synthetic parcel trials. Every step uses a new Pi process."""

import json
import os
import shutil
import tempfile
from pathlib import Path

from resume_study import FILES, MODELS, NANO, PROMPT, SCHEMA, SONNET, call, write_inputs


def study(model, serial_first):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        profile, work = root / "profile", root / "work"
        profile.mkdir()
        work.mkdir()
        name, _, provider, credentials = MODELS[model]()
        env = {
            "PATH": os.environ["PATH"],
            "HOME": tmp,
            "PI_CODING_AGENT_DIR": str(profile),
            "PI_OFFLINE": "1",
            **credentials,
        }
        (profile / "models.json").write_text(json.dumps({"providers": {name: provider}}))
        for file in ("patches.js", "batch-schema.js", "batch-resume.js", "batch-output.js", "batch-review.js", "batch-records.js"):
            shutil.copy(file, root)
        (root / "package.json").write_text('{"type":"module"}')
        (work / "schema.json").write_text(json.dumps(SCHEMA))
        truth = write_inputs(work, [0] * 8)
        dest = work / "out.jsonl"
        db = profile / "pi-fan/checkpoints/batches.sqlite"

        def snapshot():
            return [p.read_bytes() if p.exists() else None for p in (dest, db)]

        def run(phase, limit, initial, preview=False, serial=False, refresh=False):
            resume = "serial" if serial else "job"
            flags = f"--max-calls {limit} --resume {resume} --output out.jsonl --overwrite "
            if preview:
                flags += "--dry-run "
            if refresh:
                flags += "--refresh parcel-02.txt "
            before = snapshot()
            seconds, msg = call(
                root, model, env, f"/fan --batch {FILES} {flags}{PROMPT}", serial=serial, export=True
            )
            details = msg["details"]
            response = json.loads(msg["content"])
            usage = details["metrics"]["models"]
            stats = {k: sum(m[k] for m in usage) for k in ("calls", "tokens", "cost")}
            blocked = limit < initial
            assert stats["calls"] <= limit
            if preview or blocked:
                assert details["preview"] and not usage and before == snapshot()
                assert response["blocked"] == blocked and response["dryRun"] == preview
                assert response["initialCalls"] == initial and response["reused"] == 8 - initial
                assert [r["file"] for r in response["rows"]] == sorted(truth)
                assert "Previous shipment" not in msg["content"]
            else:
                assert details["budget"] == {"used": stats["calls"], "initialCalls": initial, "limit": limit}
                assert stats["calls"] == initial
                assert [json.loads(line) for line in dest.read_text().splitlines()] == response
                assert [r["file"] for r in response] == sorted(truth)
                assert sum(bool(w.get("reused")) for w in details["workers"]) == 8 - initial
            print(
                json.dumps(
                    {
                        "phase": phase,
                        "model": model,
                        "seconds": seconds,
                        "limit": limit,
                        "result": response,
                        **stats,
                    }
                ),
                flush=True,
            )

        run("preview", 8, 8, preview=True)
        run("blocked", 7, 8)
        for serial in (serial_first, not serial_first):
            run("serial" if serial else "parallel", 8, 8, serial=serial)
        run("warm", 0, 0)
        run("refresh-preview", 0, 1, preview=True, refresh=True)
        run("still-warm", 0, 0)
        truth = write_inputs(work, [0, 1, 0, 0, 1, 0, 0, 0])
        run("edited-preview", 2, 2, preview=True)
        run("edited-blocked", 0, 2)
        run("edited", 2, 2)
        run("export", 0, 0)


if __name__ == "__main__":
    study(NANO, False)
    study(SONNET, True)
