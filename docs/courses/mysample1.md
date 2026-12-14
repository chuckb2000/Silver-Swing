# mysample1

Course id: `mysample1` (data folder `data/mysample1/`), branch `design/mysample1`.

## Build summary

Built 2026-12-14 in the design chat from a photo of the developer's own drawing of an
eight-hole course on lined paper. A private course: not on the course list, opened in bonus
mode with the code the developer chose ("sketch"), and none of its rounds, eagles or
hole-outs go on a leaderboard (DECISIONS.md "A private course from a drawing"). The photo
was straightened and the drawn shapes traced (`data/mysample1/sketch/shapes.json`, page
pixels); `make_mysample1.py` turns them into the usual raw inputs (an Overpass-style GeoJSON,
a made-up DTM and CHM, the card) and the pipeline does the rest. All 16 hole and tee-set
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
-   **Trees:** 1,306 made-up trees (379 on the page): clumps between the holes, a line along
    both banks of the creek, woods round the page; none within 16 m of a line of play,
    7 m of a fairway, 12 m of a green. About a fifth conifers.

## Scorecard

Made up from the drawing (pars the developer chose; yards measured at the chosen scale).

| Hole | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Total |
|---|---|---|---|---|---|---|---|---|---|
| Par | 4 | 3 | 4 | 5 | 3 | 4 | 4 | 3 | 30 |
| HCP | 4 | 7 | 5 | 1 | 6 | 2 | 3 | 8 | |
| Blue | 362 | 162 | 326 | 523 | 203 | 438 | 362 | 143 | 2,519 |
| White | 340 | 135 | 301 | 489 | 157 | 406 | 339 | 120 | 2,287 |

No ratings: "not rated".

## Default tee

Blue, the longer set (each hole's box farther from its green).

## The developer's calls

-   2026-12-14: the routing as read (1 up the left to the round green, 2 to the kidney
    green, 3 along the banana fairway, 4 down the right over the creek, 5 west to the
    two-lobed green, 6 north over the creek, 7 south over the creek, 8 west to the green
    by the creek); about 2,500 yd at par 30; parkland; the name mysample1; a code in
    bonus mode, off every leaderboard.
-   2026-12-14: green 2's top lobe was missing from the first trace (fixed); green 6
    checked again after its flag spike and the bunker hook were taken out.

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

-   Tracing a photo: keep only the dark pen cores (the paper's ruled lines are lighter), seal
    faint outlines with thicker walls and grow back, fill bunkers from their own ring (the
    stipple splits a flood fill), and cut flag poles and neighbours' strokes off with an
    opening. Check the overlay against the drawing before building.
