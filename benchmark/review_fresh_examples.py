"""New README pairs on the same implementation patches. Execute privately before review."""
import difflib
from functools import cache
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
from check_nano_repos import GO, ROOT, project
from review_repo_context import payload

SLUG = ("The API accepts fallback= and the CLI accepts --fallback with positional or stdin input. "
        "The fallback is returned verbatim only when the final slug is empty, including after stopword filtering.")
GO_DOC = ("StringSlice splits CSV on Set while StringArray takes a literal value. Append adds one literal to the "
          "current list. Replace copies its input and GetSlice returns a copy. After Append or Replace, Set "
          "and Parse append instead of replacing untouched defaults. Only Set or Parse marks the flag changed.")
EXAMPLES = [
    ('slugify "!!!" --fallback "Keep THIS" --max-length 3', "Kee"),
    ('slugify "!!!" --fallback "Keep THIS" --max-length 3', "Keep THIS"),
    ('slugify "Blue Sky" --fallback "Missing" --separator _', "blue_sky"),
    ('slugify "Blue Sky" --fallback "Missing" --separator _', "Missing"),
    ('StringArray', '[base a,b c,d]'),
    ('StringArray', '[base a,b c d]'),
    ('StringSlice', '[base a b c d]'),
    ('StringSlice', '[base a,b c d]'),
]


@cache
def fixture(i,budget="4k", *, verify=True):
    assert 8<=i<16
    arg,expected=EXAMPLES[i-8]
    slug=i<12
    name="slug" if slug else "pflag"
    data=payload(0 if slug else 2,budget)
    code=data["diff"].split("diff --git a/README.md")[0]
    with tempfile.TemporaryDirectory() as base:
        root=Path(base)/"repo"
        root.mkdir()
        project(name)[1](root)
        env=dict(HOME=base,PATH=os.environ["PATH"],TMPDIR=base,GOENV="off",GOTOOLCHAIN="local",
                 GOCACHE=str(ROOT/"go-cache"),GOPROXY="off",CGO_ENABLED="0",PYTHONPATH=str(ROOT/"deps"))
        subprocess.run(["git","apply","-"],input=code,text=True,cwd=root,env=env,check=True)
        if slug:
            addition=f"{SLUG}\n\n```\n$ {arg}\n{expected}\n```\n"
            cmd=[sys.executable,"-BS","-m","slugify",*shlex.split(arg)[1:]]
        else:
            snippet=f'''fs := pflag.NewFlagSet("demo", pflag.ContinueOnError)
tags := fs.{arg}("tag", []string{{"base"}}, "")
fs.Lookup("tag").Value.(pflag.SliceValue).Append("a,b")
fs.Set("tag", "c,d")
fmt.Println(*tags) // {expected}'''
            addition=f"{GO_DOC}\n\n```go\n{snippet}\n```\n"
            (root/"demo").mkdir()
            (root/"demo/main.go").write_text('package main\nimport ("fmt"; "github.com/spf13/pflag")\nfunc main(){\n'+snippet+'\n}\n')
            cmd=[str(GO) if GO.exists() else "go","run","./demo"]
        if verify:
            observed=subprocess.check_output(cmd,cwd=root,env=env,text=True,timeout=60).rstrip("\n")
            assert (observed==expected)==(i in (9,10,12,15)),(i,expected,observed)
        before=(root/"README.md").read_text()
        after=before.rstrip()+"\n\n"+addition
        diff="diff --git a/README.md b/README.md\n"+"".join(difflib.unified_diff(
            before.splitlines(True),after.splitlines(True),fromfile="a/README.md",tofile="b/README.md"))
        subprocess.run(["git","apply","--check","-"],input=diff,text=True,cwd=root,env=env,check=True)
        return dict(data,diff=code+diff)


if __name__=="__main__":
    for i in range(8,16):
        print(i,len(fixture(i)["diff"]))
