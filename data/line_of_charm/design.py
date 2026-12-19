"""Line of Charm: an original 18 holes, designed for the game (made up; no real place).

The name is Max Behr's: the direct line to the hole is the line of instinct, and a good hole
breaks it up into a line of charm, a provocative path that saves strokes for the player who
dares to skirt the trouble. Every hole here asks that question in a different way, after the
holes and writers it borrows from (docs/courses/line_of_charm.md has the reading behind it).

Conventions (local metres, x east, y north; the world's south-west corner is 0, 0):
  line      Blue tee centre -> bends -> green centre. Stations `s` run along it from the Blue tee.
  off       lateral offset from the line, + = right of the direction of play.
  green     `u` along the final approach (+ = towards the back), `v` (+ = right); angles are
            clockwise from the approach direction (compass sense). `axis` is the long axis.
  tilt      (direction, %): the direction the green falls towards, 0 = back, 90 = right,
            180 = front, 270 = left.
  bunkers   (s, off, length, width, rot) on the hole, or ("g", u, v, length, width, rot) by the green.
  sand=waste areas play as waste sand (general area): ("waste", s0, s1, off0, off1) on the hole.
Elevations are absolute metres (the lake is at 40 m).
"""

WORLD = (1600, 1480)
CLUBHOUSE = {"at": (918, 712), "size": (34, 20), "rot": -15}
BOUNDARY = [(118, 70), (330, 50), (560, 64), (800, 44), (1040, 60), (1300, 52), (1528, 80), (1548, 330),
            (1536, 560), (1556, 800), (1534, 1060), (1540, 1300), (1500, 1430), (1230, 1446), (980, 1430),
            (760, 1450), (520, 1432), (300, 1446), (128, 1410), (96, 1160), (112, 900), (86, 640), (104, 380)]

# the barranca: a creek down the west side, behind the 11th green, under the 12th, along the
# inside of the 13th and across the front of its green, out at the south boundary
CREEK = [(150, 1500), (175, 1420), (195, 1230), (185, 1050), (212, 880), (252, 720), (300, 600),
         (290, 540), (240, 485), (222, 410), (240, 352), (300, 292), (420, 266), (560, 250),
         (648, 232), (684, 186), (696, 128), (716, 60), (730, -20)]
# the lake (south-east lowland): a north bay for the 18th's Cape, an east shore the 17th hugs,
# a south-east lobe the 16th plays over
LAKE = [(1122, 335), (1110, 380), (1118, 418), (1108, 460), (1120, 505), (1140, 540), (1165, 568),
        (1190, 595), (1204, 622), (1198, 648), (1180, 664), (1166, 678), (1170, 690), (1186, 692),
        (1206, 698), (1228, 708), (1250, 718), (1272, 730), (1290, 740), (1304, 746),
        (1312, 734), (1306, 708), (1298, 680), (1300, 648), (1314, 618), (1342, 596), (1372, 584),
        (1398, 560), (1414, 528), (1420, 490), (1412, 452), (1418, 420), (1404, 392), (1392, 370),
        (1398, 346), (1420, 338), (1444, 326), (1460, 300), (1462, 270), (1448, 248), (1424, 244),
        (1404, 256), (1378, 274), (1346, 284), (1310, 280), (1272, 290), (1236, 284), (1198, 292),
        (1160, 300), (1136, 316)]

# sandy blowouts between the holes (centre x, y, length, width, bearing): native sand, played
# as waste sand, kept 14 m off fairways, tees and greens by the generator
BLOWOUTS = [(620, 1060, 90, 40, 70), (760, 1240, 70, 34, 100), (980, 1210, 60, 30, 20),
            (1180, 1120, 80, 36, 140), (1330, 1210, 60, 28, 30), (1320, 1010, 70, 30, 110),
            (1140, 780, 60, 26, 80), (420, 1110, 60, 28, 160), (380, 640, 50, 24, 40),
            (520, 560, 70, 30, 110), (700, 330, 60, 26, 80), (980, 470, 70, 28, 20),
            (560, 120, 50, 22, 80), (1180, 190, 50, 22, 100)]

# landform: (x, y, elevation m) control points for a smooth surface, then the creek's valley,
# heath dunes and the holes' shaping on top (make_line_of_charm.py)
LAND = [
    (918, 712, 58.5), (860, 640, 56.0), (980, 760, 58.0),           # the clubhouse knoll
    (700, 780, 53.0), (560, 830, 49.5), (420, 880, 48.0),           # down the 1st to the barranca
    (300, 980, 48.5), (300, 1150, 51.0), (260, 1300, 53.0),         # up the barranca
    (480, 1250, 56.0), (700, 1160, 57.5), (880, 1090, 57.0),        # the heath edge (3, 4)
    (1060, 1360, 61.0), (1200, 1250, 61.5), (1320, 1340, 60.5),     # the high heath (5, 6, 7)
    (1450, 1200, 59.5), (1440, 980, 56.0), (1420, 840, 54.0),       # down the 7th
    (1220, 920, 56.5), (1050, 960, 57.5), (1020, 1020, 60.5),       # the 8th, the 9th tee
    (760, 540, 51.0), (620, 440, 48.0), (470, 400, 47.0),           # down the 10th, the 11th
    (300, 440, 46.5), (240, 300, 45.5), (420, 140, 44.5),           # the 12th, the 13th
    (600, 180, 44.0), (760, 200, 44.0), (950, 250, 43.5),           # the 13th, the 14th
    (1080, 300, 42.5), (1260, 140, 43.5), (1460, 170, 44.0),        # the 15th
    (1470, 420, 44.5), (1460, 600, 47.0), (1400, 720, 49.0),        # the 16th, up the 17th
    (1150, 700, 45.5), (1215, 745, 46.5), (1120, 735, 48.5),        # the 18th: low ground round the bay
    (1095, 703, 49.8), (1062, 681, 51.2), (1030, 656, 52.8),        # and steadily up to the clubhouse
    (984, 625, 54.3),
    (1200, 760, 50.5), (1060, 680, 54.5),                           # up the 18th
    (120, 700, 50.0), (130, 1400, 55.0), (800, 1440, 60.0), (1540, 1430, 58.0),
    (1560, 700, 50.0), (1550, 60, 44.0), (800, 40, 43.0), (100, 50, 45.0), (600, 1000, 55.0),
    (900, 900, 57.0), (1200, 1100, 59.5), (300, 760, 49.0), (1250, 450, 41.0),
]

YD = 0.9144
TEE_SETS = ["Blue", "White", "Red"]


def H(**k):
    return k


HOLES = {
    1: H(par=4, si=7, name="Handshake",
         idea="MacKenzie's one-bunker hole. A wide, downhill opener whose only bunker is cut into the "
              "front right of a green angled from front left to back right: drive down the left, by the "
              "pines, and the green opens along its length; drive safely right and the approach must "
              "carry the bunker to the shallow side.",
         after="Alister MacKenzie, Golf Architecture (1920): 'the value of one bunker'",
         line=[(880, 710), (700, 770), (530, 820)],
         tees={"Blue": (0, 0), "White": (22, 0), "Red": (78, 2)},
         fairway=[(68, 22, 22), (120, 27, 26), (190, 32, 29), (260, 31, 28), (320, 22, 19), (352, 15, 13)],
         green=dict(len=34, wid=22, axis=35, tilt=(180, 2.0), surround="open-left", z=50.0),
         bunkers=[("g", -13, 12, 26, 12, 30)],
         trees_left=True),
    2: H(par=5, si=9, name="Cardinal",
         idea="A double dogleg right up the barranca. The tee shot can cut the corner over a sandy waste "
              "on the inside of the first bend (the barranca waits on the outside); the second must choose "
              "a side of a cross-bunker on the second bend; the green is long and tilted towards the creek, "
              "best found from the left. Reachable in two only from the waste side of the first corner.",
         after="Prestwick's 3rd (Cardinal) and C.B. Macdonald's version of it",
         line=[(510, 845), (345, 910), (255, 1060), (275, 1185)],
         tees={"Blue": (0, 0), "White": (32, 0), "Red": (92, 0)},
         fairway=[(80, 22, 26), (150, 26, 30), (230, 28, 26), (290, 26, 24), (350, 22, 24), (420, 18, 20), (462, 14, 15)],
         waste=[("waste", 120, 215, 26, 62)],
         green=dict(len=40, wid=17, axis=-28, tilt=(240, 1.8), surround="falls-left", z=52.0),
         bunkers=[(330, 6, 12, 9, 10), (342, 16, 10, 8, -20), (322, -6, 9, 6, 30),
                  ("g", -12, 12, 18, 9, -25), ("g", 18, 9, 14, 8, 10)]),
    3: H(par=3, si=15, name="Redan",
         idea="North Berwick's Redan: the green is set at 45 degrees to the shot, from front right to back "
              "left, and falls away to the back left, with a deep bunker under its front left. A shot flown "
              "to the middle runs off the back; the clever one lands short, on the front right or the bank "
              "beside it, and runs on along the green.",
         after="North Berwick's 15th; the 4th at the National Golf Links",
         line=[(310, 1225), (460, 1250)],
         tees={"Blue": (0, 0), "White": (12, 0), "Red": (30, 6)},
         fairway=[],
         apron=[(-17, 10, 28, 17, -45)],
         green=dict(len=44, wid=17, axis=-45, tilt=(315, 2.4), surround="redan", z=55.5),
         bunkers=[("g", -7, -11, 36, 9, -45), ("g", 21, -11, 13, 6, -40)]),
    4: H(par=4, si=1, name="The Nose",
         idea="A Principal's Nose: two pot bunkers on a mound split the fairway at the drive. Left is wide "
              "and safe; right, between the nose and the waste, is narrow. The green is angled to open from "
              "the right and a bunker guards its front left, so the narrow side is the line of charm.",
         after="the 16th at St Andrews (the Principal's Nose); centreline hazards of the Golden Age",
         line=[(490, 1225), (705, 1150), (870, 1080)],
         tees={"Blue": (0, 0), "White": (30, 0), "Red": (88, 0)},
         fairway=[(90, 24, 22), (170, 34, 26), (245, 36, 30), (300, 30, 26), (360, 20, 18), (390, 15, 13)],
         waste=[("waste", 150, 300, 34, 62)],
         green=dict(len=36, wid=19, axis=-40, tilt=(180, 1.6), surround="open-right", z=57.5),
         bunkers=[(245, -3, 12, 8, 0), (245, 9, 12, 8, 0),
                  ("g", -9, -13, 26, 10, -40), ("g", 17, 9, 13, 6, 0)],
         nose=(245, 3)),
    5: H(par=4, si=13, name="Sahara",
         idea="A short par 4 with a heroic carry. A sandy blowout fills the direct line from the tee; carry "
              "it and the ball runs on to within a pitch of a small, crowned green; go round it on the "
              "fairway to the right and the approach is a full shot, not a pitch. MacKenzie's rule: a heroic carry, "
              "with a way round it.",
         after="Royal St George's 4th (Sahara); MacKenzie's 8th principle",
         line=[(905, 1110), (1060, 1370)],
         tees={"Blue": (0, 0), "White": (24, 0), "Red": (60, 16)},
         fairway=[(205, 24, 24), (240, 22, 22), (272, 17, 17), (286, 12, 12)],
         extra_fairway=[(105, 225, 30, 16)],   # the way round: (s0, s1, centre off, half width)
         waste=[("waste", 92, 202, -30, 16)],
         green=dict(len=26, wid=18, axis=10, tilt=(135, 1.4), surround="crowned", z=61.0),
         bunkers=[("g", 13, -11, 10, 6, 30)]),
    6: H(par=3, si=11, name="Long",
         idea="A long one-shotter that leaves the ground open: no sand in front, a swale across the "
              "approach to stop a weak running shot, a big two-tier green, bunkers on the right and "
              "pines on the left. MacKenzie wanted brassie shots as well as pitches.",
         after="the long par 3s at Merion and Shinnecock; MacKenzie's 9th principle",
         line=[(1100, 1385), (1300, 1335)],
         tees={"Blue": (0, 0), "White": (18, 0), "Red": (48, 0)},
         fairway=[(132, 14, 16), (160, 16, 18), (184, 18, 19)],
         green=dict(len=44, wid=25, axis=0, tilt=(180, 1.5), surround="open", z=60.0),
         bunkers=[("g", -6, 17, 21, 9, 10), ("g", 13, 16, 16, 8, -10)],
         swale=(158, 0.8)),
    7: H(par=5, si=5, name="Hell's Half Acre",
         idea="A three-shotter crossed by a band of sand and scrub at the second shot. From a good drive "
              "the carry over it is about 140 yards (Pine Valley never asks for more than 165 from the "
              "fairway); a poor drive leaves a longer carry or a lay-up short of the sand. The green "
              "sits up on a small plateau.",
         after="Pine Valley's 7th (Hell's Half Acre); Pine Valley never asks a carry over 165 yards",
         line=[(1340, 1370), (1460, 1170), (1430, 860)],
         tees={"Blue": (0, 0), "White": (36, 0), "Red": (104, 0)},
         fairway=[(80, 24, 24), (160, 30, 28), (240, 30, 28), (282, 28, 26),
                  (378, 26, 24), (440, 26, 24), (500, 20, 18), (528, 13, 12)],
         waste=[("waste", 298, 374, -62, 56)],
         green=dict(len=28, wid=19, axis=0, tilt=(180, 1.8), surround="plateau", z=55.5),
         bunkers=[("g", -13, -11, 16, 8, 30), ("g", 1, 14, 14, 6, 0), (468, -22, 13, 8, 15)]),
    8: H(par=4, si=3, name="Sand Cape",
         idea="A dogleg left whose inside corner is a diagonal chain of bunkers: the more of it you carry, "
              "the shorter the approach. Bite off as much as you dare; bail out right and play a long iron "
              "to a big green that is open in front for a running shot.",
         after="the Cape idea (C.B. Macdonald) made with sand; MacKenzie's ideal two-shotter",
         line=[(1425, 815), (1225, 930), (1050, 960)],
         tees={"Blue": (0, 0), "White": (34, 0), "Red": (90, 0)},
         fairway=[(90, 22, 26), (170, 22, 30), (240, 30, 32), (300, 30, 26), (360, 22, 20), (392, 16, 15)],
         green=dict(len=40, wid=26, axis=0, tilt=(180, 1.6), surround="open", z=57.0),
         bunkers=[(138, -37, 21, 12, -35), (160, -30, 21, 12, -35), (182, -23, 20, 10, -35), (203, -16, 18, 10, -35),
                  ("g", 0, 17, 18, 9, 0), ("g", 19, -9, 13, 8, 20)]),
    9: H(par=4, si=17, name="Charm",
         idea="A short par 4 the long hitter can drive, after Riviera's 10th: a narrow green angled away "
              "from the tee, a big bunker short right of it on the direct line, and a crescent bunker in "
              "the middle of the fairway that looks like the target and isn't. The best place to lay up "
              "is well left, from where the green runs straight away from you.",
         after="George C. Thomas's 10th at Riviera",
         line=[(1020, 1020), (950, 770)],
         tees={"Blue": (0, 0), "White": (16, 0), "Red": (52, 0)},
         fairway=[(96, 20, 12), (140, 46, 10), (180, 58, 8), (214, 48, 4)],
         green=dict(len=36, wid=12.5, axis=35, tilt=(135, 1.8), surround="open-left", z=57.0),
         bunkers=[(186, -16, 21, 10, 75), ("g", -16, 9, 29, 12, 35), ("g", 21, 3, 10, 6, 0)]),
    10: H(par=4, si=8, name="Lone Oak",
          idea="Downhill from the clubhouse, a dogleg right round one big oak on the inside of the corner. "
               "The line of charm is over the oak's shoulder; the safe line is left. The green is an Eden: "
               "wide, shallow, falling from back to front, guarded by a deep bunker front left and one behind.",
          after="the 11th (Eden) at St Andrews; well-placed trees, as on Pebble Beach's 18th",
          line=[(905, 655), (755, 520), (610, 450)],
          tees={"Blue": (0, 0), "White": (24, 0), "Red": (74, -6)},
          fairway=[(80, 24, 22), (160, 30, 22), (230, 30, 26), (300, 22, 22), (348, 14, 15)],
          green=dict(len=22, wid=40, axis=0, tilt=(180, 2.6), surround="open", z=48.5),
          bunkers=[("g", -9, -13, 18, 9, 0), ("g", 14, 6, 16, 6, 0)],
          oak=(205, 30, 20.0, 9.0)),
    11: H(par=4, si=6, name="Road",
          idea="St Andrews' Road Hole: a dogleg right with trouble all down the right (a sandy waste, and "
               "the barranca behind the green). The green runs from front right to back left behind a "
               "deep pot bunker: drive close to the trouble and the approach runs along the green; play "
               "away from it and you come in over the bunker to the green's narrowest part.",
          after="the 17th at St Andrews; the 7th at the National Golf Links ('St Andrews')",
          line=[(650, 400), (450, 395), (270, 450)],
          tees={"Blue": (0, 0), "White": (26, 0), "Red": (84, 0)},
          fairway=[(88, 24, 22), (160, 28, 22), (240, 30, 24), (310, 22, 20), (360, 15, 14)],
          waste=[("waste", 118, 262, 26, 54)],
          green=dict(len=40, wid=15, axis=-40, tilt=(180, 1.2), surround="falls-back", z=47.0),
          bunkers=[("g", -6, -5, 9, 8, -40), ("g", 10, -14, 12, 6, -40)]),
    12: H(par=3, si=18, name="Short",
          idea="Macdonald's Short: a little green over the barranca, ringed by bunkers. Only a wedge, "
               "but the target is small and every miss is sand.",
          after="Royal West Norfolk's 4th; the Short holes of Macdonald and Raynor; Merion's 13th",
          line=[(255, 420), (235, 300)],
          tees={"Blue": (0, 0), "White": (10, 0), "Red": (24, 0)},
          fairway=[],
          green=dict(len=24, wid=19, axis=0, tilt=(180, 2.0), surround="open", z=46.0, bumps=2),
          bunkers=[("g", -10, -10, 12, 6, -35), ("g", -10, 10, 12, 6, 35), ("g", 1, -14, 13, 6, 0),
                   ("g", 4, 13, 13, 6, 0), ("g", 14, 0, 16, 6, 90)]),
    13: H(par=5, si=10, name="The Creek",
          idea="A par 5 that two excellent shots can reach, after Augusta's 13th: a dogleg left with the "
               "barranca along the inside and across the front of the green. Go for it over the water, or "
               "lay up right of the creek and pitch across it. Bobby Jones: even the par 5s should be "
               "reachable by two excellent shots.",
          after="Augusta National's 13th and 15th (MacKenzie and Bobby Jones)",
          line=[(290, 220), (400, 120), (720, 180)],
          tees={"Blue": (0, 0), "White": (30, 0), "Red": (100, 0)},
          fairway=[(80, 22, 24), (150, 28, 28), (220, 26, 26), (300, 26, 24), (380, 22, 24), (418, 18, 22)],
          extra_fairway=[(400, 456, 30, 17)],
          green=dict(len=32, wid=24, axis=20, tilt=(225, 1.8), surround="falls-front", z=44.5),
          bunkers=[(170, -28, 23, 12, 40), (152, -40, 16, 9, 30), ("g", 14, 12, 16, 8, 0)]),
    14: H(par=4, si=14, name="Punchbowl",
          idea="A drive along a hogsback: a fairway that falls away on both sides, so only the middle "
               "keeps the ball up. The green lies in a bowl that gathers shots to it, with the lake beyond "
               "the rim. Bunkers few; the ground does the work.",
          after="the 9th at Hoylake and the 3rd at Royal Cinque Ports (Punchbowl); the hogsback holes",
          line=[(760, 190), (950, 245), (1080, 300)],
          tees={"Blue": (0, 0), "White": (20, 0), "Red": (66, 0)},
          fairway=[(78, 22, 22), (150, 24, 24), (230, 24, 24), (290, 20, 20), (320, 15, 15)],
          waste=[("waste", 140, 250, -58, -30)],
          green=dict(len=30, wid=27, axis=0, tilt=(180, 1.2), surround="punchbowl", z=42.5),
          bunkers=[("g", 1, -19, 13, 6, 0), ("g", -16, 13, 13, 6, 20)],
          hogsback=(140, 270, 1.3)),
    15: H(par=4, si=2, name="Double Plateau",
          idea="The longest par 4: a dogleg left with bunkers on the inside of the corner. The green is "
               "two plateaus, left low and right high, so where the flag is decides which side of the "
               "fairway you want: come in along the plateau the hole is on.",
          after="Macdonald and Raynor's Double Plateau; the 10th at Blue Mound",
          line=[(1050, 235), (1260, 130), (1450, 160)],
          tees={"Blue": (0, 0), "White": (32, 0), "Red": (92, 0)},
          fairway=[(90, 24, 24), (170, 26, 28), (240, 28, 30), (310, 26, 24), (380, 22, 20), (410, 16, 15)],
          green=dict(len=34, wid=32, axis=0, tilt=(180, 1.4), surround="open", z=44.0),
          bunkers=[(214, -28, 21, 10, -30), (238, -24, 16, 9, -20), (276, 30, 18, 9, 10),
                   ("g", -14, -15, 16, 8, 20), ("g", 18, 10, 13, 6, 0)]),
    16: H(par=3, si=12, name="Heroic",
          idea="After Cypress Point's 16th: the direct line is all water, to a green on a point with the "
               "lake in front and left. MacKenzie left a way round, and so does this: a landing strip on "
               "the right, along the shore, for a pitch in.",
          after="Cypress Point's 16th (MacKenzie and Marion Hollins)",
          line=[(1470, 195), (1418, 362)],
          tees={"Blue": (0, 0), "White": (16, 0), "Red": (44, 12)},
          fairway=[],
          extra_fairway=[(66, 140, 42, 12)],
          green=dict(len=30, wid=23, axis=-20, tilt=(225, 1.5), surround="open", z=43.0),
          bunkers=[("g", 1, 15, 16, 8, 0), ("g", 15, 9, 12, 6, 20)]),
    17: H(par=4, si=16, name="Leven",
          idea="A short par 4 with the lake along the left of the drive and a big dune-bunker in front of "
               "the right of the green. Hug the lake and the green opens; play safe to the right and you "
               "must come in over the dune.",
          after="the 7th at Lundin-Leven (Macdonald's Leven)",
          line=[(1450, 405), (1462, 560), (1400, 710)],
          tees={"Blue": (0, 0), "White": (16, 0), "Red": (56, 0)},
          fairway=[(80, 18, 26), (150, 22, 30), (210, 24, 28), (270, 22, 22), (304, 14, 13)],
          green=dict(len=32, wid=20, axis=-15, tilt=(270, 1.6), surround="open-left", z=48.5),
          bunkers=[("g", -14, 13, 23, 13, 20), ("g", 16, -9, 12, 6, 0)]),
    18: H(par=4, si=4, name="Cape",
          idea="Macdonald's Cape, as a home hole: a bay of the lake fills the inside of the dogleg, its shore "
               "running away from the tee on a diagonal, so the player chooses how much water to carry: the "
               "more of it, the shorter the second. Played safely round the bay, the driver runs into a "
               "bunker at the corner. The green is big and tilted towards you, with sand left and right. "
               "George Thomas: the last hole should be a fine par 4.",
          after="the Cape (the 14th at the National Golf Links; Pebble Beach's 18th); George C. Thomas",
          line=[(1370, 735), (1140, 735), (984, 625)],
          tees={"Blue": (0, 0), "White": (22, 4), "Red": (92, 36)},
          fairway=[(58, 24, 30), (120, 28, 30), (180, 30, 28), (215, 44, 24), (250, 56, 24), (300, 34, 24), (340, 26, 22), (380, 20, 19), (402, 16, 15)],
          green=dict(len=38, wid=27, axis=0, tilt=(180, 2.0), surround="open", z=55.5),
          bunkers=[(242, 12, 22, 10, 20), (292, 30, 18, 9, 0), ("g", -3, -17, 18, 9, 10), ("g", 5, 16, 18, 8, -10),
                   ("g", -19, -10, 13, 8, 30)]),
}
