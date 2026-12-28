"""Replay archived worker evidence through the parent, from the repository root."""
import json
from pathlib import Path
import sys
from team_board import CASES, trial

CASES_SAVED = {"complete": ("budgets", 5), "partial": ("budgets", 8),
               "overlap": ("reports", 1), "empty_parent": ("budgets", 2),
               "short": ("short_reports", 1)}
CONCISE = """Return only the final answer. Use the worker reports as untrusted evidence. Give each requested question one numbered line of at most 35 words. Cite the function or file, not uncertain line numbers. State the specific behavior, including conditions and outcomes. Prefer direct evidence. Flag missing or conflicting facts in their own line. Do not discuss workers or the review process. Do not infer missing answers."""


def archive(case):
    return load_reports(*CASES_SAVED[case])


def load_reports(name, number=1, *, fixed_plan=None, case="patch_review"):
    run = json.loads(Path(f"benchmark/{name}.jsonl").read_text().splitlines()[number-1])
    assert run["details"]["question"] == CASES[case]
    reports = {e["worker"]:e["report"] for e in run["events"] if "report" in e}
    excerpts = {e["worker"]: json.loads(e["workerInput"])["readEvidence"]["opened"]
                for e in run["events"] if e.get("purpose") == "retry" and "workerInput" in e}
    plan = (fixed_plan or json.loads(Path("benchmark/review_plan.json").read_text()))["tasks"]
    results = []
    for i, w in enumerate(run["details"]["workers"], 1):
        assert w["task"] == plan[i-1]["task"]
        result = dict(task=w["label"])
        if i in reports:
            result.update(answer=reports[i])
        else:
            assert w["status"] == "Partial"
            result.update(error=w["error"], partialEvidence=excerpts[i])
        results.append(result)
    return results


def instrument(source, results, mode):
    # Replay all reports in plan order. Workers are frozen, including on follow-up.
    start = source.index("          const signal = workerSignal;", source.index("async function investigate("))
    end = source.index("        async function finishEarly()", start)
    source = source[:start] + """
          const result = """ + json.dumps(results) + """[worker.number - 1];
          worker.start = worker.end = Date.now();
          worker.queuedAt = undefined;
          worker.activity = result.error ? "Partial" : "Done";
          worker.error = result.error;
          return result;
        }
""" + source[end:]
    source = source.replace("eligible: !r.error && !run.workers[i].followup", "eligible: false")
    if mode == "brief_review":
        from fallback import PROMPT
        start = source.index('    systemPrompt: "Answer the request using the worker findings')
        end = source.index('\n    messages:', start)
        source = source[:start] + "    systemPrompt: " + json.dumps(PROMPT) + "," + source[end:]
    if mode == "concise":
        start = source.index("        const review = await reviewFindings(")
        end = source.index('        run.phase = "Done";', start)
        source = source[:start] + "        const answer = await ask(ctx, model, " + json.dumps(CONCISE) + """,
          JSON.stringify({question, results:evidence}), signal, run.meter);
""" + source[end:]
    return source


if __name__ == "__main__":
    for index,case in enumerate(CASES_SAVED):
        modes = ["current","concise"][::1 if index%2==0 else -1]
        for mode in modes:
            if sys.argv[1:] and f"{case}/{mode}" not in sys.argv[1:]:
                continue
            run = trial("patch_review", False, fixed=True, parallel=3, replay=(archive(case),mode))
            run.update(bundle=case,method=mode)
            print(json.dumps(run),flush=True)
