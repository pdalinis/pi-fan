"""Audit routing, checks and price estimates for the matched coding trials."""
import json
from review_nano_routing import OUT, order, RATES, HOST, NANO


def main(path=OUT, expected=order):
    rows = list(map(json.loads, path.read_text().splitlines()))
    checks = list(map(json.loads, path.with_name(path.stem+"_checks.jsonl").read_text().splitlines()))
    assert [(r["case"],r["planner"]) for r in rows] == expected
    for i,(r,c) in enumerate(zip(rows,checks,strict=True)):
        assert (c["index"],c["case"],c["planner"]) == (i,*expected[i])
        assert r["routed"] and all(not w["fromModel"] for w in r["routes"])
        assert r["usage"][r["planner"]]["phases"]["planning"] >= 1
        if r["diff"]:
            assert r["usage"][HOST]["phases"]["patch review"] >= 1
        usage = r["usage"]
        assert sum(m["calls"] for m in usage.values()) == r["calls"] == sum(r["phases"].values())
        assert sum(sum(m["counts"]) for m in usage.values()) == r["tokens"]
        cost = sum(sum(a*b for a,b in zip(m["counts"],RATES[key],strict=True))
                   for key,m in usage.items()) / 1e6
        assert abs(cost-r["cost"])<1e-8
        r["passed"] = c["passed"] and c["docs"]
        r["cached"] = sum(m["counts"][1] for m in usage.values())
        r["sonnet"] = sum(usage[HOST]["counts"])
    for group in (rows[:4],rows[4:],rows):
        for model in (NANO,HOST):
            subset = [r for r in group if r["planner"]==model]
            print(model,len(subset),{k:round(sum(r[k] for r in subset),8)
                  for k in ("passed","seconds","calls","tokens","cached","sonnet","cost")})


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--cross",action="store_true")
    group.add_argument("--repos",action="store_true")
    args = parser.parse_args()
    if args.repos:
        import review_nano_repos as repos
        main(repos.OUT,repos.order)
    elif args.cross:
        import review_nano_cross as cross
        main(cross.OUT,cross.order)
    else:
        main()
