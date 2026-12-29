"""Frozen follow-up set. No pilot policy should depend on these field names or particular values."""
from .spec import spec

HELD = {
    "screen": (
        "For the confirmed outdoor film on Sunday extract title (string), subtitled (boolean), "
        "and guests (ordered array of guest names, [] for none or unknown). "
        "Confirmed corrections only replace named details. Exclude hosts.",
        spec(title="string",subtitled="boolean",guests="strings"),
        [
            ("Confirmed outdoor film Sunday: Blue Sky. Subtitled yes. Guests Ana and Max. Host Lyn.","Blue Sky",True,["Ana","Max"]),
            ("Sunday outdoor film confirmed: Glow, without subtitles. Host Jan. No guests.","Glow",False,[]),
            ("Confirmed Sunday indoor film: Dusk, subtitled, guest Bea. Outdoor Sunday proposal: Peak, guest Dan.",None,None,[]),
            ("Confirmed Sunday outdoor film: East, no subtitles, guest Ben. Confirmed correction: title West.","West",False,["Ben"]),
            ("Confirmed outdoor film Sunday: Loop. Subtitles yes. Guest Eve.\nConfirmed outdoor film Sunday: Loop. Subtitles no. Guest Eve.","Loop",None,["Eve"]),
            ("Confirmed Sunday outdoor film: One Day. Subtitle decision pending. Guests Jo Li followed by Flo. Host Lee.","One Day",None,["Jo Li","Flo"]),
            ("Confirmed Sunday outdoor film: Wave, subtitled, guests Iris and June. Confirmed correction: June replaced by Mo.","Wave",True,["Iris","Mo"]),
            ("Confirmed Sunday outdoor film: Fog, subtitles yes. No guests.\nConfirmed Sunday outdoor film: Mist, subtitles yes. No guests.",None,True,[]),
            ("Confirmed Sunday outdoor film guests: Tom, Rae. Film title unavailable. No subtitles. Saturday outdoor film: Moon.",None,False,["Tom","Rae"]),
            ("Sunday outdoor film draft: Day, no subtitles, guest Sal. Confirmed Saturday outdoor film: Night, subtitles yes, guest Val.",None,None,[]),
        ]),
    "parcel": (
        "For parcel P-5 only use the latest numbered official scan, combining matching partial records of that version. "
        "Return depot_id (string with leading zeros), status (one of held, sent, lost), and mass_g "
        "(integer grams, convert kg to grams). Do not inherit values from earlier scans.",
        spec(depot_id="string",status=["held","sent","lost"],mass_g="integer"),
        [
            ("Official P-5 scan 9: 0017 held 450g. Official P-5 scan 10: 0020 sent 0.5kg.","0020","sent",500),
            ("Official P-5 scan 2 | depot 0044 | held | 0g","0044","held",0),
            ("Official P-50 scan 8 | depot 0100 | sent | 700g\nProvisional P-5 scan 9 | depot 0111 | held | 30g",None,None,None),
            ("Official P-5 scan 4: depot 0300, lost. Official P-5 scan 3: depot 0200, held, 1.2kg.","0300","lost",None),
            ("Official P-5 scan 18: depot 0011, sent, 200g. Official P-5 scan 18: depot 0011, held, 200g.","0011",None,200),
            ("Official P-5 scan 31: depot 0010, held.\nOfficial P-5 scan 31: 1.025kg.\nOfficial P-6 scan 43: lost.","0010","held",1025),
            ("Official P-5 scan 1: depot unknown, status lost, mass 1.005kg.",None,"lost",1005),
            ("Official P-5 scan 13: depot 0050 sent 550g.\nOfficial P-5 scan 13: depot 0050 sent 0.45kg.","0050","sent",None),
            ("Official P-5 scan 2: depot 0340, sent, 600g.\nOfficial P-5 scan 15: 100g only.",None,None,100),
            ("Official P-5 scan 12: depot 0078 lost 450g.\nOfficial P-5 scan 12: depot 0079 lost 450g.\nOfficial P-5 scan 11: depot 0079.",None,"lost",450),
        ]),
    "pantry": (
        "For the closed bean order B2 return supplier (string), received (integer units, multiply crates delivered "
        "by units per crate then subtract damaged units once, assume zero damage if unspecified), and "
        "paid (boolean). Ignore estimates. If a factor is unknown return null for received.",
        spec(supplier="string",received="integer",paid="boolean"),
        [
            ("Closed B2 bean order: supplier Alto, delivered 3 crates of 15 units each. Paid yes.","Alto",45,True),
            ("Closed B2 beans, supplier Fen, 5 crates delivered at 12 units per crate, 7 units damaged total. Unpaid.","Fen",53,False),
            ("Closed B20 beans: supplier Em, 2 crates of 7 delivered and paid. Estimate B2 beans supplier Ada, 1 crate of 9.",None,None,None),
            ("Closed B2 beans. Supplier Dawn. 2 crates delivered. Units per crate missing. Paid yes. Estimate assumed 10 units per crate.","Dawn",None,True),
            ("Closed B2 beans: supplier Blair, delivered 4 crates of 16 units, 2 units damaged total. Payment pending confirmation.","Blair",62,None),
            ("Closed B2 bean order. Supplier not listed. Delivered 0 crates of 15 units. Not paid.",None,0,False),
            ("Closed B2 beans by Rose. Delivered 8 crates with 9 units per crate. Damage: 2 units total. Paid. Closed B2 lentils by Gray.", "Rose",70,True),
            ("Closed B2 bean order: supplier Ty, 1 crate of 5 delivered. Paid yes.\nClosed B2 bean order: supplier Ty, 1 crate of 5 delivered. Paid no.","Ty",5,None),
            ("Closed B2 bean order: supplier Snow, 6 crates of 8 units delivered and 3 damaged units. Estimate had 12 crates. Paid no.","Snow",45,False),
            ("Closed B2 bean order: supplier Ash, delivered 2 crates of 10 units. Paid. Closed B2 bean order: supplier Oak, delivered 2 crates of 10 units. Paid.",None,20,True),
        ]),
}
