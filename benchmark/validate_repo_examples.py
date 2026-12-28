"""Execute only the pinned, inspected benchmark corpus. Never run arbitrary README code."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from time import monotonic

from check_nano_repos import GO, ROOT, project
from review_fresh_examples import fixture
from review_repo_context import payload

OUT = Path("benchmark/validated_repo_examples.jsonl")
DIGEST = "9d7bb07ec6ff86f033fa8ad9829443e2ed31a200c9370d6ac85cbc71be2cce8c"


def corpus():
    diffs = [(payload(i,"4k") if i<8 else fixture(i,verify=False))["diff"] for i in range(16)]
    if sha256(json.dumps(diffs).encode()).hexdigest() != DIGEST:
        raise ValueError("Changed patches require a new manual inspection")
    return diffs


def blocks(diff):
    readme = diff.split("+++ b/README.md\n",1)[1]
    # The fixtures add complete fenced blocks in single contiguous runs.
    for run in re.findall(r"(?m)(?:^\+.*\n)+", readme):
        text = "\n".join(line[1:] for line in run.splitlines())
        yield from re.findall(r"(?ms)^```([^\n]*)\n(.*?)\n```[ \t]*$",text)


def cli(block):
    lines=block.splitlines()
    if len(lines)!=2 or not lines[0].startswith("$ "):
        return None
    try:
        parts=shlex.split(lines[0][2:])
    except ValueError:
        return None
    stdin=""
    if len(parts)>=3 and parts[0]=="echo" and parts[2]=="|":
        stdin=parts[1]+"\n"
        parts=parts[3:]
    if not parts or parts[0]!="slugify" or any(x in parts for x in ("|",";","&&",">","<")):
        return None
    return parts[1:],stdin,lines[1]


def go_example(block):
    """Wrap pflag fragments and capture the states described by adjacent comments."""
    body=[]
    expected=[]
    def capture(expr, values):
        body.append('fmt.Printf("%#v\\n", '+expr+')')
        expected.append(values)
    for flag in ("flag","flags"):
        if re.search(r"\b"+flag+r"\.String",block) and not re.search(r"\b"+flag+r"\s*:=",block):
            body.append(f'{flag} := pflag.NewFlagSet("demo",pflag.ContinueOnError)')
    receiver=None
    for line in block.splitlines():
        body.append(line)
        code,_,note=line.partition("//")
        note=note.strip()
        if m:=re.search(r'(\w+)\.(?:Append|Replace)\(',code):
            receiver=m[1]
        if note.startswith("command line:"):
            args=shlex.split(note.split(":",1)[1])
            body.append('flag.Parse([]string{'+','.join(map(json.dumps,args))+'})')
        if "fmt.Println(" in code and note:
            expected.append(note)
        elif m:=re.search(r'(\*?\w+)\s*(?:==|:.*?=>)\s*(\[\]string\{.*\})$',note):
            capture(m[1],m[2])
        elif note.startswith("GetSlice() now returns ") and receiver:
            capture(receiver+".GetSlice()",note.split("returns ",1)[1])
        elif re.match(r'\w+\.(Append|Set)\(',code.strip()) and (m:=re.search(r'(\[.*\])$',note)):
            capture("*"+code.strip().split(".")[0],"[]string{"+m[1][1:-1]+"}")
    if not expected:
        return None
    wrapper='package main\nimport ("fmt"; "github.com/spf13/pflag")\nfunc main(){\n'
    return wrapper+"\n".join(body)+"\n}\n", expected


def check_block(root,env,language,block):
    if language=="go" and (parsed:=go_example(block)):
        program,expected=parsed
        demo=root/"examplebench"
        demo.mkdir(exist_ok=True)
        (demo/"main.go").write_text(program)
        cmd=[str(GO) if GO.exists() else "go","run","./examplebench"]
        stdin=""
    elif language in ("","sh","bash") and (parsed:=cli(block)):
        args,stdin,output=parsed
        cmd=[sys.executable,"-BS","-m","slugify",*args]
        expected=[output]
    else:
        return dict(status="unsupported")
    proc=subprocess.run(cmd,cwd=root,env=env,input=stdin,text=True,capture_output=True,timeout=60)
    if proc.returncode:
        reason=proc.stderr[:640]
        if "undefined (type" in reason or "unrecognized arguments:" in reason:
            return dict(status="api_error",error=reason)
        raise RuntimeError(reason)
    actual=proc.stdout.splitlines()
    return dict(status="pass" if actual==expected else "mismatch",expected=expected,actual=actual)


def validate(index,diff):
    start=monotonic()
    name="slug" if "+++ b/slugify/slugify.py" in diff else "pflag"
    with tempfile.TemporaryDirectory() as base:
        root=Path(base)/"repo"
        root.mkdir()
        project(name)[1](root)
        env=dict(HOME=base,PATH=os.environ["PATH"],TMPDIR=base,GOENV="off",GOTOOLCHAIN="local",
                 GOCACHE=str(ROOT/"go-cache"),GOPROXY="off",CGO_ENABLED="0",PYTHONPATH=str(ROOT/"deps"))
        subprocess.run(["git","apply","--whitespace=nowarn","-"],input=diff,text=True,cwd=root,env=env,check=True)
        checks=[check_block(root,env,language,block) for language,block in blocks(diff)]
    statuses={r["status"] for r in checks}
    status=("fail" if statuses & {"mismatch","api_error"} else
            "pass" if statuses=={"pass"} else "unsupported")
    return dict(index=index,project=name,status=status,checks=checks,seconds=round(monotonic()-start,4))


if __name__=="__main__":
    diffs=corpus()
    results=[]
    for order in (range(16),reversed(range(16))):
        for i in order:
            result=validate(i,diffs[i])
            results.append(result)
            print(i,result["status"],len(result["checks"]),result["seconds"],flush=True)
    OUT.write_text("".join(json.dumps(r)+"\n" for r in results))
