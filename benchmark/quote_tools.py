"""Paid paired trials. Disable lookup tools only after checking attachment permissions."""
import argparse
import json
from batch_quotes import SETS, NANO, SONNET, FLAT, QUOTE, dataset, grade, run


def no_lookup(source):
    anchor = 'const tools = onActivity ? createReadOnlyTools('
    assert source.count(anchor) == 1
    return source.replace(anchor, 'const tools = onActivity && !ctx.directBatch ? createReadOnlyTools(')


def paired(kinds, mode):
    for i, kind in enumerate(kinds):
        prompt, _, files, _ = dataset(kind)
        quoted = mode == "quote"
        for model in ((SONNET, NANO) if i % 2 == 0 else (NANO, SONNET)):
            order = (False, True) if (model == NANO) != bool(i%2) else (True, False)
            for restricted in order:
                r = run(model, len(files), 3, files, prompt + (QUOTE if quoted else FLAT),
                        pattern="*.txt", transform=no_lookup if restricted else None)
                if restricted:
                    assert not r["tools"]
                print(json.dumps(dict(kind=kind, mode=mode, restricted=restricted,
                                      scores=grade(kind, r["rows"], quoted), **r)), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kinds", nargs="*", default=list(SETS))
    parser.add_argument("--mode", choices=["flat", "quote"], default="flat")
    args = parser.parse_args()
    paired(args.kinds, args.mode)
