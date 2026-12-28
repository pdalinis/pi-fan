"""Local diagnostic only. Replay the failed B synthesis with a concise prompt."""
import json
from pathlib import Path

from fallback import PROMPT
from review_gap import fixture
from team_board import trial

BRIEF = PROMPT + " Use follow-up findings to fill the missing fact. Include no process summary."


def evidence():
    run = json.loads(Path("benchmark/check_B_missing.jsonl").read_text())
    plan, rows = fixture(True)
    reports = [e for e in run["events"] if "report" in e]
    assert len(reports) == 1 and reports[0]["worker"] == 6
    correction = run["details"]["workers"][5]["recovery"]
    rows[5]["followup"] = dict(assignment=correction["guidance"], gap=correction["error"],
                                task=rows[5]["task"], answer=reports[0]["report"])
    return plan, rows


def final_only(src):
    start = src.index("        const review = await reviewFindings(")
    end = src.index('        run.phase = "Done";', start)
    return src[:start] + "        const answer = await ask(ctx, model, " + json.dumps(BRIEF) + """,
          JSON.stringify({ question, results }), signal, run.meter);
""" + src[end:]


if __name__ == "__main__":
    plan, rows = evidence()
    run = trial("proposals", False, fixed=True, fixed_plan=plan, parallel=3, replay=(rows, "current"),
                transform=final_only)
    assert [e["purpose"] for e in run["events"] if "usage" in e] == ["synthesis"]
    Path("benchmark/gap_answer.jsonl").write_text(json.dumps(run) + "\n")
    print(run["seconds"], run["details"]["summary"])
