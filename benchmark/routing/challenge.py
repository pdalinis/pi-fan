"""Final synthetic tasks. Keys use explicit types and only values stated or derivable from each document."""
from .spec import spec

program = spec(venue="string", acts="strings", sold_out="boolean")
program["properties"]["acts"]["items"] = spec(name="string",minutes="integer")


def act(name, minutes):
    return {"name":name, "minutes":minutes}


FINAL = {
    "concert": (
        "For the announced Tuesday matinee only, return venue, sold_out (boolean), and acts "
        "(array of objects with name and minutes as integer, in performance order). Exclude breaks, "
        "cancelled acts, and announcements for other performances. Return [] if no acts.",
        program, [
            ("Announced Tuesday matinee at Hall. Sold out. Rio 10 minutes followed by Sky 15 minutes.", "Hall",[act("Rio",10),act("Sky",15)],True),
            ("Announced Tuesday evening at Dome, full, Duo 30 minutes. Draft Tuesday matinee at Hill: Rob 12 minutes.",None,[],None),
            ("Announced Tuesday matinee at Ridge. Tickets remain. Bee for 8 min, break 5 min, Echo for 12 min.","Ridge",[act("Bee",8),act("Echo",12)],False),
            ("Announced Tuesday matinee at City Loft. Sold out. Vale 9 min cancelled. Pine 21 min confirmed.","City Loft",[act("Pine",21)],True),
            ("Announced Tuesday matinee, venue pending. Solo Mo plays 6 minutes. Ticket status unknown.",None,[act("Mo",6)],None),
            ("Announced Tuesday matinee: Grove. Sold out. El opens for 5 min, Ivo 8 min, El reprises for 3 min.","Grove",[act("El",5),act("Ivo",8),act("El",3)],True),
            ("Announced Tuesday matinee at Poplar: Dew, duration not posted. Not sold out.","Poplar",[act("Dew",None)],False),
            ("Announced Wednesday matinee at Spring, sold out, Ora 9 min. Announced Tuesday matinee at Fall, Kai 12 min. Seats available.","Fall",[act("Kai",12)],False),
            ("Announced Tuesday matinee: Bell Room, sold out. Program not yet published.","Bell Room",[],True),
            ("Announced Tuesday matinee at Elm: Grey for 14 min. Announcement correction for Tuesday matinee: Grey cancelled. Tickets available.","Elm",[],False),
        ]),
    "lease": (
        "Extract the countersigned terms for equipment lease E-9. Output unit (string, preserve zeros), "
        "months (integer) and renewal (one of automatic, manual, none). Amendments require both signatures "
        "and modify only the fields mentioned. A missing renewal clause means unknown.",
        spec(unit="string",months="integer",renewal=["automatic","manual","none"]), [
            ("E-9 countersigned. Unit 0001 for 8 months, automatic renewal.","0001",8,"automatic"),
            ("E-90 countersigned unit 0088 for 36 months, manual renewal. E-9 signed only by owner: unit 0080 for 24 months.",None,None,None),
            ("E-9 countersigned unit 0090 for 12 months. No renewal permitted. Amendment signed only by renter seeks 14 months.","0090",12,"none"),
            ("Countersigned lease E-9. Unit 0210 for 9 months. Manual renewal. Both parties signed E-9 amendment setting term to 18 months.","0210",18,"manual"),
            ("E-9 countersigned for unit 0055, 3 months. No renewal clause is present. Proposed automatic renewal rejected.","0055",3,None),
            ("E-9 countersigned copy A: unit 0081, 12 months, manual renewal. E-9 countersigned copy B: unit 0082, 12 months, manual renewal.",None,12,"manual"),
            ("E-9 countersigned. Unit 1212, 12 months, automatic renewal. E-9 amendment signed by both: no renewal permitted. Older draft lists unit 2222.","1212",12,"none"),
            ("E-9 countersigned: unit 9898, one year, manual renewal. E-8 countersigned: unit 5678, 4 months.","9898",12,"manual"),
            ("E-9 countersigned copy A: unit 0022, 6 months. E-9 countersigned copy B: unit 0022, 7 months. Both say automatic renewal.","0022",None,"automatic"),
            ("E-9 agreed in principle, unit 9970, 5 months, manual renewal. Signature lines blank.",None,None,None),
        ]),
    "readings": (
        "Use only accepted measurements of sample S3 from the highest numbered run with an accepted S3 measurement. "
        "Return count (integer number of matching measurements), mean_mg (integer mean of recorded weights "
        "in milligrams, convert grams, ignore missing weights), and dry (boolean, null if not unanimous "
        "among reported dry flags). With no eligible measurements return count 0 and null for the other fields.",
        spec(count="integer",mean_mg="integer",dry="boolean"), [
            ("Accepted S3 run 2: 400mg dry yes. Accepted S3 run 2: 0.6g dry yes.",2,500,True),
            ("Accepted S30 run 8: 10mg dry yes. Rejected S3 run 4: 300mg dry no.",0,None,None),
            ("Accepted S3 run 9: 3g dry yes. Accepted S3 run 10: 500mg dry no. Rejected S3 run 11: 99mg dry yes.",1,500,False),
            ("Accepted S3 run 4: 0mg dry no. Accepted S3 run 4: 110mg dry yes.",2,55,None),
            ("Accepted S3 run 5: weight missing, dry yes. Accepted S3 run 5: 90mg, dry yes.",2,90,True),
            ("Accepted S3 run 3: 0.009g dry no. Accepted S3 run 3: 21mg dry no. Accepted S3 run 3: 30mg dry no.",3,20,False),
            ("Accepted S3 run 3: weight missing, dry unknown. Accepted S3 run 2: 600mg dry yes.",1,None,None),
            ("Accepted S3 run 6: 0.15g. Accepted S3 run 6: 0.25g dry yes. Accepted S4 run 7: 9g dry no.",2,200,True),
            ("Accepted S3 run 31: 99mg dry no. Accepted S3 run 31: 101mg dry no. Accepted S3 run 3: 0.5g dry yes.",2,100,False),
            ("Accepted S3 run 7: 0g dry yes. Rejected S3 run 7: 20mg dry no.",1,0,True),
        ]),
    "errata": (
        "For issue 14 in English return editor (string), pages (integer) and sections (ordered array of section "
        "names, [] for none). Use the printed colophon and only published errata. Apply errata to named "
        "fields only. Remove withdrawn sections.",
        spec(editor="string",pages="integer",sections="strings"), [
            ("Printed English issue 14 colophon: editor Rowan, 64 pages. Sections: News, Design, Travel.","Rowan",64,["News","Design","Travel"]),
            ("Printed English issue 14 colophon: editor Finn, 52 pages. Sections: Notes, Events. Published errata for English issue 14: withdraw Notes.","Finn",52,["Events"]),
            ("Printed French issue 14 colophon: editor Jo, 77 pages. Sections: Art. Printed English issue 140 colophon: editor Jan, 22 pages. Sections: News.",None,None,[]),
            ("Printed English issue 14 colophon: editor Noel, 99 pages, sections Sun and Sea. Proposed errata change editor to Nina. No errata published.","Noel",99,["Sun","Sea"]),
            ("Printed English issue 14 colophon: editor Val, sections Blue, Amber, Red. Published English issue 14 errata: insert Green before Red.","Val",None,["Blue","Amber","Green","Red"]),
            ("Printed English issue 14 colophon: no editor listed, 42 pages, no sections. Published issue 14 French errata name Lola.",None,42,[]),
            ("Printed English issue 14 colophon: editor Pat, 52 pages, sections One, Two. Published English issue 14 errata set 56 pages. Published English issue 14 errata set 58 pages.","Pat",None,["One","Two"]),
            ("Printed English issue 14 colophon: editor Uma, 81 pages, section Winter. Published English issue 14 errata: editor Moe, withdraw Winter.","Moe",81,[]),
            ("Draft English issue 14 colophon: editor Irma, 64 pages, section Day. Published French issue 14 errata change editor to Bo.",None,None,[]),
            ("Printed English issue 14 colophon: editor Lea, 33 pages, sections Science, Games, Arts. Published English issue 14 errata: Games now first.","Lea",33,["Games","Science","Arts"]),
        ]),
}
