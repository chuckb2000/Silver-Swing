# Line of Charm

Course id: `line_of_charm` (data folder `data/line_of_charm/`), branch `design/line-of-charm`.

## Build summary

Designed and built 2026-12-19 in the design chat. The developer asked for a private course like
mysample1, designed by Claude after a study of golf architecture: the best courses in America,
what makes them great, and the literature on strategy and design. It is an original 18-hole course
on a made-up property (no real place, so nothing to trace), par 71, 6,811 / 6,328 / 5,378 yd.
Private: not on the course list, opened in bonus mode with the code "charm", and none of its rounds,
eagles or hole-outs go on a leaderboard (DECISIONS.md "A private course from a drawing", "Line of
Charm").

The same day the developer had it audited (an architectural and gameplay audit, 46 pages: 60 out
of 100, "substantial shortcomings ... in strategy and greens, not in craft") and asked for the
audit's changes plus a review of our own. The course was reworked hole by hole (below, "The audit
and the rework"); the game-wide parts (the club the game suggests on a par 3, a rule for pin
positions) are a separate branch, `design/par3-club`, so they can be merged or not on their own.

The design is `design.py`: the routing, each hole's line, tees, fairway widths, bunkers, waste,
gorse, short grass round the greens, green (size, shape, angle, tilt, tiers, rolls, surround) and
features, with the idea behind each hole and the course it comes from. `make_line_of_charm.py`
turns it into the usual raw inputs (an Overpass-style GeoJSON, the gorse areas, a made-up DTM and
CHM, the card) and the pipeline does the rest. Rebuild:
`python3 data/line_of_charm/make_line_of_charm.py && make course NAME=line_of_charm`
(`--plan` also writes `build/plan.png`). All 54 hole and tee-set measurements pass (they are the
card). The every-course checks (`course_play.test.ts`) and `private_course.test.ts` pass,
including "Line of Charm: the bold lines pay", which checks in the game's physics that the
strategic choices below work as described.

## Facts

-   **Location:** none; designed for the game. `state` `--` (not shown: the course isn't listed).
-   **Design:** Claude, 2026-12-19, for the developer, after MacKenzie, Macdonald and Raynor,
    George Thomas, Max Behr, George Crump and William Flynn (below); reworked after the audit the
    same day.
-   **UTM zone:** made-up spot, EPSG:32610 at x 520000 / y 5000000. World 1,600 x 1,480 m; an
    irregular property about 1,450 x 1,400 m inside the boundary, woods round it. Theme
    `line_of_charm` (the `pasatiempo` palette with a gorse bush). Wind 2-12 mph.
-   **Land:** a sandy heath in the north and north-east (3-8: dune hummocks, gorse, scattered
    pines), falling south to a lake (16-18) and west to a creek, the barranca (2, 11-13).
    Clubhouse on a knoll in the middle (58 m). The lake lies flat at 40 m; the creek falls from
    54 m in the north to 38.5 m where it leaves at the south boundary.
-   **Water:** the barranca and the lake, both red penalty areas. Their banks come down to the
    water at 22 % at most, with no step at the edge; two footbridges carry the paths over the
    creek (12, 13).
-   **Sand and scrub:** 54 bunkers (few for the length; the ground and the angles do most of the
    work), waste areas on five holes (`waste_sand`, surface 18) with gorse thickets in the part
    that is in play (surface 17, a hack out), 16 gorse clumps on the heath and three sandy
    blowouts at the edge of play, played as waste.
-   **Trees:** 8,869 made-up trees (69 % pines, typed through OSM `leaf_type` points,
    `tree_types_osm`) and 2,283 gorse bushes. Groves between the holes, scattered pines on the
    heath, pines down the left of 1 at the drive, oaks by the creek and the lake, woods outside
    the boundary; none on a line of play or a green's surround, except one oak on purpose (10).

## The study

What the great American courses have in common, and the writers behind them:

-   **Strategy over penalty.** George Thomas: "The strategy of the golf course is the soul of the
    game." Hazards are set so that the player chooses a line and the bolder line pays. Max Behr
    called the bold, tempting line the *line of charm*: the one that saves distance and opens the
    green by skirting the hazards. The course is named after it.
-   **Width and angles.** Wide fairways (Augusta was built with them) are what make a choice
    possible; the reward for the bold line is usually the angle into the green, not just yards.
-   **MacKenzie's thirteen principles** (*Golf Architecture*, 1920): two loops of nine; a large
    proportion of good two-shot holes, two or three drive-and-pitch holes and at least four
    one-shotters; little walking between greens and tees; every hole different; little blindness;
    a natural look; heroic carries, always with a way round; variety of shots (long, short,
    running); no lost balls; a course that pleases the beginner and tests the best player.
-   **Three schools**, best blended: strategic (choose your line), penal (carry it or else: Pine
    Valley) and heroic (Cypress Point's 16th, with MacKenzie's way round).
-   **Macdonald's ideal holes.** C.B. Macdonald built the National Golf Links from the best
    holes of Britain; he and Seth Raynor re-used them as "templates" (Redan, Eden, Short,
    Biarritz, Cape, Road, Punchbowl, Double Plateau, Leven, Sahara, Principal's Nose). They work
    because each asks one clear question.
-   **Par 5s reachable by two excellent shots** (Bobby Jones at Augusta), and short par 4s that
    tempt the driver (Thomas's 10th at Riviera).
-   **Greens and their surrounds** carry much of the challenge: tilt, angle and tiers decide where
    to miss; closely mown run-offs ask for touch.

Top of the current rankings: Golf Digest 2025-26: Pine Valley, Augusta National, Cypress Point;
GOLF 2027: Pine Valley, Cypress Point, Shinnecock Hills, the National Golf Links, Oakmont.

## How the course applies it

-   **Routing:** two loops of nine from the clubhouse (1 and 10 start beside it; 9 finishes near
    it, 18 below it). The holes point all round the compass, so the wind comes from every side
    over a round.
-   **Par 71, 36 out / 35 in:** four par 3s (151-225 yd: a short iron, a mid-iron, a long iron
    and a wood), four par 4s under 375 yd (5, 9, 14, 17; 9 is drivable), three par 5s (2
    reachable in two from the inside of its first corner, 13 from a good drive, 7 a
    three-shotter), and long par 4s: 4, 15, 8 and 18 are the four hardest holes, with 1 and 10 not
    far behind.
-   **Every hole asks one question, and every hazard has a way round.** The bold line (the line
    of charm) is shorter or opens the green, and the hazard beside it costs a shot when it is
    found; the safe line is always there and costs distance or angle.
-   **Templates where the land suits them,** none copied: Redan (3), Principal's Nose (4), Sahara
    (5), Biarritz (6), Cape made of sand (8), Eden green (10), Road (11), Short (12), Punchbowl
    (14), Double Plateau (15), Leven (17), Cape (18), plus a Cardinal (2), Hell's Half Acre (7), a
    Riviera-style drivable par 4 (9) and a Cypress-style heroic par 3 (16).
-   **The last three holes** run along the lake: a heroic par 3, a short par 4 round the lake's
    north-east arm, and a long par 4 home round its north bay (George Thomas wanted a fine par 4
    to finish).

## Holes

### 1. Handshake (par 4, 437 / 410 / 349 yd, stroke index 7)

MacKenzie's one-bunker hole, a wide opener falling 11 m from the clubhouse. The only bunker is cut into the front right of a green set from front left to back right and falling to the left. Drive down the left, close to the pines, and the green opens along its length and slopes towards you; play safely right and the approach must carry the bunker onto the green's shallow side, running away from you. After: Alister MacKenzie, Golf Architecture (1920): 'the value of one bunker'.

### 2. Cardinal (par 5, 518 / 483 / 418 yd, stroke index 9)

A double dogleg right with the barranca all down the left. From the tee, play to the first corner or cut it over the sandy waste inside it, with gorse in the waste for a drive that comes up short; a drive through the corner runs down to the creek. The second must carry, or stop short of, one wide cross bunker 45 m short of the green, the Cardinal's bunker. The green sits by the creek and falls towards it, with short grass between: a miss left is wet. Reachable in two only from the waste side of the first corner. After: Prestwick's 3rd (the Cardinal and its bunker) and C.B. Macdonald's version of it.

### 3. Redan (par 3, 166 / 152 / 131 yd, stroke index 15)

North Berwick's Redan: the green is set at 45 degrees to the shot, from front right to back left, and falls away to the back left, with a deep bunker under its front left. A shot flown to the middle runs off the back, down a short-grass slope; the clever one lands on the raised shoulder short and right of the green, which kicks it left and on along the green. After: North Berwick's 15th; the 4th at the National Golf Links.

### 4. The Nose (par 4, 445 / 412 / 349 yd, stroke index 1)

A Principal's Nose: two pot bunkers on a mound split the fairway at the drive. Left is wide and safe; right, between the nose and the waste, is narrow. The green is angled to open from the right and a bunker guards its front left, so the narrow side is the line of charm. A second, smaller nose waits 40 m on, where a drive from the White tee runs out. After: the 16th at St Andrews (the Principal's Nose); centreline hazards of the Golden Age.

### 5. Sahara (par 4, 331 / 305 / 266 yd, stroke index 13)

A short par 4 with a heroic carry. A sandy blowout fills the direct line from the tee, and its far half is gorse with a cross bunker for a face: carry it all and the ball runs on to within a pitch of a small, crowned green; come up short and it costs a shot. Go round it on the fairway to the right and the approach is a full shot, not a pitch. The crown is mown short, so a missed pitch runs off. MacKenzie's rule: a heroic carry, with a way round it. After: the Sahara (the old 3rd at Royal St George's, and Macdonald's version); MacKenzie's 8th principle.

### 6. Biarritz (par 3, 225 / 205 / 171 yd, stroke index 11)

A long one-shotter to a green 54 m deep with a swale across its middle, half a metre deep, and strip bunkers down both sides. No sand in front: a running shot can be bounced in and through the swale to a back pin, or a high one flown to the front. After: the Biarritz (C.B. Macdonald and Seth Raynor; named after a lost hole at Biarritz, France); the 9th at Yale; MacKenzie's 9th principle (variety of shots).

### 7. Hell's Half Acre (par 5, 596 / 556 / 482 yd, stroke index 5)

A three-shotter crossed by a band of gorse and sand 60 m deep at the second shot. After a good drive only a full 3-wood clears it; a lay-up short of it leaves about 170 m to a green raised on a plateau, and a longer drive earns an easier carry. Failing the carry costs a hack out. After: Pine Valley's 7th (Hell's Half Acre, George Crump).

### 8. Sand Cape (par 4, 447 / 410 / 349 yd, stroke index 3)

A Cape built of sand: the hole bends 37 degrees left round a diagonal chain of four bunkers. Carry the chain on the line at the green and the second is 25 m shorter and opens along the green; play safely out to the right and it is a long iron in across the green's width, falling away. After: C.B. Macdonald's Cape, with sand for the water; MacKenzie's ideal two-shotter.

### 9. Charm (par 4, 283 / 266 / 227 yd, stroke index 17)

A short par 4 the long hitter can drive, after Riviera's 10th: a narrow green angled away from the tee and falling away from its front right, a big bunker short right of it on the direct line with a shaved bank above it, and a crescent bunker in the middle of the fairway that looks like the target and isn't. Lay up to the left and the green opens along its length. After: George C. Thomas's 10th at Riviera.

### 10. Lone Oak (par 4, 433 / 371 / 316 yd, stroke index 8)

Downhill from the clubhouse, a dogleg right round one big oak standing where the drive lands, on the inside of the corner. The line of charm is over the oak's shoulder; the safe line is left and longer. The green is an Eden: wide, shallow, falling from back to front, with the Hill bunker front left, the small Strath front right and the Eden behind. After: the 11th (Eden) at St Andrews; well-placed trees, as on Pebble Beach's 18th.

### 11. Road (par 4, 425 / 396 / 333 yd, stroke index 6)

St Andrews' Road Hole: a dogleg right with trouble all down the right, a sandy waste with gorse in it. The green runs from front right to back left behind a deep pot bunker, falls away to the back left, and has short grass behind running down to a long bunker, the road. Drive close to the trouble and the approach runs in along the green from its front right; play away from it and you come in over the pot bunker to the green's narrowest part. After: the 17th at St Andrews; the 7th at the National Golf Links ('St Andrews').

### 12. Short (par 3, 151 / 137 / 122 yd, stroke index 18)

Macdonald's Short: a wedge across the barranca's bend, 100 m out, to a big square green ringed by sand, with a horseshoe ridge in the middle of it. Easy to find, hard to putt: the pin inside the horseshoe gathers, the ones outside it play across the ridge. After: Royal West Norfolk's 4th; the Short holes of Macdonald and Raynor (the Lido, Yale's 5th).

### 13. The Creek (par 5, 511 / 478 / 401 yd, stroke index 10)

A par 5 that two excellent shots can reach, after Augusta's 13th: a dogleg left with the barranca across the front of the green, 9 m short of it, and a short-grass bank between that sends a ball landing short back into the water. Bunkers sit on the inside of the corner where the driver lands. Go for the green over the water, or lay up right of the creek and pitch across it. After: Augusta National's 13th and 15th (MacKenzie and Bobby Jones).

### 14. Punchbowl (par 4, 371 / 349 / 299 yd, stroke index 14)

A drive along a hogsback: a fairway that falls away on both sides, so only the middle keeps the ball up, with gorse in the waste on the left. The green lies in a bowl whose mown walls gather a ball to it. Bunkers few; the ground does the work. After: the 9th at Hoylake and the 3rd at Royal Cinque Ports (Punchbowl); the hogsback holes.

### 15. Double Plateau (par 4, 467 / 452 / 367 yd, stroke index 2)

The longest par 4: a dogleg left with bunkers on the inside of the corner, which only an overswung driver carries. The green has two raised plateaus, front left and back right, with a trough between, so the flag decides where to come in from: the left of the fairway for the front plateau, the right for the back. After: Macdonald and Raynor's Double Plateau; the 10th at Blue Mound.

### 16. Heroic (par 3, 194 / 175 / 146 yd, stroke index 12)

After Cypress Point's 16th: the direct line is all water, to a green on a point with the lake in front and left, set low beside the water. MacKenzie left a way round, and so does this: a landing strip on the right, along the shore, for a pitch in. After: Cypress Point's 16th (MacKenzie and Marion Hollins).

### 17. Leven (par 4, 348 / 330 / 286 yd, stroke index 16)

A short par 4 bending left round the lake's north-east arm, which runs along the left of the landing area, and a big dune-bunker in front of the right of the green. Hug the water and the green opens; play safe to the right and you must come in over the dune. After: Macdonald's Leven (today's 16th at Lundin Links, the 7th of the old course shared with Leven).

### 18. Cape (par 4, 463 / 441 / 366 yd, stroke index 4)

Macdonald's Cape, as a home hole: a bay of the lake fills the inside of the dogleg, its shore running away from the tee on a diagonal and the fairway mown down to the water. The player chooses how much water to carry: the more of it, the shorter the second, and the boldest line needs a full carry of over 200 m. Played safely round the bay, the driver runs into a bunker at the corner. The green is big and tilted towards you, with sand left and right, and the second climbs to the clubhouse. George Thomas: the last hole should be a fine par 4. After: the Cape (the 14th at the National Golf Links; Pebble Beach's 18th); George C. Thomas.

## The audit and the rework

The audit's plan had three tiers. What was done, by its numbering:

-   **1. Short grass round the greens** (3, 5, 7, 11, 14; fairway to the fringe on 4, 5, 10,
    11, 14): design key `short` (mown sectors round a green). The slopes were steepened where a
    ball has to move: in the game a ball at rest on fairway grass only moves on a slope over
    20 %, so the Punchbowl's walls rise at 27 % and the falls behind 11, left of 2 and in front
    of 13 at 22 %.
-   **2. Price the sand** (2, 5, 7, 11, 14): gorse thickets (a hack out of 20-50 yd) in the half
    of each waste that is in play; a cross bunker on 5.
-   **3. The Sahara** (5): the last 50 m of the carry is gorse and a cross bunker, the crown is
    mown. With a steady player's misses the carry and the way round finished 0.09 strokes apart
    (the target was 0.1).
-   **4. Hell's Half Acre** (7): moved to 395-455 m and built as gorse; after the game's drive only
    a full 3-wood clears it (94 % or a 5-wood finds it); a lay-up leaves about 170 m.
-   **5. Hazards on the bold lines:** pines down the left of 1 at 215-250 m; the creek 9 m in front
    of 13's green with a mown bank that sends a short pitch back into it; 17's fairway to the
    shore of a new north-east arm of the lake; 18's fairway to the water, the bay's west end set
    so the boldest line needs about 208 m of carry, with fairway beyond it.
-   **6. Tiered greens** (6, 15): steps 7 m wide, 0.45-0.5 m deep; 15 has two plateaus and a low
    centre.
-   **7. Greens turned** (1, 7, 8, 9, 11, 18 fall as the audit asked) and rolls or ridges of 4-6 %
    on 1, 2, 4, 8, 12, 13, 17 and 18.
-   **8. Par 3 clubs:** in the game, on `design/par3-club` (the club whose perfect stroke finishes
    nearest the hole); on the course, 16's green is deeper and 6 is 54 m deep; 3 is left alone
    (a Redan is played short).
-   **9. The Sand Cape** (8): the hole bends 37 degrees and the last bunker ends at 220 m;
    carrying the chain leaves an approach about 25 m shorter.
-   **10-17:** the 2nd slid 40 m west along the creek with one cross bunker at 420-440 m; the
    12th's creek 94-102 m from the Blue tee; the Short's green about 650 m2 with a horseshoe ridge
    of about 17 cm; the Eden's Strath bunker and the oak at 245 m, 18 m right; the 6th a Biarritz
    and renamed; a second nose on 4 for the White tee; tee boxes about 8 x 6 m (9 x 6.5 Blue),
    every one at least 25 m from another hole's green; the water's edges regraded; 1 and 10
    stretched by about 35 yd.
-   **18. Landscape:** the heath thinned to gorse and scattered pines, groves elsewhere, three
    blowouts at the edge of play, wind up to 12 mph.
-   **Tier 3:** these notes corrected (the tree count and mix, the blowouts, the lake level, the
    Sahara and Leven citations, 17 now does hug the lake and 14 does gather); the 18th's default
    aim is in the middle of its safe window (262 degrees; the fairway runs 252-266); the 11th's
    bunkers clear of the green; trees kept 5 m off sand; the card is the measured yardages;
    bridges at 12 and 13, an irregular boundary, squared corners on the template greens; the pin
    rule is on `design/par3-club`.

Not done, and why:

-   **Default tee White:** the standing rule is that a course's default tee is its longest set
    (the every-course test checks it).
-   **A ball on a tee box plays as rough:** another hole's teeing area is general area under the
    Rules of Golf, mown like fairway; the tees that crowded greens were moved away instead.
-   **The 18th green within 50 m of the clubhouse:** it is about 80 m (edge to edge). Moving the
    clubhouse towards it takes it away from the 1st tee and the 9th green; moving the green
    crowds the 10th tee.
-   **A strategy test with realistic misses on every driving hole:** the strokes model takes about
    five minutes a hole here, too slow for the test suite (and the developer asked to skip the
    rest of the runs). It ran for 5, 7, 8, 11, 13, 14 and 18 during the rework; the permanent
    tests check each choice with perfect strikes.

## Scorecard

Made up with the design; yardages measured from the tee boxes along the hole lines as s06 measures
them.

| Hole | Par | SI | Blue | White | Red |
|---|---|---|---|---|---|
| 1 | 4 | 7 | 437 | 410 | 349 |
| 2 | 5 | 9 | 518 | 483 | 418 |
| 3 | 3 | 15 | 166 | 152 | 131 |
| 4 | 4 | 1 | 445 | 412 | 349 |
| 5 | 4 | 13 | 331 | 305 | 266 |
| 6 | 3 | 11 | 225 | 205 | 171 |
| 7 | 5 | 5 | 596 | 556 | 482 |
| 8 | 4 | 3 | 447 | 410 | 349 |
| 9 | 4 | 17 | 283 | 266 | 227 |
| Out | 36 | | 3,448 | 3,199 | 2,742 |
| 10 | 4 | 8 | 433 | 371 | 316 |
| 11 | 4 | 6 | 425 | 396 | 333 |
| 12 | 3 | 18 | 151 | 137 | 122 |
| 13 | 5 | 10 | 511 | 478 | 401 |
| 14 | 4 | 14 | 371 | 349 | 299 |
| 15 | 4 | 2 | 467 | 452 | 367 |
| 16 | 3 | 12 | 194 | 175 | 146 |
| 17 | 4 | 16 | 348 | 330 | 286 |
| 18 | 4 | 4 | 463 | 441 | 366 |
| In | 35 | | 3,363 | 3,129 | 2,636 |
| Total | 71 | | 6,811 | 6,328 | 5,378 |

No ratings: "not rated".

## Default tee

Blue, the longest set.

## The developer's calls

-   2026-12-19: "design a course for me as a private course like the course I designed (requires a
    code) ... study great golf architecture, the best courses in America, and what makes them
    great ... then come up with your own golf course design". The name, the land, the routing and
    every hole are Claude's; the code is "charm".
-   2026-12-19: "Please review this audit and make the suggested changes. Please also complete a
    holistic review based on it and figure out what things you should change and make those
    changes as well." (The rework above.) Then: skip the long strategy runs.

## Checks

-   `private_course.test.ts` "Line of Charm: the bold lines pay", with perfect strikes in calm air:
    18 (252 degrees carries the bay and finishes on fairway 15 m or more nearer than the safe
    line; 270 finds the corner bunker; the default aim is in the middle), 2 (cutting the corner
    gains 25 m), 5 (the driver carries; a 3-wood at the green finds the cross bunker; round it
    stays dry), 7 (only a full 3-wood clears the gorse; a lay-up leaves 160-190 m), 8 (over the
    chain is 20 m nearer), 11 (along the waste is 10 m nearer than the left), 3 (land short and
    right), 13 (the creek 8-10 m in front; a short pitch rolls back in), 14 (balls released on
    the walls run onto the green), the 12th's creek distance, the water's edges and the tees'
    distance from other greens.
-   With a steady player's misses (timing and power spread 2 %), before the developer asked to stop
    the runs: 5's two routes 0.09 strokes apart; 11's line along the waste 0.12 better than the
    middle; 13's corner cut and 14's driver the best lines; 8's moderate carry 0.06 better than the
    line down the fairway (its fairway beyond the chain was then widened); 7 and 18 were rebuilt
    after their runs and checked with perfect strikes.
-   Every green has its centre pin and three more (game pins: 3 % or less, 14 ft from the edge).

## New pipeline keys or theme

-   `pipeline/s07_greens.py` (optional keys, nothing changes without them): a `green_tiers` entry
    may give its line outright (`x`, `y` on it, `nx`, `ny` the unit normal towards the upper side,
    `drop_m`, `width_m`), and a hole may have several entries (the Biarritz's swale and the Double
    Plateau are two lines each); `green_bumps` (`{"hole", "bumps": [{x, y, a, s}]}`) gives a green
    designed rolls in place of the random ones, and keeps the pin's flat zone tight so it doesn't
    level them. The game's green model already took a list of tiers.
-   `private`, `waste_sand`, `gorse`, `green_tilt` and `tree_types_osm` are existing keys.
-   Theme `line_of_charm`: new palette file `assets-src/palettes/line_of_charm.json` (the
    `pasatiempo` colours with the gorse bush) and its tree and bush sheets.
-   No regression run needed: every other course is pinned to the pipeline that built it.

## Open items

1.  The Redan (3) runs off the back for the club the game picks from the Blue tee (the 6-iron,
    flown to the middle). That is the hole: take less club and land it short and right.
2.  The drivable 9th: a full driver at the green finishes beside it (sand or rough), not on it.
    As at Riviera, the lay-up left is the percentage play.
3.  Without `design/par3-club`, the club the game suggests on 6, 12 and 16 (picked by carry) runs
    10-30 m past the pin; with it, it holds.

## Sources

-   A. MacKenzie, *Golf Architecture* (1920), Project Gutenberg:
    https://www.gutenberg.org/ebooks/65319
-   GOLF, "Why Alister MacKenzie's 13 principles of golf course design remain timeless":
    https://golf.com/instruction/why-alister-mackenzie-13-principles-golf-course-design-remain-timeless/
-   The Caddy Shack, "Architect #22 - Max Behr" (the line of charm):
    https://thecaddyshack.blogspot.com/2007/05/architect-22-max-behr.html
-   Fried Egg Golf, "Golf Course Architecture 101, Part 1: Strategy":
    https://thefriedegg.com/golf-course-architecture-101-part-1-playability-width-options-strategy/
-   Fried Egg Golf, "Golf Course Architecture 101, Part 4: Greens":
    https://thefriedegg.com/golf-course-architecture-101-greens
-   Fried Egg Golf, "Golf Architecture 101: The Three (or Two?) Schools of Design":
    https://www.thefriedegg.com/podcasts/golf-architecture-101-the-three-or-two-schools-of-design
-   Fried Egg Golf, on Macdonald's ideal holes: https://www.thefriedegg.com/articles/ideal-golf-holes-cb-macdonald
-   LINKS Magazine, "Template holes": https://linksmagazine.com/template-holes/
-   The Augusta Chronicle, on Jones's par 5s:
    https://www.augusta.com/masters/story/news/augustas-par-5s-still-put-excitement-play-80-years-later
-   GOLF, Riviera (Thomas and Bell; the 10th): https://golf.com/courses/riviera-golf-top-100-courses/
-   Golf Digest 2025-26 (via WXYZ):
    https://www.wxyz.com/sports/2-michigan-courses-make-golf-digests-list-of-americas-100-great-golf-courses
-   GOLF, 2027 Top 100 in the US: https://golf.com/travel/designers-most-courses-golf-top-100-us-list/
-   The developer's audit of Line of Charm (PDF, 2026-12-19), not in the repo.
