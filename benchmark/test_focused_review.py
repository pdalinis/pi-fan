from pathlib import Path
import subprocess
import unittest

from focused_review import focused, PLANNER, REVIEW
from mixed import roles


class FocusedReviewTest(unittest.TestCase):
    def setUp(self):
        self.source = focused(Path("index.js").read_text())

    def test_consistent_instructions(self):
        self.assertEqual(roles("focused"), roles("sonnet_parent"))
        self.assertIn(PLANNER, self.source)
        self.assertIn(REVIEW, self.source)
        self.assertNotIn("request: question, assignment: item.assignment", self.source)
        self.assertIn("originalAssignment: worker.task, assignment: item.assignment", self.source)
        subprocess.run(["node", "--input-type=module", "--check"], input=self.source, text=True, check=True)

    def test_followup_selection(self):
        start = self.source.index("async function reviewFindings(")
        end = self.source.index("function workerActivity(", start)
        subprocess.run(["node", "--input-type=module"], input=self.source[start:end] + """
import assert from "node:assert/strict";
function addUsage() {}
const results = [{eligible:true},{eligible:true},{eligible:true},{eligible:true},{eligible:false}];
const items = ["missing_fact","conflict","citation",undefined,"missing_fact"].map((reason, i) => ({
  worker:i+1, reason, gap:"detail", assignment:"Investigate"
}));
const ctx = {modelRegistry:{streamSimple(model, request) {
  const format = request.tools[0].parameters.properties.items.items;
  assert.ok(format.required.includes("reason"));
  assert.deepEqual(format.properties.reason.enum, ["missing_fact", "conflict"]);
  return {async *[Symbol.asyncIterator]() {}, result:async()=>({content:[
      {type:"toolCall",name:"request_followups",arguments:{items}}
  ]})};
}}};
const review = await reviewFindings(ctx, {}, "", results, [], new AbortController().signal, {});
assert.deepEqual([...review.followups.keys()], [0,1]);
""", text=True, check=True)
