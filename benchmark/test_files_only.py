from pathlib import Path
import unittest

from analyze_files_only import group, read, validate
from batch_quotes import dataset
from files_only_cases import FRESH


class FilesOnlyTest(unittest.TestCase):
    def test_cases(self):
        for kind in FRESH:
            _, keys, files, answers = dataset(kind)
            self.assertEqual(len(keys), 2)
            self.assertEqual(len(files), 6)
            for name, fields in answers.items():
                for v in fields.values():
                    if v not in (None, "-"):
                        self.assertIn(v, files[name])

    def test_archive(self):
        for name, size, groups in (("quote_tools",32,8),("files_only",18,6)):
            with self.subTest(name=name):
                records = read(Path(__file__).with_name(name+".jsonl"))
                validate(records, name=="files_only")
                totals = list(group(name,records))
                self.assertEqual(len(totals),groups)
                for _, stats in totals:
                    self.assertEqual(stats["files"],size)
                    self.assertEqual(2*size,sum(stats[k] for k in
                                     ("correct","invalid","absent","conflict","wrong","missed")))
