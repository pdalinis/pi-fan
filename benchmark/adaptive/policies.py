"""Benchmark-only rules. No access to references, answer keys, or model identities."""

import re


def complexity(text):
    # Longer inputs, deeper nesting and repeated structures increase counting work.
    lines = text.splitlines()
    indents = [len(s) - len(s.lstrip()) for s in lines if s.strip()]
    return len(text) / 80 + len(lines) + max(indents, default=0) + 2 * text.count(">>>")


def direct(files):
    return sorted(files, key=lambda f: (-complexity(files[f]), f))[: len(files) // 4]


def suspicious(text, data):
    """Independent, intentionally approximate consistency checks for the three assignments."""
    if data is None or any(v is None and k not in ("types", "node") for k, v in data.items()):
        return 10
    problems = 0
    for key, value in data.items():
        if isinstance(value, str) and value not in text:
            problems += 1
        if key in ("types", "node") and value is None and '"' + key + '":' in text:
            problems += 1
        if isinstance(value, list) and any(s not in text for s in value):
            problems += 1
    if "returns" in data:
        for word in ("return", "raise"):
            problems += data[word + "s"] != len(re.findall(r"(?m)^\s*" + word + r"\b", text))
        problems += data["exceptions"] != re.findall(r"(?m)^\s*raise\s+(?:\w+\.)*([A-Z]\w*)\s*\(", text)
    if "examples" in data:
        prompts = re.findall(r"(?m)^[ \t]*>>>.*$", text)
        problems += data["examples"] != len(prompts)
        problems += data["outputs"] > len(prompts)
        problems += data["multiline"] != len(re.findall(r"(?m)^[ \t]*>>>.*\n[ \t]*\.\.\.", text))
    if "dependencies" in data:
        block = re.search(r'"dependencies"\s*:\s*\{([^{}]*)\}', text)
        problems += data["dependencies"] != (len(re.findall(r'"[^"]+"\s*:', block[1])) if block else 0)
    return problems


def estimate(text, prompt, schema, rates):
    # Allow for both JSON envelopes and 80 generated tokens. An estimate, never a hard ceiling.
    import json

    chars = len(json.dumps(text)) + len(prompt) + len(json.dumps(schema)) + 560
    return (chars / 3.5 * rates["input"] + 80 * rates["output"]) / 1e6


def choose(rows, files, prompt, schema, budget, rates):
    """Prioritize stronger evidence of mistakes per estimated dollar."""
    prices = {name: estimate(text, prompt, schema, rates) for name, text in files.items()}
    ranked = sorted((-suspicious(files[r["file"]], r["data"]) / prices[r["file"]], r["file"]) for r in rows)
    selected = []
    for score, name in ranked:
        if score < 0 and prices[name] <= budget:
            selected.append(name)
            budget -= prices[name]
    return sorted(selected)
