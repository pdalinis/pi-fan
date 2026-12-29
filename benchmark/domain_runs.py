"""Compare a clean Pi session and instrumented fan-out on identical read-only local fixtures."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time
from hashlib import sha256
from datetime import datetime
from domain_cases import BUILDERS
from portable_workers import MODELS,NANO,SONNET,RATES,FIELDS
from team_board import CASES,trial
from search_tools import prepare_search
from domain_variants import VARIANTS,EVIDENCE,fixed_incident,assignments

ROOT=Path("benchmark/domains")
MODELS_BY_KEY={"N":NANO,"S":SONNET}
# First letter is parent, second worker. A single letter runs ordinary Pi.
class Throttled(Exception):
    pass

def plain(model,case,fixture):
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)/"work"
        profile=Path(tmp)/"profile"
        work.mkdir()
        profile.mkdir()
        prepare_search(profile)
        fixture(work)
        name,mid,provider,credentials=MODELS[model]()
        (profile/"models.json").write_text(json.dumps({"providers":{name:provider}}))
        env=dict(PATH=os.environ["PATH"],HOME=tmp,PI_CODING_AGENT_DIR=str(profile),
                 PI_OFFLINE="1",**credentials)
        with subprocess.Popen(["pi","--offline","--no-session","--mode","rpc","-ne",
                               "--tools","read,grep,find,ls","--model",model],cwd=work,env=env,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
            def rpc(command,**kwargs):
                print(json.dumps(dict(type=command,**kwargs)),file=proc.stdin,flush=True)
                for line in proc.stdout:
                    e=json.loads(line)
                    if e.get("command")==command:
                        assert e["success"],e.get("error","rpc failure")
                        return e.get("data")
                raise RuntimeError("Pi closed early")
            try:
                rpc("get_commands")
                start=time.monotonic()
                # Ordinary Pi acknowledges prompt before streaming its answer.
                rpc("prompt",message=case.request)
                for line in proc.stdout:
                    event=json.loads(line)
                    if event.get("type")=="agent_end":
                        if any("429:" in str(m.get("errorMessage","")) for m in event.get("messages",[])):
                            raise Throttled(model)
                        break
                elapsed=round(time.monotonic()-start,2)
                messages=rpc("get_messages")["messages"]
            finally:
                proc.terminate()
                try:
                    proc.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.communicate()
        events=[]
        for m in messages:
            if m["role"]!="assistant":
                continue
            assert m["provider"]+"/"+m["model"]==model
            events.append(dict(model=model,usage=m["usage"],purpose="pi",stopReason=m["stopReason"]))
            for block in m["content"]:
                if block["type"]=="toolCall":
                    events.append(dict(tool=block["name"],args=block["arguments"],worker=0))
        answer="".join(b["text"] for b in messages[-1]["content"] if b["type"]=="text")
        return dict(events=events,seconds=elapsed,answer=answer,details={})

def grade(case,answer,*,legacy=False):
    result={}
    for key,(target,refs,wrong) in case.answers.items():
        matches=[]
        for line in answer.splitlines():
            words=re.findall(r"[a-zA-Z0-9_]+(?:[.-][a-zA-Z0-9_]+)*",line)
            if (key in words[:2] if legacy else (words[:1]==[key] or (len(words)>1 and words[0].isdigit() and words[1]==key))):
                matches.append(words[words.index(key)+1:])
        words=matches[0] if len(matches)==1 else []
        correct=target in words and not wrong.intersection(words)
        result[key]=dict(correct=correct,cited=correct and refs.issubset(words),
                         wrong=bool(wrong.intersection(words)),missing=not words)
    return result

def rescore(case,answer):
    """Only score the answer field. Quoted counterevidence in citations is allowed."""
    result={}
    for key,(target,refs,wrong) in case.answers.items():
        fields=[]
        for line in answer.splitlines():
            cols=line.strip().strip("|").split("|")
            if len(cols)<2:
                continue
            label=re.sub(r"^\d+[.)]\s*","",cols[0].strip()).strip(" *`-")
            if label.casefold()==key.casefold():
                fields.append(cols)
        value=fields[0][1].strip(" *`'\"") if len(fields)==1 else ""
        words=set(re.findall(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*"," ".join(fields[0][2:]))) if len(fields)==1 else set()
        correct=value==target
        result[key]=dict(correct=correct,cited=correct and refs.issubset(words),
                         wrong=bool(value and not correct and value!="UNKNOWN"),missing=not value)
    return result

def run(domain,seed,roles,mode):
    case=BUILDERS[domain](seed)
    def fixture(work):
        for path,text in case.files.items():
            (work/path).write_text(text)
    parent=MODELS_BY_KEY[roles[0]]
    worker=MODELS_BY_KEY[roles[-1]]
    if mode in ("pi","pirefs"):
        if mode=="pirefs":case.request+=" "+EVIDENCE
        assert len(roles)==1
        row=plain(parent,case,fixture)
    else:
        assert len(roles)==2
        CASES[domain]=case.request
        sharing,transform=VARIANTS.get(mode,("never" if mode=="serial" else mode,None))
        plan=fixed_incident(mode)
        if plan:assert domain=="incident"
        if mode in ("explicit","direct","explicitboard","sourced","separate"):
            plan=assignments(case.request)
        row=trial(domain,fixed=bool(plan),fixed_plan=plan,share=False,live_review=True,fixture=fixture,parallel=1 if mode in ("serial","separate") else 3,
                  workers=3,sharing_mode=sharing,transform=transform,
                  model_setup=MODELS[parent],worker_setup=MODELS[worker] if parent!=worker else None)
        assert row["details"]["orchestrator"]==parent
    events=row["events"]
    usage=[]
    for e in events:
        if "purpose" not in e: continue
        assert e["model"] in {parent,worker}
        counts=[e["usage"][k] for k in FIELDS]
        assert sum(counts)==e["usage"]["totalTokens"]
        cost=sum(a*b for a,b in zip(counts,RATES[e["model"]],strict=True))/1e6
        usage.append(dict(model=e["model"],purpose=e["purpose"],counts=counts,cost=cost,stop=e["stopReason"]))
    assert usage
    tools=[e for e in events if "tool" in e]
    reads=[e["args"].get("path") for e in tools if e["tool"]=="read"]
    notes=[e for e in tools if e["tool"]=="team_board"]
    if "429:" in row["answer"]:
        raise Throttled(roles)
    answer=row["answer"].removeprefix(case.request).strip()
    return dict(domain=domain,seed=seed,roles=roles,mode=mode,
                inputHash=sha256(json.dumps([case.files,case.request],sort_keys=True).encode()).hexdigest(),
                seconds=row["seconds"],calls=len(usage),tokens=sum(sum(e["counts"]) for e in usage),
                cost=round(sum(e["cost"] for e in usage),8),usage=usage,tools=len(tools),reads=len(reads),
                repeats=len(reads)-len(set(reads)),board=row["details"].get("sharing",{}).get("enabled",False),
                posts=sum(bool(e["args"].get("update")) for e in notes),boardCalls=len(notes),
                deliveries=sum(e.get("notes",0) or 0 for e in events),
                workers=[w["status"] for w in row["details"].get("workers",[])],
                lookupOrder=[(e.get("worker"),e["args"].get("path") if e.get("tool")=="read"
                              else "delivery" if e.get("notes") else "post") for e in events
                              if e.get("tool")=="read" or e.get("notes") or
                              e.get("tool")=="team_board" and e.get("args",{}).get("update")],
                opinions=[dict(worker=e["independent"],answer=e["answer"]) for e in events
                          if "independent" in e and not e["followup"]],
                answer=answer,grader=3,grades=rescore(case,answer))

def queued(domain,seeds,configs,stride=3):
    for i,seed in enumerate(seeds):
        offset=i*stride%len(configs)
        for config in configs[offset:]+configs[:offset]:
            roles,mode=config.split("-")
            yield domain,seed,roles,mode

def timeout(*_):
    raise TimeoutError("trial time limit")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("domain",choices=BUILDERS)
    parser.add_argument("batch")
    parser.add_argument("configs",nargs="+")
    parser.add_argument("--seeds",nargs="+",type=int,default=[11,29,47])
    parser.add_argument("--until",type=datetime.fromisoformat,required=True)
    parser.add_argument("--pace",type=int,default=0)
    parser.add_argument("--stride",type=int,default=3)
    args=parser.parse_args()
    assert args.until.tzinfo
    signal.signal(signal.SIGALRM,timeout)
    ROOT.mkdir(exist_ok=True)
    path=ROOT/(args.batch+".jsonl")
    jobs=list(queued(args.domain,args.seeds,args.configs,args.stride))
    keys=("domain","seed","roles","mode")
    done=[tuple(json.loads(line)[k] for k in keys) for line in path.read_text().splitlines()] if path.exists() else []
    assert done==jobs[:len(done)]
    last=0
    for job in jobs[len(done):]:
        for attempt in range(2):
            wait=max(0,last+args.pace-time.monotonic())
            remain=args.until.timestamp()-time.time()-wait
            if remain<90:raise SystemExit("deadline")
            time.sleep(wait)
            last=time.monotonic()
            signal.alarm(min(240,int(remain)))
            try:
                row=run(*job)
                break
            except Throttled:
                raise SystemExit("Provider throttled, pausing "+job[2])
            except Exception as exc:
                if attempt:raise
                print("retry",job,type(exc).__name__,flush=True)
                time.sleep(5)
            finally:
                signal.alarm(0)
        with path.open("a") as out:
            print(json.dumps(row),file=out)
        print(job,sum(g["correct"] for g in row["grades"].values()),row["seconds"],row["posts"],row["cost"],flush=True)
