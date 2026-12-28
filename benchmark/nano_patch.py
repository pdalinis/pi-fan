"""Live paired patch trials. Do not expose acceptance checks to the workers."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from nano_external import TESTS, source
from nano_matrix import PAIRS, NANO, nano, setup
from team_board import trial, CASES
from analyze_nano_matrix import FIELDS, RATES

TASKS = {
 "limit.js": "Add pause() and resume() and a read-only paused boolean to the pLimit generator. Start unpaused. While paused, allow active jobs to finish but start no queued jobs, even when concurrency increases. Keep pendingCount and clearQueue working. Resume must fill all available slots in FIFO order. Both methods must be idempotent. Avoid busy loops.",
 "retry.js": "Fix pRetry for two early exits. For an already aborted signal reject with its reason without invoking input. When shouldRetry resolves false, clean up the abort listener and stop, reject with the same decorated error and skip both onFailedAttempt and retry. Preserve successful retries.",
 "markup.py": "Add Markup.join_non_none(iterable). Like join, preserve the separator subclass, escape once and honor safe HTML. Skip only None, preserving empty strings, zero and False. Accept single-pass iterables and return an empty instance for no retained elements. Leave join unchanged.",
 "shlex.go": "Add SplitWithComments(s string) ([]string, error) using the existing tokenizer. Return word and comment token values in order, including empty ones, preserving comment whitespace but excluding the leading # and terminating newline. Return a non-nil empty slice on empty input. At EOF return nil error. For malformed input return only completed tokens and the error. Leave Split unchanged."
}
ORDER = [(name, key) for name,keys in zip(TASKS, ['ACD','CDA','DAC','ADC']) for key in keys]
OUT = Path("benchmark/nano_patch.jsonl")
GUIDE = "# API notes\n"

def original(name):
    path = Path('/private/tmp/fan-transfer-holdout') / name
    data = path.read_bytes() if path.exists() else source(name).encode()
    assert hashlib.sha256(data).hexdigest() == TESTS[name][1]
    return data.decode()

def capture(src):
    marker = 'pi.appendEntry("fan-preview", { id });'
    assert src.count(marker) == 1
    return src.replace(marker, r'appendFileSync(process.env.TRACE, JSON.stringify({approved:preview.diff})+"\n");' + marker)

def measure(name, key):
    def fixture(work):
        (work/name).write_text(original(name))
        (work/'GUIDE.md').write_text(GUIDE)
    CASES[name] = (f"Prepare a patch with two parallel workers in a single stage. One edits only {name}, "
                   "one edits only GUIDE.md to document the requested behavior in a short paragraph. "
                   "No other files or tests. " + TASKS[name])
    parent, worker = (NANO, NANO) if key == "E" else PAIRS[key]
    row = trial(name,False,fixture=fixture,live_review=True,workers=2,parallel=2,transform=capture,
                reviewer_setup=setup if key=="E" else None,
                model_setup=nano if parent==NANO else setup,worker_setup=nano if worker!=parent else None)
    d = row['details']
    events = row['events']
    calls = [e for e in events if 'purpose' in e]
    if key == "E":
        from nano_matrix import SONNET
        assert all(e["model"] == (SONNET if e["purpose"] == "patch review" else NANO) for e in calls)
    usage = {}
    for model in sorted(set(e['model'] for e in calls)):
        subset = [e for e in calls if e['model']==model]
        counts = [sum(e['usage'][k] for e in subset) for k in FIELDS]
        usage[model] = dict(counts=counts,calls=len(subset),cost=sum(a*b for a,b in zip(counts,RATES[model]))/1e6)
    return dict(case=name,pair=key,seconds=row['seconds'],parent=d['orchestrator'],reviewer=d.get('patchReviewer'),
                workers=[(w['model'],w['status']) for w in d['workers']],warning=d['warning'],
                phases=Counter(e['purpose'] for e in calls),usage=usage,
                calls=len(calls),tokens=sum(sum(m['counts']) for m in usage.values()),
                cost=sum(m['cost'] for m in usage.values()),diff=next((e['approved'] for e in events if 'approved' in e),None),
                summary=row['answer'].split('```diff')[0][-480:])

if __name__ == '__main__':
    done=list(map(json.loads,OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r['case'],r['pair']) for r in done]==ORDER[:len(done)]
    with OUT.open('a') as f:
        for name,key in ORDER[len(done):]:
            r=measure(name,key)
            print(json.dumps(r),file=f,flush=True)
            print(name,key,r['seconds'],r['calls'],r['tokens'],r['cost'],bool(r['diff']),r['workers'],flush=True)
