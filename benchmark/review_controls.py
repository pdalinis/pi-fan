"""Paired audit of identical synthetic proposals using real Pi review requests."""

import json
import os
import shutil
import tempfile
from pathlib import Path

from resume_study import MODELS, NANO, SONNET, call
from routing.spec import spec

PROMPT = (
    "Extract code (exact ID of the current consignment), depot (current depot name) and units "
    "(confirmed individual items now in stock). Ignore proposed transfers and superseded records."
)
SCHEMA = spec(code="string", depot="string", units="integer")
RULES = {"unique": ["code"], "fields": {"units": {"minimum": 0}}}


def cases():
    files, truth, proposed = {}, {}, {}
    for i in range(12):
        name = f"log-{i:02}.txt"
        code = f"C-{i:03}"
        depot = ["King", "Blue Ridge", "Dover"][i % 3]
        n = i + 31
        original = "C-007" if i == 6 else f"C{i:03}"
        evidence = f"{n} units available." if i not in (8, 9) else f"{n + 4} units less four removed."
        files[name] = (
            f"Superseded {original}, 12 units in Avon. Current consignment {code} at depot {depot}. "
            f"{evidence} Proposed transfer to Avon next month."
        )
        truth[name] = {"code": code, "depot": depot, "units": n}
        proposal = truth[name].copy()
        if i == 0:
            proposal["depot"] = None
        if i == 1:
            proposal["units"] = 777
        if i == 2:
            proposal["code"] = "C-902"
        if i == 3:
            proposal["depot"] = "Avon"
        if i == 4:
            proposal["units"] = 12
        if i == 6:
            proposal["code"] = original
        proposed[name] = proposal
    return files, truth, proposed


def run():
    files, _, proposals = cases()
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
        }
        providers = {}
        for setup in MODELS.values():
            name, _, provider, credentials = setup()
            providers[name] = provider
            env.update(credentials)
        (profile / "models.json").write_text(json.dumps({"providers": providers}))
        for f in ("patches.js", "batch-schema.js", "batch-resume.js", "batch-output.js", "batch-review.js", "batch-records.js"):
            shutil.copy(f, root)
        (root / "package.json").write_text('{"type":"module"}')
        for filename, text in files.items():
            (work / filename).write_text(text)
        (work / "schema.json").write_text(json.dumps(SCHEMA))
        (work / "rules.json").write_text(json.dumps(RULES))
        (work / "job.json").write_text(
            json.dumps(
                {"instructions": PROMPT, "workerModel": NANO, "schema": "schema.json", "verify": "rules.json"}
            )
        )

        def seed(src):
            marker = "const response = await ask(workerContext, worker.model,"
            assert src.count(marker) == 1
            return src.replace(
                marker,
                "const response = JSON.stringify("
                + json.dumps(proposals)
                + "[worker.file]) ?? await ask(workerContext, worker.model,",
            )

        def execute(method, flags, transform=None):
            cmd = f"/fan --batch --files-only --each *.txt --profile job.json --resume paired --overwrite --output audit.jsonl {flags}"
            seconds, msg = call(root, NANO, env, cmd, export=True, transform=transform)
            rows = json.loads(msg["content"])
            details = msg["details"]
            assert rows == [json.loads(l) for l in (work / "audit.jsonl").read_text().splitlines()]
            assert [r["file"] for r in rows] == sorted(files)
            usage = details["metrics"]["models"]
            if method == "seed":
                assert not usage
                assert {r["file"]: r["data"] for r in rows} == proposals
            else:
                assert all(w.get("reused") for w in details["workers"])
                assert all(set(m["purposes"]) == {"review"} for m in usage)
                if "apply" in method or "sample" in method:
                    assert not usage
                else:
                    assert {r["file"]: r["data"] for r in rows} == proposals
            print(
                json.dumps(
                    {
                        "method": method,
                        "rows": rows,
                        "seconds": seconds,
                        "review": details.get("review"),
                        "usage": usage,
                    }
                ),
                flush=True,
            )

        execute("seed", "", seed)
        for model, label in [(SONNET, "sonnet"), (NANO, "nano")]:
            for mode in ("uncertain", "all"):
                flags = f"--review {mode} --review-model {model}"
                execute(label + "-" + mode, flags)
                execute(label + "-" + mode + "-apply", flags + " --max-calls 0 --accept-corrections")
        execute("sample", "--review sample:25 --review-model same --max-calls 0")


if __name__ == "__main__":
    run()
