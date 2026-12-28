"""Paced batches, one Pi process at a time. Pass --live and a UTC deadline for paid runs."""
import argparse
from datetime import datetime
from portable_cases import api,code
import signal
import time
from review_portable import batch,records
from analyze_portable import groups,summarize
from portable_outputs import outputs
from portable_fresh import fresh

def both(*styles):
    return [(p,style) for style in styles for p in ("nano","sonnet")]

def source_first():
    # Both members of all six pairs with repeated candidate errors.
    for i,valid,data in fresh():
        if int(i)//2 in {10,14,16,18,21,22}:
            diff=data.pop("diff")
            yield i,valid,dict(data,diff=diff)


def plans():
    return [
        ("source_first",source_first(),both("proof")),
        ("strict",api("plain"),[("sonnet","strict")]),
        ("brief",api("plain"),both("brief")),
        ("trace",api("plain"),both("trace")),
        ("interfaces",api("contract"),both("trace")),
        ("implementations",api("implementation"),both("trace")),
        ("combined",api("combined"),both("trace","witness")),
        ("outputs",outputs(),both("default","trace","witness")),
        ("helpers",code("context","callers","paths"),both("default","brief","trace")),
        ("fresh",fresh(),both("default","proof")),
        ("repeat",fresh(),both("proof","default")),
        ("proof",code("context","callers","paths","holdout","data","state"),both("proof")),
        ("validation",code("holdout","data","state"),both("default","brief","trace")),
    ]

def timeout(*_):
    raise TimeoutError("Trial exceeded time allowance")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("names",nargs="+")
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--until",type=datetime.fromisoformat)
    parser.add_argument("--pace",type=float,default=0)
    parser.add_argument("--seed",type=int)
    args=parser.parse_args()
    if args.live and (not args.until or not args.until.tzinfo):
        parser.error("Supply a timezone-aware --until for live trials")
    signal.signal(signal.SIGALRM,timeout)
    last=0
    def before(at):
        nonlocal last
        signal.alarm(0)
        wait=max(0,last+args.pace-time.monotonic())
        remaining=args.until.timestamp()-time.time()
        if remaining<wait+90:
            raise SystemExit("Stopping at deadline")
        if wait:
            time.sleep(wait)
        last=time.monotonic()
        signal.alarm(90)

    experiments={name:(cases,arms) for name,cases,arms in plans()}
    for name in args.names:
        cases,arms=experiments[name]
        inputs=list(cases)
        for attempt in range(3):
            try:
                seed=args.seed if args.seed is not None else {"strict":23,"repeat":311}.get(name,91)
                batch(name,inputs,arms,seed=seed,before=before,offline=not args.live)
                break
            except Exception as exc:
                signal.alarm(0)
                if attempt==2 or not args.live:
                    raise
                print("retry",name,type(exc).__name__,flush=True)
                time.sleep(15)
            finally:
                signal.alarm(0)
        for key,rows in groups(records(name)).items():
            print(name,key,summarize(rows),flush=True)

if __name__=="__main__":
    main()
