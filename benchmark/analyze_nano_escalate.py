"""Replay policies with identical draft and reviewer outputs. Latencies are additive estimates."""
import json
import re
from nano_independent import REPLIES
from nano_escalate import drafts, OUT, NANO, SONNET, RATES
from nano_direct import DIRECT, risky, numbers


def merge(answer, fixes):
    lines = re.split(r"(?m)^(?=[1-6][.)] )", answer.strip())
    lines = [s.strip() for s in lines if s.strip()]
    assert [line[0] for line in lines] == list("123456")
    fixes = {k: re.sub(r"^" + k + r"[.)]\s+", "", v.strip()) for k, v in fixes.items()}
    return "\n\n".join(f"{s[0]}. {fixes[s[0]]}" if s[0] in fixes else s for s in lines)


def policies():
    rows = dict(drafts())
    data = list(map(json.loads, OUT.read_text().splitlines()))
    reviews = {(r["id"], r["model"]): r for r in data}
    assert len(reviews) == len(data) == 2 * len(rows)
    replies = list(map(json.loads, REPLIES.read_text().splitlines()))
    independent = {r["id"]: r for r in replies}
    assert len(independent) == len(replies)
    assert set(independent) == {k for k in rows if reviews[k, NANO]["fixes"]}
    for key, reply in independent.items():
        assert reply["model"] == SONNET
        assert set(reply["fixes"]) == set(reviews[key, NANO]["fixes"])
    direct = list(map(json.loads, DIRECT.read_text().splitlines()))
    selected = {r["id"]: r for r in direct}
    assert len(selected) == len(direct)
    assert set(selected) == {k for k, row in rows.items() if risky(row["answer"])}
    for key, reply in selected.items():
        assert reply["model"] == SONNET
        assert set(reply["fixes"]) == set(numbers(rows[key]["answer"]))
    for r in data + replies + direct:
        assert r["model"].endswith("/" + r["served"])
        assert sum(r["counts"]) == r["tokens"]
        assert abs(sum(a*b for a,b in zip(r["counts"], RATES[r["model"]]))/1e6 - r["cost"]) < 1e-9
    for policy in ("draft", "nano", "flagged", "independent", "risk", "direct", "sonnet"):
        totals = dict(seconds=0, tokens=0, calls=0, cost=0)
        routed, answers = [], {}
        for key, row in rows.items():
            for field in totals:
                totals[field] += row[field]
            nano = reviews[key, NANO]
            use_sonnet = (policy == "sonnet" or (policy in ("risk", "direct") and risky(row["answer"]))
                          or (policy in ("flagged", "independent") and nano["fixes"] != {}))
            calls = [nano] if policy in ("nano", "flagged", "independent") else []
            if use_sonnet:
                if policy == "direct":
                    calls.append(selected[key])
                elif policy == "independent":
                    calls.append(independent[key])
                else:
                    calls.append(reviews[key, SONNET])
                routed.append(key)
            for call in calls:
                totals["calls"] += 1
                for field in ("seconds", "tokens", "cost"):
                    totals[field] += call[field]
            fixes = calls[-1]["fixes"] if calls else {}
            answers[key] = merge(row["answer"], fixes or {})
        yield policy, totals, routed, answers


if __name__ == "__main__":
    for name, totals, routed, answers in policies():
        print(name, round(totals["seconds"], 3), totals["tokens"], totals["calls"],
              round(totals["cost"], 6), routed, [len(a.split()) for a in answers.values()])
