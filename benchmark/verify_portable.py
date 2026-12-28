"""Check the archived campaign without Pi, compiler, source archives or provider access."""
from hashlib import sha256
from pathlib import Path

from analyze_portable_workers import load
from review_portable import ROOT,records

def totals():
    manifest=ROOT/"SHA256SUMS"
    files=set()
    for line in manifest.read_text().splitlines():
        digest,name=line.split("  ",1)
        path=Path(name)
        assert path not in files and sha256(path.read_bytes()).hexdigest()==digest,name
        files.add(path)
    assert files==set(ROOT.glob("*.jsonl"))|{ROOT.parent/"portable_workers.jsonl"}
    rows=[r for path in sorted(ROOT.glob("*.jsonl")) for r in records(path.stem)]
    workers=load()
    return dict(reviews=len(rows),research=len(workers),
                calls=sum(r["calls"] for r in rows+workers),
                tokens=sum(sum(r["counts"]) for r in rows)+sum(r["tokens"] for r in workers),
                usd=round(sum(r["cost"] for r in rows+workers),6))

if __name__=="__main__":
    print(totals())
