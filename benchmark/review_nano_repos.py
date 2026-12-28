"""Paired full-tree trials with upstream tests and separate acceptance checks."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen
from review_nano_routing import measure, NANO, HOST

OUT = Path("benchmark/review_nano_repos.jsonl")
ROOT = Path(os.environ.get("FAN_REPOS","/private/tmp/fan-repos-v1")).resolve()
REPOS = {
    "slug": ("un33k/python-slugify","8.0.4","09c8faf36b5703d0d9492ca68af71f09bd3d7d9e6761bf945ae261788fbebeeb",
             ("slugify/slugify.py","slugify/__main__.py")),
    "pflag": ("spf13/pflag","1.0.6","b6beba1d0a8ce6e0827567931ff9b1b1c93b0fb4b091e825aa09bf0310664ff7",
              ("string_array.go","string_slice.go")),
}
TASKS = {
    "slug": "Add a final optional string parameter fallback (default empty string) to slugify and expose it as --fallback on the CLI for positional and stdin input. Return it verbatim only when the final output is empty, including after stopword filtering. Never normalize, truncate or change separators in the fallback. Preserve existing behavior otherwise. Include a short CLI example in the README.",
    "pflag": "Fix SliceValue.Append and Replace on both StringSlice and StringArray so later Set or Parse appends to programmatic values instead of discarding them. Append adds one literal element to current values including defaults. Replace takes a defensive copy, GetSlice returns a copy. Preserve first-Set default replacement when untouched, CSV parsing for StringSlice, literal values for StringArray and existing Flag.Changed semantics. Document the distinction with a brief example.",
}
first = [("slug", NANO), ("slug", HOST), ("pflag", HOST), ("pflag", NANO)]
order = first + first[::-1]


def project(name):
    repo,version,digest,files = REPOS[name]
    path = ROOT / (name+".tar.gz")
    if not path.exists():
        ROOT.mkdir(parents=True,exist_ok=True)
        with urlopen(f"https://codeload.github.com/{repo}/tar.gz/refs/tags/v{version}",timeout=30) as response:
            data = response.read()
        assert hashlib.sha256(data).hexdigest()==digest
        path.write_bytes(data)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    def fixture(work):
        with tarfile.open(path) as archive:
            for member in archive:
                if member.isdir():
                    continue
                assert member.isfile()
                member.name = member.name.split("/",1)[1]
                archive.extract(member,work,filter="data")
        assert all((work/f).is_file() for f in (*files,"README.md"))
    request = (f"--review-source Prepare a patch using two parallel workers in a single stage. The code worker edits only {files[0]} and {files[1]}. "
               "The docs worker edits only README.md to document the requested behavior. No other edits or tests. "+TASKS[name])
    return request,fixture


if __name__=="__main__":
    rows = list(map(json.loads, OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r["case"],r["planner"]) for r in rows] == order[:len(rows)]
    if sys.argv[1:] == ["--check"]:
        from check_nano_repos import verify
        sys.exit(verify(rows))
    if sys.argv[1:]:
        raise SystemExit("Use --check after inspecting patches")
    with OUT.open("a") as out:
        for name,planner in order[len(rows):]:
            r=measure(name,planner,project=project)
            print(json.dumps(r),file=out,flush=True)
            print(name,planner,r["seconds"],r["cost"],r["routed"],bool(r["diff"]),flush=True)
