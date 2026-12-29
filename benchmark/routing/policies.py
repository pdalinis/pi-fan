"""Experimental selectors. Inputs exclude reference answers and worker identity."""
import re

UNCERTAIN = re.compile(r"\b(?:draft|proposal|pending|tbd|unreported|unknown|withheld|unsigned|missing|tentative|proposed|unassigned|omitted|quote|unavailable|cancelled|provisional)\b", re.I)


def token(text, value):
    return bool(re.search(r"(?<!\w)"+re.escape(value)+r"(?!\w)",text,re.I))


def off_target(prompt, source):
    ids = re.findall(r"\b[A-Z]+-?\d+\b",prompt)
    return bool(ids and not any(token(source, ident) for ident in ids))


def review(prompt, schema, source, answer):
    if answer is None or off_target(prompt,source):
        return True
    # Single-document extraction only. Never use on general synthesis or paraphrase.
    for k, value in answer.items():
        if isinstance(value, list):
            if not value or any(not token(source, item) for item in value):
                return True
        if isinstance(value,str) and not token(source,value):
            return True
        if value is not None and UNCERTAIN.search(source) and token(source,k):
            return True
    return False


def route(prompt, schema, source):
    arrays = any(rule["type"]=="array" for rule in schema["properties"].values())
    return arrays or off_target(prompt,source) or bool(UNCERTAIN.search(source))


def budgeted(prompt, schema, files):
    """At most 20% of a batch, ranked by near IDs, ambiguity and repeated numbers."""
    def priority(source):
        ids = re.findall(r"\b[A-Z]+-?\d+\b", prompt)
        near = any(re.search(r"(?<!\w)"+re.escape(ident)+r"\d",source,re.I) for ident in ids)
        numbers = re.findall(r"\d+",source)
        return (4*int(near or off_target(prompt,source)) +
                2*int(bool(UNCERTAIN.search(source))) +
                int(len(numbers)>=5) +
                int(bool(re.search(r"\b(?:correction|amendment|errata|replaces?)\b", source, re.I))))
    ranked = sorted(files, key=lambda name:(-priority(files[name]),name))
    return [name for name in ranked[:len(files)//5] if priority(files[name])>0]
