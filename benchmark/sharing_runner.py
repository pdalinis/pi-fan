"""Run the sharing experiments with Pi in an isolated project and profile."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from search_tools import prepare_search

MODEL = "minicpm5-15b-q5"
CASES = {
    "independent": "Investigate count-lines. Use two parallel research workers. One reads count-lines.js for exactly when help succeeds, what --help x does (stderr and status), and what empty stdin prints. The other reads count-lines.test.js for the exact blank-line fixture and expected count, and whether help status and mixed arguments are tested.",
    "overlap": "Audit count-lines argument handling. Use two parallel research workers. One trace the exact help condition, output and unknown option behavior in source. The other compare README.md and tests against source for --help extra, including actual status and stderr, and identify missing coverage. Share useful discoveries if available.",
}
SUFFIX = " Cite filenames. Answer in at most 120 words. No edits."


def local_setup():
    provider = dict(baseUrl="http://127.0.0.1:8081/v1", api="openai-completions",
                    apiKey="local", models=[dict(id=MODEL, contextWindow=32768, maxTokens=4096)])
    return "local", MODEL, provider, {}


MODEL_ID = "claude-sonnet-5"


def sonnet_setup():
    profile = Path(os.environ.get("PI_CODING_AGENT_DIR", Path.home() / ".pi/agent"))
    auth = json.loads((profile / "auth.json").read_text())["litellm"]
    models = json.loads((profile / "models-store.json").read_text())["litellm"]["models"]
    item = next(m for m in models if m["id"] == MODEL_ID)
    if (item["baseUrl"].rstrip("/") != auth["env"]["LITELLM_BASE_URL"].rstrip("/") + "/v1"
            or item["api"] != "openai-completions" or auth["type"] != "api_key"):
        raise ValueError("Check the Pi LiteLLM profile URL, API type and authentication method")
    model = {k: item[k] for k in ("id","name","reasoning","input","cost","compat")}
    model.update(contextWindow=32768, maxTokens=4096)
    provider = dict(api=item["api"], baseUrl=item["baseUrl"], apiKey="$PI_BENCH_AUTH", models=[model])
    return "litellm", MODEL_ID, provider, {"PI_BENCH_AUTH":auth["key"]}


def trial(question, *, share=False, planner_only=False, sharing_mode=None, fixture=None,
          fixed_plan=None, transform=None, model_setup=local_setup, reviewer_setup=None, escalate=False, pin_code=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        work = root / "work"
        work.mkdir()
        if fixture:
            fixture(work)
        else:
            for name in ("count-lines.js", "count-lines.test.js", "README.md"):
                shutil.copy(Path("manual-test") / name, work)
        profile = root / "profile"
        profile.mkdir()
        prepare_search(profile)
        provider_name, model_id, provider, credentials = model_setup()
        providers = {provider_name: provider}
        if (escalate or pin_code) and not reviewer_setup:
            raise ValueError("Worker routing requires a reviewer profile")
        if reviewer_setup:
            import sqlite3
            from contextlib import closing
            name, reviewer, remote, keys = reviewer_setup()
            assert name not in providers
            providers[name] = remote
            credentials.update(keys)
            settings = {"patchReviewModel": name + "/" + reviewer}
            if escalate:
                settings.update(escalationModel=settings["patchReviewModel"], routeComplex=False)
            if pin_code:
                settings["category:code"] = settings["patchReviewModel"]
            config = profile / "pi-fan"
            config.mkdir()
            with closing(sqlite3.connect(config / "settings.sqlite")) as db:
                db.execute("CREATE TABLE settings (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)")
                db.execute("INSERT INTO settings VALUES (1, ?)", (json.dumps(settings),))
                db.commit()
        (profile / "models.json").write_text(json.dumps({"providers": providers}))
        shutil.copy("patches.js", root)
        shutil.copy("batch-schema.js", root)
        shutil.copy("batch-resume.js", root)
        shutil.copy("batch-output.js", root)
        shutil.copy("batch-review.js", root)
        shutil.copy("batch-records.js", root)
        (root / "package.json").write_text('{"type":"module"}')
        source = Path("index.js").read_text()
        if fixed_plan:
            anchor = "let plan = await planWorkers(ctx, model, question, signal, run.meter, count, team);"
            assert source.count(anchor) == 1
            source = source.replace(anchor, "let plan = " + json.dumps(fixed_plan) + ";")
        source = source.replace("const workerContext = { board,", "const workerContext = { workerNumber: worker.number, board,")
        for anchor, expr in [
            ("const args = event.args ?? {};", "{worker:ctx.workerNumber,tool:event.toolName,args:event.args}"),
            ("const tokens = message?.usage?.totalTokens;", "{usage:message?.usage,purpose,model:modelId(model),stopReason:message?.stopReason}"),
            ("const updates = board?.updates();", "{worker:ctx.workerNumber,notes:updates?.length,activity:updates}")
        ]:
            assert source.count(anchor) == 1
            source = source.replace(anchor, anchor + """
            appendFileSync(process.env.TRACE, JSON.stringify(%s) + "\\n");""" % expr)
        if planner_only:
            anchor = 'const patchMode = plan?.mode === "patch";'
            assert source.count(anchor) == 1
            source = source.replace(anchor, """
        pi.sendMessage({ customType: "fan-answer", display: true, content: question,
          details: { mode: sharing, decision: plan?.share, share, stages: plan.tasks.map(t => t.stage ?? 1) } });
        return;
        """ + anchor)
        if transform:
            source = transform(source)
        ext = root / "index.js"
        ext.write_text('import { appendFileSync } from "node:fs";\n' + source)
        trace = root / "trace"
        env = dict(PATH=os.environ["PATH"], HOME=tmp, PI_CODING_AGENT_DIR=str(profile),
                   PI_OFFLINE="1", TRACE=str(trace), **credentials)
        with subprocess.Popen(["pi", "--offline", "--no-session", "--mode", "rpc", "-ne",
                               "-e", str(ext), "--tools", "read,grep,find,ls", "--model", provider_name+"/"+model_id],
                              env=env, cwd=work, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            def rpc(command, **kwargs):
                print(json.dumps(dict(type=command, **kwargs)), file=proc.stdin, flush=True)
                for line in proc.stdout:
                    event = json.loads(line)
                    if event.get("command") == command:
                        assert event["success"], event
                        return event.get("data")
                    if event.get("method") == "notify":
                        print(event, file=sys.stderr)
                raise RuntimeError("Pi closed")
            try:
                assert "fan" in [c["name"] for c in rpc("get_commands")["commands"]]
                count = len(fixed_plan["tasks"]) if fixed_plan else 2
                rpc("prompt", message=f"/fan-workers {count}")
                rpc("prompt", message="/fan-parallel 2")
                if planner_only or sharing_mode:
                    mode = "auto" if planner_only else sharing_mode
                    assert mode in ("never", "always", "auto") and not share
                    rpc("prompt", message="/fan-sharing " + mode)
                start = time.monotonic()
                rpc("prompt", message="/fan " + ("--share " if share else "") + question)
                elapsed = round(time.monotonic()-start, 2)
                result = rpc("get_messages")["messages"][-1]
                assert result.get("customType") == "fan-answer", result
                return dict(seconds=elapsed, answer=result["content"], details=result["details"],
                            events=list(map(json.loads, trace.read_text().splitlines())))
            finally:
                proc.terminate()
                try:
                    proc.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.communicate()
