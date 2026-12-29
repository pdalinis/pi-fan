"""Offline regression checks for the file-lookup experiment."""
from contextlib import redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from batch_lookup import ARCHIVE, case_for, jobs, score
from search_tools import prepare_search


class LookupTest(unittest.TestCase):
    def test_isolated_search_binaries(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp)/"personal"
            profile = Path(tmp)/"isolated"
            profile.mkdir()
            (source/"bin").mkdir(parents=True)
            for name in ("fd", "rg", "private"):
                binary = source/"bin"/name
                binary.write_text("placeholder")
                binary.chmod(0o700)
            (source/"auth.json").write_text("{}")
            with patch.dict(os.environ, {"PI_CODING_AGENT_DIR": str(source), "PATH": ""}):
                prepare_search(profile)
            self.assertEqual(list(profile.iterdir()), [profile/"bin"])
            self.assertEqual({p.name for p in (profile/"bin").iterdir()}, {"fd", "rg"})
            for name in ("fd", "rg"):
                self.assertEqual((profile/"bin"/name).resolve(), (source/"bin"/name).resolve())

    def test_path_precedence_and_unavailable(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home/"bin").mkdir()
            (home/"bin"/"fd").touch(mode=0o700)
            (home/"bin"/"rg").touch(mode=0o600)
            profile = home/"tmp"
            profile.mkdir()
            diagnostics = StringIO()
            with patch.dict(os.environ, {"PI_CODING_AGENT_DIR":tmp, "PATH":str(home/"bin")}), redirect_stderr(diagnostics):
                prepare_search(profile)
            self.assertFalse((profile/"bin").exists())
            self.assertIn("rg unavailable", diagnostics.getvalue())
            self.assertNotIn("fd unavailable", diagnostics.getvalue())

    def test_known_and_missing_sources(self):
        for name in ("exhibits", "venues", "parcels"):
            case, tasks = case_for(name)
            self.assertEqual(len(tasks), 3)
            absent = [k for k,(v,_,_) in case.answers.items() if v == "UNKNOWN"]
            self.assertEqual(len(absent), 1)
            for key,(value,refs,_) in case.answers.items():
                self.assertTrue(refs <= case.files.keys())
                self.assertEqual(sum(key in t for t in tasks), 1)
                if value == "UNKNOWN":
                    words = case.files[next(iter(refs))].split()
                    link, = [w.rstrip(".") for w in words if w.rstrip(".").endswith((".txt",".csv"))]
                    self.assertNotIn(link, case.files)
                else:
                    self.assertTrue(any(value in case.files[p] for p in refs))

    def test_archived_lookups(self):
        rows = list(map(json.loads, ARCHIVE.read_text().splitlines()))
        self.assertEqual([(r["case"],r["model"],r["arm"]) for r in rows], list(jobs()))
        for row in rows:
            correct, cited, linked, missing, finds, unavailable, seconds, calls, tokens, cost = score(row)
            self.assertTrue(0 <= cited <= correct <= 6)
            self.assertTrue(0 <= linked <= 2 and missing in (0, 1))
            self.assertTrue(min(seconds, calls, tokens, cost) > 0)
            self.assertEqual(unavailable, 0 if row["arm"] == "installed" else finds)
            for event in row["tools"]:
                self.assertIn(event["lookup"], (1,2,3))
                if event["unavailable"]:
                    self.assertEqual(event["method"], "find")
                    self.assertTrue(event["failed"])
