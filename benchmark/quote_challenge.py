"""Harder prose with partial scope matches and frequently repeated decoys."""
CHALLENGE = {
    "roster": ("Extract the lead and editor for the English print edition of Prism. "
               "Use only final credits. An explicit final correction amends only the specified credit.",
               ("lead", "editor"), [
        ("Final credits for Prism, English digital edition: lead Mae, editor Art.\n"
         "Final credits for Prism, French print edition: lead Tam, editor Jo.\n"
         "The English print team remains undecided. Draft Prism credits suggest lead Dee and editor Kim.", None, None),
        ("Prism English print edition — final credits name Nia as lead.\n"
         "Digital and print editions in Spanish have the same lead, Nia, with editor Fox.\n"
         "The English print editor was never announced.", "Nia", None),
        ("Final credits: Prism in English, print edition, lead Dax and editor Rio.\n"
         "Final correction for Prism's English digital edition only: substitute Eli as lead.\n"
         "Prism English print final correction: replace Rio with Kay.", "Dax", "Kay"),
        ("Final credits for Prism's English print edition list lead Jo and editor Lin.\n"
         "Final credits for Prism's English print edition list editor Fin and lead Jo.\n"
         "The first set appears twice in the minutes. No correction was issued.", "Jo", "-"),
        ("Final Prism English print credits list editor Jan.\n"
         "Final Prism English print credits list editor Jan and lead Syd.\n"
         "Final Prism English print credits list lead Sal. A draft lists Sal too.", "-", "Jan"),
        ("English print edition of Prism: an earlier draft had lead Vin and editor Ava.\n"
         "Final credits omitted both names.\nFinal English print credits of Prisms list lead Kit and editor Ola.", None, None),
        ("Prism English print edition final credits name Mara as editor.\n"
         "The English digital lead, Leo, agreed to help Prism's print team.\n"
         "Final correction for Prism English print edition names Uma as lead.", "Uma", "Mara"),
        ("Final credits for the English print edition of Prism: lead Ken, editor Vera.\n"
         "Final credits for the English print edition of Prism: lead Cam, editor Dana.\n"
         "A reader recommends Cam and Vera.", "-", "-"),
    ]),
    "pass": ("Extract the gate and zone for pass A-70 at the evening session. "
             "Only issued passes are eligible. Use the highest numeric revision of an eligible pass. "
             "Ignore previous revisions even when a field is blank.", ("gate","zone"), [
        ("Issued A-70 evening revision 9, gate Oak, zone Blue.\nIssued A-70 evening revision 10, gate Ash.\n"
         "Draft A-70 evening revision 11, zone Red.", "Ash", None),
        ("Issued A-70 morning revision 12, gate Pier, zone Plum.\nIssued A-700 evening revision 12, gate Park, zone Lime.\n"
         "Requested A-70 evening revision 12, gate Lake, zone Rust.", None, None),
        ("Issued A-70 evening revision 5, gate Rock, zone Sky.\nIssued A-70 evening revision 5, gate Elm, zone Sky.\n"
         "Issued A-70 evening revision 4, gate Rock, zone Sky.", "-", "Sky"),
        ("Issued A-70 evening revision 2, gate Bay, zone Snow.\nIssued A-70 evening revision 3, no gate or zone assigned.\n"
         "A-70 evening draft revision 4 mentions gate Bay and zone Ice.", None, None),
        ("Issued A-70 evening revision 6, gate Pool.\nIssued A-70 evening revision 6, zone Gold.\n"
         "Issued A-70 morning revision 7, gate Tree, zone Navy.", "Pool", "Gold"),
        ("Issued A-70 evening revision 8, zone Gray.\nIssued A-70 evening revision 8, zone Grey.\n"
         "Issued A-70 evening revision 7, gate Deck, zone Gray.", None, "-"),
        ("Issued A-70 evening revision 14, gate Rise, zone Ink.\nIssued A-70 evening revision 3, gate Hall, zone Rose.\n"
         "Issued A-70 evening revision 9, gate King, zone Pink.", "Rise", "Ink"),
        ("Issued A-70 evening revision 45, zone Aqua.\nIssued A-70 evening revision 44, gate Sea, zone Blue.\n"
         "Reprint of issued A-70 evening revision 44, gate Sea.", None, "Aqua"),
    ]),
    "trial": ("Extract the color and finish of sample B4 after drying in trial 3. "
              "Use only observations marked verified. Predictions and observations before drying do not count.",
              ("color","finish"), [
        ("Verified trial 3: before drying B4 was green and matte. After drying B4 was blue.\n"
         "Verified trial 3: after drying B5 had a satin finish.", "blue", None),
        ("Verified trial 3: B4 before drying was red and rough.\n"
         "Verified trial 3: B4 after drying is expected to be gray and smooth. No dried observation exists.", None, None),
        ("Verified trial 3: dry B4 color rose, finish glossy.\n"
         "Verified trial 3: after drying, B4 color pink, finish glossy.\nUnverified trial 3: dry B4 color pink.", "-", "glossy"),
        ("Verified trial 3: B4 after drying had a waxy finish.\n"
         "Verified trial 3: before drying B4 was gray.\nVerified trial 13: after drying B4 was brown.", None, "waxy"),
        ("Verified trial 3: B4 after drying was black with finish satin.\n"
         "Verified trial 3: B4 after drying was black with finish matte.\n"
         "Verified trial 3: B4 before drying was black with finish satin.", "black", "-"),
        ("Verified trial 3: after drying B4 was orange with a coarse finish.\n"
         "Unverified trial 3: after drying B4 was white with a soft finish.", "orange", "coarse"),
        ("Verified trial 3: B4 before drying was gold and shiny. After drying it was dull and tan.\n"
         "Prediction for trial 3: B4 would be red and satin after drying.", "tan", "dull"),
        ("Verified trial 3: B40 after drying was blue and smooth.\n"
         "Unverified trial 3: B4 after drying was blue and smooth.\nVerified trial 4: dry B4 was blue and smooth.", None, None),
    ]),
}
