"""Check patch trial routing and accounting, summarize paired outcomes."""
import json
from check_nano_patch import OUT, RESULTS
from nano_patch import ORDER, PAIRS, RATES, TASKS
from nano_matrix import NANO, SONNET


def analyze(retry=False, review_only=False):
    rows = list(map(json.loads, OUT.read_text().splitlines()))
    checks = list(map(json.loads, RESULTS.read_text().splitlines()))
    for entries in (rows, checks):
        assert [(r["case"],r["pair"]) for r in entries] == ORDER
    if retry:
        indices = [i for i,r in enumerate(rows) if '"code":"429"' in r["summary"]]
        for entries, path in ((rows,OUT),(checks,RESULTS)):
            repeats = list(map(json.loads,path.with_name(path.name.replace("patch","patch_retry")).read_text().splitlines()))
            assert len(repeats) == len(indices)
            for i,r in zip(indices,repeats):
                assert (r["case"], r["pair"]) == ORDER[i]
                entries[i] = r
    if review_only:
        from nano_patch_review_only import OUTPUT
        more = list(map(json.loads,OUTPUT.read_text().splitlines()))
        tests = list(map(json.loads,RESULTS.with_name("nano_patch_review_only_checks.jsonl").read_text().splitlines()))
        assert len(tests) == len(more)
        completed = []
        for r,t in zip(more,tests):
            assert r["case"] == t["case"] == list(TASKS)[len(completed)]
            assert r["pair"] == t["pair"] == "E"
            if '"code":"429"' not in r["summary"]:
                completed.append(r["case"])
                rows.append(r)
                checks.append(t)
        print("Excluded throttled E attempts:",len(more)-len(completed))
        rows = [r for r in rows if r["case"] in completed]
        checks = [t for t in checks if t["case"] in completed]
        if not rows:
            print("No completed comparisons")
            return
    for r, test in zip(rows,checks):
        parent, worker = (NANO, NANO) if r["pair"] == "E" else PAIRS[r["pair"]]
        reviewer = SONNET if r["pair"] == "E" else parent
        if r["pair"] == "E":
            assert r["usage"].get(SONNET,{}).get("calls",0) == r["phases"].get("patch review",0)
        assert r["parent"] == parent
        assert r["reviewer"] in (reviewer,None)
        if not r["workers"]:
            assert r["phases"] == {"planning": 1} and '"code":"429"' in r["summary"] and not r["diff"]
        else:
            assert len(r["workers"]) == 2 and all(w[0]==worker for w in r["workers"])
        assert not test["passed"] or r["diff"]
        if r["diff"]:
            assert r["reviewer"] == reviewer and r["phases"]["patch review"] >= 1
        assert set(r["usage"]) <= {worker,parent,reviewer}
        assert sum(r["phases"].values()) == r["calls"] == sum(u["calls"] for u in r["usage"].values())
        assert r["tokens"] == sum(sum(u["counts"]) for u in r["usage"].values())
        for model,u in r["usage"].items():
            assert abs(u["cost"]-sum(a*b for a,b in zip(u["counts"], RATES[model]))/1e6)<1e-8
        assert abs(r["cost"]-sum(u["cost"] for u in r["usage"].values()))<1e-8
        print(r["case"],r["pair"],r["seconds"],r["calls"],test["passed"],test["docs"],r["phases"])
    blocked = {r["case"] for r in rows if '"code":"429"' in r["summary"]}
    print("All attempts")
    summarize(rows,checks)
    print("Matched tasks excluding", sorted(blocked))
    summarize([r for r in rows if r["case"] not in blocked], [r for r in checks if r["case"] not in blocked])


def summarize(rows,checks):
    for key in sorted({r["pair"] for r in rows}):
        group = [r for r in rows if r["pair"] == key]
        successes = sum(t["passed"] and t["docs"] for t in checks if t["pair"]==key)
        print(key,"approved",sum(bool(r["diff"]) for r in group),"passed with docs",successes,
              {k:round(sum(r[k] for r in group),7) for k in ("seconds","tokens","cost","calls")})


if __name__ == "__main__":
    import sys
    analyze(retry="--retry" in sys.argv, review_only="--review-only" in sys.argv)
