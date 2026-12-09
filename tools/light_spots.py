"""His Sensitive Bnuy Areas, spot by spot (owner, 2026-12-09; METHOD §3): every spot the rules find in his eyes, ears
and peets in the other photos, decided one by one, with the reason. The rules in tools/light.py only find the
candidates; this file is where each is decided. A spot is named by its photo, its kind and a point on it (x, y in the
photo's pixels, chosen by looking at it); a decision belongs to the spot whose centre is nearest its point (within
MATCH_PX), so a spot that spreads near another is never decided by the other's entry.

Decisions:
  "not touched"  him, kept exactly as photographed (a mark, a nail, a toe, debris, a marking, skin, his eye's shine)
  "background"   not him: the background showing through a gap in his fur; left out, like his edge
  "fur"          his fur (the light step takes the light out of it)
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
