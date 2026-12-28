"""Diagnostic only. Re-review saved approved diffs without test outcomes or model labels."""
import json
from nano_patch import TASKS, OUT, CASES, trial, nano, setup, RATES, FIELDS
from nano_matrix import SONNET

REPLAY = OUT.with_name("nano_patch_replay.jsonl")


def review(row, include_source=False):
    name = row["case"]
    CASES[name] = (f"Prepare a patch with two parallel workers in a single stage. One edits only {name}, "
                   "one edits only GUIDE.md to document the requested behavior in a short paragraph. "
                   "No other files or tests. " + TASKS[name])
    info = dict(workers=[dict(worker=1,stage=1,assignment=TASKS[name],files=[name]),
                         dict(worker=2,stage=1,assignment="Document the requested behavior",files=["GUIDE.md"])],
                diff=row["diff"])
    if include_source:
        from nano_patch import original
        info["originalSource"] = {name: original(name)}
    def transform(src):
        marker = "let plan = await planWorkers(ctx, model, question, signal, run.meter, count, team);"
        assert src.count(marker)==1
        return src.replace(marker, """
        const reviewer = resolveModel(ctx, config.patchReviewModel);
        const input = JSON.stringify({question, ...%s});
        const result = await reviewPatch(ctx, reviewer, input, 2, signal, run.meter);
        pi.sendMessage({customType:"fan-answer",display:true,content:JSON.stringify(result),
                        details:{review:modelId(reviewer),verdict:result}});
        return;
        """ % json.dumps(info))
    run = trial(name,False,live_review=True,fixture=lambda work: None,workers=2,
                model_setup=nano,reviewer_setup=setup,transform=transform)
    calls = [e for e in run["events"] if "purpose" in e]
    assert calls and all(e["model"]==SONNET and e["purpose"]=="patch review" for e in calls)
    counts = [sum(e["usage"][f] for e in calls) for f in FIELDS]
    assert run['details'].get('review')==SONNET,run['answer'][-280:]
    return dict(case=name,pair=row["pair"],seconds=run["seconds"],calls=len(calls),model=SONNET,
                counts=counts,cost=sum(n*r for n,r in zip(counts,RATES[SONNET]))/1e6,
                verdict=run["details"]["verdict"])


if __name__ == "__main__":
    inputs=[r for r in map(json.loads,OUT.read_text().splitlines()) if r["diff"]]
    import sys
    include_source = "--source" in sys.argv
    if include_source:
        REPLAY = OUT.with_name("nano_patch_replay_source.jsonl")
        inputs = [r for r in inputs if r["case"] == "limit.js"]
    seen=list(map(json.loads,REPLAY.read_text().splitlines())) if REPLAY.exists() else []
    assert [(r["case"],r["pair"]) for r in seen]==[(r["case"],r["pair"]) for r in inputs[:len(seen)]]
    with REPLAY.open("a") as f:
        for row in inputs[len(seen):]:
            result=review(row, include_source)
            print(json.dumps(result),file=f,flush=True)
            print(row["case"],row["pair"],result["verdict"].get("revisions"),flush=True)
