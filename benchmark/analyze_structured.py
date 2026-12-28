"""Offline validation and replay accounting for the six-question patch review."""
import json
from pathlib import Path
import re
from time import perf_counter

from synthesis import load_reports
from team_board import CASES

SOURCES = ["patches.js"] * 5 + ["test/patches.test.js"]
FIELDS = {"source", "first", "second", "gap"}


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def parse(report, expected):
    if report.get("error") or not report.get("answer"):
        raise ValueError("missing report")
    text = report["answer"].strip()
    fence = re.fullmatch(r"```(?:json)?\s*\n(.*)\n```", text, re.S)
    try:
        data = json.loads(fence[1] if fence else text, object_pairs_hook=unique_fields)
    except json.JSONDecodeError:
        raise ValueError("invalid JSON") from None
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError("wrong fields")
    if data["gap"] is not False:
        raise ValueError("gap")
    if data["source"] != expected or not Path(expected).is_file():
        raise ValueError("source mismatch")
    facts = [data[k] for k in ("first", "second")]
    if any(not isinstance(f, str) or not f.strip() or not f.isprintable() for f in facts):
        raise ValueError("invalid finding")
    facts = [" ".join(f.split()) for f in facts]
    if facts[0].casefold() == facts[1].casefold():
        raise ValueError("repeated finding")
    return facts


def first_sentence(text):
    # Diagnostic only. Avoid splitting file names and numbered list prefixes.
    text = re.sub(r"^\d+[.)]\s+", "", text)
    return re.split(r"(?<=[.?!])\s+(?=[A-Z])", text, maxsplit=1)[0]


def compact(text):
    # Exploratory formatting for this fixture. Keep the assigned path in the heading.
    text = first_sentence(text)
    numbers = r"\d+(?:[-–]\d+)?(?:, \d+)*"
    text = re.sub(r" \((?:lines? |patches\.js:)" + numbers + r"\)", "", text, flags=re.I)
    text = re.sub(r"\b([\w./-]+\.js):" + numbers, r"\1", text)
    text = re.sub(r" at lines? " + numbers, "", text, flags=re.I)
    return text


def assemble(reports, policy="field", *, diagnostic=False, sources=SOURCES):
    """Reject overlong answers intact. Never cut a finding mid-sentence."""
    if policy not in ("field", "worker", "total", "sentence", "compact"):
        raise ValueError(policy)
    if len(reports) != len(sources):
        return None, ["expected six reports"]
    lines, errors = [], []
    for i, (report, source) in enumerate(zip(reports, sources), 1):
        try:
            facts = parse(report, source)
        except ValueError as error:
            errors.append(f"Q{i} {error}")
            continue
        if policy == "sentence":
            facts = [first_sentence(f) for f in facts]
        if policy == "compact":
            facts = [compact(f) for f in facts]
        counts = [len(f.split()) for f in facts]
        if policy == "field" and max(counts) > 15:
            errors.append(f"Q{i} field exceeds 15 words")
        if policy == "worker" and sum(counts) > 30:
            errors.append(f"Q{i} worker exceeds 30 words")
        sentences = [f if f.endswith((".", "!", "?")) else f + "." for f in facts]
        lines.append(f"{i}. `{source}` " + " ".join(sentences))
    answer = "\n".join(lines)
    if len(answer.split()) >= 250:
        errors.append("answer reaches 250 words")
    return (None if errors and not diagnostic else answer), errors


def cost(run):
    events = [e["usage"] for e in run["events"] if "usage" in e]
    tokens = sum(e["totalTokens"] for e in events)
    assert tokens == sum(m["tokens"] for m in run["details"]["metrics"]["models"])
    return dict(seconds=run["seconds"], calls=len(events), tokens=tokens)


def analyze():
    workers = json.loads(Path("benchmark/structured_reports.jsonl").read_text())
    review = json.loads(Path("benchmark/structured_review.jsonl").read_text())
    assert workers["details"]["question"] == review["details"]["question"] == CASES["patch_review"]
    assert all(e["purpose"] == "synthesis" for e in review["events"])
    reports = load_reports("structured_reports")
    answer = review["answer"].removeprefix(CASES["patch_review"]).strip()
    yield dict(method="workers", **cost(workers))
    yield dict(method="review", answer=answer, **cost(review))
    for policy in ("field", "worker", "total", "sentence", "compact"):
        start = perf_counter()
        body, errors = assemble(reports, policy)
        elapsed = perf_counter() - start
        usage = cost(review) if errors else dict(seconds=0, calls=0, tokens=0)
        usage["seconds"] += elapsed
        candidate, _ = assemble(reports, policy, diagnostic=True)
        yield dict(method=policy, errors=errors, candidate_words=len(candidate.split()),
                   answer=body or answer, **usage)


if __name__ == "__main__":
    for row in analyze():
        print(json.dumps(row))
