"""Paired local report-generation calls on fixed excerpts, without tools."""
import json
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from aligned import PLAIN
from team_board import MODEL
from transfer import plan, SETS

RANGES = [(51, 58), (60, 72), (74, 84), (86, 89), (91, 125), (79, 95)]
SCHEMA = dict(type="object", additionalProperties=False,
              properties={k: dict(type="boolean" if k == "gap" else "string")
                          for k in ("source", "first", "second", "gap")},
              required=["source", "first", "second", "gap"])


def payload(i, mode):
    q = i if i < 7 else 1
    path = SETS["proposals"][q-1][0]
    start, end = RANGES[q-1]
    excerpt = "\n".join(Path(path).read_text().splitlines()[start-1:end])
    assignment = plan("proposals")["tasks"][q-1]["task"]
    guidance = PLAIN
    if i == 7:
        guidance = guidance.replace("code snippets, ", "")
        assignment += " Include the exact JavaScript regular expression literal used in this check."
    messages = [dict(role="system", content=guidance),
                dict(role="user", content=json.dumps(dict(assignment=assignment, excerpt=excerpt)))]
    body = dict(model=MODEL, messages=messages, max_tokens=4096, temperature=0, seed=41)
    if mode == "schema":
        body["response_format"] = dict(type="json_schema",
                                       json_schema=dict(name="report", strict=True, schema=SCHEMA))
    return body


def collect(i, mode):
    req = Request("http://127.0.0.1:8081/v1/chat/completions", data=json.dumps(payload(i, mode)).encode(),
                  headers={"Content-Type": "application/json"})
    start = perf_counter()
    try:
        with urlopen(req, timeout=300) as stream:
            reply = json.load(stream)
    except HTTPError as exc:
        raise RuntimeError(exc.read()[:500]) from exc
    choice = reply["choices"][0]
    return dict(question=i, mode=mode, seconds=round(perf_counter()-start, 3),
                usage=reply["usage"], stop=choice["finish_reason"], answer=choice["message"]["content"] or "")


if __name__ == "__main__":
    for i in range(1, 8):
        for mode in (("schema", "prompt") if i % 2 else ("prompt", "schema")):
            print(json.dumps(collect(i, mode)), flush=True)
