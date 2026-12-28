"""Apply inspected diffs in fresh trees and run upstream and independent checks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from review_nano_repos import project, ROOT, REPOS, OUT, order

CHECKS=Path("benchmark/external_checks").resolve()
GO=Path(os.environ.get("FAN_PATCH_DEPS","/private/tmp/fan-transfer-holdout/deps")).resolve()/"go/bin/go"


def check(name,diff=None):
    with tempfile.TemporaryDirectory() as base:
        root=Path(base)/"repo"
        root.mkdir()
        project(name)[1](root)
        env=dict(HOME=base,PATH=os.environ["PATH"],TMPDIR=base,GOENV="off",GOTOOLCHAIN="local",
                 GOCACHE=str(ROOT/"go-cache"),GOPROXY="off",CGO_ENABLED="0",PYTHONPATH=str(ROOT/"deps"))
        def call(cmd,**kw):
            return subprocess.run(cmd,cwd=root,env=env,capture_output=True,text=True,timeout=90,**kw)
        before=(root/"README.md").read_text()
        if diff:
            paths=call(["git","apply","--numstat","-"],input=diff,check=True)
            assert {line.split("\t")[-1] for line in paths.stdout.splitlines()} <= {*REPOS[name][3],"README.md"}
            call(["git","apply","--whitespace=nowarn","-"],input=diff,check=True)
            assert all(not (root/p).is_symlink() for p in (*REPOS[name][3],"README.md"))
        if name=="slug":
            suite=[sys.executable,"-BS","-m","unittest","test"]
            hidden=[sys.executable,"-BS","slug_repo.py"]
            target="slug_repo.py"
        else:
            suite=[str(GO) if GO.exists() else "go","test","-count=1","./..."]
            hidden=suite[:-1]+["-run","^TestFanMutation$","."]
            target="pflag_repo_test.go"
        upstream=call(suite)
        shutil.copy(CHECKS/target,root/target)
        extra=call(hidden)
        return dict(upstream=upstream.returncode==0,hidden=extra.returncode==0,
                    passed=upstream.returncode==extra.returncode==0,
                    docs=before!=(root/"README.md").read_text(),
                    log=(upstream.stdout+upstream.stderr+extra.stdout+extra.stderr)[:1200])


def verify(rows):
    assert [(r["case"],r["planner"]) for r in rows] == order
    controls={name:check(name) for name in REPOS}
    for name,c in controls.items():
        assert c["upstream"] and not c["hidden"] and ("unexpected keyword argument" if name=="slug" else "GetSlice alias") in c["log"],c
    OUT.with_name(OUT.stem+"_controls.json").write_text(json.dumps(controls,indent=2)+"\n")
    results=[]
    for i,r in enumerate(rows):
        result=check(r["case"],r["diff"]) if r["diff"] else dict(passed=False,docs=False,log="No approved preview")
        results.append(dict(index=i,case=r["case"],planner=r["planner"],**result))
        print(i,r["case"],result["passed"],result["docs"],result["log"] if not result["passed"] else "")
    OUT.with_name(OUT.stem+"_checks.jsonl").write_text("".join(json.dumps(r)+"\n" for r in results))
    return int(not all(r["passed"] and r["docs"] for r in results))
