"""Synthetic source documents and independent hand-written keys. No keys are sent to Pi."""

from .spec import spec
from .held import HELD
from .challenge import FINAL
from .transfer import TRANSFER

COMMON = (" Use only the attached document. Return exactly the named fields. "
          "Use JSON null for an unknown or conflicting scalar. Resolve fields independently. "
          "Never use position to break a tie. Copy text exactly without surrounding punctuation.")

PILOT = {
    "kiln": (
        "From the signed record for kiln K7 return batch (string, preserve leading zeros), "
        "pieces (integer), and cooled (boolean). Only the highest numeric revision counts. "
        "Do not fill omitted fields from another revision.",
        spec(batch="string", pieces="integer", cooled="boolean"),
        [
            ("Signed K7 rev 2 | batch 0009 | pieces 12 | cooled yes", "0009",12,True),
            ("Signed K7 rev 4 | batch 0010 | pieces 0 | cooled no", "0010",0,False),
            ("Signed K70 rev 8 | batch 0023 | pieces 9 | cooled yes\nDraft K7 rev 4 | batch 0045 | pieces 6 | cooled no",None,None,None),
            ("Signed K7 rev 9 | batch 0100 | pieces 11 | cooled yes\nSigned K7 rev 10 | batch 0110 | cooled no","0110",None,False),
            ("Signed K7 rev 5 | batch 0020 | pieces 8 | cooled no\nSigned K7 rev 5 | batch 0020 | pieces 9 | cooled no","0020",None,False),
            ("Signed K7 rev 7 | batch 0012 | pieces 17 | cooling state unreported","0012",17,None),
            ("Signed K7 rev 15 | pieces 22\nSigned K7 rev 15 | batch 0029 | cooled yes\nUnsigned K7 rev 16 | batch 0030 | pieces 11","0029",22,True),
            ("Signed K7 rev 11 | batch 0040 | pieces 18 | cooled yes\nSigned K7 rev 11 | batch 0040 | pieces 18 | cooled no","0040",18,None),
            ("Signed K7 rev 4 | batch absent | pieces zero | cooled false\nDraft correction to 12 pieces",None,0,False),
            ("Signed K7 rev 8 | batch 0812 | pieces 13 | cooled yes\nSigned K7 rev 2 | batch 0020 | pieces 44 | cooled no","0812",13,True),
        ]),
    "tour": (
        "For the approved noon harbor tour return guide (string), boat (one of sail, motor, row), "
        "and stops (array of strings in itinerary order, empty array if none). "
        "Explicit approved changes replace only named details.",
        spec(guide="string",boat=["sail","motor","row"],stops="strings"),
        [
            ("Approved noon harbor tour. Ana guides a motor boat via Bay and Cape.", "Ana","motor",["Bay","Cape"]),
            ("Approved noon harbor tour: guide Leo, sail boat. Nonstop.","Leo","sail",[]),
            ("Approved morning harbor tour: guide Eve, row, stops Hill and Flat. Noon harbor tour pending.",None,None,[]),
            ("Approved noon harbor tour: guide Jin, row, via Lake.\nApproved noon change: use sail instead.","Jin","sail",["Lake"]),
            ("Approved noon harbor tour: guide Kit, motor, via Isla.\nApproved noon harbor tour: guide Bea, motor, via Isla.",None,"motor",["Isla"]),
            ("Approved noon harbor tour via Low Point then Rock. Boat and guide TBD. Draft staffing: Moe on sail.",None,None,["Low Point","Rock"]),
            ("Approved noon harbor tour: guide Sam, motor, via Blue, Red and Gold. Approved change removes Red.","Sam","motor",["Blue","Gold"]),
            ("Approved noon harbor tour: guide Robin. Boat sail. Via Oak.\nApproved noon harbor tour: guide Robin. Boat row. Via Oak.","Robin",None,["Oak"]),
            ("Approved noon harbor tour: guide Jo, row. Via Hill, Port, Hill again. Keep repeated stops.","Jo","row",["Hill","Port","Hill"]),
            ("Noon harbor tour draft: guide Noah on sail, via Pier. Approved noon canal tour: guide Nell on motor, via Pier.",None,None,[]),
        ]),
    "rental": (
        "Extract the final camera rental for job M-12. Return tag (string), charge_cents (integer cents, "
        "multiply daily price by billed days and subtract any one-time credit), and returned (boolean). "
        "Do not include deposits. If days or price is missing, charge_cents is null.",
        spec(tag="string",charge_cents="integer",returned="boolean"),
        [
            ("Final M-12 camera tag 007. 3 billed days at $8.25/day. Returned yes.", "007",2475,True),
            ("Final M-12 camera tag RF. 2 billed days at $10/day. $1.50 credit. Deposit $15. Not returned.","RF",1850,False),
            ("Final M-120 camera tag B3. 1 day at $8. Returned. M-12 quote only, tag A1.",None,None,None),
            ("Final M-12 camera tag 010. Price $5.25/day. Return status missing. Quote was 2 days.","010",None,None),
            ("Final M-12 camera tag L0. 0 billed days at $7.99/day. Returned no.","L0",0,False),
            ("Final M-12 camera tag Sky. 5 billed days at $4.10/day. $0.50 credit. Return check pending.","Sky",2000,None),
            ("Final M-12 camera. Tag missing. 4 billed days at $3.33/day. Returned true. Deposit $5.",None,1332,True),
            ("Final M-12 camera tag Ray. 1 billed day. Price withheld. Returned yes. Final M-12 tripod price $3.","Ray",None,True),
            ("Final M-12 camera tag Fox. 2 billed days at $1/day. Returned yes.\nFinal M-12 camera tag Fox. 2 billed days at $1/day. Returned no.","Fox",200,None),
            ("Final M-12 camera tag 008. 7 billed days at $2.35/day. Credit $1.45 once. Deposit refunded. Item still out.","008",1500,False),
        ]),
}


def dataset(kind):
    task, schema, records = CASES[kind]
    files, truth = {}, {}
    for i, (source, *values) in enumerate(records, 1):
        name = f"doc-{i:02}.txt"
        files[name] = source
        truth[name] = dict(zip(schema["required"],values,strict=True))
    return task + COMMON, schema, files, truth


CASES = {**PILOT, **HELD, **FINAL, **TRANSFER}
# Post-hoc prompt sensitivity check. Preserve the original transfer trial and its key.
route_prompt, route_schema, route_rows = TRANSFER["routes"]
CASES["clarified"] = (
    route_prompt + " Omit the words 'trail' and 'bridge' from returned names.",
    route_schema, route_rows,
)
