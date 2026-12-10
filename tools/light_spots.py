"""His Sensitive Bnuy Areas, spot by spot (owner, 2026-12-09; METHOD §3): every spot the rules find in his eyes, ears
and peets in the other photos, decided one by one, with the reason. The rules in tools/light.py only find the
candidates; this file is where each is decided. A spot is named by its photo, its kind and a point on it (x, y in the
photo's pixels, chosen by looking at it); a decision belongs to the spot whose centre is nearest its point (within
MATCH_PX), so a spot that spreads near another is never decided by the other's entry.

Decisions:
  "not touched"  him, kept exactly as photographed (a mark, a nail, a toe, debris, a marking, skin, his eye's shine)
  "background"   not him: the background showing through a gap in his fur; left out, like his edge
  "fur"          his fur (the light step takes the light out of it)

His ears (owner, 2026-12-09: "The flesh is thinner, the fur is wispier, and that little brown spot is probably just
there for the same reason he has the little eye marks ... treat his ears with extra special care, and do everything
on a case by case basis"): his pink skin, the faint pink at its soft edge, and his ears' darker grey-brown marking
are all him, kept as photographed. Only where his outline lets the background show through is anything left out.
"""
MATCH_PX = 8

OWNER_0909 = "owner, 2026-12-09"
BLANKET = ("background", "his hair tips with the navy blanket showing between them along his outline: part "
           "background, like the spot you showed me (joined to the blanket; L* 30-50, between his fur and the blanket)")
THROUGH = ("background", "the navy blanket seen through his wispy fur under his peet (navy-blue like the blanket, "
           "his white hairs crossing over it)")
WEDGE = ("background", "a black wedge where his peet tucks in, the blanket showing through it with his white hairs "
         "crossing over it (bluish like the blanket, not warm like him)")
TOE = ("not touched", "a warm brownish crease or parting between his toes at the bottom of his peet (not navy like "
       "the blanket); caution, and the owner's 'little toe/nail marks'")
REAL_03 = ("not touched", "a real thing on his peet where it tucks in, not the background and not shade (owner, "
           "2026-12-09: 'they definitely seem like actual things on the peets, not shadows')")
MARK = ("not touched", "a real mark on his peet (warm brown, not navy like the blanket)")

# his ears
SKIN = ("not touched", "his ear's thin pink skin, seen between the wispy hairs over it (owner, 2026-12-09: 'The flesh "
        "is thinner, the fur is wispier')")
SKIN_BITS = ("not touched", "small bits of the same thin skin between the hairs over it")
SKIN_EDGE = ("not touched", "the soft edge of his ear's pink skin, where its fine hairs and the skin mix: paler pink "
             "than the skin, pinker than the ear fur around it; part of his ear, so kept")
EAR_MARKING = ("not touched", "his ears' darker grey-brown fur: a marking, like his eye marks (owner, 2026-12-09: "
               "'that little brown spot is probably just there for the same reason he has the little eye marks')")
TIP_SPOT = ("not touched", "the dark grey-brown spot near his ear's tip, well inside his outline: 'that little brown "
            "spot' (owner, 2026-12-09), a marking like his eye marks")
RIM_BAND = ("not touched", "the dark band along his ear's rim: his ears' darker grey-brown marking")
INNER_FOLD = ("not touched", "the brownish inside of his ear where it folds, beside its pale rim: a marking or its own "
              "shade, and when unsure, not touched")
OTHER_EAR = ("not touched", "the grey back of his other ear behind this one (seen up close: grey like his ear, not the "
             "brown background)")
EAR_CREASE = ("not touched", "the crease at the lower end of his ear's skin, where his ear folds: a real fold of his "
              "ear, kept")
EAR_BASE = ("not touched", "darker hairs at his ear's base: his ears' darker marking; caution")
FRINGE = ("background", "his white hair tips at his outline with the dark brown background showing between them (seen "
          "up close: the dark is the background's warm brown, joined to it): part background, like his edge")

# kind "outline gap": dark as the background next to him and joined to it through his outline (light.outline_gaps).
# kind "peet spot": a dark spot on a peet (light.dark_marks, near the peet's edges too).
# kind "eye shine": a bright piece inside his eye's shape that the eye rule left out.
SPOTS = {
    # ---- 08, from the front
    ("08", "outline gap", (288, 994)): ("background", "the navy blanket showing through a gap between the fur tufts "
                                        "where his left-of-photo peet meets his body (owner, 2026-12-09: 'you "
                                        "included a little bit of the navy blanket he is standing on next to the "
                                        "peet itself')"),
    ("08", "outline gap", (266, 966)): BLANKET,
    ("08", "outline gap", (276, 973)): BLANKET,
    ("08", "outline gap", (555, 1061)): THROUGH,
    ("08", "outline gap", (579, 1078)): BLANKET,
    ("08", "peet spot", (238, 924)): BLANKET,
    ("08", "peet spot", (243, 931)): BLANKET,
    ("08", "peet spot", (423, 1040)): THROUGH,
    ("08", "peet spot", (260, 957)): BLANKET,
    ("08", "peet spot", (267, 966)): BLANKET,
    ("08", "peet spot", (274, 968)): BLANKET,
    ("08", "peet spot", (291, 991)): ("background", "the rest of the blanket spot the owner pointed out"),
    ("08", "peet spot", (282, 1021)): BLANKET,
    ("08", "peet spot", (418, 1038)): THROUGH,
    ("08", "peet spot", (309, 1041)): ("not touched", "a faint darker crease on his pale peet, well inside it, shaped "
                                       "like the crease between two toes"),
    ("08", "peet spot", (388, 1056)): ("not touched", "a warm brownish patch on the bottom of his left-of-photo peet, "
                                       "white hairs over it: a mark on his peet, not the blanket (brown, not navy)"),
    ("08", "peet spot", (393, 1057)): ("not touched", "part of the brownish patch at (388, 1056)"),
    ("08", "peet spot", (575, 1061)): THROUGH,
    ("08", "peet spot", (605, 1103)): ("not touched", "a faint warm grey-brown spot on his right-of-photo peet: "
                                       "caution"),
    ("08", "peet spot", (666, 1109)): ("not touched", "a distinct very dark dot (perhaps a nail) on his "
                                       "right-of-photo peet"),
    ("08", "peet spot", (653, 1110)): ("not touched", "the lighter brown patch beside the dark dot at (666, 1109)"),
    ("08", "peet spot", (700, 1121)): BLANKET,
    ("08", "peet spot", (638, 1131)): TOE,
    # ---- 03, from his right side
    ("03", "outline gap", (772, 1025)): REAL_03,
    ("03", "outline gap", (736, 1043)): WEDGE,
    ("03", "outline gap", (736, 1050)): WEDGE,
    ("03", "peet spot", (740, 1040)): WEDGE,
    ("03", "peet spot", (698, 1086)): ("not touched", "a smudge on the sole of his peet: a real thing on it (owner, "
                                       "2026-12-09: 'actual hock marks/nails/maybe something like debris')"),
    ("03", "peet spot", (772, 1026)): REAL_03,                  # the same thing, found by both rules
    # ---- 07, from his left side
    ("07", "outline gap", (322, 981)): ("not touched", "one pixel of the shaded pocket where his toes are, not the "
                                        "blanket: measured, its colour is his fur's in that shade (b* +3.8; his fur "
                                        "that dark +3.8, his hair tips over the blanket +1.5); first decided "
                                        "background by eye"),
    ("07", "peet spot", (306, 930)): BLANKET,
    ("07", "peet spot", (310, 944)): BLANKET,
    ("07", "peet spot", (315, 961)): BLANKET,
    ("07", "peet spot", (318, 968)): BLANKET,
    ("07", "peet spot", (325, 982)): ("not touched", "two distinct brownish spots just inside the front edge of his "
                                      "peet, where his toes are: toe or nail marks, beside a shaded pocket (the "
                                      "pocket's darkest pixel measures as his fur in shade, not the blanket)"),
    ("07", "peet spot", (322, 1026)): TOE,
    ("07", "peet spot", (352, 1039)): TOE,
    # ---- his ears. kind "ear skin": a piece of his ear's pink skin (light.ear_skin); "ear faint pink": paler pink
    # at the skin's soft edge, pinker than his white fur but not as pink as half way to the ear fur around it;
    # "ear mark": a darker zone on his ear (light.dark_marks), skin and faint pink left out.
    ("08", "ear skin", (652.7, 240.8)): SKIN,
    ("08", "ear faint pink", (652.2, 201.1)): SKIN_EDGE,
    ("08", "ear faint pink", (668.3, 232.4)): SKIN_EDGE,
    ("08", "ear faint pink", (637.1, 252.8)): SKIN_EDGE,
    ("08", "ear faint pink", (667.1, 276.7)): ("not touched", "the faint pinkish-brown below and beside his ear's "
                                              "skin, the same thin skin seen through more of the wispy hairs"),
    ("08", "ear faint pink", (643.5, 263.0)): SKIN_EDGE,
    ("08", "ear faint pink", (646.8, 274.4)): SKIN_EDGE,
    ("08", "ear faint pink", "all"): SKIN_BITS,
    ("03", "ear skin", (582.6, 272.3)): SKIN,
    ("03", "ear skin", "all"): SKIN_BITS,
    ("03", "ear faint pink", (545.1, 238.7)): SKIN_EDGE,
    ("03", "ear faint pink", (608.6, 240.7)): SKIN_EDGE,
    ("03", "ear faint pink", (602.7, 355.1)): SKIN_EDGE,
    ("03", "ear faint pink", "all"): SKIN_BITS,
    ("03", "ear mark", (544.4, 203.1)): ("not touched", "the darker fur cupping the top of his ear's skin: his ears' "
                                         "darker grey-brown marking"),
    ("03", "ear mark", (534.6, 216.1)): ("not touched", "more of the darker fur cupping the top of his ear's skin"),
    ("03", "ear mark", (607.3, 218.8)): TIP_SPOT,
    ("03", "ear mark", (625.3, 234.6)): TIP_SPOT,
    ("03", "ear mark", (501.7, 280.0)): FRINGE,
    ("03", "ear mark", (500.3, 285.8)): FRINGE,
    ("03", "ear mark", (499.7, 298.0)): FRINGE,
    ("03", "ear mark", (503.4, 299.4)): FRINGE,
    ("03", "ear mark", (611.7, 365.4)): EAR_CREASE,
    ("03", "ear mark", (579.4, 365.4)): EAR_BASE,
    ("07", "ear skin", (613.7, 295.4)): SKIN,
    ("07", "ear skin", "all"): SKIN_BITS,
    ("07", "ear faint pink", (619.3, 254.4)): SKIN_EDGE,
    ("07", "ear faint pink", (673.2, 246.4)): ("not touched", "the narrow top end of his ear's skin, under darker fur"),
    ("07", "ear faint pink", (568.4, 365.1)): SKIN_EDGE,
    ("07", "ear faint pink", "all"): SKIN_BITS,
    ("07", "ear mark", (562.6, 369.9)): ("not touched", "dark at the base end of his ear's skin, where his ear opens: "
                                         "a real part of his ear, kept"),
    ("07", "ear mark", (589.4, 382.7)): EAR_BASE,
    ("07", "ear mark", (618.0, 401.3)): EAR_BASE,
    ("04", "ear skin", (575.8, 282.4)): SKIN,
    ("04", "ear faint pink", (561.1, 251.3)): SKIN_EDGE,
    ("04", "ear faint pink", (541.7, 305.3)): ("not touched", "grey-pink where his ear's skin meets the darker grey "
                                              "fur inside his ear: skin and marking mixed, both kept"),
    ("04", "ear faint pink", (568.0, 306.6)): SKIN_EDGE,
    ("04", "ear faint pink", "all"): SKIN_BITS,
    ("04", "ear mark", (489.7, 241.5)): OTHER_EAR,
    ("04", "ear mark", (472.8, 297.3)): OTHER_EAR,
    ("04", "ear mark", (585.7, 238.9)): ("not touched", "dark grey under his ear's upper rim: his ears' darker "
                                         "marking"),
    ("04", "ear mark", (519.6, 246.7)): EAR_MARKING,
    ("04", "ear mark", (524.1, 304.2)): EAR_MARKING,
    ("04", "ear mark", (579.7, 319.3)): EAR_CREASE,
    ("06", "ear skin", (413.5, 283.8)): SKIN,
    ("06", "ear skin", (390.8, 322.0)): ("not touched", "pink bits of his ear's skin between the hairs, running down "
                                         "towards his ear's base"),
    ("06", "ear skin", "all"): SKIN_BITS,
    ("06", "ear faint pink", (417.4, 267.9)): SKIN_EDGE,
    ("06", "ear skin", (396.9, 312.3)): ("not touched", "more pink bits of his ear's skin between the hairs, running "
                                         "down towards his ear's base"),
    ("06", "ear skin", (379.9, 338.4)): ("not touched", "the dark pinkish-brown spot at his ear's base (likely where "
                                         "his ear opens): as pink as his ear's skin and joined to it by the bits "
                                         "between the hairs; it was below the ear's box and only flagged 'darker' "
                                         "until the box was made taller"),
    ("06", "ear faint pink", "all"): SKIN_BITS,
    ("06", "ear mark", (375.5, 229.1)): INNER_FOLD,
    ("06", "ear mark", (388.0, 236.6)): INNER_FOLD,
    ("06", "ear mark", (371.7, 263.9)): INNER_FOLD,
    ("06", "ear mark", (376.3, 269.9)): INNER_FOLD,
    ("06", "ear mark", (414.7, 255.3)): ("not touched", "the darker grey-brown above his ear's skin: his ears' "
                                         "marking"),
    ("06", "ear mark", (301.2, 322.3)): ("background", "a white tuft on his head at his outline with the dark brown "
                                         "background showing between its hairs (seen up close): part background, "
                                         "like his edge"),
    ("06", "ear mark", (300.6, 347.6)): ("background", "more of the same tuft at his outline, the dark brown "
                                         "background between its hairs (seen up close)"),
    ("06", "ear mark", (373.3, 340.1)): ("not touched", "the darker rim around the pink spot at his ear's base: part "
                                         "of his ear there, kept"),
    ("06", "ear mark", (567.8, 218.9)): TIP_SPOT,
    ("06", "ear mark", (552.8, 265.6)): EAR_MARKING,
    ("06", "ear mark", (548.6, 290.0)): EAR_MARKING,
    ("06", "ear mark", (574.1, 265.5)): ("not touched", "his darker grey rim on the back of his ear, a lighter rim "
                                         "between it and the background: him, his marking"),
    ("06", "ear mark", (587.7, 315.9)): ("not touched", "darker grey at the base of the back of his ear, well inside "
                                         "his outline, a lighter band between it and the background (seen up close): "
                                         "his ears' marking"),
    ("05", "ear mark", (443.0, 173.0)): RIM_BAND,
    ("05", "ear mark", (442.7, 196.4)): RIM_BAND,
    ("05", "ear mark", (437.7, 209.5)): RIM_BAND,
    ("05", "ear mark", (456.2, 230.3)): RIM_BAND,
    ("05", "ear mark", (445.1, 249.2)): RIM_BAND,
    ("05", "ear mark", (436.6, 269.2)): RIM_BAND,
    ("05", "ear mark", (423.9, 286.2)): RIM_BAND,
    ("05", "ear mark", (420.8, 287.0)): RIM_BAND,
    ("05", "ear mark", (655.8, 200.6)): EAR_MARKING,
    ("05", "ear mark", (661.1, 246.9)): EAR_MARKING,
    # ---- 10, from underneath
    ("10", "peet spot", "all"): ("not touched", "hock, toe and nail marks on his paw soles (owner, 2026-12-09: 'they "
                                 "are part of his peets, don't smooth them out')"),
    # ---- his eyes' shine
    ("17", "eye shine", (336, 270)): ("not touched", "the shine in his right eye, joined to the fur only because that "
                                      "side is nearer the light (owner, 2026-12-09: 'That's physics for you')"),
    ("17", "eye shine", "all"): ("fur", "pale strands and pale fur at the rim of his other eye, not a glint (its glint "
                                 "is already inside his eye); stays flagged 'brighter'"),
    ("08", "eye shine", "all"): ("fur", "pale fur between his lashes along his eye's rim, not a glint"),
    ("03", "eye shine", "all"): ("fur", "pale fur in his eye's front corner and between his lashes along the lower "
                                 "rim, not a glint"),
    ("07", "eye shine", "all"): ("fur", "pale fur between his lashes along the lower rim, not a glint"),
    ("09", "eye shine", "all"): ("fur", "pale gaps between his lashes and along the rim (seen from above), not a "
                                 "glint (his glints are inside his eyes)"),
    ("04", "eye shine", "all"): ("fur", "one pale pixel at his eye's rim, not a glint"),
}


def decide(key, kind, centre):
    """The decision for the spot whose centre is (x, y) in photo pixels: (decision, why, by). The entry made for
    that very spot (its point nearest the centre, within MATCH_PX) first, else one made for every spot of that kind
    in that photo ("all"), else None. by: the entry that decided it."""
    best = None
    for (k, kd, at), d in SPOTS.items():
        if k == key and kd == kind and at != "all":
            dist = ((centre[0] - at[0]) ** 2 + (centre[1] - at[1]) ** 2) ** 0.5
            if dist <= MATCH_PX and (best is None or dist < best[0]):
                best = (dist, d, list(at))
    if best:
        return best[1][0], best[1][1], best[2]
    d = SPOTS.get((key, kind, "all"))
    return (d[0], d[1], "all") if d else None
