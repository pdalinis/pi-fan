"""New questions for routing evaluation. One point per item in each paired comment."""
from nano_plain import execute
from nano_validation import CASES, SETS
from transfer import background

SETS["details"] = [
    ("patches.js", "Read", "What does proposalReads.readFile record for a successful read and what type does it return?"), # hash by path / Buffer
    ("patches.js", "Replacement", "What type and length does parseProposal require of oldText for replace?"), # string / nonempty
    ("patches.js", "Environment", "What happens to inherited GIT_ variables and what locale is set for Git?"), # remove / LC_ALL=C
    ("patches.js", "Output", "What encoding and maxBuffer does the Git helper use?"), # utf8 / 64 MiB
    ("patches.js", "Anchor", "For an ambiguous oldText, how far before the first match can the excerpt start and how long can it be?"), # 160 / 640
    ("patches.js", "Overlap", "What range and replacement conditions cause an overlap to be silently skipped?"), # same start and end / identical newText
]
CASES["details"] = (background("details") + " Use six workers in a single parallel stage, one per question. " +
                    " ".join(f"{i}. {q}" for i, (_, _, q) in enumerate(SETS["details"], 1)) +
                    " Give six numbered answers with file or function references. Keep the final answer under 250 words.")

if __name__ == "__main__":
    execute("details", [(p, "details", "A") for p in ("brief", "plain")])
