"""Separate semantic checks. Inputs are local public README excerpts or CPython functions."""

import inspect
import json
import ntpath
import posixpath
import statistics
import string
import textwrap
from pathlib import Path
from urllib.parse import unquote_plus

from routing.spec import spec

CLAIMS = {
    "ms": (
        "Negative durations work. | Passing the number 60000 without options yields the string 1 minute. | Leap seconds are supported.",
        "TFU",
    ),
    "balanced-match": (
        "Only string delimiters work. | The example with two disjoint pairs leaves the second pair in post. | The library guarantees constant memory usage.",
        "FTU",
    ),
    "shebang-command": (
        "The env node example returns env. | The API accepts a string argument. | Multiple interpreter flags are preserved verbatim.",
        "FTU",
    ),
    "path-key": (
        "It always returns uppercase PATH on Windows. | An alternative environment object can be supplied. | The default platform is process.platform.",
        "FTT",
    ),
    "p-retry": (
        "Exponential backoff is supported. | The example retries when it gets a 404. | The example sets retries to five.",
        "TFT",
    ),
    "which": (
        "Results are cached across PATH changes. | The synchronous version can return null on a miss with nothrow enabled. | A promise interface is shown.",
        "FTT",
    ),
    "get-east-asian-width": (
        "The example reports width 2 for 字. | The example classifies 字 as narrow. | Unicode data is described as updated yearly.",
        "TFT",
    ),
    "isexe": (
        "On Windows it tests PATHEXT. | It always raises on missing files even with ignoreErrors enabled. | A synchronous version exists.",
        "TFT",
    ),
    "brace-expansion": (
        "The descending 2..0 example omits zero. | Duplicate strings are possible. | A numeric step of two is illustrated.",
        "FTT",
    ),
    "partial-json": (
        "A Python implementation is mentioned. | Only CommonJS is built. | The JavaScript implementation needs native compiled code.",
        "TFF",
    ),
    "extend": (
        "This is a port of a jQuery method. | The native Object.assign alternative offers the same deep copy option. | Some native implementations may deviate from the specification.",
        "TFT",
    ),
    "cross-spawn": (
        "Node 7 users are advised to install version 6. | Only asynchronous spawn is addressed. | The Windows limitations described include paths with spaces.",
        "TFT",
    ),
}
OPTIONS = ["supported", "contradicted", "unknown"]
TASKS = {
    "claims": (
        "Assess claims a, b and c independently against the README excerpt. Return supported if the excerpt entails a claim, contradicted if it rules it out, or unknown if neither. Base this only on the excerpt. Treat example outputs as evidence.",
        spec(**{k: OPTIONS for k in "abc"}),
    ),
    "calls": (
        "Read the CPython implementation and trace three calls without running code. For each of a, b and c return the exact Python str(result) as a JSON string. For string results return just the content, preserving whitespace. For tuples use Python tuple formatting. Assume the standard library is imported.",
        spec(a="string", b="string", c="string"),
    ),
}


def claims():
    root = Path.home() / ".local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules"
    for name, (questions, labels) in CLAIMS.items():
        package = root / name
        meta = json.loads((package / "package.json").read_text())
        doc = (package / "README.md").read_text()[:3000]
        source = "\n".join(k + ": " + q for k, q in zip("abc", questions.split(" | "), strict=True))
        gold = {k: OPTIONS["TFU".index(label)] for k, label in zip("abc", labels, strict=True)}
        yield "claims", name + "@" + meta["version"], source + "\nREADME excerpt\n" + doc, gold


def calls():
    # Evaluate only these fixed, pure library calls. No expressions from files or models are executed.
    cases = [
        (string.capwords, [("  tWo   WORDS ",), ("hELLo--wORLd", "-"), ("a b:c D", ":")]),
        (textwrap.dedent, [("  A\n    B\n  C",), ("\tA\n  B",), ("    an\n  \n    end\n",)]),
        (textwrap.indent, [("a\n\nb", "*"), (" \n a\n", "++"), ("x\ny\n", "> ")]),
        (posixpath.split, [("///a//b",), ("a/b///",), ("///",)]),
        (posixpath.join, [("a", "/b", "c"), ("a/", "b", ""), ("//a", "../b")]),
        (posixpath.commonprefix, [(["a/b", "a/bb"],), (["aa", "ab", "ac"],), (["/alpha", "/alps"],)]),
        (ntpath.normcase, [("Ab/C",), ("C:/Temp/mIx.Txt",), ("//SRV/Foo/",)]),
        (statistics.median, [([1, 5, 9, 6],), ([3, 3, 4, 4, 9],), ([-1, 1],)]),
        (statistics.median_low, [([1, 5, 9, 6],), ([8, 3, 7, 7],), ([-2, 8, 0, -1],)]),
        (statistics.median_high, [([1, 5, 9, 6],), ([8, 3, 7, 7],), ([-2, 8, 0, -1],)]),
        (statistics.mode, [("bbcca",), ([8, 2, 2, 8],), ([4, 3, 2],)]),
        (unquote_plus, [("a+b%2Bc",), ("%2520+%2F",), ("++%20+",)]),
    ]
    for fn, args in cases:
        source = textwrap.dedent(inspect.getsource(fn))
        if fn in (posixpath.split, posixpath.join):
            source += "\nFor str paths _get_sep returns '/'.\n"
        gold = {}
        for k, params in zip("abc", args, strict=True):
            source += f"\n{k}: {fn.__name__}({', '.join(map(repr, params))})"
            gold[k] = str(fn(*params))
        yield "calls", fn.__module__ + "." + fn.__name__, source, gold
