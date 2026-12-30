"""Run the five cold conditions in rotating order through isolated Pi processes."""

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

from batch_review.cases import GROUPS, dataset
from resume_study import MODELS, NANO, SONNET, call

METHODS = {
    "nano": (NANO, ""),
    "sonnet": (SONNET, ""),
    "select": (NANO, f"--review uncertain --review-model {SONNET}"),
    "full": (NANO, f"--review all --review-model {SONNET}"),
    "same": (NANO, "--review uncertain --review-model same"),
}


def run(group, method, pilot=False):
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
        if pilot:
            path = root / "batch-review.js"
            src = path.read_text()
            # The pilot sent the decision instructions in the system prompt only.
            start = src.index(" +", src.index("const input = JSON.stringify({ assignment:"))
            end = src.index("  return { system, input,", start)
            path.write_text(src[:start] + ";\n" + src[end:])
        (root / "package.json").write_text('{"type":"module"}')
        prompt, schema, files, _ = dataset(group)
        for name, text in files.items():
            (work / name).write_text(text)
        (work / "schema.json").write_text(json.dumps(schema))
        primary, options = METHODS[method]
        if options:
            options += " --accept-corrections"
        cmd = f"/fan --batch --files-only --each *.txt --schema schema.json --retry-model same --output result.jsonl {options} {prompt}"
        elapsed, msg = call(root, primary, env, cmd, export=True)
        details = msg["details"]
        rows = json.loads(msg["content"])
        assert [row["file"] for row in rows] == sorted(files)
        assert rows == [json.loads(line) for line in (work / "result.jsonl").read_text().splitlines()]
        print(
            json.dumps(
                {
                    "group": group,
                    "method": method,
                    "seconds": elapsed,
                    "rows": rows,
                    "review": details.get("review"),
                    "usage": details["metrics"]["models"],
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("groups", nargs="*", default=GROUPS)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--methods", nargs="+", default=list(METHODS), choices=METHODS)
    args = parser.parse_args()
    for i, group in enumerate(args.groups):
        k = (i * 2) % len(args.methods)
        for method in args.methods[k:] + args.methods[:k]:
            run(group, method, args.pilot)
