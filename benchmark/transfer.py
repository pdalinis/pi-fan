"""Run two held-out six-question sets using the plain structured prompt."""
import json
from pathlib import Path
import sys

from aligned import PLAIN
from synthesis import load_reports
from team_board import CASES, trial

SETS = {
    "proposals": [
        ("patches.js", "Object extraction", "Which braces delimit the input to patchObject and what outside characters disqualify it?"),
        ("patches.js", "Proposal fields", "What does parseProposal require of rationale and edits at the top level?"),
        ("patches.js", "Git status", "Which nonzero exit is tolerated by git and what happens to other nonzero exits?"),
        ("patches.js", "Temporary directory", "Where does scratch create its directory and what happens if the callback throws?"),
        ("patches.js", "Ownership", "How does assignPatchOwners pick the author for linked tasks and what happens to the other members?"),
        ("test/patches.test.js", "Linked files test", "In the linked files test, which two paths does the owner receive and which task stays unchanged?")
    ],
    "usage": [
        ("package.json", "Package", "What npm package name and minimum Node version are declared?"),
        ("package.json", "Extension", "Which module type and Pi extension entry point are declared?"),
        ("README.md", "Board scope", "Is sharing on by default and which workers can share a board?"),
        ("README.md", "Note limits", "What note length is recommended and at what limit are notes automatically cut?"),
        ("README.md", "Delivery", "When do peers receive a changed note and can it reopen a completed assignment?"),
        ("README.md", "History", "At what estimated capacity is tool history shortened and which excerpts are prioritized?")
    ],
}


def background(case):
    sources = ", ".join(dict.fromkeys(s for s, _, _ in SETS[case]))
    return f"Research pi-fan in {sources}. No edits."


def plan(case):
    tasks = []
    for i, (source, label, question) in enumerate(SETS[case], 1):
        tasks.append(dict(label=f"Q{i} {label}", category="research", stage=1,
                          task=f"Inspect {source}. {question} Put {source} in the source field."))
    return dict(mode="research", tasks=tasks)


for name, items in SETS.items():
    CASES[name] = (background(name) + " Use six workers in a single parallel stage, one per question. " +
                   " ".join(f"{i}. {q}" for i, (_, _, q) in enumerate(items, 1)) +
                   " Give six numbered answers with file or function references. Keep the final answer under 250 words.")


def reports(case):
    return load_reports(case + "_reports", fixed_plan=plan(case), case=case)


if __name__ == "__main__":
    for case in sys.argv[1:] or SETS:
        for stage in ("reports", "review"):
            options = (dict(report_guidance=PLAIN, worker_background=background(case), collect_reports=True)
                       if stage == "reports" else dict(replay=(reports(case), "current")))
            run = trial(case, False, fixed=True, parallel=3, fixed_plan=plan(case), **options)
            Path(f"benchmark/{case}_{stage}.jsonl").write_text(json.dumps(run) + "\n")
            print(case, stage, run["seconds"], run["details"]["summary"], flush=True)
