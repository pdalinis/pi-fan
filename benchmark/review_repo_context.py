"""Blind Sonnet reviews of saved full-repository proposals. No grades in prompts."""
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
from analyze_nano_matrix import RATES, FIELDS
from review_nano_repos import OUT as INPUT, HOST, project
from sharing_runner import trial, sonnet_setup

OUT = Path("benchmark/review_repo_context.jsonl")
MODES = ("4k", "16k", "excerpts")
FIRST = [(i, MODES[(i+j)%3]) for i in range(8) for j in range(3)]
ORDER = FIRST + FIRST[::-1]


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",",":"))


def size(value):
    return len(encode(value).encode())


@cache
def proposal(i):
    assert sha256(INPUT.read_bytes()).hexdigest()=="4b04f39f017a487b028d3d15c3453043648b5819d0ab2c530438e5dde1818d50"
    row = json.loads(INPUT.read_text().splitlines()[i])
    question, fixture = project(row["case"])
    question = question.removeprefix("--review-source ")
    diff = row["diff"]
    paths = re.findall(r"^\+\+\+ b/(.+)$",diff,re.M)
    assert len(paths)==3 and paths[-1]=="README.md"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        fixture(root)
        subprocess.run(["git","apply","--whitespace=nowarn","-"],cwd=root,input=diff,text=True,check=True)
        files = {name:(root/name).read_text() for name in paths}
    workers = [dict(worker=1,stage=1,assignment="Implement the requested behavior",files=paths[:-1]),
               dict(worker=2,stage=1,assignment="Document the requested behavior with an example",files=paths[-1:])]
    return dict(question=question,workers=workers,diff=diff),files


def excerpts(diff,files):
    # Expand around post-edit hunks in implementation files, keeping whole lines.
    ranges = {}
    for part in diff.split("diff --git ")[1:]:
        name = part.splitlines()[0].split(" b/")[1]
        if name.endswith(".md"):
            continue
        ranges[name] = [(int(start)-1,int(count or 1)) for start,count in
                        re.findall(r"^@@ .*? \+(\d+)(?:,(\d+))? @@",part,re.M)]
        assert ranges[name]
    best = {}
    for context in range(0,33):
        result = {}
        for name,hunks in ranges.items():
            lines=files[name].splitlines(keepends=True)
            spans=[]
            for start,count in hunks:
                left,right=max(0,start-context),min(len(lines),start+count+context)
                if spans and spans[-1][1]>=left:
                    spans[-1][1]=max(spans[-1][1],right)
                else:
                    spans.append([left,right])
            result[name]="".join(f"@@ lines {a+1}-{b} @@\n"+''.join(lines[a:b]) for a,b in spans)
        if size(result)>4096:
            break
        best=result
    assert len(best)==2
    return best


def payload(i,mode):
    base,files=proposal(i)
    if mode=="excerpts":
        selected=excerpts(base["diff"],files)
    else:
        selected={}
        for name,text in files.items():
            if size({**selected,name:text}) <= (4096 if mode=="4k" else 16384):
                selected[name]=text
    data=dict(base)
    if selected and size(dict(base,proposedSource=selected))+4096<=32768:
        data["proposedSource"]=selected
    return data


def run(i,mode):
    return review(i,mode,payload(i,mode))


def review(i,mode,data,extra="",*,model_setup=sonnet_setup,reviewer=HOST,approval_rule=None):
    source=data.get("proposedSource",{})
    def inject(src):
        if approval_rule:
            old="If evidence is insufficient, request a focused correction from the responsible worker."
            assert src.count(old)==1
            src=src.replace(old,json.dumps(approval_rule)[1:-1])
        if extra:
            end='Do not claim tests ran.'
            assert src.count(end)==1
            src=src.replace(end,end+" "+json.dumps(extra)[1:-1])
        marker="let plan = await planWorkers(ctx, model, question, signal, run.meter, count, team);"
        assert src.count(marker)==1
        return src.replace(marker, """
        const input = %s;
        const verdict = await reviewPatch(ctx, model, input, %d, signal, run.meter, %s);
        pi.sendMessage({customType:"fan-answer",display:true,content:JSON.stringify(verdict),
                        details:{verdict}});
        return;
        """ % (json.dumps(encode(data)),len(data["workers"]),json.dumps(bool(source))))
    row=trial(data["question"],model_setup=model_setup,fixture=lambda work:None,transform=inject)
    calls=[e for e in row["events"] if "purpose" in e]
    assert calls and all(e["purpose"]=="patch review" and e["model"]==reviewer for e in calls)
    counts=[sum(e["usage"][key] for e in calls) for key in FIELDS]
    assert sum(counts)==sum(e["usage"]["totalTokens"] for e in calls)
    return dict(index=i,mode=mode,model=reviewer,files=list(source),sourceBytes=size(source) if source else 0,
                inputHash=sha256(encode(data).encode()).hexdigest(),calls=len(calls),seconds=row["seconds"],
                counts=counts,cost=round(sum(a*b for a,b in zip(counts,RATES[reviewer],strict=True))/1e6,8),
                verdict=row["details"]["verdict"])


if __name__=="__main__":
    done=list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r["index"],r["mode"]) for r in done]==ORDER[:len(done)]
    with OUT.open("a") as out:
        for i,mode in ORDER[len(done):]:
            row=run(i,mode)
            print(json.dumps(row),file=out,flush=True)
            print(i,mode,row["seconds"],len(row["verdict"].get("revisions",[])),flush=True)
