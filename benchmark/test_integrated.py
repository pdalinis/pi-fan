from pathlib import Path
import subprocess
import unittest

from integrated_patch import instrument, ROUTER


class IntegratedTest(unittest.TestCase):
    def test_hook(self):
        src = instrument(Path("index.js").read_text())
        subprocess.run(["node", "--input-type=module", "--check"], input=src, text=True, check=True)
        self.assertIn("let plan = await planWorkers(", src)
        self.assertIn("if (paths.length)", src)

    def test_routes(self):
        subprocess.run(["node", "--input-type=module"], input=ROUTER + r"""
import assert from "node:assert/strict";
const opened = Array.from({length:6}, () => new Set(["patches.js"]));
const good = {first:"Overlap fails. Identical edits are skipped.", second:"Compare ranges.", source:"patches.js",gap:false};
const rows = opened.map((_, i) => ({task:"Q"+(i+1),answer:JSON.stringify(good)}));
const route = () => assembleReports(rows,opened);
assert.equal(route().reason,"direct");
assert.ok(route().body.includes(good.first));
for (const [patch,reason] of [[{gap:true},"fields or gap"],[{source:"README.md"},"source"],
  [{first:"word ".repeat(250)},"length"],[{second:good.first},"duplicate"],[{first:"lines 34-36"},"finding or citation"]]) {
  rows[0].answer=JSON.stringify({...good,...patch});
  assert.equal(route().reason,reason);
}
rows[0].answer="{";
assert.equal(route().reason,"json");
rows[0].task="Q2";
assert.equal(route().reason,"order");
""",text=True,check=True)

    def test_named_sources(self):
        from integrated_patch import SOURCES_JS, bounded
        source = Path("index.js").read_text().replace("const workerContext = { board,", "const workerContext = { workerNumber: worker.number, board,")
        src = bounded(source)
        self.assertIn("assignment: worker.task, workerNumber:", src)
        self.assertIn("required.every(p => paths.includes(p))", src)
        subprocess.run(["node", "--input-type=module", "--check"], input=src, text=True, check=True)
        subprocess.run(["node", "--input-type=module"], input=SOURCES_JS + """
import assert from "node:assert/strict";
assert.deepEqual(namedSources("Check test/patches.test.js"), ["test/patches.test.js"]);
assert.deepEqual(namedSources("Inspect README.md and package.json."), ["README.md","package.json"]);
""", text=True, check=True)
