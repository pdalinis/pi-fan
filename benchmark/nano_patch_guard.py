"""Check the single guard suggested by the source-assisted replay on the saved patch."""
import json
import subprocess
import tempfile
from pathlib import Path
from check_nano_patch import OUT, GUIDE, original, check

if __name__ == "__main__":
    row = next(r for r in map(json.loads,OUT.read_text().splitlines())
               if r["case"]=="limit.js" and r["pair"]=="D")
    result = next(r for r in map(json.loads,OUT.with_name("nano_patch_replay_source.jsonl").read_text().splitlines())
                  if r["pair"]=="D")
    assert "!paused" in result["verdict"]["revisions"][0]["instruction"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"limit.js").write_text(original("limit.js"))
        (root/"GUIDE.md").write_text(GUIDE)
        subprocess.run(["git","apply","-"],input=row["diff"],cwd=root,text=True,check=True)
        src = (root/"limit.js").read_text()
    old = "while (activeCount < concurrency && queue.size > 0)"
    assert src.count(old)==1
    fixed = src.replace(old,"while (!paused && activeCount < concurrency && queue.size > 0)")
    before = check("limit.js",baseline=src)
    after = check("limit.js",baseline=fixed)
    print(before, after)
    assert before["log"]=="timeout" and after["passed"]
