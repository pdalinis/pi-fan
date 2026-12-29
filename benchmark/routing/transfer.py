"""New tasks for an unchanged 20% selector. No labels are available to the selector."""
from .spec import spec

TRANSFER = {
    "journal": (
        "Read published journal notices for the paper J8. Return reviewer (string), public (boolean "
        "meaning open access), and doi_suffix (string, preserve leading zeros). "
        "Use only published facts and apply published corrections to their stated field only.",
        spec(reviewer="string",public="boolean",doi_suffix="string"),
        [
            ("Published J8. Reviewer Rae. Open access. DOI suffix 007.", "Rae",True,"007"),
            ("Published J8. Reviewer withheld. Subscription only. DOI suffix A91.",None,False,"A91"),
            ("Published J81. Reviewer Max. Open access. DOI suffix T35. J8 revocation draft only.",None,None,None),
            ("Published J8 notice: reviewer Ian, DOI suffix 014, subscription only. Published correction J8: make open access.","Ian",True,"014"),
            ("Published J8 notice A: reviewer Ann, open access, DOI suffix 110. Published J8 notice B: reviewer Lee, open access, DOI suffix 110.",None,True,"110"),
            ("Published J8. Reviewer May. DOI suffix not assigned. Proposed open access plan awaits a vote.","May",None,None),
            ("Published J8: reviewer Mel, subscription only, DOI suffix 037. Published J8 correction: reviewer Moe. J9 open access.","Moe",False,"037"),
            ("Published J8 says open access, reviewer Ivy. A second published notice says J8 is subscription only, reviewer Ivy.","Ivy",None,None),
            ("Published J8, DOI suffix 006, reviewer Joe. Author requests open access.","Joe",None,"006"),
            ("J8 is pending publication, expected reviewer Bo and DOI suffix 013. Published J7 is subscription only.",None,None,None),
        ]),
    "routes": (
        "Return the approved walking route for the east loop, with trail (string), "
        "kilometers (integer total of active segments), and bridges (ordered array of bridge names, [] if none). "
        "Skip detours and cancelled segments. If no approved east loop exists return null scalars.",
        spec(trail="string",kilometers="integer",bridges="strings"),
        [
            ("Approved east loop, Fern trail. 5 km over Oak bridge then 3 km over Elm bridge.","Fern",8,["Oak","Elm"]),
            ("Approved east loop, Fawn trail. 4 km via Blue bridge. 3 km over Leaf bridge cancelled.","Fawn",4,["Blue"]),
            ("Approved west loop, Rose trail, 6 km over Low bridge. Draft east loop, Clay trail, 3 km via Dry bridge.",None,None,[]),
            ("Approved east loop: Gold trail, 5 km, no bridges. Detour 2 km over Sun bridge.","Gold",5,[]),
            ("Approved east loop: Hermit trail. 1 km across Stone bridge, 2 km across Bright bridge, 1 km across Stone bridge again.","Hermit",4,["Stone","Bright","Stone"]),
            ("Approved east loop, Berry trail, 7 km via Fox bridge. Approved west loop: Rain trail, 3 km via Tea bridge.","Berry",7,["Fox"]),
            ("Approved east loop, unnamed trail. 2 km over Gold bridge and 4 km with no bridges.",None,6,["Gold"]),
            ("Approved east loop, Ship trail. 6 km over New Port bridge, then 1 km over Ash bridge. Proposed detour via Fort bridge.","Ship",7,["New Port","Ash"]),
            ("Approved east loop: Mine trail. One segment 2 km then two separate segments of 3 km each. No bridges.","Mine",8,[]),
            ("East loop unavailable. Approved eastern spur on East trail 1 km via Pike bridge.",None,None,[]),
        ]),
    "stock": (
        "Extract checked physical stock of item W-3. Return bin (string), sellable (integer units physically "
        "present minus damaged units, zero damaged unless stated), and audited (boolean indicating an "
        "explicit completed audit). Exclude incoming units. Use the latest numbered checked count.",
        spec(bin="string",sellable="integer",audited="boolean"),
        [
            ("Checked count 1 W-3 bin Q2. Present 12, damaged 4, audit complete.","Q2",8,True),
            ("Checked count 2 W-3 bin A9. 8 incoming. 7 present. No audit performed.","A9",7,False),
            ("Checked count 9 W-3 bin C1. Present 3, audit complete. Checked count 10 W-3 bin C2. Present 2.","C2",2,None),
            ("Checked count 21 W-30 bin C4 present 12, audit complete. W-3 count pending.",None,None,None),
            ("Checked count 2 W-3 bin R6. Present 6, all damaged. Audit completed.","R6",0,True),
            ("Checked count 6 W-3 bin X2. Present 5. Checked count 6 W-3 bin X2. Present 8. Audit completed per both records.","X2",None,True),
            ("Checked W-3 count 12, bin 008. Present 0. Incoming 125. Audit not started.","008",0,False),
            ("W-3 checked count 4 records 15 physically present, 1 damaged, audit complete. Draft count 5 lists bin G3.",None,14,True),
            ("Checked W-3 count 8. Bin J4, audit incomplete, physically present 10 and damaged 2. 6 incoming.","J4",8,False),
            ("Checked W-3 count 9 lists bin F9 and completed audit. Present quantity missing. Checked W-3 count 8 had 11 units.","F9",None,True),
        ]),
    "menu": (
        "For the printed lunch menu select the main dish, returning name (string), spice (one of mild, medium, hot), "
        "and sides (string array in listed order, [] if none). Published corrections supersede only the named field.",
        spec(name="string",spice=["mild","medium","hot"],sides="strings"),
        [
            ("Printed lunch menu. Main dish Curry, spice hot, sides Rice and Beans.","Curry","hot",["Rice","Beans"]),
            ("Printed dinner menu. Main Stew, medium, side Bread. Lunch draft only: Pie with Peas.",None,None,[]),
            ("Printed lunch menu main Roast, spice mild. Sides Carrots and Corn. Published correction: remove Corn.","Roast","mild",["Carrots"]),
            ("Printed lunch menu main Roll. Sides Salad then Fries. Spice pending.","Roll",None,["Salad","Fries"]),
            ("Printed lunch menu main Tart, medium. No sides. Published correction to lunch spice: hot.","Tart","hot",[]),
            ("Printed lunch menu A: main Rice, mild, side Kale. Printed lunch menu B: main Rice, hot, side Kale.","Rice",None,["Kale"]),
            ("Printed lunch menu main Fish, sides Green Beans and Mash, spice medium. Proposed correction adds Sauce.","Fish","medium",["Green Beans","Mash"]),
            ("Printed lunch menu. Starter Salad, mild, with Bread. Main Soup, hot, no sides.","Soup","hot",[]),
            ("Printed lunch menu. Main unnamed, medium, with Peas and Carrots. Draft called it Tofu.",None,"medium",["Peas","Carrots"]),
            ("Printed lunch menu main Pasta with Kale and Bread. Spice mild. Published correction: main Gnocchi.","Gnocchi","mild",["Kale","Bread"]),
        ]),
    "ballot": (
        "Only use certified counts for motion C6. Return yes (integer affirmative votes), no (integer negative votes), "
        "and passed (boolean true if yes strictly exceeds no, null if either count is unknown). "
        "Sum distinct districts, ignore abstentions. An identical repeated district is a duplicate.",
        spec(yes="integer",no="integer",passed="boolean"),
        [
            ("Certified C6 North yes 8, no 3. South yes 2, no 9.",10,12,False),
            ("Certified C6 North yes 5, no 5, abstain 9.",5,5,False),
            ("Certified C60 yes 43, no 20. Provisional C6 yes 5, no 4.",None,None,None),
            ("Certified C6 East yes 7, no 2. Certified C6 East yes 7, no 2. Certified C6 West yes 2, no 4.",9,6,True),
            ("Certified C6 East yes 10, negative count unavailable.",10,None,None),
            ("Certified C6 A yes 0, no 1. Certified C6 B yes 2, no 0.",2,1,True),
            ("Certified C6, district D, yes 4, no 7. Certified C6 district D, yes 5, no 7.",None,7,None),
            ("Certified C6 Zone1 yes 20 no 17. Zone2 draft C6 yes 1 no 8.",20,17,True),
            ("Certified C6 West yes 18 no 16, Central yes 6 no 9, East yes 4 no 3.",28,28,False),
            ("Certified C6 North zero affirmative, zero negative. Abstentions 6.",0,0,False),
        ]),
    "gallery": (
        "From the final wall card for exhibit A5 return creator (string), decade (integer starting year "
        "of the decade, e.g. 1984 falls in 1980), and medium (one of ink, oil, chalk). "
        "Exclude preliminary notes and comments by visitors.",
        spec(creator="string",decade="integer",medium=["ink","oil","chalk"]),
        [
            ("Final wall card A5. Lyle, 1978, oil.","Lyle",1970,"oil"),
            ("Final wall card A5. By Wu, year 2000, chalk. Visitor says 1998.","Wu",2000,"chalk"),
            ("Final wall card A50: Ian, 1981, ink. Preliminary A5 notes: Jan, 1965, oil.",None,None,None),
            ("Final A5 wall card: creator unknown, 1923, oil.",None,1920,"oil"),
            ("Final wall card A5: Lio, undated, ink. Draft listed 2017.","Lio",None,"ink"),
            ("Final wall card A5 English: Bee, 1984, ink. Final wall card A5 French: Bea, 1984, ink.",None,1980,"ink"),
            ("Final wall card A5. Mara, 1999. Medium withheld. Visitor guesses chalk.","Mara",1990,None),
            ("Final wall card A5 says Sol, 1909, chalk. Another final wall card A5 says Sol, 1910, chalk.","Sol",None,"chalk"),
            ("Final wall card A5. Pat, 2020. Oil on board. Final wall card A6. Kim, 2009, ink.","Pat",2020,"oil"),
            ("Preliminary wall card for A5 gives Nash, 1859, ink. No final wall card exists.",None,None,None),
        ]),
}
