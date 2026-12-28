"""Check for selective follow-ups on identical reports with and without one omitted fact."""
import json
from pathlib import Path
import sys

from focused_review import focused
from mixed import check_models
from replay_focused import original
from review_matrix import PAIRS, config
from team_board import trial


def fixture(missing):
    plan, rows = original()
    if missing:
        last = json.loads(rows[5]["answer"])
        last.update(second="The unchanged task is unknown.", gap=True)
        rows[5]["answer"] = json.dumps(last)
    return plan, rows


def inject(source, rows):
    source = focused(source)
    anchor = "          const signal = workerSignal;"
    assert source.count(anchor) == 1
    return source.replace(anchor, """
          if (!followupInput) {
            worker.start = worker.end = Date.now();
            worker.queuedAt = undefined;
            worker.activity = "Done";
            const row = """ + json.dumps(rows) + """[worker.number - 1];
            seenSources[worker.number-1] = new Set([JSON.parse(row.answer).source]);
            return row;
          }
""" + anchor)


def run_check(key, missing):
    assert key in ("B", "D")
    plan, rows = fixture(missing)
    run = trial("proposals", False, fixed=True, fixed_plan=plan, parallel=3,
                transform=lambda src: inject(src, rows), **config(key))
    run["mode"] = "missing" if missing else "complete"
    check_models(run, PAIRS[key])
    requested = [i for i,w in enumerate(run["details"]["workers"],1) if (w.get("recovery") or {}).get("followup")]
    print(key, run["mode"], requested, run["details"]["summary"], flush=True)
    Path(f'benchmark/check_{key}_{run["mode"]}.jsonl').write_text(json.dumps(run) + "\n")


if __name__ == "__main__":
    for key in sys.argv[1:] or ["D", "B"]:
        for missing in ([False, True] if key == "D" else [True, False]):
            run_check(key, missing)
