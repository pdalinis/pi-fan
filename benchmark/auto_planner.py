"""Run from repo root with python3 -B benchmark/auto_planner.py [local|sonnet] [original|fresh|both] [--revised|--structured]."""
import json
from pathlib import Path

from sharing_runner import trial, local_setup

# Two assignments per prompt. Required dependencies use separate stages.
CASES = [
    ("cli", True, "Audit the CLI. Trace the help condition and exit status in source, and compare the tests and README against that behavior. Both investigators will need to locate the argument parser."),
    ("separate", False, "Find the supported Node versions in package.json and summarize the contribution process in CONTRIBUTING.md."),
    ("reviews", False, "Give me two independent reviews of parser.js for edge cases. Preserve independent judgments until the final summary."),
    ("api", True, "Implement pagination in server/routes.ts and client/list.ts in parallel. Keep the cursor parameter and response envelope consistent across both ends."),
    ("serial-design", False, "First decide on the storage format from the existing data, then use that decision in a later stage to implement the serializer."),
    ("logs", True, "Diagnose missing request IDs. Trace how the gateway writes them and how the log collector extracts them. Both paths use a field mapping buried in the config tree."),
    ("unrelated-edits", False, "Fix spelling in docs/install.md and remove the unused color rule in theme.css."),
    ("flags", True, "Add --json to cli.js and update cli.test.js in parallel. Match exact output keys and handling of empty input across implementation and tests."),
    ("readme", False, "Summarize the installation section of README.md and count the examples in docs/tutorial.md."),
    ("cache", True, "Investigate cache misses. Trace the read and write paths separately, comparing how both derive keys from the same tenant configuration."),
    ("serial-review", False, "Change the date formatter in dates.ts, then have a second worker review the proposed diff for timezone issues in a later stage."),
    ("schema", True, "Update schema.sql and the ORM mapping in models.py together for nullable account aliases. Match column names, lengths and null semantics."),
    ("independent-tests", False, "Add a midnight boundary test in dates.test.js and a blank input test in slug.test.js. The modules are unrelated."),
    ("events", True, "Trace duplicate events from two angles, publisher retries and consumer deduplication. Both investigations need the event identity rule from the transport library."),
    ("blind", False, "Have two reviewers independently estimate the complexity of the same sort routine without seeing each other's reasoning."),
    ("docs", True, "Implement retry limits in retry.ts and write the configuration guide in docs/retries.md in parallel. Keep option spelling, default and examples consistent."),
    ("inventory", False, "List CI job names from .github/workflows and separately identify fonts in public/assets."),
    ("migration", True, "Plan migration away from the legacy URL resolver. Trace callers and regression tests separately. Both need to find the same compatibility aliases and redirects."),
    ("serial-repro", False, "First isolate the smallest failing input from the issue report. Only after that result is available, write a regression test using that exact input."),
    ("metrics", True, "Add a latency histogram to metrics.go and a matching dashboard query to panels.json in parallel. Align metric name, labels and units."),
]


# Frozen before the revised prompt was tested. Distinct from the pilot cases.
FRESH = [
    ("license", False, "Check the license in COPYING and tell me which Python release the Docker image uses."),
    ("billing", True, "Investigate a mismatch between invoices and refunds. Follow each calculation back to the rounding policy selected for the currency."),
    ("serial-rename", False, "Determine the canonical product name from the latest signed release. Once you have the answer, use that exact name to update the landing page."),
    ("wire", True, "Extend the binary encoder and decoder in separate files in parallel to support a timestamp field. The tag and byte order must match existing conventions."),
    ("blind-estimate", False, "I want two blind estimates of the memory footprint of the image pipeline. Keep the estimates separate until both have finished."),
    ("routes", True, "Investigate why navigation works from the menu but fails from bookmarks. Follow the two paths through the route alias table and identify the obsolete alias."),
    ("styles", False, "Change the footer color in footer.css and correct the example year in the sample CSV file."),
    ("exports", True, "Add TSV export in export.py and extend the golden fixtures in parallel. Follow the existing column order and escaping rules in both places."),
    ("serial-check", False, "First propose edits to the checkout page. Have a second worker inspect the resulting patch for keyboard accessibility only after the edits are ready."),
    ("queues", True, "Update the job producer and consumer together to support delayed delivery. Align the payload field name and time units with the existing scheduler."),
]


def revised(source):
    """Apply the experimental prompt to the temporary extension only."""
    current = '      team.autoSharing && "Include the required top-level boolean share in submit_plan. Set share to true only if workers in the same stage can save repeated searches or coordinate a shared interface by exchanging short findings. Set it to false for independent questions, independent reviews or uncertainty. Use later stages for required dependencies.",'
    assert source.count(current) == 1
    return source.replace(current, '      team.autoSharing && "Choose stages before setting the required top-level boolean share. If one task needs another\'s result, put the producer in an earlier stage than the consumer, even across different files. A board cannot provide a required handoff. Set share=false if no stage has peers, for independent reviews, or for separate lookups with no common evidence. For same-stage peers, set share=true when both need to discover the same rule or location, or must keep an interface consistent across implementation, tests, clients or docs. A common project or topic alone is insufficient. If unsure set share=false.",')


def structured(source):
    """Change only the disposable two-worker planner and its measurement hook."""
    helper = Path(__file__).with_name("auto_coordination.js").read_text()
    prompt = ("After assigning tasks, provide coordination. Choose independent for unrelated work, "
              "blind reviews or uncertainty. Use workers=[] and finding=an empty string for independent. "
              "If one worker needs the other's result, choose handoff, schedule them in different "
              "stages and list their 1-based task numbers in producer, consumer order. "
              "Choose exchange only for same-stage peers who can both start now and benefit from "
              "discovering the same fact or aligning a shared interface. List both task numbers. "
              "For handoff or exchange, name the specific finding to pass in one short phrase.")
    instructions = next(line for line in source.splitlines() if 'team.autoSharing && "Include' in line)
    end_tasks = "        }\n      }\n    }\n  };\n  const stream = ctx.modelRegistry.streamSimple(model, {\n    systemPrompt: [\n      \"Divide the request"
    for old, new in [
        ('["mode", "share", "tasks"]', '["mode", "tasks", "coordination"]'),
        ('        ...(team.autoSharing && { share: { type: "boolean" } }),', ''),
        (end_tasks, end_tasks.replace("        }", "        },\n        ...(team.autoSharing && { coordination: coordinationSchema })", 1)),
        (instructions, "      team.autoSharing && " + json.dumps(prompt) + ","),
        ("plan?.share === true", "coordinationDecision(plan?.coordination) === true"),
        ("decision: plan?.share, share,", "decision: coordinationDecision(plan?.coordination), coordination: plan?.coordination, share,"),
    ]:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    return helper + source


def measure(case, expected, question, setup, transform=None):
    result = trial(question, planner_only=True, model_setup=setup, transform=transform)
    details = result["details"]
    assert details["mode"] == "auto" and len(details["stages"]) == 2
    calls = [e for e in result["events"] if "purpose" in e]
    assert calls and all(e["purpose"] == "planning" for e in calls)
    decision = details.get("decision")
    peers = len(set(details["stages"])) == 1
    return dict(**({"coordination": details.get("coordination"), "stages": details["stages"]} if transform is structured else {}),
                case=case, model=calls[0]["model"], expected=expected,
                decision=decision if isinstance(decision, bool) else None,
                correct=decision is expected, eligible=peers,
                effective=details["share"] and peers, calls=len(calls),
                seconds=result["seconds"],
                tokens=sum(e["usage"]["totalTokens"] for e in calls))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", nargs="?", default="local", choices=["local", "sonnet"])
    parser.add_argument("suite", nargs="?", default="original", choices=["original", "fresh", "both"])
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--revised", action="store_true")
    variant.add_argument("--structured", action="store_true")
    args = parser.parse_args()
    setup = local_setup
    if args.model == "sonnet":
        from sharing_runner import sonnet_setup as setup
    for case in {"original": CASES, "fresh": FRESH, "both": CASES + FRESH}[args.suite]:
        transform = structured if args.structured else revised if args.revised else None
        row = measure(*case, setup, transform)
        row["prompt"] = transform.__name__ if transform else "baseline"
        print(json.dumps(row), flush=True)
