"""Build answer keys from public distribution files without executing source code."""

import ast
import doctest
import hashlib
import json
import sysconfig
import textwrap
from pathlib import Path

from routing.spec import spec

from . import semantic

TASKS = {
    **semantic.TASKS,
    "code": (
        "Analyze this Python function. Count explicit return statements (returns), count all raise statements including bare re-raises (raises), and list exception class names directly constructed in raise statements in source order, including duplicates (exceptions). For raise pkg.Error(...) use Error. Skip variables and bare re-raises in the list. Ignore comments and strings.",
        spec(returns="integer", raises="integer", exceptions="strings"),
    ),
    "docs": (
        "Analyze the Python interactive examples in this documentation. Count primary >>> prompts including setup commands (examples), examples with expected output (outputs), and examples with a continuation prompt ... on the following line (multiline). Count examples, not lines. Expected output starts directly after command lines and continues until a blank line, the next prompt, or dedent. Tracebacks count as output.",
        spec(examples="integer", outputs="integer", multiline="integer"),
    ),
    "packages": (
        "Read this npm manifest. Return the exact top-level engines.node range (node), the exact top-level types entry point (types, do not substitute typings or nested exports), and the count of names in the top-level dependencies object (dependencies). Missing strings are null. Missing dependencies count as zero. Ignore dev, peer and optional dependency sections.",
        spec(node="string", types="string", dependencies="integer"),
    ),
}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def python_samples():
    parser = doctest.DocTestParser()
    root = Path(sysconfig.get_path("stdlib"))
    for path in sorted(root.glob("*.py")):
        source = path.read_text()
        lines = source.splitlines()
        for fn in ast.walk(ast.parse(source)):
            if not isinstance(fn, ast.FunctionDef):
                continue
            ref = f"{path.name}:{fn.lineno}:{fn.name}"
            doc = ast.get_docstring(fn) or ""
            if 220 <= len(doc) <= 3000 and ">>>" in doc:
                try:
                    examples = parser.get_examples(doc)
                except ValueError:
                    examples = []
                if len(examples) >= 2 and any(e.want for e in examples):
                    yield (
                        "docs",
                        ref,
                        doc,
                        {
                            "examples": len(examples),
                            "outputs": sum(bool(e.want) for e in examples),
                            "multiline": sum(e.source.count("\n") > 1 for e in examples),
                        },
                    )
            body = textwrap.dedent("\n".join(lines[fn.lineno - 1 : fn.end_lineno]))
            if not 550 <= len(body) <= 3500 or ">>>" in doc:
                continue
            nodes = list(ast.walk(fn))
            if any(isinstance(x, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) for x in nodes[1:]):
                continue
            returns = sum(isinstance(x, ast.Return) for x in nodes)
            raises = sorted(
                (x for x in nodes if isinstance(x, ast.Raise)), key=lambda x: (x.lineno, x.col_offset)
            )
            names = []
            for x in raises:
                if isinstance(x.exc, ast.Call):
                    func = x.exc.func
                    if isinstance(func, (ast.Name, ast.Attribute)):
                        names.append(func.id if isinstance(func, ast.Name) else func.attr)
            if returns + len(raises) >= 3 and all(n[:1].isupper() for n in names):
                yield "code", ref, body, {"returns": returns, "raises": len(raises), "exceptions": names}


def packages():
    root = Path.home() / ".local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules"
    for pattern in ("*/package.json", "@*/*/package.json"):
        for path in sorted(root.glob(pattern)):
            if path.resolve() != path or not path.is_relative_to(root):
                continue
            doc = path.read_text()
            item = json.loads(doc)
            if item.get("private") or len(doc) > 8000 or not item.get("license"):
                continue
            yield (
                "packages",
                item["name"] + "@" + item["version"],
                doc,
                {
                    "node": item.get("engines", {}).get("node"),
                    "types": item.get("types"),
                    "dependencies": len(item.get("dependencies", {})),
                },
            )


def groups(include_semantic=False):
    from collections import defaultdict

    pool = defaultdict(dict)
    for kind, ref, body, key in [*python_samples(), *packages()]:
        pool[kind][digest(body)] = ref, body, key
    if include_semantic:
        for kind, ref, body, key in [*semantic.calls(), *semantic.claims()]:
            pool[kind][digest(body)] = ref, body, key
    for kind in TASKS:
        samples = sorted(pool[kind].items())
        for index in range(len(samples) // 12):
            yield f"{kind}-{index}", samples[12 * index : 12 * (index + 1)]


def materialize(label, samples):
    prompt, schema = TASKS[label.split("-")[0]]
    names = [f"file-{i:02}.txt" for i in range(len(samples))]
    files = dict(zip(names, [s[1][1] for s in samples], strict=True))
    truth = dict(zip(names, [s[1][2] for s in samples], strict=True))
    return prompt, schema, files, truth
