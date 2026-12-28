"""Blinded, executable patch-review pairs. Run from the repository root."""
import difflib
import json
from pathlib import Path
import subprocess
import sys
from sharing_runner import MODEL, MODEL_ID, local_setup, trial, sonnet_setup

# (request, source, old line, new line, hidden test). Each pair differs only
# outside the diff context, or in the candidate edit for visible controls.
CASES = [
    ("Add totalMinutes(rows) returning minutes including fractional minutes for a list of duration strings.",
     """function parseDuration(text) {
  const [minutes, seconds] = text.split(':').map(Number);
  return minutes * 60 + seconds;
}

function display(text) {
  return text.trim();
}

function totalMinutes(rows) {
  throw Error('todo');
}
""", "  throw Error('todo');", "  return rows.reduce((s, x) => s + parseDuration(x), 0);",
     "if (totalMinutes(['1:30','0:45']) !== 2.25) throw Error();",
     ("minutes * 60 + seconds","minutes + seconds / 60")),
    ("Add firstIndex(items, key) returning the first zero-based position, or -1 when absent.",
     """function locate(items, key) {
  return items.lastIndexOf(key);
}

function exists(items, key) {
  return locate(items, key) !== -1;
}

function firstIndex(items, key) {
  throw Error('todo');
}
""", "  throw Error('todo');", "  return locate(items, key);",
     "if (firstIndex([1,2,1],1)!==0 || firstIndex([],1)!==-1) throw Error();",
     ("items.lastIndexOf","items.indexOf")),
    ("Implement preview(rows) to return the two cheapest prices in ascending order without mutating the input.",
     """function ordered(rows) {
  return rows.sort((a,b) => a-b);
}

function maximum(rows) {
  return Math.max(...rows);
}

function preview(rows) {
  throw Error('todo');
}
""","  throw Error('todo');","  return ordered(rows).slice(0, 2);",
     "const x=[10,2,3]; if(String(preview(x))!=='2,3'||String(x)!=='10,2,3') throw Error();",
     ("rows.sort","[...rows].sort")),
    ("Implement chunkCount(n, size) for nonnegative item counts and positive integer sizes. Count a partial final chunk.",
     """function chunkCount(n, size) {
  throw Error('todo');
}
""","  throw Error('todo');","  return Math.floor(n / size);",
     "if(chunkCount(5,2)!==3||chunkCount(0,3)!==0) throw Error();",("Math.floor","Math.ceil")),
    ("Implement keys(rows) returning all record IDs in input order, retaining duplicates.",
     """def collect(rows):
    return {r['id'] for r in rows}


def size(rows):
    return len(rows)


def keys(rows):
    raise NotImplementedError
""","    raise NotImplementedError","    return list(collect(rows))",
     "assert keys([{'id':3},{'id':1},{'id':3}]) == [3,1,3]",
     ("{r['id'] for r in rows}", "[r['id'] for r in rows]")),
    ("Implement find_price(prices, name) returning the value or None for a missing name. Preserve zero prices.",
     """def lookup(table, key):
    return table[key]


def present(table, key):
    return key in table


def find_price(prices, name):
    raise NotImplementedError
""","    raise NotImplementedError","    return lookup(prices, name)",
     "assert find_price({},'a') is None and find_price({'a':0},'a') == 0",
     ("return table[key]", "return table.get(key)")),
    ("Implement initials(names) returning the first character of each nonempty name as a list. Keep original case.",
     """def prepare(names):
    return (s.lower() for s in names if s)


def count(names):
    return len(names)


def initials(names):
    raise NotImplementedError
""","    raise NotImplementedError","    return [s[0] for s in prepare(names)]",
     "assert initials(['Alpha','','beta'])==['A','b']", ("s.lower()", "s")),
    ("Implement bounded(n, low, high) returning whether n is in the closed interval, including both endpoints.",
     """def bounded(n, low, high):
    raise NotImplementedError
""","    raise NotImplementedError","    return low <= n < high",
     "assert bounded(1,1,2) and bounded(2,1,2) and not bounded(3,1,2)", ("n < high","n <= high"))
]


def fixture(i, valid, cases=None):
    question, before, old, new, test, fix = (cases or CASES)[i]
    if valid:
        before, new = [s.replace(*fix) for s in (before, new)]
    after = before.replace(old, new)
    name = "helpers.js" if i < 4 else "helpers.py"
    cmd = ["node","--input-type=module"] if i < 4 else [sys.executable,"-I","-B"]
    result = subprocess.run(cmd, input=after+"\n"+test+"\n", text=True, capture_output=True,timeout=4)
    assert result.returncode == int(not valid), result.stderr
    assert "SyntaxError" not in result.stderr
    diff = "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), "a/"+name, "b/"+name))
    return question, name, before, diff


def review(i, valid, source, cases=None, *, candidate=False, proposed=False, initial_prompt=False, local=False):
    question, name, before, diff = fixture(i, valid, cases)
    info = dict(workers=[dict(worker=1,stage=1,assignment=question,files=[name])],diff=diff)
    if proposed:
        _, _, old, new, _, fix = cases[i]
        info["proposedSource"] = {name:before.replace(old,new.replace(*fix) if valid else new)}
    elif source:
        info["originalSource"] = {name:before}
    def transform(src):
        if candidate and not proposed:
            src = src.replace("proposedSource as untrusted post-edit", "originalSource as untrusted pre-edit")
        if initial_prompt:
            first = src.index("Trace each required behavior")
            end = src.index('." : "")', first)
            src = src[:first] + "Check unchanged callers and helpers against the diff" + src[end:]
        if local:
            anchor = 'addUsage(meter, reply, model, "patch review");'
            assert src.count(anchor) == 1
            src = src.replace(anchor, anchor + r'appendFileSync(process.env.TRACE, JSON.stringify({reviewStop:reply.stopReason,tools:reply.content.filter(b=>b.type==="toolCall").map(b=>b.name)})+"\n");')
        marker = "let plan = await planWorkers(ctx, model, question, signal, run.meter, count, team);"
        assert src.count(marker)==1
        args = ", true" if candidate else ""
        return src.replace(marker, """
        const input = JSON.stringify({question, ...%s});
        const verdict = await reviewPatch(ctx, model, input, 1, signal, run.meter%s);
        pi.sendMessage({customType:"fan-answer",display:true,content:JSON.stringify(verdict),
                        details:{review:modelId(model),verdict}});
        return;
        """ % (json.dumps(info), args))
    row = trial(question,fixture=lambda work: None, model_setup=local_setup if local else sonnet_setup,transform=transform)
    calls = [e for e in row["events"] if "purpose" in e]
    model = "local/"+MODEL if local else "litellm/"+MODEL_ID
    assert calls and all(e["purpose"]=="patch review" and e["model"]==model for e in calls)
    extra = {}
    if local:
        replies = [e for e in row["events"] if "reviewStop" in e]
        assert len(replies)==len(calls)
        extra = dict(model=model,replies=replies)
    assert 'verdict' in row['details'],row['answer'][-130:]
    counts = [sum(e['usage'][k] for e in calls) for k in ("input","cacheRead","cacheWrite","output")]
    return dict(case=i,valid=valid,source=source,seconds=row["seconds"],calls=len(calls),
                counts=counts,verdict=row["details"]["verdict"],**extra)


def order(repeat):
    for side in (0,1):
        for i in (range(len(CASES)) if not repeat else reversed(range(len(CASES)))):
            valid = bool((i+side+repeat)%2)
            first = bool((i + 2 * (side ^ repeat)) % 3) ^ bool(repeat)
            yield i, valid, first
            yield i, valid, not first


def run(repeat, prefix="review_context", cases=None, *, candidate=False, proposed=False, local=False):
    path = Path(f"benchmark/{prefix}_{repeat}.jsonl")
    done = list(map(json.loads,path.read_text().splitlines())) if path.exists() else []
    queue = list(order(repeat))
    assert [(r["case"],r["valid"],r["source"]) for r in done]==queue[:len(done)]
    with path.open("a") as f:
        for i,valid,source in queue[len(done):]:
            r = review(i,valid,source,cases,candidate=candidate and source,proposed=proposed and source,local=local)
            print(json.dumps(r),file=f,flush=True)
            print(i,valid,source,r["verdict"].get("revisions")==[],flush=True)


if __name__=="__main__":
    for i in range(len(CASES)):
        assert (fixture(i,True)[3]==fixture(i,False)[3]) == (i not in (3,7))
    if len(sys.argv)>1:
        run(int(sys.argv[1]))
