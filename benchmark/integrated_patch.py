"""Transform only the disposable Pi extension used by integrated.py."""
import json
from aligned import PLAIN
from fallback import PROMPT
from schema_reports import SCHEMA

ROUTER = r"""
function assembleReports(rows, opened) {
  if (rows.length !== 6) return { reason: "count" };
  const lines = [];
  for (const [i, row] of rows.entries()) {
    if (row.error || !row.answer) return { reason: "incomplete" };
    if (!new RegExp("^Q" + (i + 1) + "\\b", "i").test(row.task)) return { reason: "order" };
    let data;
    try { data = JSON.parse(row.answer); } catch { return { reason: "json" }; }
    if (!data || Object.keys(data).sort().join() !== "first,gap,second,source" || data.gap !== false)
      return { reason: "fields or gap" };
    if (!opened[i]?.has(data.source) || !/^[\w./-]+$/.test(data.source)) return { reason: "source" };
    const facts = [data.first, data.second];
    if (facts.some(f => typeof f !== "string" || !f.trim() || /[\x00-\x1f]|\b(?:lines?\s+\d+|L\d+\b)/i.test(f)
      || f.toLowerCase().includes(data.source.split("/").pop().toLowerCase())))
      return { reason: "finding or citation" };
    if (data.first.trim().toLowerCase() === data.second.trim().toLowerCase()) return { reason: "duplicate" };
    lines.push((i+1) + ". `" + data.source + "` " +
      facts.map(f => f.trim().replace(/([^.!?])$/, "$1.")).join(" "));
  }
  const body = lines.join("\n");
  const words = body.split(/\s+/).length;
  return words < 250 ? {reason: "direct", words, body} : {reason: "length", words};
}
"""

STREAM = r"""ctx.modelRegistry.streamSimple(m, context, !ctx.workerNumber ? options : {
  ...options,
  onPayload: async (payload, model) => {
    const body = (await options?.onPayload?.(payload, model)) ?? payload;
    const paths = [...ctx.readHistory.opened.values()].map(h => h.path.replace(/^\.\//, ""));
    if (paths.length) {
      delete body.tools;
      delete body.tool_choice;
      delete body.parallel_tool_calls;
      body.response_format = {type:"json_schema", json_schema:{name:"report", strict:true, schema:SCHEMA}};
    }
    appendFileSync(process.env.TRACE, JSON.stringify({worker:ctx.workerNumber,paths,schema:!!body.response_format})+"\n");
    return body;
  }
})"""


def instrument(src):
    def replace(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    replace('ctx.modelRegistry.streamSimple(m, context, options)',
            STREAM.replace("SCHEMA", json.dumps(SCHEMA)))
    anchor = '"Call submit_plan once with a short label and self-contained instructions for each worker."'
    replace(anchor, json.dumps("Preserve question order. Label tasks Q1 through Q6 with a brief topic after each number. "
                               "Each task must include the relevant source path and the complete assigned subquestion. "
                               "Leave formatting to the worker protocol. Call submit_plan once."))
    replace('const original = worker.task === question ? question : JSON.stringify({ request: question, assignment: worker.task });',
            'const original = JSON.stringify({ assignment: worker.task });')
    start = src.index('"Investigate your assignment. For large files')
    end = src.index(',\n', start)
    src = src[:start] + json.dumps("Investigate only the assignment. Use read to open the relevant source in full. "
                                   "After a successful read the next turn is your final report. " + PLAIN) + src[end:]
    replace('async function investigate(', 'const seenSources = [];\n        async function investigate(')
    replace('return { task: worker.label, answer };', r"""
            seenSources[worker.number-1] = new Set([...readHistory.opened.values()].map(h => h.path.replace(/^\.\//, "")));
            appendFileSync(process.env.TRACE, JSON.stringify({worker:worker.number,report:answer})+"\n");
            return { task: worker.label, answer };""")
    anchor = 'const review = await reviewFindings(ctx, model, question, evidence, workerTools, signal, run.meter);'
    replace(anchor, r"""const route = assembleReports(results, seenSources);
        appendFileSync(process.env.TRACE, JSON.stringify({route:route.reason, words:route.words})+"\n");
        const review = route.body ? {answer:route.body, followups:new Map()} :
          await reviewFindings(ctx, model, question, evidence, workerTools, signal, run.meter);""")
    start = src.index('    systemPrompt: "Answer the request using the worker findings')
    end = src.index('\n    messages:', start)
    return ROUTER + src[:start] + '    systemPrompt: ' + json.dumps(PROMPT) + ',' + src[end:]


SOURCES_JS = r"""
function namedSources(assignment) {
  const files = ["README.md","package.json","index.js","patches.js","test/patches.test.js","test/test_package.py"];
  return files.filter(file => assignment.includes(file));
}
"""


def bounded(src):
    """Only the benchmark fixture. It contains no symlinks or writable worker tools."""
    src = instrument(src)
    src = src.replace("const workerContext = { workerNumber:",
                      "const workerContext = { assignment: worker.task, workerNumber:")
    src = src.replace("if (paths.length) {", r"""
    const required = namedSources(ctx.assignment);
    if (paths.length && required.every(p => paths.includes(p))) {""")
    src = SOURCES_JS + src.replace("After a successful read the next turn is your final report.",
        "Read every file named in the assignment before reporting. Use the read tool directly on these relative paths.")
    anchor = "if (ctx.reads) tools.push(submitPatch);"
    assert src.count(anchor) == 1
    return src.replace(anchor, r"""
  for (const tool of tools) {
    const execute = tool.execute.bind(tool);
    tool.execute = async (id, args, ...rest) => {
      if ([args.path, args.pattern].some(p => typeof p === "string" &&
          (/^(?:\/|~)/.test(p) || p.split("/").includes("..")))) {
        appendFileSync(process.env.TRACE, JSON.stringify({blocked:tool.name, worker:ctx.workerNumber})+"\n");
        throw new Error("Use project-relative paths. The working directory is the project root.");
      }
      return execute(id, args, ...rest);
    };
  }
  """ + anchor).replace("Investigate only the assignment.", "Investigate only the assignment. Work from the project root using relative paths only.")
