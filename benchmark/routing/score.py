"""Independent scorer for the experiment's strict object schemas."""
from collections import Counter
from .cases import dataset


def equal(left, right):
    if type(left) is not type(right):
        return False
    if isinstance(left,dict):
        return left.keys()==right.keys() and all(equal(v,right[k]) for k,v in left.items())
    if isinstance(left,list):
        return len(left)==len(right) and all(equal(v,w) for v,w in zip(left,right))
    return left == right


def valid(schema, answer):
    # Independent checks for exactly the keyword combinations used in the synthetic tasks.
    if schema["type"] == "object":
        return (type(answer) is dict and set(answer) == set(schema["required"]) and
                all(valid(spec,answer[k]) for k,spec in schema["properties"].items()))
    if schema["type"] == "array":
        return type(answer) is list and all(valid(schema["items"],v) for v in answer)
    if answer is None:
        return "null" in schema["type"]
    kind = schema["type"] if isinstance(schema["type"], str) else schema["type"][0]
    expected = {"string":str,"boolean":bool,"integer":int}[kind]
    return type(answer) is expected and ("enum" not in schema or answer in schema["enum"])


def evaluate(kind, rows):
    _, schema, _, truth = dataset(kind)
    counts = Counter()
    for row in rows:
        answer = row["data"]
        gold = truth[row["file"]]
        exact = valid(schema,answer) and all(equal(answer[k],v) for k,v in gold.items())
        counts.update(files=1,exact=int(exact),invalid=int(not valid(schema,answer)))
        for key,value in gold.items():
            if not isinstance(answer,dict) or key not in answer:
                counts["omitted"] += 1
            elif equal(answer[key],value):
                counts["correct"] += 1
            elif value is None:
                counts["unsupported"] += 1
            elif answer[key] is None:
                counts["missed"] += 1
            else:
                counts["wrong"] += 1
    return counts
