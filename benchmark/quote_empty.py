"""Paid paired study of the missing-value rule, using the same restricted command."""
import argparse
import json

from quote_candidates import LIST, FLAT, NANO, SONNET, dataset, run, score

KINDS = ("workshop","pass","museum")
OLD = "Use null for missing values."
NEW = ("Keep every requested field, even when all values are missing. "
       "Use null for missing values unless the request specifies another representation.")


LITERAL = ("Include every requested key. For missing values use JSON null, never the string 'null', "
           "unless a different representation is requested.")


def instruction(text):
    def transform(source):
        assert source.count(OLD) == 1
        return source.replace(OLD, text)
    return transform


def prompt_for(kind, mode):
    task, _, files, _ = dataset(kind)
    if mode == "flat":
        return task + FLAT, files
    return task.replace("For absent, unknown or unresolved conflicting values return JSON null. ", "") + LIST, files


def study(literal=False):
    for i, kind in enumerate(KINDS):
        for model in ((SONNET,NANO) if i%2 == 0 else (NANO,SONNET)):
            for mode in ("list", "flat"):
                prompt, files = prompt_for(kind, mode)
                reverse = (model == NANO) ^ (mode == "list") ^ bool(i%2)
                variants = ("revised","original") if reverse else ("original","revised")
                for variant in (("literal",) if literal else variants):
                    transform = {"original":None, "revised":instruction(NEW), "literal":instruction(LITERAL)}[variant]
                    result = run(model,len(files),3,files,prompt,pattern="*.txt",files_only=True,
                                 transform=transform)
                    assert not result["tools"]
                    print(json.dumps(dict(result, kind=kind, mode=mode, variant=variant,
                                          scores=score(kind,result["rows"],mode))), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--literal", action="store_true")
    study(parser.parse_args().literal)
