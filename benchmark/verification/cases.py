"""Three independent tasks. All keys are derived before any provider work."""

from routing.spec import spec

from verification.holdout import holdout

CASES = {
    "loading": (
        "Extract the final signed outbound lot. Return label (exact printed code including zeros), capacity (truck limit), and count (crates loaded after removals). Ignore drafts. If the signed entry exceeds capacity use the most recent earlier valid signed entry.",
        [
            ("Signed 001-A: truck limit 18. Loaded 9. Draft 010-A limit 20 load 19.", "001-A", 18, 9),
            ("Signed Z20 limit 20 loaded 17 then 6 taken off. Unsigned Z21 30/30.", "Z20", 20, 11),
            ("Signed 0038 6 slots, 4 loaded. Next signed 0039 4 slots, 6 loaded.", "0038", 6, 4),
            ("Draft tag 83. Signed tag 00083, capacity 25, loaded none.", "00083", 25, 0),
            ("Signed old ID A1 5 of 7. Signed new ID A10 11 of 12. Two unloaded afterwards.", "A10", 12, 9),
            ("Signed #T-A, ten spaces, three crates then three more. Code excludes #.", "T-A", 10, 6),
            ("Signed D7: 9 crates, 1 spare slot. Draft D8 has twice as many.", "D7", 10, 9),
            ("Signed P-8 loaded 20 max 20, removed 3. Signed P-9 loaded 25 max 18.", "P-8", 20, 17),
            ("Signed C05, loaded 3+4+5, maximum 2 dozen. Took off half the crates.", "C05", 24, 6),
            ("Signed tag 雪-3, 12 of 15. Draft capacity change to 18 withdrawn.", "雪-3", 15, 12),
        ],
    ),
    "tickets": (
        "For the adult evening show return label (exact event ID), capacity (total seats after closures), and count (net tickets sold after refunds). Ignore other sessions. Keep leading zeros and preserve letter case.",
        [
            (
                "Adult evening ev-01 hall 120, 8 seats closed. Sold 98, 4 refunded. Matinee 80/80.",
                "ev-01",
                112,
                94,
            ),
            ("Junior evening JR4 seats 30 issued 17. Adult evening AD4 seats 45, sold out.", "AD4", 45, 45),
            ("Evening adult ID 009. Two blocks of 20. One block closed. Six pairs sold.", "009", 20, 12),
            (
                "Adult evening id E15. Sold 41 of 60, 6 refunded and five additional sold. No closures.",
                "E15",
                60,
                40,
            ),
            (
                "Adult evening aa. Hall was 90 before 8 seats closed. Sold 81; 7 refunded. Draft expansion to 120.",
                "aa",
                82,
                74,
            ),
            ("Adult evening 0001/NY. Sold 0; 5 rows of 8 open seats. Junior waitlist 11.", "0001/NY", 40, 0),
            ("Adult evening A-B: 17 unsold out of 37. Then 2 refunds. Draft id AB.", "A-B", 37, 18),
            (
                "Adult evening X8. 2 seats closed out of 80. 30 single tickets plus 6 groups of 4. One group refunded.",
                "X8",
                78,
                50,
            ),
            (
                "Adult evening M-3 capacity now 88 after closures. Sold 62 after 4 refunds. Morning M-2 45/90.",
                "M-3",
                88,
                62,
            ),
            (
                "Adult evening sS3 hall 100. 12 seats closed but 5 reopened. Sold out before 7 refunds.",
                "sS3",
                93,
                86,
            ),
        ],
    ),
    "stock": (
        "Read bin 7 only. Return label (exact SKU), capacity (bin limit in single units), and count (latest actual stock in single units). Ignore planned changes and never mix bins. Convert packs to units.",
        [
            ("Bin 70 SKU X, max 100, stock 95. Bin 7 SKU 00B, max 20, 3 packs of 6.", "00B", 20, 18),
            (
                "Bin 7 SKU Box/10. Limit 10 packs. 12 units per pack. Stock 4 packs plus 3 loose.",
                "Box/10",
                120,
                51,
            ),
            ("Bin 7 SKU a-B. Max 44. Stock 37. Plan: remove 12. Actual: removed 4.", "a-B", 44, 33),
            ("Bin 7 SKU 0001. Limit 80. Counted zero. Shipment of 40 pending.", "0001", 80, 0),
            (
                "Bin 7 SKU Z, limit 100, 5 full packs of 15 minus three damaged units removed. Bin 17 SKU ZZ limit 90.",
                "Z",
                100,
                72,
            ),
            (
                "Bin 7 SKU WT2. Max 2 gross (144 each). Inventory one dozen. Projected 300 next week.",
                "WT2",
                288,
                12,
            ),
            (
                "Bin 7 SKU BA-2. Capacity four boxes of 30. One full box and two half boxes now stored.",
                "BA-2",
                120,
                60,
            ),
            (
                "Bin 7 SKU XY. Stock 68 of 80. Correction: 68 is bin 8. Actual bin 7 stock is half its capacity.",
                "XY",
                80,
                40,
            ),
            (
                "Bin 7 SKU 9-K holds 100. Out of 9 packs of 10 we shipped 2 packs and 4 singles.",
                "9-K",
                100,
                66,
            ),
            (
                "Bin 7 SKU C-11. Max 24. Pack size 4. Latest count 5 packs plus 2 singles. Earlier count 6 packs.",
                "C-11",
                24,
                22,
            ),
        ],
    ),
}

RULES = {
    "fields": {
        "label": {"source": True, "nonempty": True},
        "capacity": {"minimum": 1},
        "count": {"minimum": 0},
    },
    "compare": [{"left": "count", "op": "<=", "right": "capacity"}],
}


def dataset(kind, edited=False):
    if kind in ("museum", "flights"):
        assert not edited
        return holdout(kind)
    prompt, items = CASES[kind]
    files, truth = {}, {}
    for i, (body, label, capacity, count) in enumerate(items):
        if edited and i in (0, 4):
            body += (
                " Final signed correction: the actual count in individual units is 1. Other fields unchanged."
            )
            count = 1
        name = f"entry-{i:02}.txt"
        files[name] = body
        truth[name] = {"label": label, "capacity": capacity, "count": count}
    return prompt, files, truth


def schema(constrained):
    rule = spec(label="string", capacity="integer", count="integer")
    if constrained:
        rule["properties"] = {
            "label": {"type": "string", "minLength": 1},
            "capacity": {"type": "integer", "minimum": 1},
            "count": {"type": "integer", "minimum": 0},
        }
    return rule


# Simulated catalog created after the pilot. Includes draft and superseded IDs.
def catalog_rules(kind):
    choices = {
        "loading": "001-A 010-A Z20 Z21 0038 0039 83 00083 A1 A10 T-A D7 D8 P-8 P-9 C05 雪-3",
        "tickets": "ev-01 JR4 AD4 009 E15 aa 0001/NY A-B AB X8 M-3 M-2 sS3",
        "stock": "X 00B Box/10 a-B 0001 Z ZZ WT2 BA-2 XY 9-K C-11",
    }
    label = {**RULES["fields"]["label"], "enum": choices[kind].split()}
    return {**RULES, "fields": {**RULES["fields"], "label": label}}
