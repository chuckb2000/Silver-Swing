# mysample1

Course id: `mysample1` (data folder `data/mysample1/`), branch `design/mysample1`.

## Build summary

Built 2026-12-14 in the design chat from a photo of the developer's own drawing of an
eight-hole course on lined paper. A private course: not on the course list, opened in bonus
mode with the code "sketch", and none of its rounds, eagles or hole-outs go on a
leaderboard (DECISIONS.md "A private course from a drawing"). The photo was straightened
and `pipeline/sketch_trace.py` traces the drawn shapes along the centre of the pen lines
(`sketch/seeds.json` says which shape is what; out: `sketch/shapes.json`, page pixels);
`make_mysample1.py` turns them into the usual raw inputs (an Overpass-style GeoJSON, a
made-up DTM and CHM, the card) and the pipeline does the rest. Rebuild:
`python3 pipeline/sketch_trace.py mysample1 && python3 data/mysample1/make_mysample1.py &&
make course NAME=mysample1`. All 16 hole and tee-set
measurements pass (they are the card). Every-course checks (`course_play.test.ts`, which
also runs on private courses) and `private_course.test.ts` pass.

## Facts

-   **Location:** none; drawn by hand. `state` `--` (not shown anywhere: the course isn't
    listed). Course id `mysample1`.
-   **Design:** the developer, 2026-12-14 (the drawing).
-   **UTM zone:** made-up spot, EPSG:32610 at x 500000 / y 5000000, as the practice ground.
    World 530 x 680 m: the page (1,100 x 1,510 px after straightening) at 0.365 m a pixel,
    64 m of lawn and trees round it. Theme `worcester_cc` (parkland). Wind 1-7 mph.
-   **Data:** the drawing (`sketch/sketch.jpg`, straightened) and the traced shapes
    (`sketch/shapes.json`); everything else is made up by `make_mysample1.py`.
-   **Water:** the creek, a red penalty area on the page; past the page edges it is plain
    water (out of bounds). Out of bounds is the edge of the page.
-   **Trees:** 1,307 made-up trees (375 on the page): clumps between the holes, a line along
    both banks of the creek, woods round the page; none within 16 m of a line of play,
    7 m of a fairway, 12 m of a green. About a fifth conifers. Eleven more by the creek are
    in `course_config.json` `drop_trees` (below).

## Scorecard

Made up from the drawing (pars the developer chose; yards measured at the chosen scale).

| Hole | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Total |
|---|---|---|---|---|---|---|---|---|---|
| Par | 4 | 3 | 4 | 5 | 3 | 4 | 4 | 3 | 30 |
| HCP | 4 | 7 | 5 | 1 | 6 | 2 | 3 | 8 | |
| Blue | 366 | 161 | 325 | 523 | 203 | 442 | 361 | 141 | 2,522 |
| White | 341 | 135 | 301 | 489 | 156 | 407 | 339 | 119 | 2,287 |

No ratings: "not rated".

## Default tee

Blue, the longer set (each hole's box farther from its green).

## The developer's calls

-   2026-12-14: the routing as read (1 up the left to the round green, 2 to the kidney
    green, 3 along the banana fairway, 4 down the right over the creek, 5 west to the
    two-lobed green, 6 north over the creek, 7 south over the creek, 8 west to the green
    by the creek); about 2,500 yd at par 30; parkland; the name mysample1; a code in
    bonus mode, off every leaderboard.
-   2026-12-14: the first trace (shapes filled as blobs, then smoothed) did not look like the
    drawing - green 6 where it meets its fairway, green 8 and its bunker, hole 1's bunkers
    and fairway ("you need a better tracing system"). Retraced with `pipeline/sketch_trace.py`,
    which follows the centre of each pen line; checked shape by shape against the photo.
-   2026-12-14: the developer asked whether the trees by the creek kept a player from
    reaching the 7th green. They did: from the right side of the fairway's last 30 m (61 of
    the 253 spots on a 3 m grid over its last 65 m) the club the game picks, struck perfectly
    at the middle of the green, went into them, and from 27 spots no club got over (the trees
    are 14-24 m tall and 10-35 m in front). Eight are dropped there and three more on the left of 4's crossing of
    the creek, where second shots from the left end of the first fairway hit them
    (`drop_trees`; the trees along the creek either side of these stay). Now no fairway spot
    on 7 is blocked; `private_course.test.ts` "the creek trees leave the way open" checks
    both holes.

## New pipeline keys or theme

-   `course_config.json` `"private": true` (s10 writes `"private": true` to course.json;
    default off, no other course has it). `pipeline/land.py` skips the daily rotation for
    such a course. No regression run needed (pinned courses).

## Open items

1.  The greens and fairways are as drawn, so big: green 4 is about 68 x 44 m and hole 6's
    lower fairway about 70 m wide. Recommendation: play it first; shrinking is a scale
    change in `make_mysample1.py` if wanted.
2.  Green 7 is read as a green (the circle with the flag) and an approach (the shape beside
    it, mown as fairway); the line between them was read as their edge, not a tier.
3.  The hatch marks were read as slopes: a rise from hole 1's neck up to green 1, the
    ground falling away past the marks in hole 3's bend (green 3 in a shallow bowl), and
    green 5's two lobes as tiers (the south one 0.6 m lower; the flag on the north one).

## Lessons

-   Fill-and-smooth tracing (flood fills on thickened ink, then openings and closings to tidy
    up) moves edges and swaps area between touching shapes; trace along the pen's centre line
    instead (`pipeline/sketch_trace.py`) and check every shape on a photo-beside-trace sheet
    (`data/<id>/build/sketch/`).
-   Ruled lines: take off the darkness of long, straight, level lines only where it is about
    the pixel's own (pen crossing a ruled line is darker and stays); how dark a ruled line looks
    depends on the light on the page.
-   A long shape cut into pieces by marks (stipple, wave marks in the creek) is best given a
    path down its middle in `seeds.json`; hatching that touches an outline is erased there.
-   Made-up trees kept off the lines of play can still wall off a green: where a fairway ends
    to one side of the line (7 turns left over the creek), the trees in the corner stand
    between the end of the fairway and the green. Fly the approach from every fairway spot
    before showing the course.
