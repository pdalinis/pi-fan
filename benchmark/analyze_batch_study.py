"""Validate the batch-mode archive and rebuild its paired comparisons offline."""
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median

from batch_study import BUILDERS, ROOT, jobs, key, score
from domain_runs import rescore

RECORDS = "trains badges"
ALL = "trains badges galleries rentals"
STUDIES = {
    "discovery": (RECORDS, (11,23,37,53,67), "base focus check base_share"),
    "guidance": (RECORDS, (83,97,113,127,149,167), "base direct fields both"),
    "provided": (RECORDS+" galleries", (113,193,223,241,277), "packet base rows"),
    "file": (ALL, (307,331,353,379,401), "attach base attach_serial"),
    "linked": ("badges rentals galleries trains", (431,463,491,509), "linked attach pi"),
    "ranking": ("rentals", (463,541,431,571,491,601,619,641), "rank text attach"),
    "holdout": ("archives rentals badges galleries trains", (701,719,743), "text attach pi"),
    "reporting": ("archives", (701,719,743), "exact attach"),
}
DEST = Path("docs/benchmarks/batch-study-tables.md")
MANIFEST = ROOT / "SHA256SUMS"


def load(name):
    domains, seeds, modes = STUDIES[name]
    rows = list(map(json.loads, (ROOT/(name+".jsonl")).read_text().splitlines()))
    assert [key(r) for r in rows] == list(jobs(domains.split(), seeds, ("N","S"), modes.split()))
    for r in rows:
        assert r["seconds"]>0 and r["calls"] >= len(r["parts"])
        assert sum(r["counts"])>0 and min(r["counts"])>=0
        if "_share" not in r["mode"]:
            assert not (r["posts"] or r["deliveries"])
        r["score"] = score(r)
    return rows


def summary(rows):
    return [round((median if i==3 else sum)(v),6) for i,v in enumerate(zip(*(r["score"] for r in rows)))]


def extra_values(row):
    """Credit a uniquely labeled KEY=value in the correct assignment. Never add citation credit."""
    case, _ = BUILDERS[row["domain"]](row["seed"])
    parts = row["parts"]
    answer = "\n".join(parts)
    grades = rescore(case, answer)
    recovered = []
    for i, (key_name, (target, _, _)) in enumerate(case.answers.items()):
        label = r"(?i:\b" + re.escape(key_name) + r"\b)"
        if grades[key_name]["correct"] or len(re.findall(label,answer)) != 1:
            continue
        part = parts[0 if len(parts)==1 else i//2]
        if re.search(label+r"[ \t]*=[ \t]*"+re.escape(target)+r"[ \t]*(?=[;|\n]|$)",part):
            recovered.append(key_name)
    return recovered


def paired(rows, original, alternative):
    def group(mode):
        items = [r for r in rows if r["mode"] == mode]
        matched = {(*key(r)[:3],r["digest"]):r for r in items}
        assert len(matched)==len(items)
        return matched
    left, right = group(original), group(alternative)
    assert left and left.keys()==right.keys()
    ratios = [left[k]["seconds"]/right[k]["seconds"] for k in left]
    return len(ratios), sum(x>1 for x in ratios), round(median(ratios),3)


def render():
    data = {name:load(name) for name in STUDIES}
    all_rows = [r for rows in data.values() for r in rows]
    totals = summary(all_rows)
    lines = ["# Batch experiments by configuration", "",
             "See the [study and interpretation](batch-study.md) for task definitions, caveats and the model prompts. "
             "N denotes Nano and S denotes Sonnet. Each run has six answer fields. Fully cited fields must also be correct. "
             "A sibling match means a value equals the expected answer for another worker's corresponding field. "
             "This is a diagnostic for possible record confusion, including coincidental matches.", "",
             f"Across {len(all_rows)} saved trials, the providers reported {totals[4]:,} calls, {totals[5]:,} tokens "
             f"and an estimated cost of ${totals[6]:.2f} at configured rates. Time is median seconds. Other columns are totals.", ""]
    for name,rows in data.items():
        domains,seeds,modes = STUDIES[name]
        lines += [f"## {name.title()}", "",
                  f"[Saved answers](../../benchmark/batch_study/{name}.jsonl) · Tasks {domains} · Seeds "+", ".join(map(str,seeds)), "",
                  "| Model | Mode | Runs | Correct | Fully cited | Sibling matches | Seconds | Calls | Tokens | Est. USD | Posts | Deliveries |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for role in ("N","S"):
            for mode in modes.split():
                group = [r for r in rows if r["role"]==role and r["mode"]==mode]
                n = len(group)
                c,ref,m,t,calls,tokens,usd,posts,deliveries = summary(group)
                lines.append(f"| {role} | {mode} | {n} | {c}/{6*n} | {ref}/{6*n} | {m} | {t:.2f} | "
                             f"{calls} | {tokens:,} | {usd:.5f} | {posts} | {deliveries} |")
        lines += [""]
    lines += ["## Paired speed comparisons", "",
              "Each ratio is the median of the individual baseline times divided by the matched candidate times. "
              "Ratios above one indicate a faster candidate. Times include answering the full request, including incorrect responses.", "",
              "| Trial set | Baseline | Candidate | Candidate faster | Median ratio |", "|---|---|---|---:|---:|"]
    for study, pairs in {
        "provided":[("base","rows")], "file":[("base","attach"),("attach_serial","attach")],
        "linked":[("pi","attach"),("attach","linked")], "ranking":[("attach","text"),("attach","rank")],
        "holdout":[("pi","attach"),("pi","text"),("attach","text")]
    }.items():
        for left,right in pairs:
            n,faster,ratio = paired(data[study],left,right)
            lines.append(f"| {study} | {left} | {right} | {faster}/{n} | {ratio:.2f} |")
    lines += ["", "## Supplemental format audit", "",
              "The strict scores above are unchanged. These are additional exact values found as a single unambiguous "
              "`KEY=value` in the assigned answer. This check does not grant source credit or resolve unlabeled answers.", "",
              "| Trial set | Dataset | Seed | Model | Mode | Exact values outside the required format |",
              "|---|---|---:|---|---|---|"]
    for study,rows in data.items():
        for row in rows:
            extra = extra_values(row)
            if extra:
                domain,seed,role,mode = key(row)
                lines.append(f"| {study} | {domain} | {seed} | {role} | {mode} | {', '.join(extra)} |")
    return "\n".join(lines)+"\n"


def manifest():
    paths = sorted(ROOT.glob("*.jsonl"))
    assert {p.stem for p in paths}==set(STUDIES)
    return "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in paths)


def verify():
    assert MANIFEST.read_text()==manifest()
    assert DEST.read_text()==render()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    if parser.parse_args().write:
        table, hashes = render(), manifest()
        DEST.write_text(table)
        MANIFEST.write_text(hashes)
    verify()
