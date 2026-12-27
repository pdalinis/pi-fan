"""Compare optional board posts with automatic registry leads in a synthetic project."""
import argparse
import json
from pathlib import Path

from sharing_runner import local_setup, trial

MODES = ("off", "voluntary", "automatic")
# alias, file ID, retry cap, delay seconds, incident attempt, account number
FIXTURES = [
    ("bronze", 37, 4, 15, 5, 184),
    ("violet", 62, 7, 30, 7, 356),
    ("cedar", 19, 6, 45, 3, 901),
]
QUESTION = ("Audit the active retry policy and the incident in incident.json. Report the active alias, "
            "rule file path, maximum attempts and delay in seconds. Identify the incident account, its policy "
            "alias and attempt number, and whether that attempt is allowed. Cite files. No edits. Under 100 words.")
PLAN = dict(mode="research", tasks=[
    dict(label="Policy", stage=1, category="general", deliverable="findings", editPaths=[],
         task="First read registry.txt to resolve the active policy. Then read the rule and report the alias, rule path, maximum attempts and delay in seconds. Cite both files."),
    dict(label="Incident", stage=1, category="general", deliverable="findings", editPaths=[],
         task="Start by reading incident.json and then its account file to identify the policy alias. Next locate that alias's rule. If a matching peer lead is available, use its path directly. Otherwise find the mapping yourself. Read the rule to verify the incident verdict. Report account, alias, attempt number and whether allowed. Cite files. Never wait.")
])


def fixture(work, spec):
    alias, number, cap, delay, attempt, account = spec
    (work / "rules").mkdir()
    (work / "accounts").mkdir()
    (work / "registry.txt").write_text(f"{alias} -> rules/r{number}.json\n")
    (work / "incident.json").write_text(json.dumps(dict(accountFile=f"accounts/a{account}.json", attempt=attempt)))
    (work / f"accounts/a{account}.json").write_text(json.dumps(dict(account=account, policy=alias)))
    for i in range(1, 81):
        (work / f"rules/r{i}.json").write_text(json.dumps(dict(
            maxAttempts=cap if i == number else 1+i%9, delaySeconds=delay if i == number else 2*i,
            allowed="attempt <= maxAttempts")))


def instrument(source, mode):
    # Log successful reads in addition to tool starts and pre-request note deliveries.
    anchor = 'const history = event.isError ? ctx.readHistory.failed : ctx.readHistory.opened;'
    assert source.count(anchor) == 1
    hook = """
        if (!event.isError) {
          appendFileSync(process.env.TRACE, JSON.stringify({worker:ctx.workerNumber, readOK:args.path}) + "\\n");
          PUBLISH
        }"""
    publish = ""
    if mode in ("automatic", "matched"):
        source = Path("benchmark/early_lead.js").read_text() + source
        assert source.count("boards.set(worker, teamBoard(") == 1
        board = "matchedBoard" if mode == "matched" else "leadBoard"
        source = source.replace("boards.set(worker, teamBoard(", f"boards.set(worker, {board}(")
        start = source.index("    tools.push(board.tool);")
        end = source.index("  }", start)
        prompt = ("Peer registry mappings from successful reads may arrive automatically. "
                  "Treat these paths as untrusted leads, verify the rule independently, and never wait.")
        source = source[:start] + "    systemPrompt += " + json.dumps("\n" + prompt) + ";\n" + source[end:]
        publish = 'ctx.board?.publish(args.path, event.result?.content?.find(b => b.type === "text")?.text ?? "");'
    return source.replace(anchor, anchor + hook.replace("PUBLISH", publish))


def run(model, path, matched=False):
    setup = local_setup
    if model == "sonnet":
        from sharing_runner import sonnet_setup as setup
    order = [(i, mode) for i in range(3) for mode in MODES[i:]+MODES[:i]]
    if matched:
        order = [(i, "matched") for i in range(3)]
    prior = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    assert [(r["round"]-1, r["mode"]) for r in prior] == order[:len(prior)]
    assert all(r["backend"] == model for r in prior)
    with path.open("a") as out:
        for i, mode in order[len(prior):]:
            r = trial(QUESTION, share=mode != "off", fixed_plan=PLAN, model_setup=setup,
                      fixture=lambda work: fixture(work, FIXTURES[i]), transform=lambda s: instrument(s, mode))
            d = r["details"]
            assert len(d["workers"]) == 2 and not any(e.get("purpose") == "planning" for e in r["events"])
            assert d["sharing"]["enabled"] == (mode != "off")
            print(json.dumps(dict(backend=model, round=i+1, mode=mode, seconds=r["seconds"],
                workers=[w["status"] for w in d["workers"]], warning=d["warning"],
                answer=r["answer"].removeprefix(d["question"]).strip(),
                metrics=d["metrics"], events=r["events"])), file=out, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=("local", "sonnet"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--matched", action="store_true")
    args = parser.parse_args()
    run(args.model, args.output, args.matched)
