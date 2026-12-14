# A course from a drawing

How to turn a photo of a course drawn by hand into a playable course (design chat,
2026-12-14; the first was mysample1, `docs/courses/mysample1.md`). Not a real place, so
CLAUDE.md hard rule 1 doesn't apply; the drawing is the only source and every shape must
match it.

The one rule that matters: **trace along the pen lines and check the result against the
drawing before showing it.** The first mysample1 trace filled blobs and smoothed them; the
developer saw at once that it didn't look like the drawing ("you need a better tracing
system").

## 1. Ask (one AskUserQuestion, before any work)

- The routing as read from the drawing (hole numbers by the tees, flags in the greens): send
  a picture with each hole's line from tee to green and the readings (two boxes per number =
  two tee sets; dotted shapes = bunkers; a wavy band = water; hatch marks = slopes).
- The total length and par (scale), the setting (parkland, links, desert ...: the theme and
  trees), the name (the course id), and whether it is private (a code in bonus mode, no
  leaderboards) or listed.

## 2. Straighten the page

    python3 pipeline/sketch_page.py <id> <photo>

Finds the sheet's white drawing area as four fitted edges (under a printed header; a thumb
over a corner is fine) and writes `data/<id>/sketch/sketch.jpg`, `page.json`, and
`data/<id>/build/sketch/corners.png`. Look at corners.png; if a corner is off, pass
`--corners TLx,TLy TRx,TRy BRx,BRy BLx,BLy` (photo pixels, upright). Don't commit the photo
itself if it shows anything about the developer (a printed letterhead, a desk): only the
straightened page.

## 3. Say what each shape is

`data/<id>/sketch/seeds.json` (mysample1's is the model): for every drawn shape a name, its
`kind` (green, fairway, bunker, tee, water), `hole`, and `seeds` - points inside it, in page
pixels of sketch.jpg. Read the points off a copy of the page with a 50 px grid drawn on it.

- A long shape that marks cut into pieces (a creek with wave marks, a bunker full of
  stipple): a `path` down its middle instead; every piece the path crosses is the shape.
- A shape split by its flag, a curl or a ruled-line remnant: a second seed in the other part.
- Hatching that touches an outline: an `erase` polygon round it (it would cut the shape).
- A gap too wide to close by itself: a `lines` entry across it.
- `pins`: the foot of each drawn flag, by hole. `hatch`: where slopes are drawn, for the ground.

## 4. Trace and check every shape

    python3 pipeline/sketch_trace.py <id>

It follows the centre of the pen lines (ruled lines and the red margin taken out by how they
look, stipple dropped, gaps closed where two line ends meet), and writes
`data/<id>/sketch/shapes.json` and photo-beside-trace sheets in `data/<id>/build/sketch/`
(`page.png`, `part_00.png` ... `part_11.png`). It stops on a shape that ran out through a gap
(`OPEN`): move its seed, give it a path, or add a line.

Look at every part sheet at full size, shape by shape: each traced edge on its pen line, every
bunker whole and apart from what it doesn't touch on paper, tees whole, the creek without
gaps. Fix with seeds/paths/erase/lines and run again until every shape matches.

## 5. Build

- `data/<id>/make_<id>.py`, copied from `data/mysample1/make_mysample1.py`: the scale `S`
  (m per page px, so the back tees come to the agreed length), `PARS`, `SI`, `BENDS` (the
  fairway's middle at each turn of each hole, page px), the ground (rolling, water in a shallow
  valley, a slope for each hatch), the trees (none on the lines of play or the shapes).
- The made-up trees must not wall off a green: from every spot on a hole's last fairway, the
  club the game picks, struck perfectly at the middle of the green with no wind, touches no
  tree (and on a par 5, a second shot from the first fairway reaches the next one). mysample1's
  7th had trees in the corner where its fairway ends to one side of the line;
  `private_course.test.ts` "the creek trees leave the way open" is the check to copy. Drop the
  trees in the way with `course_config.json` `drop_trees` (x, y from `trees.json`, a reason).
- `data/<id>/course_config.json` like mysample1's: `private` if private, the tee sets (Blue =
  the box farther from the green), `default_tee` the longest, `green_tiers` for a drawn tier,
  the theme for the setting.
- `python3 data/<id>/make_<id>.py && make course NAME=<id>`: every hole passes yardage
  validation (the card is measured from the same shapes).

## 6. Compare the course with the drawing, then show it

Render the built course's terrain (and trees) over the page's area at the page's size, put it
beside sketch.jpg, and look at the whole page and close up at every tricky spot (greens
touching fairways, bunkers beside greens, water). Only then send the developer the
side-by-side.

## 7. Into the game

- Private: add the course to `PRIVATE_COURSES` in `game/src/data/privateCourses.ts` with its
  code's hash (`codeHash("code")`); `private_course.test.ts` and the every-course checks pick
  it up. Listed: `make land NAME=<id>` as for any course.
- Tests: `npx tsc --noEmit -p .`, `npx vitest run tests/unit/private_course.test.ts
  tests/unit/course_play.test.ts -t "<id>|private"`, the e2e `private_course.spec.ts` for a
  private course. `docs/courses/<id>.md`; a branch and a PR; merge only on "merge".
