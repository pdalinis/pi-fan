import unittest
from pathlib import Path

from analyze_batch_quotes import load, summary, verify
from batch_quotes import CHALLENGE, DEVELOPMENT, HOLDOUT, NANO, SONNET, SETS, dataset, extract, flags
from quote_scope import scoped
from quote_tools import no_lookup


class EvidenceTest(unittest.TestCase):
    def test_shape(self):
        self.assertIsNone(extract({"a":{}}, ["a"], True))
        self.assertIsNone(extract({"a":" "}, ["a"], False))
        self.assertIsNone(extract({"a":None, "extra":True}, ["a"], False))
        self.assertEqual(extract({"a":None}, ["a"], False), {"a":None})

    def test_verbatim(self):
        source = "Issued X2 at gate 11."
        def check(value, quote):
            return flags({"gate":dict(value=value, quote=quote)}, ["gate"], source)
        self.assertEqual(check(None, None), [])
        self.assertEqual(check(None, source), ["null-quote"])
        self.assertEqual(check("11", source), [])
        self.assertEqual(check("1", source), ["value"])
        self.assertEqual(check("11", "gate 11!"), ["quotation"])
        self.assertEqual(check("11", None), ["quotation"])

    def test_scope_limitations(self):
        keys = ["name"]
        source = "Signed L-310. Name Sue."
        row = {"name":dict(value="Sue",quote=source)}
        self.assertFalse(flags(row,keys,source))
        self.assertEqual(scoped(row,keys,source,["L-31"]), ["scope"])
        self.assertFalse(scoped(row,keys,source,["signed","L-310"]))
        self.assertEqual(scoped(row,keys,source,["sign"]), ["scope"])
        self.assertEqual(scoped({"name":dict(value="unknown",quote="unknown")}, keys,
                                "unknown", []), ["placeholder"])
        # A token match alone cannot decide whether a named record is eligible.
        source = "Cancelled L-31. Name Sue."
        row["name"]["quote"] = source
        self.assertFalse(scoped(row,keys,source,["L-31"]))

    def test_sources(self):
        for kind in SETS:
            _, _, files, answers = dataset(kind)
            self.assertEqual(set(files), set(answers))
            for name, fields in answers.items():
                for value in fields.values():
                    if value not in (None, "-"):
                        self.assertIn(value, files[name])

    def test_permissions(self):
        source = (Path(__file__).resolve().parents[1] / "index.js").read_text()
        limited = no_lookup(source)
        self.assertIn('if (!workerContext.activeTools.includes("read"))', limited)
        self.assertIn('onActivity && !ctx.directBatch ? createReadOnlyTools', limited)

    def test_saved_trials(self):
        runs = load()
        verify(runs)
        for group in (DEVELOPMENT, HOLDOUT, CHALLENGE):
            for model in (NANO, SONNET):
                for mode in ("flat","quote","retry","scoped"):
                    if mode == "scoped" and (model == SONNET or group == DEVELOPMENT):
                        continue
                    totals = summary(runs, group, model, mode)
                    self.assertEqual(totals["files"], sum(len(SETS[k][2]) for k in group))
                    self.assertEqual(2*totals["files"], sum(totals[key] for key in
                                     ("correct","invalid","absent","conflict","wrong","missed")))
