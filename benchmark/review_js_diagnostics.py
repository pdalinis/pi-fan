"""Sonnet or Nano review of identical synthetic README additions with and without local compiler evidence."""
import argparse
import difflib
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from bench_static_js import build, REPOS
from review_repo_context import review

OUT=Path("benchmark/review_js_diagnostics.jsonl")
NANO_OUT=OUT.with_stem(OUT.stem+"_nano")
STRICT_OUT=NANO_OUT.with_stem(NANO_OUT.stem+"_strict")
RULE=("Only request a revision for a concrete defect that violates the request. "
      "Check calls, argument types and any claimed outputs. For each revision identify the exact faulty expression, "
      "explain the contradiction and give a specific minimal correction. "
      "Do not request stylistic improvements, longer examples, optional outputs, or verification of speculative problems. "
      "Missing context alone is not a defect. If you cannot demonstrate a defect, approve with revisions set to []. "
      "Put any uncertainty in the summary. Never put praise, approval or optional suggestions in revisions.")
RULE_HASH=sha256(RULE.encode()).hexdigest()
MODES=("plain","diagnostics")
# One pair per package, all eight full-block mutations with controls, four
# output claims, and the upstream intentional compiler-error example.
PAIRS={"yocto-queue":1,"p-map":2,"camelcase":3,"mitt":2,"tiny-invariant":2}


def prepare():
    packages,all_cases=build()
    changed={(c["name"],c["line"]) for c in all_cases if c["kind"]=="mutated"}
    cases=[]
    for c in all_cases:
        key=(c["name"],c.get("line"))
        if (c["kind"] in ("output","mutated") or
            c["kind"]=="native" and (key in changed or key==("mitt",85)) or
            c["kind"]=="paired" and c["pair"]==PAIRS[c["name"]]):
            cases.append(dict(c,valid=c.get("valid",True)))
    assert len(cases)==31
    snippets=[dict(lang=c["lang"],text=c["text"]) for c in cases]
    run,=json.loads(subprocess.check_output(["node","benchmark/bench_static_js.mjs"],
        input=json.dumps(dict(packages=packages,examples=snippets,details=True)),text=True,timeout=60))
    return list(zip(cases,run["rows"],strict=True))


def payload(case,diag,mode):
    name=case["name"]
    tag=REPOS[name][1]
    question=(f"Add a {case['lang']} example to README.md for {name} {tag}. "
              "Check the example against the package's public API and types, including any stated outputs. "
              "Assume application-specific helper names and third-party dependencies are provided by the reader. "
              "An explicitly marked intentional type error is acceptable. No implementation changes.")
    base=f"# {name}\n"
    proposed=base+"\n```"+case["lang"]+"\n"+case["text"].rstrip()+"\n```\n"
    diff="diff --git a/README.md b/README.md\n"+"".join(difflib.unified_diff(
        base.splitlines(True),proposed.splitlines(True),fromfile="a/README.md",tofile="b/README.md"))
    data=dict(question=question,workers=[dict(worker=1,stage=1,assignment="Add the requested example.",files=["README.md"])],diff=diff)
    if mode=="diagnostics":
        data["staticReview"]=dict(scope="TypeScript 5.9.3, example lines only. Advisory, no runtime checks.",
            status=diag["status"],diagnostics=diag.get("messages",[]))
    return data


def order():
    # Alternate which arm is first for successive examples.
    return [(i,m) for i in range(31) for m in (MODES if i%2==0 else MODES[::-1])]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--nano",action="store_true")
    parser.add_argument("--strict",action="store_true",help="Test the concrete-defect rule on Nano")
    args=parser.parse_args()
    settings={}
    if args.nano or args.strict:
        from nano_matrix import NANO, nano
        settings=dict(model_setup=nano,reviewer=NANO)
        OUT=NANO_OUT
    if args.strict:
        OUT=STRICT_OUT
        settings["approval_rule"]=RULE
    pairs=prepare()
    rows=list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r["index"],r["mode"]) for r in rows]==order()[:len(rows)]
    if args.strict:
        assert all(r["ruleHash"]==RULE_HASH for r in rows)
    with OUT.open("a") as out:
        for i,mode in order()[len(rows):]:
            c,d=pairs[i]
            r=review(i,mode,payload(c,d,mode),**settings)
            if args.strict:
                r["ruleHash"]=RULE_HASH
            print(json.dumps(r),file=out,flush=True)
            print(i,c["name"],mode,r["seconds"],len(r["verdict"].get("revisions",[])),flush=True)
