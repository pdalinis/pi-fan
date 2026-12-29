"""RPC harness. Only the trace hooks and the explicitly labelled routing experiments modify the extension."""
import json
from portable_workers import NANO, SONNET, MODELS
from team_board import CASES as COMMANDS, trial
from .cases import dataset


def other(model):
    return SONNET if model == NANO else NANO


def measure(kind, model, method, slots=3, *, routed=(), selection=None, schema_override=None, faults=False, transform=None, inputs=None):
    prompt, schema, files, _ = inputs if inputs is not None else dataset(kind)
    if selection is not None:
        files = {name:files[name] for name in selection}
    def fixture(work):
        (work/"contract.json").write_text(json.dumps(schema_override or schema))
        for name, source in files.items():
            (work/name).write_text(source)

    flags = "--format json" if method=="plain" else "--schema contract.json"
    if method in ("switch","same"):
        flags += " --retry-model " + (other(model) if method=="switch" else "same")
    COMMANDS["structured"] = f"--batch --files-only --each *.txt {flags} {prompt}"

    def trace(src):
        marker = "            if (batch?.format) {"
        assert src.count(marker)==1
        hook = """
              if (!worker.retry) {
                appendFileSync(process.env.TRACE, JSON.stringify({file:worker.file,first:response})+"\\n");
              }"""
        if faults:
            assert method in ("same","switch")
            src = src.replace("const response = await ask(workerContext, worker.model,", "let response = await ask(workerContext, worker.model,")
            hook = """
              if (!worker.retry && worker.number <= 3) {
                appendFileSync(process.env.TRACE, JSON.stringify({file:worker.file,before:response})+"\\n");
                response = ["not JSON", "{}", '{"batch":12,"pieces":"six","cooled":false}'][worker.number-1];
              }""" + hook
        src = src.replace(marker, marker+hook)
        if routed:
            marker = "          const model = resolveModel(ctx, pinned ??"
            assert src.count(marker)==1
            src = src.replace(marker,"          const model = "+json.dumps(sorted(routed))+
                              ".includes(task.file) ? resolveModel(ctx,"+json.dumps(other(model))+
                              ") : resolveModel(ctx, pinned ??")
        return transform(src) if transform else src

    result = trial("structured",False,fixture=fixture,live_review=True,parallel=slots,
                   sharing_mode="never",model_setup=MODELS[other(model)],worker_setup=MODELS[model],transform=trace)
    events = result["events"]
    assert not any("tool" in e for e in events)
    rows = json.loads(result["answer"])
    assert [row["file"] for row in rows] == sorted(files)
    first = {e["file"]:e["first"] for e in events if "first" in e}
    for row,worker in zip(rows,result["details"]["workers"],strict=True):
        row["model"] = worker["model"]
        if (worker.get("retry") or {}).get("started"):
            row["retry"] = worker["retry"]["error"]
            row["first"] = first.get(row["file"])
        elif row["error"]:
            row["first"] = first.get(row["file"])
    if faults:
        for row in rows[:3]:
            row["before"] = next(e["before"] for e in events if e.get("file")==row["file"] and "before" in e)
            assert "retry" in row
    calls = [e for e in events if "purpose" in e]
    return dict(kind=kind,model=model,method=method,slots=slots,faults=faults,seconds=result["seconds"],calls=len(calls),
                tokens=sum(e["usage"]["totalTokens"] for e in calls),
                cost=sum(m["cost"] for m in result["details"]["metrics"]["models"]),
                usage=result["details"]["metrics"]["models"],rows=rows)


def emit(*args, **kwargs):
    r = measure(*args, **kwargs)
    print(json.dumps(r),flush=True)
    return r
