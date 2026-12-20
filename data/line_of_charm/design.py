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
  bunkers   (s, off, length, width, rot) on the hole, ("g", u, v, length, width, rot) by the green, or
            ("w", x, y, length, width, bearing) anywhere.
  sand=waste areas play as waste sand (general area): ("waste", s0, s1, off0, off1) on the hole.
  gorse     (s0, s1, off0, off1): thickets cut out of the waste (or the rough); the ground plays as gorse.
  short     (a0, a1, width): short grass round the green beyond its fringe, between two angles (same
            sense as tilt), `width` metres out: banks and hollows that move a ball need short grass.
  green     shape "square" (Macdonald's squared corners), pin (u, v) the design pin, tiers
            [(u, v, normal angle, drop, width)] (a step through (u, v), upper side where the normal
            points), bumps [(u, v, height, sigma)] (designed rolls and hollows).
  trees     (s0, s1, side -1 left / +1 right, d0, d1): pines planted d0-d1 m outside the fairway edge.
  blobs     extra fairway (x, y, length, width, bearing).
Elevations are absolute metres (the lake is at 40 m).
"""
import math

WORLD = (1600, 1480)
CLUBHOUSE = {"at": (918, 712), "size": (34, 20), "rot": -15}
# an irregular line: a lane in along the creek's mouth, the wood that bites in by the 6th and 7th,
# a neighbour's field by the 13th
BOUNDARY = [(118, 70), (330, 50), (470, 74), (560, 92), (640, 60), (800, 44), (1040, 60), (1160, 36), (1300, 52),
            (1528, 80), (1556, 220), (1548, 330), (1518, 470), (1536, 560), (1574, 700), (1556, 800), (1534, 1060),
            (1552, 1180), (1540, 1300), (1500, 1430), (1380, 1458), (1230, 1446), (1120, 1412), (980, 1430),
            (860, 1470), (760, 1450), (640, 1418), (520, 1432), (300, 1446), (190, 1438), (128, 1410), (80, 1300),
            (96, 1160), (130, 1040), (112, 900), (70, 780), (86, 640), (120, 520), (104, 380), (76, 220)]

# the barranca: a creek down the west side, behind the 11th green, under the 12th, along the
# inside of the 13th and across the front of its green, out at the south boundary
CREEK = [(150, 1500), (175, 1420), (195, 1230), (185, 1050), (212, 880), (252, 720), (300, 600),
         (290, 540), (240, 485), (222, 410), (240, 352), (300, 292), (420, 266), (560, 250),
         (648, 232), (684, 186), (696, 128), (716, 60), (730, -20)]
# the lake (south-east lowland): a north bay for the 18th's Cape, a north-east arm the 17th's drive
# runs along, a south-east lobe the 16th plays over
LAKE = [(1122, 335), (1110, 380), (1118, 418), (1108, 460), (1120, 505), (1140, 540), (1165, 568),
        (1190, 595), (1204, 622), (1202, 648), (1190, 664), (1178, 678), (1182, 690), (1196, 694),
        (1206, 698), (1228, 708), (1250, 718), (1272, 730), (1290, 740), (1304, 746),
        (1312, 734), (1308, 712), (1308, 690), (1322, 670), (1348, 662), (1376, 658), (1396, 648),
        (1410, 630), (1416, 606), (1412, 582), (1404, 560), (1414, 528), (1420, 490), (1412, 452), (1418, 420),
        (1404, 392), (1392, 370),
        (1398, 346), (1420, 338), (1444, 326), (1460, 300), (1462, 270), (1448, 248), (1424, 244),
        (1404, 256), (1378, 274), (1346, 284), (1310, 280), (1272, 290), (1236, 284), (1198, 292),
        (1160, 300), (1136, 316)]

# sandy blowouts at the edge of play (centre x, y, length, width, bearing): native sand, played as
# waste sand, kept 10 m off fairways, tees and greens by the generator (the audit: the rest, out of
# play, were scenery and are gone)
BLOWOUTS = [(712, 1214, 70, 30, 100), (1338, 958, 60, 26, 120), (1500, 1098, 46, 20, 10)]

# gorse on the heath (centre x, y, length, width, bearing): thickets between the holes, some at the
# edge of the rough where a wild drive finds them. The ground under them plays as gorse (a hack out).
GORSE = [(600, 1290, 60, 26, 80), (640, 1080, 70, 30, 60), (820, 1230, 50, 22, 110), (960, 1050, 46, 20, 30),
         (1010, 1250, 44, 20, 20), (1150, 1170, 80, 34, 140), (1230, 1080, 70, 28, 100), (1290, 1240, 56, 24, 40),
         (1180, 1420, 50, 16, 95), (1385, 1300, 34, 16, 160), (1500, 960, 40, 18, 0), (1160, 1010, 60, 24, 70),
         (420, 1150, 50, 22, 150), (560, 1170, 40, 18, 120), (880, 1150, 36, 16, 60), (1300, 1110, 44, 18, 30)]

# footbridges over the barranca (x, y, bearing of the deck, length, width): cart path, free relief
BRIDGES = [(258, 330, 45, 16, 3.0), (683, 210, 95, 16, 3.0)]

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
    (1150, 700, 42.8), (1215, 745, 44.0), (1120, 735, 46.5),        # the 18th: low ground round the bay
    (1430, 620, 43.2), (1440, 560, 44.0),                           # the 17th: down to the north-east arm
    (1095, 703, 48.5), (1062, 681, 50.6), (1030, 656, 52.6),        # and steadily up to the clubhouse
    (984, 625, 54.3),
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
         idea="MacKenzie's one-bunker hole, a wide opener falling 11 m from the clubhouse. The only bunker is cut "
              "into the front right of a green set from front left to back right and falling to the left. Drive "
              "down the left, close to the pines, and the green opens along its length and slopes towards you; "
              "play safely right and the approach must carry the bunker onto the green's shallow side, running "
              "away from you.",
         after="Alister MacKenzie, Golf Architecture (1920): 'the value of one bunker'",
         line=[(880, 710), (700, 770), (499, 829)],
         tees={"Blue": (0, 0), "White": (24, 3), "Red": (80, 2)},
         fairway=[(68, 22, 22), (120, 27, 26), (190, 32, 29), (260, 31, 28), (330, 24, 22), (374, 17, 15)],
         green=dict(len=34, wid=22, axis=35, tilt=(260, 2.0), surround="open-left", z=50.0,
                    bumps=[(9, -6, -0.26, 2.8)]),
         short=[(150, 240, 9)],
         bunkers=[("g", -13, 12, 26, 12, 30)],
         trees=[(200, 270, -1, 1.5, 13)]),
    2: H(par=5, si=9, name="Cardinal",
         idea="A double dogleg right with the barranca all down the left. From the tee, play to the first corner "
              "or cut it over the sandy waste inside it, with gorse in the waste for a drive that comes up short; a drive through the corner runs down to the creek. The "
              "second must carry, or stop short of, one wide cross bunker 45 m short of the green, the Cardinal's "
              "bunker. The green sits by the creek and falls towards it, with short grass between: a miss left is "
              "wet. Reachable in two only from the waste side of the first corner.",
         after="Prestwick's 3rd (the Cardinal and its bunker) and C.B. Macdonald's version of it",
         line=[(450, 870), (262, 930), (218, 1075), (222, 1200)],
         tees={"Blue": (0, 0), "White": (32, -3), "Red": (92, 0)},
         fairway=[(80, 22, 26), (150, 26, 28), (200, 30, 30), (260, 24, 26), (330, 22, 24), (400, 20, 22), (452, 16, 16)],
         waste=[("waste", 112, 196, 24, 58)],
         gorse=[(118, 150, 26, 42)],
         green=dict(len=40, wid=17, axis=-20, tilt=(250, 1.8), surround="falls-left", z=52.0,
                    bumps=[(11, 2, -0.24, 2.8)]),
         short=[(200, 330, 20)],
         bunkers=[(430, 0, 38, 11, 90), ("g", -10, 12, 18, 9, -15), ("g", 16, 9, 14, 8, 10)]),
    3: H(par=3, si=15, name="Redan",
         idea="North Berwick's Redan: the green is set at 45 degrees to the shot, from front right to back left, "
              "and falls away to the back left, with a deep bunker under its front left. A shot flown to the "
              "middle runs off the back, down a short-grass slope; the clever one lands on the raised shoulder "
              "short and right of the green, which kicks it left and on along the green.",
         after="North Berwick's 15th; the 4th at the National Golf Links",
         line=[(310, 1225), (460, 1250)],
         tees={"Blue": (0, 0), "White": (13, -2), "Red": (32, 4)},
         fairway=[],
         apron=[(-17, 10, 28, 17, -45)],
         green=dict(len=44, wid=17, axis=-45, tilt=(315, 2.4), surround="redan", z=55.5, shape="square", nb=0),
         short=[(95, 205, 16), (285, 345, 14)],
         bunkers=[("g", -7, -11, 36, 9, -45), ("g", 15, 11, 12, 6, -40)]),
    4: H(par=4, si=1, name="The Nose",
         idea="A Principal's Nose: two pot bunkers on a mound split the fairway at the drive. Left is wide and "
              "safe; right, between the nose and the waste, is narrow. The green is angled to open from the "
              "right and a bunker guards its front left, so the narrow side is the line of charm. A second, "
              "smaller nose waits 40 m on, where a drive from the White tee runs out.",
         after="the 16th at St Andrews (the Principal's Nose); centreline hazards of the Golden Age",
         line=[(490, 1225), (705, 1150), (870, 1080)],
         tees={"Blue": (0, 0), "White": (30, 2), "Red": (88, 0)},
         fairway=[(90, 24, 22), (170, 34, 26), (245, 36, 30), (300, 30, 26), (360, 22, 20), (392, 16, 14)],
         waste=[("waste", 150, 300, 34, 62)],
         green=dict(len=36, wid=16.5, axis=-40, tilt=(180, 1.6), surround="open-right", z=57.5,
                    bumps=[(10, -3, -0.22, 2.6)]),
         short=[(140, 225, 8)],
         bunkers=[(245, -3, 12, 8, 0), (245, 9, 12, 8, 0), (287, -1, 9, 6, 0), (287, 8, 9, 6, 0),
                  ("g", -9, -13, 26, 10, -40), ("g", 17, 9, 13, 6, 0)],
         nose=(245, 3), nose2=(287, 3.5)),
    5: H(par=4, si=13, name="Sahara",
         idea="A short par 4 with a heroic carry. A sandy blowout fills the direct line from the tee, and its far "
              "half is gorse with a cross bunker for a face: carry it all and the ball runs on to within a pitch "
              "of a small, crowned green; come up short and it costs a shot. Go round it on the fairway to the "
              "right and the approach is a full shot, not a pitch. The crown is mown short, so a missed pitch "
              "runs off. MacKenzie's rule: a heroic carry, with a way round it.",
         after="the Sahara (the old 3rd at Royal St George's, and Macdonald's version); MacKenzie's 8th principle",
         line=[(905, 1110), (1060, 1370)],
         tees={"Blue": (0, 0), "White": (24, -3), "Red": (60, 16)},
         fairway=[(205, 24, 24), (240, 22, 22), (272, 17, 17), (286, 12, 12)],
         extra_fairway=[(105, 225, 30, 16)],   # the way round: (s0, s1, centre off, half width)
         waste=[("waste", 88, 160, -30, 16)],
         gorse=[(148, 194, -28, 4)],
         green=dict(len=26, wid=18, axis=10, tilt=(135, 1.4), surround="crowned", z=61.0, nb=2),
         short=[(0, 360, 10)],
         bunkers=[(203, -8, 38, 10, 90), ("g", 13, -11, 10, 6, 30)]),
    6: H(par=3, si=11, name="Biarritz",
         idea="A long one-shotter to a green 54 m deep with a swale across its middle, half a metre deep, and "
              "strip bunkers down both sides. No sand in front: a running shot can be bounced in and through "
              "the swale to a back pin, or a high one flown to the front.",
         after="the Biarritz (C.B. Macdonald and Seth Raynor; named after a lost hole at Biarritz, France); "
               "the 9th at Yale; MacKenzie's 9th principle (variety of shots)",
         line=[(1100, 1385), (1300, 1335)],
         tees={"Blue": (0, 0), "White": (19, -3), "Red": (50, 3)},
         fairway=[(124, 13, 15), (150, 15, 17), (176, 16, 17)],
         green=dict(len=54, wid=23, axis=0, tilt=(180, 1.2), surround="open", z=60.0, shape="square",
                    pin=(12, 0), tiers=[(-5.5, 0, 180, 0.5, 7.0), (5.5, 0, 0, 0.5, 7.0)]),
         bunkers=[("g", -1, -15.5, 46, 5, 0), ("g", 2, 15.5, 46, 5, 0)]),
    7: H(par=5, si=5, name="Hell's Half Acre",
         idea="A three-shotter crossed by a band of gorse and sand 60 m deep at the second shot. After a good "
              "drive only a full 3-wood clears it; a lay-up short of it leaves about 170 m to a green raised on "
              "a plateau, and a longer drive earns an easier carry. Failing the carry costs a hack out.",
         after="Pine Valley's 7th (Hell's Half Acre, George Crump)",
         line=[(1340, 1370), (1460, 1170), (1430, 860)],
         tees={"Blue": (0, 0), "White": (36, 3), "Red": (104, 0)},
         fairway=[(80, 24, 24), (160, 30, 28), (240, 30, 28), (300, 28, 26), (380, 26, 24),
                  (460, 24, 22), (500, 20, 18), (528, 13, 12)],
         waste=[("waste", 390, 400, -54, 50)],
         gorse=[(403, 447, -50, 46, "cut")],   # thicket blobs reach about 8 m past both ends: 395-455 on the ground
         green=dict(len=28, wid=19, axis=0, tilt=(265, 1.8), surround="plateau", z=55.5),
         bunkers=[(500, -20, 13, 8, 15),
                  ("g", -13, -11, 16, 8, 30), ("g", 1, 14, 14, 6, 0)]),
    8: H(par=4, si=3, name="Sand Cape",
         idea="A Cape built of sand: the hole bends 37 degrees left round a diagonal chain of four bunkers. Carry "
              "the chain on the line at the green and the second is 25 m shorter and opens along the green; "
              "play safely out to the right and it is a long iron in across the green's width, falling away.",
         after="C.B. Macdonald's Cape, with sand for the water; MacKenzie's ideal two-shotter",
         line=[(1425, 815), (1262, 950), (1065, 958)],
         tees={"Blue": (0, 0), "White": (34, 3), "Red": (90, 0)},
         fairway=[(90, 22, 26), (160, 24, 30), (211, 30, 34), (262, 26, 28), (320, 22, 22), (360, 20, 20), (383, 16, 15)],
         blobs=[(1196, 910, 92, 58, 291)],
         green=dict(len=40, wid=26, axis=-20, tilt=(45, 1.6), surround="open", z=57.0,
                    bumps=[(9, -9, 0.2, 2.6), (9.5, -3, 0.2, 2.6), (10, 3, 0.2, 2.6), (10.5, 9, 0.2, 2.6)]),
         bunkers=[("w", 1284, 914, 22, 11, 255), ("w", 1266, 911, 22, 11, 255), ("w", 1247, 906, 22, 11, 255),
                  ("w", 1228, 899, 20, 10, 255), ("g", -4, 15, 18, 9, -10), ("g", 18, -10, 13, 8, 20)]),
    9: H(par=4, si=17, name="Charm",
         idea="A short par 4 the long hitter can drive, after Riviera's 10th: a narrow green angled away from the "
              "tee and falling away from its front right, a big bunker short right of it on the direct line with "
              "a shaved bank above it, and a crescent bunker in the middle of the fairway that looks like the "
              "target and isn't. Lay up to the left and the green opens along its length.",
         after="George C. Thomas's 10th at Riviera",
         line=[(1020, 1020), (950, 770)],
         tees={"Blue": (0, 0), "White": (16, 3), "Red": (52, 0)},
         fairway=[(96, 20, 12), (140, 46, 10), (180, 58, 8), (214, 48, 4)],
         green=dict(len=36, wid=12.5, axis=35, tilt=(315, 2.2), surround="open-left", z=57.0),
         short=[(105, 175, 10)],
         bunkers=[(186, -16, 21, 10, 75), ("g", -16, 9, 29, 12, 35), ("g", 21, 3, 10, 6, 0)]),
    10: H(par=4, si=8, name="Lone Oak",
          idea="Downhill from the clubhouse, a dogleg right round one big oak standing where the drive lands, on "
               "the inside of the corner. The line of charm is over the oak's shoulder; the safe line is left and "
               "longer. The green is an Eden: wide, shallow, falling from back to front, with the Hill bunker "
               "front left, the small Strath front right and the Eden behind.",
          after="the 11th (Eden) at St Andrews; well-placed trees, as on Pebble Beach's 18th",
          line=[(929.5, 677.1), (755, 520), (610, 450)],
          tees={"Blue": (0, 0), "White": (57, 0), "Red": (107, -6)},
          fairway=[(113, 24, 22), (193, 30, 22), (263, 30, 26), (333, 22, 22), (381, 14, 15)],
          green=dict(len=22, wid=40, axis=0, tilt=(180, 2.6), surround="open", z=48.5, shape="square", nb=0),
          short=[(150, 210, 8)],
          bunkers=[("g", -9, -13, 18, 9, 0), ("g", -9, 12, 8, 7, 0), ("g", 14, 6, 16, 6, 0)],
          oak=(245, 18, 20.0, 9.0)),
    11: H(par=4, si=6, name="Road",
          idea="St Andrews' Road Hole: a dogleg right with trouble all down the right, a sandy waste with gorse in "
               "it. The green runs from front right to back left behind a deep pot bunker, falls away to the back "
               "left, and has short grass behind running down to a long bunker, the road. Drive close to the "
               "trouble and the approach runs in along the green from its front right; play away from it and you "
               "come in over the pot bunker to the green's narrowest part.",
          after="the 17th at St Andrews; the 7th at the National Golf Links ('St Andrews')",
          line=[(650, 400), (450, 395), (270, 450)],
          tees={"Blue": (0, 0), "White": (26, 3), "Red": (84, 0)},
          fairway=[(88, 24, 22), (160, 30, 22), (240, 40, 24), (290, 34, 21), (320, 24, 20), (350, 15, 14), (368, 8, 12)],
          waste=[("waste", 118, 262, 26, 54)],
          gorse=[(150, 186, 28, 41), (214, 248, 27, 39)],
          green=dict(len=40, wid=15, axis=-40, tilt=(315, 2.0), surround="falls-back", z=47.0, shape="square"),
          short=[(120, 180, 9), (300, 360, 11), (0, 40, 11)],
          bunkers=[(200, 34, 12, 7, 0), ("g", -9, -9, 9, 8, -40), ("g", 18, 0, 30, 5, -40)]),
    12: H(par=3, si=18, name="Short",
          idea="Macdonald's Short: a wedge across the barranca's bend, 100 m out, to a big square green ringed by "
               "sand, with a horseshoe ridge in the middle of it. Easy to find, hard to putt: the pin inside the "
               "horseshoe gathers, the ones outside it play across the ridge.",
          after="Royal West Norfolk's 4th; the Short holes of Macdonald and Raynor (the Lido, Yale's 5th)",
          line=[(348, 380), (235, 300)],
          tees={"Blue": (0, 0), "White": (13, 3), "Red": (27, -3)},
          fairway=[],
          green=dict(len=28, wid=25, axis=0, tilt=(180, 1.5), surround="open", z=46.0, shape="square", pin=(1.5, 0),
                     bumps=[(1.5 + 7.0 * math.cos(math.radians(a)), 7.0 * math.sin(math.radians(a)), 0.13, 1.6)
                            for a in (-125, -100, -75, -50, -25, 0, 25, 50, 75, 100, 125)]),
          bunkers=[("g", -18.5, -9, 12, 6, -35), ("g", -18.5, 9, 12, 6, 35), ("g", 0, -17.5, 14, 6, 0),
                   ("g", 2, 17.5, 14, 6, 0), ("g", 19, 0, 18, 6, 90)]),
    13: H(par=5, si=10, name="The Creek",
          idea="A par 5 that two excellent shots can reach, after Augusta's 13th: a dogleg left with the barranca "
               "across the front of the green, 9 m short of it, and a short-grass bank between that sends a ball "
               "landing short back into the water. Bunkers sit on the inside of the corner where the driver lands. "
               "Go for the green over the water, or lay up right of the creek and pitch across it.",
          after="Augusta National's 13th and 15th (MacKenzie and Bobby Jones)",
          line=[(290, 220), (400, 120), (713, 178)],
          tees={"Blue": (0, 0), "White": (30, 3), "Red": (100, 0)},
          fairway=[(80, 22, 24), (150, 28, 28), (220, 26, 26), (300, 26, 24), (380, 22, 24), (410, 18, 20)],
          extra_fairway=[(398, 452, 30, 17)],
          green=dict(len=32, wid=24, axis=20, tilt=(225, 1.8), surround="falls-front", fall=(22, 10.0), z=44.5,
                    bumps=[(7, -8, -0.24, 2.8)]),
          short=[(145, 265, 10)],
          bunkers=[("w", 489, 152, 18, 9, 80), ("w", 512, 160, 14, 8, 70), ("g", 14, 12, 16, 8, 0)]),
    14: H(par=4, si=14, name="Punchbowl",
          idea="A drive along a hogsback: a fairway that falls away on both sides, so only the middle keeps the "
               "ball up, with gorse in the waste on the left. The green lies in a bowl whose mown walls gather a "
               "ball to it. Bunkers few; the ground does the work.",
          after="the 9th at Hoylake and the 3rd at Royal Cinque Ports (Punchbowl); the hogsback holes",
          line=[(760, 190), (950, 245), (1080, 300)],
          tees={"Blue": (0, 0), "White": (20, 3), "Red": (66, 0)},
          fairway=[(78, 22, 22), (150, 24, 24), (230, 24, 24), (290, 20, 20), (322, 15, 15)],
          waste=[("waste", 140, 250, -58, -30)],
          gorse=[(158, 236, -46, -32)],
          green=dict(len=30, wid=27, axis=0, tilt=(180, 1.2), surround="punchbowl", z=42.5),
          short=[(0, 360, 14)],
          bunkers=[("g", 1, -24, 13, 6, 0), ("g", -16, 19, 13, 6, 20)],
          hogsback=(140, 270, 1.3)),
    15: H(par=4, si=2, name="Double Plateau",
          idea="The longest par 4: a dogleg left with bunkers on the inside of the corner, which only an "
               "overswung driver carries. The green has two raised plateaus, front left and back right, with a "
               "trough between, so the flag decides where to come in from: the left of the fairway for the front "
               "plateau, the right for the back.",
          after="Macdonald and Raynor's Double Plateau; the 10th at Blue Mound",
          line=[(1050, 235), (1260, 130), (1450, 160)],
          tees={"Blue": (0, 0), "White": (14, 3), "Red": (92, 0)},
          fairway=[(90, 24, 24), (170, 26, 28), (240, 28, 30), (310, 26, 24), (380, 22, 20), (410, 16, 15)],
          green=dict(len=36, wid=34, axis=0, tilt=(180, 1.0), surround="open", z=44.0, shape="square", pin=(9.5, 9.5),
                     tiers=[(-4, -4, 225, 0.45, 7.0), (4, 4, 45, 0.45, 7.0)]),
          short=[(150, 210, 8)],
          bunkers=[(214, -28, 21, 10, -30), (238, -24, 16, 9, -20), (276, 30, 18, 9, 10),
                   ("g", -14, -19, 16, 8, 20), ("g", 18, 13, 13, 6, 0)]),
    16: H(par=3, si=12, name="Heroic",
          idea="After Cypress Point's 16th: the direct line is all water, to a green on a point with the lake in "
               "front and left, set low beside the water. MacKenzie left a way round, and so does this: a landing "
               "strip on the right, along the shore, for a pitch in.",
          after="Cypress Point's 16th (MacKenzie and Marion Hollins)",
          line=[(1490, 200), (1418, 362)],
          tees={"Blue": (0, 0), "White": (17, -2), "Red": (44, 10)},
          fairway=[],
          extra_fairway=[(66, 140, 42, 12)],
          green=dict(len=35, wid=23, axis=-20, tilt=(225, 1.5), surround="open", z=43.0, level=41.0),
          bunkers=[("g", 1, 15, 16, 8, 0), ("g", 15, 9, 12, 6, 20)]),
    17: H(par=4, si=16, name="Leven",
          idea="A short par 4 bending left round the lake's north-east arm, which runs along the left of the "
               "landing area, and a big dune-bunker in front of the right of the green. Hug the water and the "
               "green opens; play safe to the right and you must come in over the dune.",
          after="Macdonald's Leven (today's 16th at Lundin Links, the 7th of the old course shared with Leven)",
          line=[(1450, 405), (1462, 560), (1400, 710)],
          tees={"Blue": (0, 0), "White": (16, 3), "Red": (56, 0)},
          fairway=[(80, 18, 26), (150, 22, 30), (210, 40, 28), (260, 34, 22), (300, 16, 13)],
          green=dict(len=32, wid=20, axis=-15, tilt=(270, 1.6), surround="open-left", z=48.5,
                    bumps=[(-8, -7, 0.2, 2.5), (-8.5, -1, 0.2, 2.5), (-8, 5, 0.2, 2.5)]),
          short=[(195, 300, 8)],
          bunkers=[("g", -14, 13, 23, 13, 20), ("g", 16, -9, 12, 6, 0)]),
    18: H(par=4, si=4, name="Cape",
          idea="Macdonald's Cape, as a home hole: a bay of the lake fills the inside of the dogleg, its shore "
               "running away from the tee on a diagonal and the fairway mown down to the water. The player "
               "chooses how much water to carry: the more of it, the shorter the second, and the boldest line "
               "needs a full carry of over 200 m. Played safely round the bay, the driver runs into a bunker at "
               "the corner. The green is big and tilted towards you, with sand left and right, and the second "
               "climbs to the clubhouse. George Thomas: the last hole should be a fine par 4.",
          after="the Cape (the 14th at the National Golf Links; Pebble Beach's 18th); George C. Thomas",
          line=[(1380, 752), (1152, 720), (984, 625)],
          tees={"Blue": (0, 0), "White": (20, -3), "Red": (92, 30)},
          fairway=[(62, 24, 30), (120, 30, 32), (180, 44, 34), (225, 52, 34), (260, 50, 28), (300, 36, 24),
                   (340, 26, 22), (380, 20, 19), (408, 16, 15)],
          green=dict(len=38, wid=27, axis=0, tilt=(200, 2.0), surround="open", z=55.5,
                    bumps=[(10, -10, 0.2, 2.8), (10, -3, 0.2, 2.8), (10, 4, 0.2, 2.8), (10, 11, 0.2, 2.8)]),
          short=[(150, 210, 8)],
          blobs=[(1160, 678, 44, 26, 250)],
          bunkers=[("w", 1128, 752, 22, 11, 290), (290, 32, 18, 9, 0), ("g", -3, -17, 18, 9, 10), ("g", 5, 16, 18, 8, -10),
                   ("g", -19, -10, 13, 8, 30)]),
}
