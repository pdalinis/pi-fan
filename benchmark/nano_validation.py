"""Holdout questions on other details of the same project. Fix scoring before running."""
from nano_plain import execute
from team_board import CASES
from transfer import SETS

SETS["validation"] = [
    ("package.json","Registry","Which license and publish access are declared?"),
    ("README.md","Settings","Where do settings live by default and what is their scope across projects?"),
    ("README.md","Preview","Which command applies a reviewed patch and what does reloading do to the preview?"),
    ("patches.js","Replacements","What order are replacement ranges applied in and what happens to a file if the final text equals the original?"),
    ("patches.js","Modes","What two octal modes does combineProposals use for executable and non-executable scratch files?"),
    ("patches.js","Apply","What Git command validates the diff without writing, and under what condition does checkPatch actually apply it?")
]
# One point per fact: MIT/public, ~/.pi/agent/pi-fan/settings.sqlite/shared by profile,
# /fan-apply/reload discards, descending offsets/skip unchanged, 0755/0644,
# git apply --check/only with apply=true after validation.
CASES["validation"]=("Research pi-fan in package.json, README.md and patches.js. No edits. "
    "Use six workers in a single parallel stage, one per question. " +
    " ".join(f"{i}. {q}" for i, (_,_,q) in enumerate(SETS["validation"],1)) +
    " Give six numbered answers with file or function references. Keep the final answer under 250 words.")

if __name__=="__main__":
    execute("validation",[("plain","validation",k) for k in "ACCA"])
