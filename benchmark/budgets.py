"""Run python3 -B benchmark/budgets.py > benchmark/budgets.jsonl from repo root."""
import json
import sys
from isolation import BACKGROUND
from reports import BRIEF
from team_board import trial

CAPS = [512, 1024, 2048, 4096]
ORDER = CAPS + CAPS[::-1]


def instrument(source, cap):
    assert cap in CAPS
    anchor = "ctx.modelRegistry.streamSimple(m, context, options)"
    assert source.count(anchor) == 1
    wrapper = r"""ctx.modelRegistry.streamSimple(m, context, !ctx.workerNumber ? options : {
      ...options, maxTokens: CAP,
      onPayload: async (payload, model) => {
        const body = (await options?.onPayload?.(payload, model)) ?? payload;
        const limit = body.max_tokens ?? body.max_completion_tokens;
        appendFileSync(process.env.TRACE, JSON.stringify({worker:ctx.workerNumber,purpose,limit}) + "\n");
        if (limit !== CAP) throw new Error("Worker token limit mismatch");
        return body;
      }
    })"""
    source = source.replace(anchor, wrapper.replace("CAP", str(cap)))
    anchor = "addUsage(meter, event.message, model, purpose);"
    assert source.count(anchor) == 1
    return source.replace(anchor, anchor + r"""
        if (ctx.workerNumber) appendFileSync(process.env.TRACE, JSON.stringify({
          worker:ctx.workerNumber,purpose,stop:event.message.stopReason,
          generated:event.message.usage?.output
        }) + "\n");""")


if __name__ == "__main__":
    for cap in list(map(int,sys.argv[1:])) or ORDER:
        run = trial("patch_review", False, fixed=True, parallel=3, report_guidance=BRIEF,
                    worker_background=BACKGROUND, worker_cap=cap)
        run.update(style="isolated_brief", cap=cap)
        print(json.dumps(run), flush=True)
