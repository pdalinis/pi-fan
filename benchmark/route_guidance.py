"""Paid prompt comparisons. The only treatment is an addition to structured batch instructions."""
import argparse
import json
from routing.cases import PILOT,HELD,dataset
from routing.live import NANO, SONNET, emit

CHECK = (" First identify which statements apply to the exact subject and version. Discard the rest before "
         "filling fields. Do not inherit missing values or resolve ties by order. Keep explicit zero and false. "
         "Check every list member and conversion against the applicable evidence.")
SHORT = (" Filter by exact subject, status and version first. Preserve zero, false and list order. "
         "Check conflicts and conversions field by field.")


def treatment(text):
    def transform(src):
        anchor = '  return instructions + (worker.file'
        assert src.count(anchor)==1
        return src.replace(anchor, '  instructions += '+json.dumps(text)+';\n'+anchor)
    return transform


def study(kinds,model):
    variants = [("check",CHECK),("control",""),("short",SHORT)]
    for i,kind in enumerate(kinds):
        for label,text in variants[i%3:]+variants[:i%3]:
            emit(kind,model,label,transform=treatment(text))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("kinds",nargs="*",default=[*PILOT,*HELD])
    p.add_argument("--sonnet",action="store_true")
    args=p.parse_args()
    study(args.kinds,SONNET if args.sonnet else NANO)
