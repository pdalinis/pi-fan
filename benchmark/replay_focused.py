"""Revisit the original implementation batch without any new worker calls."""
import json
from pathlib import Path

from focused_review import focused
from sonnet import setup
from team_board import local_setup, trial
from transfer import CASES


def original():
    run = json.loads(Path("benchmark/live_proposals_sonnet_parent.jsonl").read_text())
    assert run["details"]["question"] == CASES["proposals"]
    tasks = [{k:w[k] for k in ("label", "task", "category", "stage")} for w in run["details"]["workers"]]
    first = {}
    for e in run["events"]:
        if "route" in e:
            break
        if "report" in e:
            first[e["worker"]] = e["report"]
    assert set(first) == set(range(1, 7))
    rows = [dict(task=t["label"], answer=first[i]) for i, t in enumerate(tasks, 1)]
    return dict(mode="research", tasks=tasks), rows


def replay(src):
    src = focused(src)
    _, reports = original()
    start = src.index("          const signal = workerSignal;", src.index("async function investigate("))
    end = src.index("        async function finishEarly()", start)
    src = src[:start] + """
          worker.start = worker.end = Date.now();
          worker.queuedAt = undefined;
          worker.activity = "Done";
          return """ + json.dumps(reports) + """[worker.number - 1];
        }
""" + src[end:]
    start = src.index("        const route = assembleReports(")
    end = src.index('        run.phase = "Done";', start)
    return src[:start] + r"""
        if (!evidence.every(r => r.eligible)) throw new Error("Ineligible replay input");
        const review = await reviewFindings(ctx, model, question, evidence, workerTools, signal, run.meter);
        appendFileSync(process.env.TRACE, JSON.stringify({requested:[...review.followups.values()]})+"\n");
        const answer = review.answer || "No final answer on first review.";
""" + src[end:]


if __name__ == "__main__":
    plan, _ = original()
    run = trial("proposals", False, fixed=True, fixed_plan=plan, parallel=3, transform=replay,
                model_setup=setup, worker_setup=local_setup)
    assert [e["purpose"] for e in run["events"] if "usage" in e] == ["synthesis"]
    assert "requested" in run["events"][-1]
    Path("benchmark/focused_replay.jsonl").write_text(json.dumps(run) + "\n")
    print(run["events"][-1], run["seconds"])
