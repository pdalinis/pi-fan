"""Separate differences on routed and non-routed files, then replay selection on fixed responses."""
from collections import Counter
from itertools import combinations

from .cases import FINAL,dataset
from .policies import budgeted
from .score import evaluate
from portable_workers import NANO, SONNET


def paired(rounds, kinds=FINAL):
    stats = Counter()
    distribution = Counter({0:1})
    for kind in kinds:
        prompt, schema, files, _ = dataset(kind)
        chosen = set(budgeted(prompt,schema,files))
        assert len(chosen)==2
        gains = Counter()
        for records in rounds:
            def grades(model,method):
                r, = [r for r in records if r["kind"]==kind and r["model"]==model and r["method"]==method]
                return {row["file"]:evaluate(kind,[row])["exact"] for row in r["rows"]}
            base = grades(NANO,"schema")
            cap = grades(NANO,"budget")
            alt = grades(SONNET,"schema")
            for name in files:
                where = "selected" if name in chosen else "others"
                stats[where+"_base"] += base[name]
                stats[where+"_cap"] += cap[name]
                stats[where+"_sonnet"] += alt[name]
                gains[name] += alt[name]-base[name]
        # Use the same random two files in every repeat of a task to match the fixed selector.
        possibilities = Counter(gains[a]+gains[b] for a,b in combinations(files,2))
        updated = Counter()
        for total, n in distribution.items():
            for delta, k in possibilities.items():
                updated[total+delta] += n*k
        distribution = updated
    gain = stats["selected_sonnet"]-stats["selected_base"]
    assert sum(distribution.values())==45**len(kinds)
    stats["replayed_gain"] = gain
    stats["random_mean_gain"] = sum(d*n for d,n in distribution.items())/sum(distribution.values())
    stats["random_match_or_better"] = sum(n for d,n in distribution.items() if d>=gain)/sum(distribution.values())
    return dict(stats)
