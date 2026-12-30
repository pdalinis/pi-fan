"""Check stale-result handling with a shared project, two providers and separate Pi processes."""

import json
import os
import shutil
import tempfile
from pathlib import Path

from resume_study import FILES, MODELS, NANO, PROMPT, SCHEMA, SONNET, call, write_inputs


def changes():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        profile, work = root / "profile", root / "work"
        profile.mkdir()
        work.mkdir()
        env = {
            "PATH": os.environ["PATH"],
            "HOME": tmp,
            "PI_CODING_AGENT_DIR": str(profile),
            "PI_OFFLINE": "1",
        }
        providers = {}
        for model in (NANO, SONNET):
            name, _, provider, credentials = MODELS[model]()
            providers[name] = provider
            env.update(credentials)
        (profile / "models.json").write_text(json.dumps({"providers": providers}))
        for f in ("patches.js", "batch-schema.js", "batch-resume.js", "batch-output.js", "batch-review.js", "batch-records.js"):
            shutil.copy(f, root)
        (root / "package.json").write_text('{"type":"module"}')
        schema = work / "schema.json"
        schema.write_text(json.dumps(SCHEMA))
        inputs = write_inputs(work, [0, 0, 0, 0, 2, 0])
        shared = work / "guide.md"
        shared.write_text("Use only the current shipment.")

        def check(phase, changed, model=NANO, prompt=PROMPT, options=FILES):
            cmd = f"/fan --batch --resume current {options} --file guide.md {prompt}"
            elapsed, msg = call(root, model, env, cmd)
            rows = json.loads(msg["content"])
            details = msg["details"]
            actual = [r["file"] for r, w in zip(rows, details["workers"], strict=True) if not w.get("reused")]
            assert actual == sorted(changed), (phase, actual)
            assert [r["file"] for r in rows] == sorted(inputs)
            assert all(r["data"] == inputs[r["file"]] for r in rows), phase
            usage = details["metrics"]["models"]
            stats = {k: sum(m[k] for m in usage) for k in ("calls", "tokens", "cost")}
            assert stats["calls"] == len(actual)
            print(
                json.dumps(
                    dict(
                        phase=phase,
                        model=model,
                        seconds=elapsed,
                        files=sorted(inputs),
                        processed=actual,
                        **stats,
                    )
                ),
                flush=True,
            )

        check("start", inputs)
        check("unchanged", [])
        check("refresh", ["parcel-04.txt"], options=FILES + " --refresh parcel-04.txt")
        check("after-refresh", [])
        check("switch", inputs, SONNET)
        check("same-provider-again", [], SONNET)
        check("switch-back", [])
        check("new-prompt", inputs, prompt=PROMPT + " Read each field separately.")
        check("new-retry", inputs, options=FILES.replace("same", SONNET))
        shared.write_text("Only the current shipment is relevant.")
        check("shared-edit", inputs)
        schema.write_text(json.dumps({**SCHEMA, "additionalProperties": True}))
        check("schema-edit", inputs)
        (work / "parcel-05.txt").rename(work / "first.txt")
        inputs["first.txt"] = inputs.pop("parcel-05.txt")
        check("rename", ["first.txt"])
        (work / "parcel-00.txt").unlink()
        inputs.pop("parcel-00.txt")
        check("removed", [])
        check("repeat", [])


if __name__ == "__main__":
    changes()
