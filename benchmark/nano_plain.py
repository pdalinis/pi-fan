"""Short prose synthesis with explicit conditions. Benchmark only."""
from nano_review import brief, execute, METHODS


def plain(source):
    source=brief(source)
    return source.replace(
        "Preserve exact literals and cite a file or function. Use at most 45 words.",
        "Answer each part in plain language including all cases and exceptions. Quote literal values exactly. "
        "Cite a file or function. Omit code snippets and line numbers. Aim for 40 words."
    ).replace(
        "Preserve exact literals and exceptions. Mark unresolved facts. No process commentary.",
        "Use plain language. Preserve names, numeric values, every disjunct and important exceptions. "
        "Omit code expressions, quotes, line numbers and process commentary. Only mark actual gaps in requested facts."
    )


METHODS["plain"]=plain
if __name__=="__main__":
    execute("plain",[("plain",case,k) for case,keys in (("proposals","AC"),("patch_review","CA"),("usage","AC")) for k in keys])
