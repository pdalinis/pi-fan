"""Benchmark-only alignment of citation and follow-up instructions for configuration C."""
import json

from fallback import PROMPT
from integrated_patch import bounded

PLANNER = ("Workers report two short plain-text findings with a separate file path. "
           "Each task should specify the file and facts to investigate only. "
           "Do not request quotes, snippets, line numbers or extra evidence. A file or function reference suffices.")
REVIEW = ("Compare the reports with the user's actual questions. A source path or function name suffices. "
          "Use request_followups only for a specific unanswered fact or contradictory claims that affect "
          "the answer and can be resolved by an eligible worker. Identify the precise missing fact or conflict. "
          "Never request line numbers, quotes, further corroboration or formatting changes. "
          "If all requested facts are present, give the final answer immediately. " + PROMPT)
REASONS = '["missing_fact", "conflict"]'


def focused(source):
    source = bounded(source)

    def replace(old, new):
        nonlocal source
        assert source.count(old) == 1, old
        source = source.replace(old, new)

    replace("Leave formatting to the worker protocol.", PLANNER)
    replace(json.dumps(PROMPT), json.dumps(REVIEW))
    replace("Request one focused follow-up for each worker with a material, recoverable gap.",
            "Resolve only a missing fact or contradiction required to answer the user. No citation upgrades.")
    replace('required: ["worker", "gap", "assignment"], properties: {',
            'required: ["worker", "gap", "assignment", "reason"], properties: { reason: {type:"string", enum:' + REASONS + '},')
    replace("if (Number.isInteger(item?.worker) && results[item.worker - 1]?.eligible &&",
            "if (" + REASONS + ".includes(item?.reason) && Number.isInteger(item?.worker) && results[item.worker - 1]?.eligible &&")
    replace("request: question, assignment: item.assignment, priorFindings: results[i].answer",
            "originalAssignment: worker.task, assignment: item.assignment, gap: item.gap, priorFindings: results[i].answer")
    replace("worker.followup = { followup: true, error: item.gap, guidance: item.assignment };",
            "worker.followup = { followup: true, error: item.gap, guidance: item.assignment, reason: item.reason };")
    return source
