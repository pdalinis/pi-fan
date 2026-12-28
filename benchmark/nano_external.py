"""Pre-scored questions on four public files. Run from project root."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from nano_direct import numbers
from nano_escalate import request_review, SONNET
from nano_matrix import run
from nano_plain import METHODS
from team_board import CASES
from transfer import SETS

# Two independent rubric items per question, withheld from both providers.
TESTS = {
    "limit.js": ("sindresorhus/p-limit/v6.2.0/index.js",
        "4c87c6def171663d055c973f0afad6b85012483d5d3ddd8c17d3763c77e90279", [
        ("Which finite and infinite concurrency values pass validation?", "positive integers", "positive infinity"),
        ("Which two conditions let resumeNext dispatch a job?", "active below concurrency", "queue nonempty"),
        ("What exactly does enqueue put in the queue and why?", "internal promise resolver", "preserve async context"),
        ("If a job rejects, what does the caller see and what happens to the slot?", "rejection propagates", "slot released"),
        ("When does the concurrency setter try to drain the queue and does reducing the limit stop active jobs?", "microtask", "no"),
        ("What happens to pending jobs and their returned promises when clearQueue runs?", "queued jobs removed", "promises remain pending")]),
    "retry.js": ("sindresorhus/p-retry/v6.2.1/index.js",
        "609140b8fe66ff1f378a34c696f91ad653556b3b7593e02894761c2b56412e89", [
        ("What is the default retry budget and how many retriesLeft on failed attempt 3 with that budget?", "10", "8"),
        ("Which TypeErrors bypass shouldRetry and what error is propagated?", "non-network", "same error"),
        ("For an already aborted signal, is a listener installed and is operation.attempt still invoked?", "no", "yes"),
        ("If shouldRetry resolves false, what is rejected and does execution reach onFailedAttempt?", "current error", "yes"),
        ("When input throws an AbortError wrapping an Error, which object escapes and is it decorated with counts?", "original error", "yes"),
        ("What two actions does cleanUp take on successful input?", "remove abort listener", "stop operation")]),
    "markup.py": ("pallets/markupsafe/3.0.2/src/markupsafe/__init__.py",
        "b2bf94ebfdbb0df692ae3e639c763158dfa9be1336eec8e50e994c0cf64a9bb9", [
        ("What exact type check selects the escape fast path and why avoid using __class__?", "type(s) is str", "proxy may report other class"),
        ("What are the text contents of escape(None) and escape_silent(None)?", "None string", "empty"),
        ("Which of old and new does Markup.replace escape before calling the superclass?", "old unchanged", "new escaped"),
        ("Which hook wins if both HTML hooks exist in format_field and how is its result processed?", "__html_format__", "escape then str"),
        ("What happens with only __html__ and a nonempty format spec, and what happens for an empty spec?", "ValueError", "call __html__"),
        ("What warning stacklevel and metadata lookup does __getattr__ use for __version__?", "2", "importlib.metadata.version markupsafe")]),
    "shlex.go": ("google/shlex/e7afc7fbc51079733e9468cdfd1efcd7d196cd1d/shlex.go",
        "f34d676ee244f328c7cb43ff9cb285562df0afde0dc49a7d4f9705fe2703220b", [
        ("What does Lexer.Next do with comment tokens and unknown token types?", "skips comments", "returns error"),
        ("How is an unquoted # handled at startState versus inside an existing word?", "starts comment", "literal"),
        ("Which whitespace ends a comment and what happens to spaces within it?", "newline", "appended"),
        ("How is a backslash treated inside single quotes versus double quotes?", "literal", "escape next rune"),
        ("What exact errors does scanStream report for EOF just after an escape versus inside an otherwise unfinished quote?", "EOF found after escape character", "EOF found when expecting closing quote"),
        ("What does Split return for completed words followed by a malformed quoted word, and how does it handle normal EOF?", "completed words plus error", "words plus nil")])
}
OUT = Path("benchmark/nano_external.jsonl")
ORDER = [(name, mode) for mode in ("brief", "plain") for name in
         (list(TESTS) if mode == "brief" else list(TESTS)[::-1])]


def source(name):
    path, digest, _ = TESTS[name]
    with urlopen("https://raw.githubusercontent.com/" + path, timeout=30) as response:
        data = response.read()
    assert hashlib.sha256(data).hexdigest() == digest
    return data.decode()


def measure(name, mode, text):
    def transform(src):
        old = 'const files = ["README.md", "package.json", "patches.js", "test/patches.test.js"];'
        src = METHODS[mode](src)
        assert src.count(old) == 1
        return src.replace(old, 'const files = ' + json.dumps([name]) + ';')
    questions = [q for q, _, _ in TESTS[name][2]]
    SETS[name] = [(name, str(i), q) for i, q in enumerate(questions, 1)]
    CASES[name] = (f"Research {name}. No edits. Use six workers in a single parallel stage, one per question. " +
                   " ".join(f"{i}. {q}" for i, q in enumerate(questions, 1)) +
                   " Give six numbered answers with file or function references. Keep the final answer under 250 words.")
    row = run(name, "A", mode, transform=transform, fixture=lambda work: (work/name).write_text(text))
    return dict(**row, question=CASES[name], selected=numbers(row["answer"]))


if __name__ == "__main__":
    assert hashlib.sha256(Path("benchmark/nano_direct.py").read_bytes()).hexdigest() == "96cf71a9127992e2304cefa448baccecf0660e7f9fce6bdf7f077ed784708b29"
    done = list(map(json.loads, OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r["case"],r["protocol"]) for r in done] == ORDER[:len(done)]
    sources = {name: source(name) for name in TESTS} if len(done) < len(ORDER) else {}
    with OUT.open("a") as out:
        for name, mode in ORDER[len(done):]:
            row = measure(name, mode, sources[name])
            print(mode, row["selected"], flush=True)
            print(json.dumps(row), file=out, flush=True)
