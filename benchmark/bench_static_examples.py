"""Paired declaration checks. Fetch and parse pinned source as data only."""
import hashlib
import io
import json
import os
import re
import textwrap
from pathlib import Path
import tarfile
import time
from urllib.request import urlopen
from static_examples import Index

ROOT=Path(os.environ.get("FAN_STATIC_CACHE","/private/tmp/fan-static"))
OUT=Path("benchmark/static_examples_results.jsonl")
REPOS={
    "python-qrcode":("lincolnloop/python-qrcode","v8.2","072dc52937ccfaff68a70c93081ad333e33201159ff5aeef8a49e8d2e643ea1b","qrcode"),
    "python-dotenv":("theskumar/python-dotenv","v1.1.1","94850b99f1b4705b25abecff1471f4d82450758bf2864f12b04df940feb66cd5","src/dotenv"),
    "humanize":("python-humanize/humanize","4.12.3","815651ba828ea902cf4fc146a6ef69ac394a43934b082bf7dcda20c8c489c7ea","src/humanize"),
    "packaging":("pypa/packaging","25.0","15b6ba95eb12d8f99dcf215ea37cbea16812ef28358e8ef3d9344acb827acac1","src/packaging"),
    "tomli":("hukkin/tomli","2.2.1","3af7c4b571d1ccddaba020c558da0ce5b5e24edc830e478a903d82dc2d9013ae","src/tomli"),
}


def sources(name):
    project,tag,digest,folder=REPOS[name]
    path=ROOT/(name+".tgz")
    if path.exists():
        data=path.read_bytes()
    else:
        with urlopen(f"https://codeload.github.com/{project}/tar.gz/refs/tags/{tag}",timeout=30) as resp:
            data=resp.read()
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("Archive digest mismatch for "+name)
    if not path.exists():
        ROOT.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    package=folder.split("/")[-1]
    files={}
    docs={}
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for entry in tar:
            p=Path(entry.name.partition("/")[2])
            if entry.isfile() and str(p) in ("README.md","README.rst","docs/version.rst","docs/specifiers.rst"):
                docs[str(p)]=tar.extractfile(entry).read().decode()
            if entry.isfile() and p.parent==Path(folder) and p.suffix==".py":
                key=package if p.stem=="__init__" else package+"."+p.stem
                files[key]=tar.extractfile(entry).read().decode()
    if package not in files:
        raise ValueError(name)
    return files,docs


# Adapted from upstream usage and declarations. Each pair changes a single claim.
QR="import qrcode\nqr=qrcode.QRCode()\n"
ENV="from dotenv import load_dotenv, dotenv_values\n"
H="import humanize\n"
V="from packaging.version import Version, parse\n"
T="import tomli\n"
PAIRS={
    "python-qrcode":[
        (QR+"qr.make(fit=True)",QR+"qr.make(fits=True)"),
        (QR+"qr.add_data('abc')",QR+"qr.add_data()"),
        (QR+"qr.clear()",QR+"qr.reset_cache()"),
        ('qr --output=test.png "Some text"','qr --outfile=test.png "Some text"',"qrcode.console_scripts","qr")],
    "python-dotenv":[
        (ENV+"load_dotenv(override=True)",ENV+"load_dotenv(overwrite=True)"),
        (ENV+"dotenv_values('.env')",ENV+"dotenv_values('.env', override=True)"),
        ("dotenv list --format=json","dotenv list --format=yaml","dotenv.cli","dotenv list"),
        ("dotenv list --format=shell","dotenv list --output=shell","dotenv.cli","dotenv list")],
    "humanize":[
        (H+"humanize.naturalsize(1000,binary=True)",H+"humanize.naturalsize(1000,binaries=True)"),
        (H+"humanize.scientific(500,precision=1)",H+"humanize.scientific(500,1,2)"),
        (H+"humanize.intcomma(5000)",H+"humanize.intcomma()"),
        (H+"humanize.precisedelta(12,minimum_unit='seconds')",H+"humanize.precisedelta(12,min_unit='seconds')")],
    "packaging":[
        (V+"Version('1.0')",V+"Version('1.0',strict=True)"),
        (V+"parse('1.0a5')",V+"parse()"),
        (V+"parse('2')",V+"parse('2',version='3')"),
        ("from packaging.specifiers import SpecifierSet as S\ns=S('>=1')\ns.contains('2')",
         "from packaging.specifiers import SpecifierSet as S\ns=S('>=1')\ns.contains()")],
    "tomli":[
        (T+"tomli.loads('x=1')",T+"tomli.loads()"),
        (T+"tomli.load(f,parse_float=float)",T+"tomli.load(f,float)"),
        (T+"tomli.loads('x=1.5',parse_float=float)",T+"tomli.loads('x=1.5',parse_int=int)"),
        (T+"tomli.load(f)",T+"tomli.load(f,encoding='utf8')")],
}
OUTPUTS=[
    (H+"humanize.naturalsize(1_000_000)","1.0 MB","1.0 GB"),
    (H+"humanize.naturalsize(1_000_000,binary=True)","976.6 KiB","976.6 MiB"),
    (V+"Version('1.0').is_postrelease","False","True"),
    (V+"Version('1.0.post0').post","0","1"),
]


def scan(idx,docs):
    results=[]
    for path,text in docs.items():
        for m in re.finditer(r"(?ms)^```(python|pycon|py) *\n(.*?)^``` *$|^\.\. (code:: python|doctest::) *\n((?:[ \t]+[^\n]*\n|\n)+)",text):
            language=m[1] or m[3]
            snippet=textwrap.dedent(m[2] or m[4])
            if language in ("pycon","doctest::"):
                snippet="\n".join(line[4:] for line in snippet.splitlines() if line.startswith((">>> ","... ")))
            check=idx.check_python(snippet)
            if check["status"]=="unsupported":
                calls=idx.partial_calls(snippet)
                if calls:
                    check.update(status="partial",calls=calls)
            results.append(dict(path=path,line=text.count("\n",0,m.start())+1,**check))
    return results


def main():
    data={name:sources(name) for name in REPOS}
    rows=[]
    for run in range(2):
        start=time.perf_counter()
        indexes={name:Index(text) for name,(text,_) in data.items()}
        group=[]
        for name,pairs in PAIRS.items():
            idx=indexes[name]
            for number,(good,bad,*cli) in enumerate(pairs):
                for snippet,valid in [(good,True),(bad,False)]:
                    r=idx.check_cli(snippet,*cli) if cli else idx.check_python(snippet)
                    group.append(dict(project=name,pair=number,kind="cli" if cli else "python",
                                      text=snippet,valid=valid,**r))
        for number,(text,good,bad) in enumerate(OUTPUTS):
            name="humanize" if text.startswith(H) else "packaging"
            for expected,valid in [(good,True),(bad,False)]:
                r=indexes[name].check_python(text+"\n"+repr(expected))
                group.append(dict(project=name,pair=number,kind="output",text=text,expected=expected,valid=valid,**r))
        elapsed=time.perf_counter()-start
        print(run,round(elapsed,4),len(group))
        for row in group:
            if row["kind"]!="output" and row["status"]!=("match" if row["valid"] else "issue"):
                print(row)
        native={name:scan(idx,data[name][1]) for name,idx in indexes.items()}
        rows.append(dict(seconds=elapsed,examples=group,native=native))
    OUT.write_text("".join(json.dumps(row)+"\n" for row in rows))


if __name__=="__main__":
    main()
