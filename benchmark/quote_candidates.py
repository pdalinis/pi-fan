"""Paid comparison of asking for one answer versus listing all eligible alternatives."""
import json
from batch_quotes import NANO, SONNET, CHALLENGE, FLAT, QUOTE, dataset, flags, grade, run
from files_only_cases import FRESH

LIST = (" For each field return an array of all distinct eligible values, including competing values "
        "when eligible statements disagree. Return an empty array for absent values. "
        "Each item must have exactly two keys, value and quote. "
        "Copy one contiguous passage verbatim from the file containing that value and its context.")
VARIANTS = {"flat": FLAT, "quote": QUOTE, "list": LIST}


def reconcile(data, keys, source):
    if not isinstance(data, dict) or set(data) != set(keys):
        return None, ["shape"]
    result = {}
    for field, items in data.items():
        if not isinstance(items, list):
            return None, ["shape"]
        values = set()
        for pair in items:
            issues = flags({field:pair}, [field], source)
            if issues or pair["value"] is None:
                return None, issues or ["null-item"]
            values.add(pair["value"])
        result[field] = next(iter(values)) if len(values) == 1 else None
    return result, []


def score(kind, rows, mode):
    if mode != "list":
        return grade(kind, rows, mode=="quote")
    _, keys, files, _ = dataset(kind)
    translated = []
    for row in rows:
        values, _ = reconcile(row["data"], keys, files[row["file"]])
        translated.append(dict(row, data=values))
    return grade(kind, translated, False)


def study():
    for i, kind in enumerate((*FRESH,*CHALLENGE)):
        prompt, _, files, _ = dataset(kind)
        # Avoid contradictory instructions about how to encode missing and disputed values.
        list_prompt = prompt.replace("For absent, unknown or unresolved conflicting values return JSON null. ", "")
        assert list_prompt != prompt
        for model in ((NANO,SONNET) if i%2 == 0 else (SONNET,NANO)):
            modes = list(VARIANTS)
            modes = modes[i%3:] + modes[:i%3]
            for mode in (modes if model == NANO else modes[::-1]):
                instructions = (list_prompt if mode=="list" else prompt) + VARIANTS[mode]
                result = run(model,len(files),3,files,instructions,pattern="*.txt",files_only=True)
                assert not result["tools"]
                print(json.dumps(dict(result, kind=kind, mode=mode,
                                      scores=score(kind,result["rows"],mode))), flush=True)


if __name__ == "__main__":
    study()
