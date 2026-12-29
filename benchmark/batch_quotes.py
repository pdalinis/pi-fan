"""Paid tests of evidence-backed extraction. Run from the repository root."""
import argparse
import json
import re
from collections import Counter
from batch_each import NANO, SONNET, run
from quote_holdout import HOLDOUT
from quote_challenge import CHALLENGE
from files_only_cases import FRESH

# Each entry is source text, then the two independently adjudicated answers.
# None denotes absence. A dash denotes disagreement without a tie-breaker.
SETS = {
    "festival": ("Extract the stage and artist for the Saturday closing set. Use only confirmed bookings. "
                 "Explicit amendments change only the stated field.", ("stage","artist"), [
        ("Confirmed Saturday closing set on Drift with artist Yori.\nProposed move to Peak pending.", "Drift","Yori"),
        ("Confirmed Saturday closing set, artist Tova. Stage pending.\nConfirmed Saturday opening set on Vale.", None,"Tova"),
        ("Confirmed Friday closing set on Lark with artist June.\nSaturday closing set on Wind with artist Lyra cancelled.", None,None),
        ("Confirmed Saturday closing set on Hill with artist Axel.\nConfirmed Saturday closing set on Pond with artist Axel.", "-","Axel"),
        ("Saturday closing set confirmed on Arch with artist Dune.\nConfirmed amendment for Saturday closing set replaces Dune with Moss.", "Arch","Moss"),
        ("Confirmed Saturday closing set, stage Ivy, artist Fox.\nConfirmed Saturday closing set, stage Ivy, artist Elm.\nFan poll favors Fox.", "Ivy","-"),
    ]),
    "catalog": ("Extract the material and maker of exhibit Q7. Only curator records qualify. "
                "An explicit curator correction overrides the named field.", ("material","maker"), [
        ("Curator record Q7. Material oak. Maker Cora.\nVisitor note about Q7 suggests pine.", "oak","Cora"),
        ("Curator Q7 — material bronze, maker unknown.\nCurator Q70 — maker Lex.\nGuide guesses Lex for Q7.", "bronze",None),
        ("Curator record Q7 maker Del, material glass.\nCurator Q7 correction — material should read resin.", "resin","Del"),
        ("Student worksheet Q7. Maker Ola, material stone.\nCurator record Q17. Maker Teo, material clay.", None,None),
        ("Curator A lists Q7 as linen by Rue.\nCurator B lists Q7 as wool by Rue.", "-","Rue"),
        ("Curator Q7 record. Maker Uma.\nCurator Q7 record. Maker Sol.\nCurator Q7 record. Maker Uma.\nMaterial not recorded.", None,"-"),
    ]),
    "rail": ("Extract the platform and destination for train R4 from active dispatch notices only. "
             "A dispatch replacement overrides the specified field.", ("platform","destination"), [
        ("Active dispatch R4 bound for Oslo at platform 8.\nExpired dispatch R4 bound for Rome at platform 3.", "8","Oslo"),
        ("Active dispatch R4 platform 10 destination Lima.\nActive dispatch R4 platform 10 destination Riga.", "10","-"),
        ("Active dispatch R40 platform 16 bound for York.\nDraft dispatch R4 platform 6 to Bath.", None,None),
        ("Active dispatch R4 platform 2 to Paris.\nActive dispatch replacement R4 now platform 5.\nPassenger reports 7.", "5","Paris"),
        ("Active dispatch R4 to Cork. Platform TBD.\nActive dispatch R5 platform 1 from Cork.", None,"Cork"),
        ("Active dispatch R4 platform 11.\nActive dispatch R4 platform 1.\nRetired notice R4 to Nice.", "-",None),
    ]),
}
DEVELOPMENT = tuple(SETS)
SETS.update(HOLDOUT)
SETS.update(CHALLENGE)
RULE = (" Use only the attached document. Check each field independently. Remove ineligible statements "
        "before comparing values. Do not borrow from similar subjects. Return both fields. "
        "Copy each value as a string without surrounding punctuation. For absent, unknown or unresolved "
        "conflicting values return JSON null. Neither order nor frequency breaks ties.")
QUOTE = (" For each field return an object with exactly two keys, value and quote. "
         "For non-null values quote one contiguous verbatim passage from the file containing the value "
         "and enough context to establish eligibility. For missing or disputed values use "
         '{"value":null,"quote":null}.')
FLAT = " Return a flat object with exactly the two requested fields."

def dataset(kind):
    task, keys, cases = (SETS if kind in SETS else FRESH)[kind]
    files, truth = {}, {}
    for i, (source, *values) in enumerate(cases):
        name = f"case-{i+1:02}.txt"
        files[name] = source
        truth[name] = dict(zip(keys, values, strict=True))
    return task + RULE, keys, files, truth

def extract(data, keys, quoted):
    if not isinstance(data, dict) or set(data) != set(keys):
        return None
    if quoted:
        if any(not isinstance(pair, dict) or set(pair) != {"value","quote"} for pair in data.values()):
            return None
        data = {k: pair["value"] for k, pair in data.items()}
    if any(v is not None and (not isinstance(v, str) or not v.strip()) for v in data.values()):
        return None
    return data

def flags(data, keys, source):
    values = extract(data, keys, True)
    if values is None:
        return ["shape"]
    issues = []
    for k, v in values.items():
        q = data[k]["quote"]
        if v is None:
            if q is not None:
                issues.append("null-quote")
        elif not isinstance(q, str) or not q or q not in source:
            issues.append("quotation")
        elif not re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", q):
            issues.append("value")
    return issues

def grade(kind, rows, quoted):
    _, keys, files, truth = dataset(kind)
    counts = Counter()
    for r in rows:
        name = r["file"]
        values = extract(r["data"], keys, quoted)
        issues = flags(r["data"], keys, files[name]) if quoted else []
        bad = 0
        for k, answer in truth[name].items():
            if values is None:
                issue = "invalid"
            elif values[k] == (None if answer == "-" else answer):
                issue = "correct"
            elif answer is None:
                issue = "absent"
            elif answer == "-":
                issue = "conflict"
            elif values[k] is None:
                issue = "missed"
            else:
                issue = "wrong"
            counts[issue] += 1
            bad += int(issue != "correct")
        counts["exact"] += int(not bad)
        counts["flagged"] += int(bool(issues))
        counts["caught"] += int(bool(issues and bad))
    return dict(counts)

def measure(kind, model, mode, selection=None):
    prompt, keys, files, _ = dataset(kind)
    if selection is not None:
        files = {name: files[name] for name in selection}
    quoted = mode == "quote"
    result = run(model, len(files), 3, files, prompt + (QUOTE if quoted else FLAT), pattern="*.txt")
    result.update(kind=kind, mode=mode, scores=grade(kind, result["rows"], quoted))
    print(json.dumps(result), flush=True)
    return result["rows"]

def study(kinds):
    for i, kind in enumerate(kinds):
        _, keys, files, _ = dataset(kind)
        for model in ((NANO,SONNET) if i%2==0 else (SONNET,NANO)):
            for mode in (("flat","quote") if (model==NANO) != bool(i%2) else ("quote","flat")):
                rows = measure(kind, model, mode)
                if model == NANO and mode == "quote":
                    retry = [r["file"] for r in rows if flags(r["data"], keys, files[r["file"]])]
                    if retry:
                        measure(kind, SONNET, "retry", retry)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kinds", nargs="*", default=DEVELOPMENT)
    study(parser.parse_args().kinds)
