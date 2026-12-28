"""Two unseen source files with private executable checks and predeclared documentation criteria."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from review_nano_routing import measure, NANO, HOST

OUT = Path("benchmark/review_nano_cross.jsonl")
FILES = {
    "keys.py": ("tkem/cachetools/v5.5.0/src/cachetools/keys.py",
                "00e81fa22fa88a804e9c4124d75e7ff6ab341ca212ad89db715e05d21c99d729"),
    "lru.go": ("golang/groupcache/2c02b8208cf8c02a3e358cb1d9b60950647543fc/lru/lru.go",
               "09457d325209f5e45e81222c0ef5cebe33fd2cee31114dd2e0239723b7915219"),
}
TASKS = {
    "keys.py": "Export a new key factory make_key(ignore=(), *, typed=False). Snapshot the iterable of keyword names once at factory creation, treating a bare string as a single name. Return a callable accepting arbitrary args and kwargs. Omit only the named keyword arguments before delegating to typedkey when typed is true or hashkey otherwise. Keep all positional arguments and allow keyword names including typed and ignore. Do not mutate caller inputs or change existing helpers.",
    "lru.go": "Add Cache.Resize(maxEntries int) int. Reject negative limits by returning -1 without changing anything. Otherwise update MaxEntries and return the number evicted, evicting least recently used first with OnEvicted called once per eviction in order. Zero means unlimited. Preserve survivor recency and enforce the new limit on future Add calls. Handle zero-value and cleared caches.",
}
RUBRIC = {
    "keys.py": ["factory returns callable", "names snapshotted at creation", "string as one name", "keywords only", "typed vs default behavior"],
    "lru.go": ["new capacity", "eviction count", "negative returns -1 unchanged", "zero unlimited", "LRU callback order"],
}
first = [("keys.py", NANO), ("keys.py", HOST), ("lru.go", HOST), ("lru.go", NANO)]
order = first + first[::-1]


def source(name):
    path,digest = FILES[name]
    with urlopen("https://raw.githubusercontent.com/"+path,timeout=30) as response:
        data = response.read()
    assert hashlib.sha256(data).hexdigest()==digest
    return data.decode()


def main():
    rows = list(map(json.loads, OUT.read_text().splitlines())) if OUT.exists() else []
    assert [(r["case"],r["planner"]) for r in rows] == order[:len(rows)]
    if sys.argv[1:] == ["--check"]:
        from check_nano_cross import verify
        return verify(rows)
    if sys.argv[1:]:
        raise SystemExit("Use --check after inspecting patches")
    with OUT.open("a") as out:
        for name,planner in order[len(rows):]:
            r = measure(name,planner,tasks=TASKS,source=source)
            print(json.dumps(r),file=out,flush=True)
            print(name,planner,r["seconds"],r["cost"],r["routed"],bool(r["diff"]),flush=True)


if __name__=="__main__":
    sys.exit(main())
