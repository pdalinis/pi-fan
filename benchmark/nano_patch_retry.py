"""One separate repeat for each trial with a recorded HTTP 429."""
from nano_patch import OUT, measure, json

RETRIES = OUT.with_name("nano_patch_retry.jsonl")

if __name__ == "__main__":
    limited = [(r["case"],r["pair"]) for r in map(json.loads,OUT.read_text().splitlines())
               if '"code":"429"' in r["summary"]]
    done = list(map(json.loads,RETRIES.read_text().splitlines())) if RETRIES.exists() else []
    assert [(r["case"],r["pair"]) for r in done] == limited[:len(done)]
    with RETRIES.open("a") as f:
        for name,key in limited[len(done):]:
            r = measure(name,key)
            print(json.dumps(r),file=f,flush=True)
            print(name,key,r["seconds"],r["calls"],bool(r["diff"]),r["summary"][-200:],flush=True)
