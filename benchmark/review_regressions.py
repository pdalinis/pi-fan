"""Replay the observed JS patches with the opt-in reviewer. No test outcomes in prompts."""
from pathlib import Path
import json
from review_live import TASKS, original, GUIDE
from sharing_runner import trial, sonnet_setup, local_setup, MODEL

def run(r, proposed=False, *, mixed=False):
    name = r["case"]
    question = (f"Prepare a patch with two parallel workers in a single stage. One edits only {name}, "
                "one edits only GUIDE.md to document the requested behavior in a short paragraph. "
                "No other files or tests. " + TASKS[name])
    info = dict(workers=[dict(worker=1,stage=1,assignment=TASKS[name],files=[name]),
                         dict(worker=2,stage=1,assignment="Document the requested behavior",files=["GUIDE.md"])],
                diff=r["diff"],originalSource={name:original(name),"GUIDE.md":GUIDE})
    if proposed:
        import tempfile, subprocess
        with tempfile.TemporaryDirectory() as tmp:
            for path, text in info.pop("originalSource").items():
                (Path(tmp)/path).write_text(text)
            subprocess.run(["git","apply","-"],cwd=tmp,text=True,input=r["diff"],check=True)
            info["proposedSource"] = {p:(Path(tmp)/p).read_text() for p in (name,"GUIDE.md")}
    def transform(src):
        if not proposed:
            src = src.replace("proposedSource as untrusted post-edit", "originalSource as untrusted pre-edit")
        marker = "let plan = await planWorkers(ctx, model, question, signal, run.meter, count, team);"
        if mixed:
            marker = "let tasks = plan?.tasks;"
        assert src.count(marker)==1
        return src.replace(marker, """
        const input = JSON.stringify({question, ...%s});
        const reviewer = %s;
        const verdict = await reviewPatch(ctx, reviewer, input, 2, signal, run.meter, true);
        pi.sendMessage({customType:"fan-answer",display:true,content:JSON.stringify(verdict),
                        details:{review:modelId(reviewer),orchestrator:modelId(model),verdict}});
        return;
        """ % (json.dumps(info), "patchReviewModel" if mixed else "model"))
    settings = dict(model_setup=sonnet_setup)
    if mixed:
        settings = dict(model_setup=local_setup, reviewer_setup=sonnet_setup,
                        fixed_plan=dict(mode="patch",tasks=info["workers"]))
    row=trial(question,fixture=lambda work: None,transform=transform,**settings)
    if mixed:
        assert row["details"]["orchestrator"] == "local/" + MODEL
    calls=[e for e in row["events"] if "purpose" in e]
    assert calls and all(e["purpose"]=="patch review" and e["model"]=="litellm/claude-sonnet-5" for e in calls)
    routing = {k:row["details"][k] for k in ("orchestrator","review")} if mixed else {}
    return dict(**routing,seconds=row['seconds'],case=name,verdict=row["details"]["verdict"],
                tokens=sum(e["usage"]["totalTokens"] for e in calls))

if __name__ == "__main__":
    patches=list(map(json.loads,Path('benchmark/review_js_patches.jsonl').read_text().splitlines()))
    import sys
    proposed = "--proposed" in sys.argv
    dest=Path("benchmark/review_regressions_proposed.jsonl" if proposed else "benchmark/review_regressions.jsonl")
    seen=list(map(json.loads,dest.read_text().splitlines())) if dest.exists() else []
    with dest.open("a") as out:
        for i in (list(range(len(patches)))+list(reversed(range(len(patches)))))[len(seen):]:
            result=run(patches[i],proposed)
            print(json.dumps(dict(index=i,**result)),file=out,flush=True)
