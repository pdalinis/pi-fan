"""Paid checks of the actual command path and a separate failure-retry experiment."""
import json

from batch_quotes import NANO, SONNET, FLAT, dataset, extract, grade, run
from files_only_cases import FRESH


def measure(kind, model, slots, restricted, selection=None):
    prompt, _, files, _ = dataset(kind)
    if selection is not None:
        files = {name:files[name] for name in selection}
    r = run(model, len(files), slots, files, prompt + FLAT, pattern="*.txt", files_only=restricted)
    if restricted:
        assert not r["tools"]
    print(json.dumps(dict(kind=kind, mode="flat", restricted=restricted, retry=selection is not None,
                          scores=grade(kind, r["rows"], False), **r)), flush=True)
    return r["rows"]


def study():
    for i, kind in enumerate(FRESH):
        _, keys, _, _ = dataset(kind)
        for model in ((NANO, SONNET) if i%2 == 0 else (SONNET, NANO)):
            order = [(3,False), (3,True), (1,True)]
            if (model==NANO) == bool(i%2):
                order.reverse()
            for slots, restricted in order:
                rows = measure(kind, model, slots, restricted)
                invalid = [r["file"] for r in rows if extract(r["data"], keys, False) is None]
                if restricted and slots == 3 and invalid:
                    measure(kind, SONNET if model == NANO else NANO, slots, True, invalid)


if __name__ == "__main__":
    study()
