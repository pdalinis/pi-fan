import json
import unittest
from unittest.mock import patch
from bench_static_examples import OUT
from static_examples import Index


class StaticExamples(unittest.TestCase):
    def setUp(self):
        self.idx=Index({
            "pkg":"from .api import C, fn, dynamic\nraise RuntimeError('never import')",
            "pkg.api":"""class C:
    def __init__(self,n=0): ...
    def step(self,arg,/,*,size): ...
def fn(v,extra=None): ...
def dynamic(**kwargs): ...
""",
            "pkg.cli":"""parser.add_option("--json",action="store_true")
@cli.command()
@click.option("--kind",type=click.Choice(["one","two"]))
def show(): ...
"""
        })

    def test_no_execution(self):
        with patch("builtins.exec",side_effect=AssertionError):
            self.assertEqual(self.idx.check_python("import pkg\npkg.fn(1)")["status"],"match")
            self.assertEqual(self.idx.check_python("import pkg\npkg.fn(open('x','w'))")["status"],"unsupported")

    def test_bound_and_keyword_only(self):
        prefix="from pkg import C as Thing\nx=Thing()\n"
        self.assertEqual(self.idx.check_python(prefix+"x.step(5,size=2)")["status"],"match")
        for bad in ("x.step(5)","x.step(5,2)","x.step(arg=2,size=2)"):
            self.assertEqual(self.idx.check_python(prefix+bad)["status"],"issue")

    def test_abstain(self):
        for call in ("dynamic(whatever=1)","fn(**data)","fn(1)\n'wrong'","fn("):
            self.assertEqual(self.idx.check_python("from pkg import fn,dynamic\n"+call)["status"],"unsupported")

    def test_embedded_call(self):
        results=self.idx.partial_calls("from pkg import fn\nwith open('data') as f:\n fn(f.read(), typo=3)")
        self.assertEqual([r["status"] for r in results],["issue"])
        self.assertFalse(self.idx.partial_calls("import pkg\npkg=other\npkg.fn()"))

    def test_cli(self):
        for option,status in [("--kind=one","match"),("--kind=other","issue"),("--js","issue")]:
            self.assertEqual(self.idx.check_cli("demo show "+option,"pkg.cli","demo show")["status"],status)
        self.assertEqual(self.idx.check_cli("demo --json","pkg.cli","demo")["status"],"match")
        self.assertEqual(self.idx.check_cli("demo -- --json","pkg.cli","demo")["status"],"unsupported")

    def test_paired_records(self):
        a,b=map(json.loads,OUT.read_text().splitlines())
        self.assertEqual(a["examples"],b["examples"])
        self.assertEqual(a["native"],b["native"])
        self.assertEqual(len(a["examples"]),48)
        self.assertFalse(any(x["valid"] and x["status"]=="issue" for x in a["examples"]))
        self.assertEqual(sum(x["status"]=="issue" for x in a["examples"]),19)
        self.assertTrue(all(x["status"]=="unsupported" for x in a["examples"] if x["kind"]=="output"))
