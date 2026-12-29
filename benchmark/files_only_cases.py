"""Fresh file-only evaluation. Keys follow the convention used in batch_quotes."""
FRESH = {
    "workshop": ("Extract the bench and tutor for the afternoon ceramics workshop. "
                 "Only assigned places on the final list qualify. A final correction replaces just the named field.",
                 ("bench","tutor"), [
        ("Final list, afternoon ceramics workshop. Bench C3 assigned with tutor Irene.\nDraft had bench B4 and tutor Dan.", "C3","Irene"),
        ("Final list, morning ceramics workshop. Bench T1 and tutor Moe.\n"
         "Final list, afternoon carving workshop. Bench T9 and tutor Zed.\nNo places assigned for afternoon ceramics.", None,None),
        ("Final list assigns bench B8 and tutor Elle to the afternoon ceramics workshop.\n"
         "Final correction to afternoon ceramics workshop changes tutor to Sky.", "B8","Sky"),
        ("Final list one assigns the afternoon ceramics workshop bench A3 and tutor Mel.\n"
         "Final list two assigns the afternoon ceramics workshop bench A5 and tutor Mel. No correction is recorded.", "-","Mel"),
        ("Afternoon ceramics workshop final list assigns tutor Jo. Bench not allocated.\n"
         "Draft afternoon ceramics workshop suggested bench C5.", None,"Jo"),
        ("Final list for afternoon ceramics workshop assigns bench E3 and tutor Chris.\n"
         "Final list for afternoon ceramics workshop assigns bench E3 and tutor Cleo. Poll favors Cleo.", "E3","-"),
    ]),
    "orchard": ("Extract cultivar and weight for crate K-18 from sealed packing slips. "
                "Use only the highest numeric version among eligible slips. Include g in the weight without spaces.",
                ("cultivar","weight"), [
        ("SEALED K-18 v8 | cultivar Dawn | weight 770g\nSEALED K-18 v12 | cultivar Snow | weight 690g", "Snow","690g"),
        ("SEALED K-18 v15 | cultivar Amber\nSEALED K-18 v14 | cultivar Surf | weight 450g\n"
         "Draft K-18 v16 | weight 770g", "Amber",None),
        ("SEALED K-180 v2 | cultivar Wild | weight 740g\nOpen K-18 v1 | cultivar Jade | weight 850g", None,None),
        ("SEALED K-18 v9 | cultivar Jade | weight 550g\nSEALED K-18 v9 | cultivar Jade | weight 595g\n"
         "SEALED K-18 v3 | weight 550g", "Jade","-"),
        ("SEALED K-18 v31 | weight 230g\nSEALED K-18 v31 | cultivar Sugar\nSEALED K-81 v32 | cultivar Late | weight 995g", "Sugar","230g"),
        ("SEALED K-18 v2 | cultivar Amber | weight 180g\nSEALED K-18 v2 | cultivar Ember | weight 180g", "-","180g"),
    ]),
    "program": ("Extract the presenter and title of the Sunday guest talk. Use only published programs. "
                "Published replacements override only the field they explicitly change.", ("presenter","title"), [
        ("Published program: Sunday guest talk, presenter Amal, title Still Waters.\n"
         "Published replacement: Sunday guest talk changes title to Low Tide.", "Amal","Low Tide"),
        ("Published program: Sunday guest talk, presenter Bo, title Ocean Light.\n"
         "Published program: Sunday guest talk, presenter Ola, title Ocean Light.", "-","Ocean Light"),
        ("Published program lists the Sunday guest talk title as Bird Song. Presenter to be announced.\n"
         "Published Saturday guest talk presenter Kai.", None,"Bird Song"),
        ("Published Sunday opening talk: presenter Rom, title Far Away.\n"
         "Draft Sunday guest talk: presenter Yan, title Open Sky.", None,None),
        ("Published program: Sunday guest talk, presenter Mary, title Polar Night.\n"
         "Published program: Sunday guest talk, presenter Mary, title Summer Sun.\n"
         "Committee member suggests Polar Night.", "Mary","-"),
        ("Published program for Sunday guest talk: presenter Iris, title Deep Time.\n"
         "Proposed replacement presenter Ana is unavailable.", "Iris","Deep Time"),
    ]),
}
