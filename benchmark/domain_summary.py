"""Generate detailed tables from the recorded expansion experiments."""
from pathlib import Path
from statistics import median
from hashlib import sha256
from analyze_domains import ROOT,load,groups,stats,confirmed_choices

DEST=Path("docs/benchmarks/domain-tables.md")
MANIFEST=ROOT/"SHA256SUMS"

PAIRS=[
    ("Live Sonnet, serial vs parallel", ("docs","incident","verify","knowledge","inventory","reports"), "SS-serial","SS-never"),
    ("Live Sonnet, ordinary vs parallel", ("docs","incident","verify","knowledge","inventory","reports"), "S-pi","SS-never"),
    ("Sonnet, structured requests", ("itemized","item_repeat","bids","bid_repeat"), "S-pi","SS-direct"),
    ("Sonnet, fresh repeats only", ("item_repeat","bid_repeat"), "S-pi","SS-direct"),
    ("Nano, structured requests", ("items_nano","bids_nano"), "N-pi","SN-direct"),
    ("Same requests, direct Nano vs direct Sonnet", ("items_nano","bids_nano","itemized","bids"), "SN-direct","SS-direct"),
    ("Sonnet, knowledge checklist with vs without follow-ups", ("coverage","one_pass"), "SS-cover","SS-once"),
]

def files():
    return sorted(ROOT.glob("*.jsonl"))

def manifest(paths):
    return "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in paths)

def table(name,rows):
    lines=[f"## {name}", "",
           "| Configuration | Runs | Correct | With full sources | Median s | Calls | Tokens | Est. USD | Board runs | Posts | Deliveries | Repeat reads |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label,rs in sorted(groups(rows).items()):
        a=stats(rs)
        lines.append(f'| {label} | {a["runs"]} | {a["correct"]}/{a["items"]} | {a["cited"]}/{a["items"]} | {a["median"]:.2f} | {a["calls"]} | {a["tokens"]:,} | {a["cost"]:.5f} | {a["board"]} | {a["posts"]} | {a["deliveries"]} | {a["repeats"]} |')
    return lines

def incident_timing(batches):
    lines=["## When incident leads arrived","",
           "Each plan assigned two workers to use a release or cause code. The counts below classify each of those workers by its first board delivery relative to its first explicit read of `engine.log`. Search can also reveal the code. A delivery alone does not prove the recipient used it.","",
           "| Configuration | Recipients | No delivery | After reading | Before reading | Delivered without a read |",
           "|---|---:|---:|---:|---:|---:|"]
    for name in ("incident_fixed","narrow"):
        for mode,rs in sorted(groups(batches[name]).items()):
            counts=[0,0,0,0]
            for r in rs:
                for worker in (2,3):
                    events=[kind for w,kind in r["lookupOrder"] if w==worker]
                    if "delivery" not in events:
                        counts[0]+=1
                    elif "engine.log" not in events:
                        counts[3]+=1
                    elif events.index("engine.log") < events.index("delivery"):
                        counts[1]+=1
                    else:
                        counts[2]+=1
            lines.append(f"| {mode} | {sum(counts)} | "+" | ".join(map(str,counts))+" |")
    return lines+[""]

def by_phase(batches):
    _,names,_,_=PAIRS[0]
    rows=[r for name in names for r in batches[name]]
    lines=["## Where the model calls went","",
           "The same 20 live Sonnet requests in each configuration. Follow-up counts include calls to use tools while investigating a gap. Synthesis includes the first review and any final combination of findings.","",
           "| Configuration | Purpose | Runs using it | Calls | Tokens | Est. USD |",
           "|---|---|---:|---:|---:|---:|"]
    for key in ("S-pi","SS-serial","SS-never","SS-auto","SS-always"):
        rs=groups(rows)[key]
        for phase in ("pi","planning","worker","retry","follow-up","synthesis"):
            uses=[(i,e) for i,r in enumerate(rs) for e in r["usage"] if e["purpose"]==phase]
            if uses:
                runs=len({i for i,_ in uses})
                tokens=sum(sum(e["counts"]) for _,e in uses)
                cost=sum(e["cost"] for _,e in uses)
                lines.append(f"| {key} | {phase} | {runs} | {len(uses)} | {tokens:,} | {cost:.5f} |")
    return lines+[""]

def render(paths):
    batches={p.stem:load(p.stem) for p in paths}
    rows=[r for rs in batches.values() for r in rs]
    a=stats(rows)
    lines=["# Research outside codebases — detailed results","",
           "See the [interpretation and methods](domains.md) for scope, prompt variants and limitations. "
           "S denotes Sonnet 5 and N denotes GPT-5.4 Nano. A single letter denotes ordinary read-only Pi. "
           "A pair identifies the parent and worker configuration. Direct runs skip the parent calls. "
           "Each row totals all runs except for median elapsed seconds. A complete source score requires both the exact value and every required filename on that line.","",
           f'Saved {a["runs"]} runs, {a["items"]:,} answer slots, {a["calls"]:,} metered calls, '
           f'{a["tokens"]:,} reported tokens and an estimated ${a["cost"]:.2f}. '
           "These are repeated tasks and include development trials. Failed attempts before a usable result were not metered here.",""]
    lines+=["## Matched comparisons","",
            "Each comparison matches domain, seed and input hash. The speed ratio is the median of each baseline time divided by its alternative time. "
            "A complete request has all six values correct. A fully cited request also has every required filename for all six. "
            "The fresh Sonnet repeats are included in the structured Sonnet total.","",
            "| Comparison | Baseline | Alternative | Alternative faster | Speed ratio | Complete baseline | Complete alternative | Fully cited baseline | Fully cited alternative |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for label,names,left,right in PAIRS:
        selected=[r for name in names for r in batches[name]]
        n,wins,ratio=compare(selected,left,right)
        by=groups(selected)
        counts=[sum(all(g[field] for g in r["grades"].values()) for r in by[arm])
                for field in ("correct","cited") for arm in (left,right)]
        lines.append(f"| {label} | {left} | {right} | {wins}/{n} | {ratio:.2f} | "+
                     " | ".join(f"{count}/{n}" for count in counts)+" |")
    lines.append("")
    lines+=by_phase(batches)
    lines+=incident_timing(batches)
    for name,rs in batches.items():
        lines+=table(name,rs)
        lines+=["",f'[Raw {rs[0]["domain"]} results](../../benchmark/domains/{name}.jsonl) · Seeds '+", ".join(str(s) for s in sorted({r["seed"] for r in rs})),""]
    return "\n".join(lines)

def compare(rows,left,right):
    by=groups(rows)
    before={(r["domain"],r["seed"],r["inputHash"]):r for r in by[left]}
    after={(r["domain"],r["seed"],r["inputHash"]):r for r in by[right]}
    assert before.keys()==after.keys() and len(before)==len(by[left])==len(by[right])
    ratios=[before[k]["seconds"]/after[k]["seconds"] for k in before]
    return len(ratios),sum(r>1 for r in ratios),round(median(ratios),3)

def verify():
    # Local trial batches outside the published manifest are independent.
    saved=MANIFEST.read_text()
    paths=[Path(line.split("  ",1)[1]) for line in saved.splitlines()]
    assert paths==sorted(set(paths)) and set(paths)<=set(files())
    assert saved==manifest(paths)
    assert DEST.read_text()==render(paths)
    return paths

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    if parser.parse_args().write:
        paths=files()
        tables=render(paths)
        MANIFEST.write_text(manifest(paths))
        DEST.write_text(tables)
    for path in verify():
        rows=load(path.stem)
        if rows[0]["domain"] in ("shortlist","named_bids"):
            for k,v in groups(rows).items():print(path.stem,k,confirmed_choices(v))
        for a,b in [("SS-serial","SS-never"),("S-pi","SS-direct"),("SS-separate","SS-direct"),("N-pi","SN-direct")]:
            if {a,b}<=groups(rows).keys():
                print(path.stem,a,b,compare(rows,a,b))
