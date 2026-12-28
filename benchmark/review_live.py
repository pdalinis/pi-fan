"""Local smoke test against the two JavaScript tasks with the release candidate."""
import json
import sys
from hashlib import sha256
from urllib.request import urlopen
from pathlib import Path
from sharing_runner import MODEL, local_setup, trial, sonnet_setup

OUT = Path("benchmark/review_live_proposed.jsonl")


TASKS = {
 "limit.js": "Add pause() and resume() and a read-only paused boolean to the pLimit generator. Start unpaused. While paused, allow active jobs to finish but start no queued jobs, even when concurrency increases. Keep pendingCount and clearQueue working. Resume must fill all available slots in FIFO order. Both methods must be idempotent. Avoid busy loops.",
 "retry.js": "Fix pRetry for two early exits. For an already aborted signal reject with its reason without invoking input. When shouldRetry resolves false, clean up the abort listener and stop, reject with the same decorated error and skip both onFailedAttempt and retry. Preserve successful retries.",
}
GUIDE = "# API notes\n"
FILES = {
    "limit.js": ("p-limit/v6.2.0", "4c87c6def171663d055c973f0afad6b85012483d5d3ddd8c17d3763c77e90279"),
    "retry.js": ("p-retry/v6.2.1", "609140b8fe66ff1f378a34c696f91ad653556b3b7593e02894761c2b56412e89")
}


def original(name):
    path,digest = FILES[name]
    with urlopen(f"https://raw.githubusercontent.com/sindresorhus/{path}/index.js",timeout=30) as response:
        data = response.read()
    assert sha256(data).hexdigest()==digest
    return data.decode()


def capture(src):
    marker = 'pi.appendEntry("fan-preview", { id });'
    assert src.count(marker) == 1
    return src.replace(marker, r'appendFileSync(process.env.TRACE, JSON.stringify({approved:preview.diff})+"\n");' + marker)

def instrument(src):
    src = capture(src)
    marker = "run.patchReviewer = modelId(patchReviewModel);"
    assert src.count(marker)==1
    return src.replace(marker, r'appendFileSync(process.env.TRACE, JSON.stringify({files:Object.keys(review.proposedSource ?? {})})+"\n");' + marker)


def run(name, local=False):
    def fixture(work):
        (work/name).write_text(original(name))
        (work/'GUIDE.md').write_text(GUIDE)
    request = (f"--review-source Prepare a patch with two parallel workers in a single stage. One edits only {name}, "
               "one edits only GUIDE.md to document the requested behavior in a short paragraph. "
               "No other files or tests. " + TASKS[name])
    row = trial(request,fixture=fixture,model_setup=local_setup if local else sonnet_setup,transform=instrument)
    calls = [e for e in row["events"] if "purpose" in e]
    expected = "local/" + MODEL if local else "litellm/claude-sonnet-5"
    assert calls and all(e["model"]==expected for e in calls)
    extra = {}
    if local:
        extra = dict(model=expected,workers=[w["status"] for w in row["details"]["workers"]],
                     reviewer=row["details"].get("patchReviewer"),summary=row["answer"].split("```diff")[0][-450:])
    return dict(case=name, pair="local" if local else "D", seconds=row["seconds"],calls=len(calls),
                tokens=sum(e["usage"]["totalTokens"] for e in calls),
                files=[e["files"] for e in row["events"] if "files" in e],
                diff=next((e["approved"] for e in row["events"] if "approved" in e),None),
                warning=row["details"]["warning"],**extra)


if __name__=="__main__":
    if sys.argv[1:] not in ([], ["--minicpm"]):
        raise SystemExit("Expected [--minicpm]")
    local = bool(sys.argv[1:])
    if local:
        OUT = OUT.with_name("review_minicpm_live.jsonl")
    done = list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    with OUT.open("a") as out:
        for name in ["limit.js","retry.js"][len(done):]:
            result=run(name,local)
            print(json.dumps(result),file=out,flush=True)
            print(name,result["seconds"],result["files"],bool(result["diff"]),flush=True)
