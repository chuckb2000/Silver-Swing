# Line of Charm

Course id: `line_of_charm` (data folder `data/line_of_charm/`), branch `design/line-of-charm`.

## Build summary

Designed and built 2026-12-19 in the design chat. The developer asked for a private course like
mysample1, designed by Claude after a study of golf architecture: the best courses in America,
what makes them great, and the literature on strategy and design. It is an original 18-hole course
on a made-up property (no real place, so nothing to trace), par 71, 6,723 / 6,268 / 5,344 yd.
Private: not on the course list, opened in bonus mode with the code "charm", and none of its rounds,
eagles or hole-outs go on a leaderboard (DECISIONS.md "A private course from a drawing", "Line of
Charm").

The design is `design.py`: the routing, each hole's line, tees, fairway widths, bunkers, waste,
green (size, angle, tilt, surround) and features, with the idea behind each hole and the course it
comes from. `make_line_of_charm.py` turns it into the usual raw inputs (an Overpass-style GeoJSON,
a made-up DTM and CHM, the card) and the pipeline does the rest. Rebuild:
`python3 data/line_of_charm/make_line_of_charm.py && make course NAME=line_of_charm`
(`--plan` also writes `build/plan.png`). All 54 hole and tee-set measurements pass (they are the
card). The every-course checks (`course_play.test.ts`) and `private_course.test.ts` pass,
including "Line of Charm: the bold lines pay", which checks in the game's physics that the
strategic choices below work as described.

## Facts

-   **Location:** none; designed for the game. `state` `--` (not shown: the course isn't listed).
-   **Design:** Claude, 2026-12-19, for the developer, after MacKenzie, Macdonald and Raynor,
    George Thomas, Max Behr, George Crump and William Flynn (below).
-   **UTM zone:** made-up spot, EPSG:32610 at x 520000 / y 5000000. World 1,600 x 1,480 m;
    the property about 1,435 x 1,390 m inside the boundary, woods round it. Theme `pasatiempo`
    (pines, oaks, white sand). Wind 1-7 mph.
-   **Land:** a sandy heath in the north and north-east (5-7: dune hummocks, blowouts), falling
    south to a lake (16-18) and west to a creek, the barranca (2, 11-13). Clubhouse on a knoll in
    the middle (58 m); the lowest ground is the lake (40 m).
-   **Water:** the barranca and the lake, both red penalty areas.
-   **Sand:** 55 bunkers (few for the length; the ground and the angles do most of the work),
    waste areas on the line of play on five holes (`waste_sand`, surface 18) and 12 sandy
    blowouts between the holes, played as waste.
-   **Trees:** 13,079 made-up trees (about 70 % conifers): stands between the holes, oaks by the
    creek and the lake, woods outside the boundary; none on a line of play, an approach or a
    green's surround, except one oak on purpose (10).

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
    one-shotters; little walking between greens
    and tees; every hole different; little blindness; a natural look; heroic carries, always with a
    way round; variety of shots (long, short, running); no lost balls; a course that pleases the
    beginner and tests the best player.
-   **Three schools**, best blended: strategic (choose your line), penal (carry it or else: Pine
    Valley, where Crump still kept the carries from the fairway modest) and heroic (Cypress Point's
    16th, with MacKenzie's way round).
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

-   **Routing:** two loops of nine from the clubhouse (1 and 10 start beside it; 9 and 18 finish
    near it). The holes point all round the compass, so the wind comes from every side over a
    round.
-   **Par 71, 36 out / 35 in:** four par 3s (133-225 yd: a wedge, a mid-iron, a long iron and a
    wood), four par 4s under 375 yd (5, 9, 14, 17; 9 is drivable), three par 5s (2 reachable in two
    from the inside of its first corner, 13 from a good drive, 7 a three-shotter), and long par 4s
    (4, 8, 15, 18) as the hardest holes.
-   **Every hole asks one question, and every hazard has a way round.** The bold line (the line
    of charm) is shorter or opens the green; the safe line is always there and costs a shot's
    worth of distance or angle.
-   **Templates where the land suits them,** none copied: Redan (3), Principal's Nose (4), Sahara
    (5), Cape made of sand (8), Eden green (10), Road (11), Short (12), Punchbowl (14), Double
    Plateau (15), Leven (17), Cape (18), plus a Cardinal (2), Hell's Half Acre (7), a Riviera-style
    drivable par 4 (9) and a Cypress-style heroic par 3 (16).
-   **The last three holes** run along the lake: a heroic par 3, a short par 4, and a long par 4
    home (George Thomas wanted a fine par 4 to finish).

## Holes

### 1. Handshake (par 4, 404 / 376 / 316 yd, stroke index 7)

MacKenzie's one-bunker hole. A wide, downhill opener whose only bunker is cut into the front right
of a green angled from front left to back right: drive down the left, by the pines, and the green
opens along its length; drive safely right and the approach must carry the bunker to the shallow
side. After: MacKenzie, *Golf Architecture*: "the value of one bunker".

### 2. Cardinal (par 5, 519 / 489 / 423 yd, stroke index 9)

A double dogleg right up the barranca. The tee shot can cut the corner over a sandy waste on the
inside of the first bend (the barranca waits on the outside); the second must choose a side of a
cross-bunker on the second bend; the green is long and tilted towards the creek, best found from
the left. Reachable in two only from the waste side of the first corner (a driver cut over it
finishes about 40 m nearer). After: Prestwick's 3rd (Cardinal) and Macdonald's version.

### 3. Redan (par 3, 166 / 153 / 134 yd, stroke index 15)

The green is set at 45 degrees to the shot, from front right to back left, and falls away to the
back left at 2.4 %, with a deep bunker under its front left. A
shot flown to the middle runs off the back; the clever one lands short, on the front right or the
bank beside it, and runs on along the green. After: North Berwick's 15th; the 4th at the National.

### 4. The Nose (par 4, 445 / 414 / 349 yd, stroke index 1)

A Principal's Nose: two pot bunkers on a mound split the fairway at the drive. Left is wide and
safe; right, between the nose and the waste, is narrow. The green is angled to open from the right
and a bunker guards its front left, so the narrow side is the line of charm. After: the 16th at
St Andrews; the centreline hazards of the Golden Age.

### 5. Sahara (par 4, 331 / 305 / 266 yd, stroke index 13)

A short par 4 with a heroic carry. A sandy blowout fills the direct line from the tee; carry it and
the ball runs on to within a pitch of a small, crowned green; go round it on the fairway to the
right and the approach is a full shot, not a pitch. After: Royal St George's 4th (Sahara);
MacKenzie's rule of a heroic carry with a way round.

### 6. Long (par 3, 225 / 206 / 173 yd, stroke index 11)

A long one-shotter that leaves the ground open: no sand in front, a swale across the approach to
stop a weak running shot, a big two-tier green, bunkers on the right and pines on the left.
MacKenzie wanted brassie shots as well as pitches. After: the long par 3s at Merion and
Shinnecock.

### 7. Hell's Half Acre (par 5, 596 / 556 / 482 yd, stroke index 5)

A three-shotter crossed by a band of sand and scrub at the second shot. From a good drive the carry
over it is about 140 yards; a poor drive leaves a longer carry or a lay-up short of the sand. The
green sits up on a small plateau. After: Pine Valley's 7th.

### 8. Sand Cape (par 4, 446 / 409 / 348 yd, stroke index 3)

A dogleg left whose inside corner is a diagonal chain of bunkers: the more of it you carry, the
shorter the approach, and a drive aimed over it that comes up short finds sand. Bail out right
and play a long iron to a big green that is open in front for a running shot. After: the Cape idea
made with sand; MacKenzie's ideal two-shotter.

### 9. Charm (par 4, 280 / 264 / 227 yd, stroke index 17)

A short par 4 the long hitter can drive: a narrow green angled away from the tee, a big bunker short
right of it on the direct line, and a crescent bunker in the middle of the fairway that looks like
the target and isn't. The best place to lay up is well left, from where the green runs straight
away from you. A full driver at the green finishes beside it, in sand or rough, for a delicate
pitch. After: George Thomas's 10th at Riviera.

### 10. Lone Oak (par 4, 397 / 371 / 316 yd, stroke index 8)

Downhill from the clubhouse, a dogleg right round one big oak on the inside of the corner. The
line of charm is over the oak's shoulder; the safe line is left. From the right side at 165-180 m
the oak stands in the way (a stymie, on purpose). The green is an Eden: wide, shallow, falling
from back to front, guarded by a deep bunker front left and one behind. After: the 11th at St
Andrews; well-placed trees, as on Pebble Beach's 18th.

### 11. Road (par 4, 425 / 396 / 333 yd, stroke index 6)

A dogleg right with trouble all down the right (a sandy waste, and the barranca behind the green).
The green runs from front right to back left behind a deep pot bunker: drive close to the trouble
and the approach runs along the green; play away from it and you come in over the bunker to the
green's narrowest part. After: the 17th at St Andrews; the 7th at the National ("St Andrews").

### 12. Short (par 3, 133 / 122 / 107 yd, stroke index 18)

A little green over the barranca, ringed by bunkers. Only a wedge, but the target is small and
every miss is sand. After: Royal West Norfolk's 4th; Macdonald and Raynor's Short; Merion's 13th.

### 13. The Creek (par 5, 519 / 486 / 409 yd, stroke index 10)

A par 5 that two excellent shots can reach: a dogleg left with the barranca along the inside and
across the front of the green. From a good drive (about 200 m left) a 5-wood holds the green and a
3-wood runs through; or lay up right of the creek and pitch across it. After: Augusta's 13th and
15th; Bobby Jones's "reachable by two excellent shots".

### 14. Punchbowl (par 4, 371 / 349 / 299 yd, stroke index 14)

A drive along a hogsback: a fairway that falls away on both sides, so only the middle keeps the
ball up. The green lies in a bowl that gathers shots to it, with the lake beyond the rim. Bunkers
few; the ground does the work. After: the Punchbowl greens of the old links; the hogsback holes.

### 15. Double Plateau (par 4, 467 / 432 / 367 yd, stroke index 2)

The longest par 4: a dogleg left with bunkers on the inside of the corner. The green is two
plateaus, left low and right high, so where the flag is decides which side of the fairway you want:
come in along the plateau the hole is on. After: Macdonald and Raynor's Double Plateau.

### 16. Heroic (par 3, 191 / 174 / 144 yd, stroke index 12)

The direct line is all water, to a green on a point with the lake in front and left. There is a way
round, as at Cypress Point: a landing strip on the right, along the shore, for a pitch in. After:
Cypress Point's 16th (MacKenzie and Marion Hollins).

### 17. Leven (par 4, 348 / 330 / 286 yd, stroke index 16)

A short par 4 with the lake along the left of the drive and a big dune-bunker in front of the right
of the green. Hug the lake and the green opens; play safe to the right and you must come in over
the dune. After: the 7th at Lundin Links (Macdonald's Leven).

### 18. Cape (par 4, 460 / 436 / 365 yd, stroke index 4)

A bay of the lake fills the inside of the dogleg, its shore running away from the tee on a
diagonal, so the player chooses how much water to carry: the more of it, the shorter the second
(about 177 m left down the safe line, 155 m over the most of it that the fairway allows; further
left is the bank and the water). Played safely round the bay, the driver runs into a bunker at the
corner. The green is big and tilted towards you, with sand left and right; the second climbs to the
clubhouse. After: the Cape (the 14th at the National Golf Links; Pebble Beach's 18th); George
Thomas.

## Scorecard

Made up with the design; yardages measured from the tee boxes along the hole lines as s06 measures
them.

| Hole | Par | SI | Blue | White | Red |
|---|---|---|---|---|---|
| 1 | 4 | 7 | 404 | 376 | 316 |
| 2 | 5 | 9 | 519 | 489 | 423 |
| 3 | 3 | 15 | 166 | 153 | 134 |
| 4 | 4 | 1 | 445 | 414 | 349 |
| 5 | 4 | 13 | 331 | 305 | 266 |
| 6 | 3 | 11 | 225 | 206 | 173 |
| 7 | 5 | 5 | 596 | 556 | 482 |
| 8 | 4 | 3 | 446 | 409 | 348 |
| 9 | 4 | 17 | 280 | 264 | 227 |
| Out | 36 | | 3,412 | 3,172 | 2,718 |
| 10 | 4 | 8 | 397 | 371 | 316 |
| 11 | 4 | 6 | 425 | 396 | 333 |
| 12 | 3 | 18 | 133 | 122 | 107 |
| 13 | 5 | 10 | 519 | 486 | 409 |
| 14 | 4 | 14 | 371 | 349 | 299 |
| 15 | 4 | 2 | 467 | 432 | 367 |
| 16 | 3 | 12 | 191 | 174 | 144 |
| 17 | 4 | 16 | 348 | 330 | 286 |
| 18 | 4 | 4 | 460 | 436 | 365 |
| In | 35 | | 3,311 | 3,096 | 2,626 |
| Total | 71 | | 6,723 | 6,268 | 5,344 |

No ratings: "not rated".

## Default tee

Blue, the longest set.

## The developer's calls

-   2026-12-19: "design a course for me as a private course like the course I designed (requires a
    code) ... study great golf architecture, the best courses in America, and what makes them
    great ... then come up with your own golf course design". The name, the land, the routing and
    every hole are Claude's; the code is "charm".

## Checks

-   Each hole's choices played in the game's physics (perfect strikes, calm): on 18 the driver
    down the first leg finishes in the corner bunker, 177 m out; aimed 4, 8 and 12 degrees over
    the bay it finishes on the fairway 167, 160 and 155 m out. On 2 cutting the corner gains
    40 m. On 5 the driver carries the blowout to 59 m out; the 3-wood at the green finds it; round
    it to the right stays dry. On 7 the drive stays short of the sand; a 7-iron carries it, a
    9-iron doesn't. On 3 a 7-iron to the middle holds; a 6-iron runs off. These are
    `private_course.test.ts` "Line of Charm: the bold lines pay".
-   From every fairway spot within 215 m of each green, the club the game picks at the middle of
    the green is clear of trees, except on 10 from the right at 165-180 m (the oak).
-   Every green has its centre pin and three more (game pins: 3 % or less, 14 ft from the edge).

## New pipeline keys or theme

None. `private`, `waste_sand`, `green_tilt` and `green_tiers` are existing keys; the theme is
`pasatiempo`. No regression run needed (pinned courses).

## Open items

1.  The Redan (3) runs off the back for the club the game picks from the Blue tee (the 6-iron,
    flown to the middle). That is the hole, but the player has to learn it: take less club.
2.  The drivable 9th: a full driver at the green finishes beside it (sand or rough), not on it;
    an overswing can reach the green but the narrow green rarely holds it. As at Riviera, the
    lay-up left is the percentage play.
3.  On the long par 3s (6, 16 from the Blue tee) the club the game picks lands on the green and
    can run through: the game picks by carry.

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
-   Tom Doak, *The Confidential Guide to Golf Courses* (Pine Valley's carries; Riviera's 10th).
