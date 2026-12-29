"""Paid holdout. Ask for an audit trail and independently redo inconsistent results."""
import json
import sys
from batch_each import manifests, run, PROMPT, NANO, SONNET

AUDIT = PROMPT + (" Include products, an array of integers giving the unit count for each included row "
                  "in file order. Verify that units equals the sum of products.")

def consistent(data):
    if not isinstance(data, dict) or not isinstance(data.get("id"), str):
        return False
    products = data.get("products")
    return (isinstance(products, list) and all(type(v) is int for v in products)
            and type(data.get("units")) is int and sum(products) == data["units"])

def score(rows, expected):
    return sum(isinstance(data, dict) and all(data.get(k)==v for k,v in expected[name].items())
               for name, data in rows.items())

def study(n=25, reverse=False):
    files, expected = manifests(n, holdout=True)
    def measure(model, inputs, prompt, variant):
        result = run(model, len(inputs), 3, inputs, prompt)
        values = {row["file"]:row["data"] for row in result["rows"]}
        print(json.dumps(dict(result, variant=variant, correct=score(values, expected))), flush=True)
        return values
    primary, verifier = (SONNET, NANO) if reverse else (NANO, SONNET)
    if not reverse:
        measure(NANO, files, PROMPT, "baseline")
    audited = measure(primary, files, AUDIT, "audit")
    retry = {name:files[name] for name, data in audited.items() if not consistent(data)}
    if retry:
        audited.update(measure(verifier, retry, AUDIT, "recheck"))
    print(json.dumps(dict(variant="combined", rechecked=len(retry), correct=score(audited, expected))), flush=True)
    if not reverse:
        measure(SONNET, files, PROMPT, "baseline")

if __name__ == "__main__":
    study(reverse="--reverse" in sys.argv)
