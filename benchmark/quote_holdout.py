"""Previously unseen tasks for the evidence study. None means absent, '-' means unresolved."""
HOLDOUT = {
    "museum": ("Extract the lender and courier for loan L-31. Only signed receipts count. "
               "Signed revisions override only the field they explicitly amend.", ("lender","courier"), [
        ("Signed receipt L-31 | lender Vale | courier Ivo\nSigned receipt L-13 | lender Clay | courier Uma", "Vale","Ivo"),
        ("Signed receipt L-31 | lender Eden | courier unassigned\nUnsigned receipt L-31 | lender Eden | courier Enzo", "Eden",None),
        ("Signed receipt L-31 | courier Ali | lender Jo\nSigned revision L-31 | lender is now Bo\nDraft revision L-31 | courier now Lyn", "Bo","Ali"),
        ("Signed receipt L-310 | lender Nori | courier Rio\nL-31 draft only | lender Vito | courier Luna", None,None),
        ("Signed receipt L-31 | courier Theo | lender Joy\nSigned receipt L-31 | lender Kim | courier Theo\nEmail suggests Kim", "-","Theo"),
        ("Signed receipt L-31 | lender Devon\nSigned receipt L-31 | courier Ann\nUnsigned L-31 note | courier Ben", "Devon","Ann"),
        ("Signed receipt L-31 | courier Kim\nSigned receipt L-31 | courier Pax\nSigned receipt L-31 | courier Pax\nSigned receipt L-32 | lender Fay", None,"-"),
        ("Signed receipt L-31 | lender not recorded | courier not recorded\nLender Dax and courier Ren appear on signed receipt L-21.", None,None),
    ]),
    "result": ("Extract the winner and score of the junior final. Only certified results count. "
               "A certified correction takes precedence for the corrected field.", ("winner","score"), [
        ("Certified junior final. Winner Otters, score 7-3.\nLive blog reports a 9-2 win for Owls.", "Otters","7-3"),
        ("Certified junior semifinal: Foxes won 4-2.\nCertified senior final: Hawks won 3-0.\nJunior final scheduled tomorrow.", None,None),
        ("Junior final, certified | winner Bees | score 2-1\nCertified junior final correction | score now 3-1\nJunior final proposal | winner Ducks", "Bees","3-1"),
        ("Certified junior final | winner Pines | score 6-1\nCertified junior final | winner Pines | score 6-2\nUnofficial summary | Pines 6-2", "Pines","-"),
        ("Certified junior final score 1-0. Winner withheld.\nThe junior final fan poll favors Cats.", None,"1-0"),
        ("Certified junior final lists Robins as winners by forfeit. No score was awarded.\nCertified senior final score 2-0.", "Robins",None),
        ("Certified junior final | winner Foxes | score 8-5\nCertified junior final | score 8-5 | winner Lynx", "-","8-5"),
        ("Prediction for junior final: Colts win 6-4.\nCertified results pending for junior final.\nCertified junior consolation game: Cubs win 2-1.", None,None),
    ]),
    "dispatch": ("Extract the shelter and driver for van V2 on Tuesday. Use only approved assignments. "
                 "An approved reassignment changes the named field only.", ("shelter","driver"), [
        ("Approved Tuesday V2 | shelter South | driver Pat\nApproved Tuesday V20 | driver Pia | shelter West", "South","Pat"),
        ("Tuesday approval pending for V2 to Pine with Les.\nApproved Monday V2 | shelter Elm | driver Ben", None,None),
        ("Approved Tuesday V2 | shelter Reed | driver Jules\nApproved Tuesday V2 reassignment | replace Jules with Perry\nSuggested shelter Ash rejected.", "Reed","Perry"),
        ("Approved Tuesday V2 | shelter East | driver Quinn\nApproved Tuesday V2 | shelter East | driver Dana\nApproved Tuesday V2 | shelter East | driver Quinn", "East","-"),
        ("Approved Tuesday V2 | driver Sal | shelter undecided\nApproved Tuesday V3 | shelter Cove | driver Sal", None,"Sal"),
        ("Approved Wednesday V2 | driver Remy | shelter Port\nApproved Tuesday V2 | shelter Oak\nTuesday V2 unofficial backup driver Remy", "Oak",None),
        ("Approved Tuesday V2 | shelter Lake | driver Bee\nApproved Tuesday V2 | shelter Glen | driver Bee", "-","Bee"),
        ("Approved Tuesday V2 | driver Geo\nApproved Tuesday V2 | shelter Edge\nTuesday V2 cancelled proposal for Cam to take over.", "Edge","Geo"),
    ]),
}
