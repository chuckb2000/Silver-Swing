# Decisions log

Changes from the starting values in CLAUDE.md, and choices the spec left open. Newest first within each area. Date: 2026-10-18 (first build session, then the first and second playtests).

## Overnight requests (developer, 2026-10-19/20; branch `design/overnight`)

The developer was away overnight and asked for the work not to stop for permission, so the calls below are the design chat's, for review.

### Swing and physics

- **Meter speeds up toward 100 %** (developer: "the meter should accelerate as it gets closer to 100. Then the speed it comes back ... should be the speed it was going when the second click ... no faster than you had it going originally").
  - The cursor's speed grows in step with its position, from the current starting speed at 0 % to the original speed at 100 %, and holds that speed to 110 %.
  - The original speed is the spec's trip time: 1.2 / 1.0 / 0.8 s per 100 % on Easy / Normal / Pro. The starting speeds stay 2.0 / 1.6 / 1.25 s.
  - After tap 2 the cursor comes back at the speed it had at tap 2.
  - **Peak speed halved back** (developer, 2026-10-20 playtest: "the meter gets going a little too fast now ... split the difference"): the speed at 100 % is now halfway between the old constant speed and the spec's, 1.6 / 1.3 / 1.0 s per 100 % on Easy / Normal / Pro (was 1.2 / 1.0 / 0.8). The starting speeds are unchanged.
  - With these speeds a full swing reaches 100 % in 1.44 s on Normal (1.79 s Easy, 1.12 s Pro; a constant meter at the starting speed took 1.6 s on Normal), and a 30 % chip comes back at 87 % of a full swing's return speed (86 % on Easy and Pro). Recomputed from `src/data/difficulty.ts` in the afternoon review, 2026-10-20 (the note had said 1.25 s and 74 %, the figures before the peak speed was halved back).
  - `SwingMeter.tapTimes` gives the robot golfer exact tap times.
- **Only the dead centre of the green zone goes straight** (developer). Inside the zone, a tap off centre curves the ball that way, in proportion to the offset. At the zone's edge the curve is 0.4 × the club's curve factor: a driver curves 0.8°, about 3 yd, half the smallest yellow miss. Putts start up to 0.25° off line at the edge.
  - The inner 30 % of the zone still says "perfect".
  - The rest of the zone says "great!", with a "tiny draw" or "tiny fade" line.
- **Topspin rolls less:** first-bounce speed × (1 + 0.10 × spin), was × 1.15, and roll deceleration × (1 − 0.15 × spin), was × 0.75. A driver with full topspin now rolls 36.6 yd instead of 43.2 yd (−15 %). Backspin is unchanged.
- **Wind unchanged** (developer: "if that's the case as is, ignore my comment"). A 6 mph direct crosswind already moves a driver 5.3 yd at landing and about 7 yd at rest, inside the developer's 4-6 yd reference, so no change was made. Unit test: `physics.test.ts`.

### Pins

- **Pins further from the edge** (developer: "a little too close to the edge"): extra pins are now at least 14 ft (4.27 m) from every edge. A green too small for three such pins steps down to 12 ft, then 10 ft. Over 85 % of extra pins are at 14 ft.

### Names and leaderboards

- **No duplicate names** (developer: "Don't let people use the same name on the leaderboard").
  - Each copy of the game makes a private player key (16 characters, stored in settings).
  - A name on the shared boards belongs to the first key that uses it (server table `names`). Names already on the board with no key are claimable once.
  - The name box checks the name online and refuses one another device holds.
  - The same person on a second device copies the player code (settings) across. One key holds at most 8 names (a family computer).
- **Nobody as "player"** (developer): the name box refuses "player". Unnamed rounds never go to the shared board, and the server hides any stored as "player". A player with no name is asked for one at "tee off" (they may skip it).
- **Recent eagles and most birdies** (developer).
  - **Recent eagles list:** player, course, hole and date for every eagle or better, newest first (by the time the server received it, so a phone's wrong clock can't reorder the list).
  - **Live reporting:** an eagle is sent the moment the ball drops, so it counts even if the round is never finished (developer's follow-up). An unnamed player is asked for a name on the hole-complete panel.
  - **Most birdies in a round:** player, course, number, date. Birdies or better are counted, from non-casual rounds of any length.
  - **Not split by course for now:** both lists cover every course, but every row keeps its course, and the server accepts `?course=` for a later split.
  - **Casual rounds are kept off both lists.**
  - **Server:** tables `eagles` and `names`, and columns `owner`, `birdies` and `casual` on `rounds`. The server creates them itself on the first request after a deploy (schema version in table `meta`), then counts birdies and eagles in old rounds 10 at a time. Every request stays under the free plan's 50 database queries.
  - **No manual database step is needed.**

### Loading

- **The freeze when loading a course** (developer: "often freezes when I try to load a course for the first time"). Phaser reuses a scene object when it restarts, and the HUD kept the texts of the previous round, which were destroyed by then. The second round in a tab, which is what loading another course after a round starts, threw inside the game loop and froze the game. The HUD and play scenes now reset their state in `create()`.
- **Load hardening:**
  - the course screen shows load progress;
  - after 20 s with no progress it offers a reload, which reopens the same course;
  - every file gets 3 tries;
  - a load overtaken by another stops quietly;
  - menus work after a failed load;
  - "continue round" has the same watchdog.

### Course data

- **Tees centred on their boxes** (developer: "the tee on langston number 2 is barely on the tee box. Nearly every tee on langston isn't actually in the center ... should be checked on every course").
  - The virtual tee was the box centroid, moved along the hole line to match the card. That centroid lies outside L-shaped or curved boxes, and the move could reach the box edge.
  - The tee is now the box's pole of inaccessibility (the point deepest inside it).
  - A move to match the card stays on the box's centre ridge: points at least 85 % as deep inside the box as the deepest point across it. It also stays clear of the edge by 2.5 m or half the box's inscribed radius, whichever is more (at most 70 % of that radius on a narrow box, so a strip that tapers toward the back keeps a usable centre line).
  - **Clear of trees:** a tee is now clear when a perfect drive misses the trees aimed both at the middle of the fairway and straight down the hole line (the game's line aim). The line check was added because centring the Tualatin 11 tee put the line through a 26 m oak's crown.
  - Every course was rebuilt; yardage changes are in each `validation_report.md`.
  - **Tee positions on main:** 75 of the 333 tees stood less than half the box's depth from its edge.
  - **Tee positions now:** 5 do. They sit 2.2-3.0 m inside a long box, at the end of its centre line. The 6 tees with no mapped box are unchanged open items (East Potomac Blue 13 and Red 5, 6 and 8, Oswego Lake 3).
  - **Cost to yardage:** 11 holes went from pass to flag (3-8 %): East Potomac Blue 5, 9, 16 and 11 White; Langston 2 Royal, 13 White and 14 White; Indian Island 1 and 5; Waverley 6 and 11.
  - **Over 8 %:** only holes the developer accepted earlier.
    - Tualatin 10 from the back tee is now +8.3 % (was +7.0 %): the tee moved 2.5 m back onto the box's centre line. Accepted by the developer (2026-10-20).
    - The others: East Potomac Blue 15 and Red 8, Langston 6 Royal, Tualatin 8, Eastmoreland 17 White and Waverley 17 (Waverley 17's tee moved back by the developer on 2026-10-21: now -3.2 %, a flag).
- **Rounded fairway corners** (developer: "jagged corner should be removed from the fairway ... even if the OSM was jagged"). Fairway outlines are smoothed (resampled every 0.5 m, Gaussian with σ = 4 m along the outline) before rasterising. Each fairway keeps its original shape within 2 m of a green, so approaches still meet the green. A smoothing that changes a fairway's area by over 10 % is skipped. Edges move at most 3.2 m (Langston, Indian Island, Oswego Lake, Franklin measured), inside the spec's 5 m per side for surface edges. σ = 6 m would round more but reaches 4.8 m.
- **Langston 16 and 17:** the three lidar trees standing in those fairways are removed (`drop_trees`).
- **East Potomac Blue 10:** the two lidar trees at the front of the tee box are removed (`drop_trees`). They drew over the box beside the aim line. The rest of the row along the cart path stays.

## Third playtest (developer, 2026-10-19)

- **Regression check only for pipeline code** (developer, 2026-10-19): course chats rebuild every existing course only when they changed code in `pipeline/`, once before asking to merge, and compare against the committed files (no "before" rebuild). Data, config and scorecard changes for their own course skip it. Rebuilding every course (East Potomac is slow) was holding up three course chats at once.
- **Tracing Google or Bing screenshots** (developer, 2026-10-19): allowed. The developer takes on the terms-of-service risk; the New York State imagery for Indian Island was too poor to trace well. Conditions in CLAUDE.md 5.1 and docs/COURSE_BUILD.md rule 1.2: the developer supplies the screenshots, each is georeferenced (>= 3 control points, fit error reported), traced features carry `source=google`/`bing` and are listed in the validation report, and none of it goes into OpenStreetMap.
- **Quitting a round** (developer, 2026-10-19): a "menu" button beside the wind panel opens the pause menu (before only Esc did, so a phone couldn't): resume, settings, save & exit (the round is kept and continues from the title screen) and quit round (after a confirm: the round is discarded, not saved, not on the leaderboard).
- **Settings during a round** (developer, 2026-10-19): opened from the pause menu, settings show only units, input latency, volume, sound and pixel size. Hand, difficulty, the OB rule (E-5) and the casual rules are fixed when the round starts (`Round.cfg.settings`) and are hidden, with a note to change them from the title screen. The golfer sprite and the miss words now read the round's hand, not the live setting, so they always match the ball.
- **Bunker label:** a greenside bunker lie reads "bunker" (it overflowed the info panel).
- **Swing meter:** no white mark at the zone centre. Taps are counted 30 ms early (`DISPLAY_LAG_MS`, on top of the latency setting): the cursor on screen trails the real one by about a frame plus input delay, so the perfect spot sat about 2 % of the bar right of the green box at Normal speed.
- **Aiming keeps the view:** after dragging the view, aiming no longer snaps the camera back to the golfer; it only follows if the landing marker would leave the screen.
- **Name at the end of the round:** the summary has a name button (orange "enter your name" while the name is still "player"); the round is sent to the shared leaderboard when the player leaves the summary, so a new name goes with it. The name is remembered for the next rounds.
- **Banned words:** `src/save/names.ts` (shared by the game and the server): strong words refused anywhere in a name, mild words (ass, dick, ...) only as a whole word, after replacing look-alikes (1/!/| as i or l, 0 o, 3 e, 4/@ a, 5/$ s, 7 t ...), removing spaces and dots and collapsing repeated letters. The name box refuses such names; the server stores them as "player" and shows "player" for any already stored. Known false positive: names containing a strong word (Scunthorpe).
- **Wedges release a little more:** full-shot roll-out PW 5 yd (was 4), GW 4 (3), SW 3 (2), LW 2 (1); short swings get extra release (`chipRelease`, x1.4 at a 10 % swing, fading to x1 at full), not from bunkers. A 10 m sand-wedge chip now rolls about 1.1 m on the green (was 0.4), a pitching-wedge chip 1.7 m (0.8).
- **Title screen (option C, developer's pick after seeing a side-view panorama):** behind the title menu, a rotating set of course views drawn exactly as in the game (sprites/title/<id>.png, 720 x 400 around each course's card green, one per place, rendered by `assets-src/course_cards.py`); each drifts slowly for 9 s and cross-fades into the next, slightly darkened; twice the size on a tall phone screen. The course fly-over stays behind the other menus (and is the fallback). The logo is a silver lidded loving cup with tall handles and a golf ball on the lid, on a wooden plinth (`sprites/trophy.png`, `assets-src/title_art.py`), beside the title (above it on a narrow screen).
- **Highland Links tee boxes:** grown 1.5 m per side (`tee_grow_m`; the OSM boxes were 25-50 m2) and a moved virtual tee is kept 2 m inside its box (`tee_inset_m`; hole 1 sat on the front edge). Yardages unchanged in status (hole 1 259 yd vs card 250, +3.7 %, as before). Other courses are unaffected (the keys default off).

## Pin positions and meter (developer, 2026-10-19)

- **More pin positions** (developer: "every pin being in the center of the green will get boring"). Every green keeps its centre pin (course.json `pin`) and gets up to three more, found by the game from the same green model the physics uses (`src/systems/game/pins.ts`), so every course has them without a rebuild. Rules: on the green and at least 10 ft (3.048 m) from every edge (developer); no steeper than 3 % within a club-length of the cup (the green model tilts 1-3 % with undulations; superintendents keep hole locations under about 3 % at stimp 10); at least 15 ft apart. For interest each green gets, where it allows, one hard pin (tucked near a bunker, water or out of bounds, or close to an edge), one easy pin in open space and one medium pin, each in a part of the green (front / middle / back, left / right of the line in) the others don't use. Every green on every course has 3 or 4 locations; finding them takes 50-320 ms per course.
- **A mix every round** (developer: "a way to ensure every round gets a mix of pin positions"): when a round starts it gets a pin sheet like a superintendent's (`pinSheet`): about a third front, middle and back pins and about a third easy, medium and hard ones, never three holes in a row at the same depth, the centre pin on only a few holes, and a different pin when the same green comes round again (a 9-hole course played twice). Seeded by the round, so the sheet differs from round to round; the pins are stored in the round (`RoundConfig.pins`), so a resumed round keeps them, and a round saved before this plays the centre pins. The hole intro names the pin ("pin back right").
- **Meter: a line at the middle of the green** (developer: "a dash in the middle of the green to show where is optimal to hit", then "fully vertical within the meter"): a dark line the full height of the bar at the zone centre. (The white centre line removed after the third playtest was a different, brighter mark.)
- **Meter: no jump back after a tap** (developer: "it jumps back after you click it. This shouldn't be there, part of it is timing it up"). The 30 ms display-lag allowance from the third playtest is gone: a tap counts at the moment it happens (its event time), so the cursor stops where it was. The input-latency setting (default 0) still shifts taps for anyone who wants it.
- **Meter: no ghost tick** (developer: "bars on the meter showing the optimal-ish percentage of power"): the faint line at the last shot's power is removed (spec 6.2 and 6.4 asked for it). The 25 / 50 / 75 / 100 scale marks stay.

## Eastmoreland requests (2026-10-19)

- **Flowering shrubs, trees.json `c: 3`** (request 1, for the Crystal Springs Rhododendron Garden): a sheet `sprites/shrubs.png/json` from `assets-src/shrubs.py` (run by `make assets`), frames `s_<w>_<h>_<variant>` on their own grid (6-24 px wide, 4-20 px tall). A bush is a low, lumpy mound of leaf clumps lit from the upper left, with round trusses of blossom spaced over the top and the lit side and a dark outline. Variant = index in trees.json % 8: pink, magenta, purple, white, red, coral, pale pink, and one not in flower, so the pipeline sets each bush's colour by its place in the list (as with the cherries). The size choice (`shrubKey` in `src/ui/shrubs.ts`, `shrub_key` in shrubs.py, kept the same and tested) uses the crown width and 0.6 x width + height x 1.4 px, so a 2 m bush shows its top and front. Loaded only when a course has `c: 3`; physics treats it as a deciduous tree; course cards draw it too. `shrub(W, H, variant)` draws one at any size for the putting views. The pipeline side (exporting the garden bushes as `c: 3` and dropping the flat paint) is the course chat's.

## East Potomac requests (developer, 2026-10-19)

- **Places with several courses:** courses sharing a `group` in courses/index.json show as one card for the place (its logo, "N courses"); tapping it shows the place's courses as cards. Chosen over a course row on the new-round screen because each course has its own holes, par, tees and card art, and it matches the state → course step.
- **Logos:** the place's logo (`east_potomac`, the memorial) on its card; each course on a disc in its colour (`east_potomac_blue`, `_white`, `_red`; the developer preferred the disc to a coloured outline). A course without its own logo falls back to its place's.
- **Tees:** a tee row on the new-round screen when a course has more than one tee set; the choice is remembered per course (settings `tees`) and the leaderboard gets a tee tab for such courses. The developer wants East Potomac Blue to play the Blue tees by default: its `defaultTee` in the course data (East Potomac chat).
- **Unrated tees** (rating 0, the par-3 Red course) show "not rated".
- **Flowering trees:** trees.json `c: 2` trees are drawn from their own sprite sheet (`sprites/blossom.png`, `assets-src/blossom.py`, run by `make assets`): an umbrella crown of blossom clusters with branches showing, three varieties (Yoshino, Kwanzan, Akebono) by tree index. Same size grid and choice as deciduous trees, which they fall back to; physics treats them as deciduous. Course cards draw them too. Theme tree sheets are unchanged.

## Course data read without a canvas (2026-10-19, a friend's report)

- **Report:** out of bounds in the middle of hole 6 and fairway lies reading as rough (hole 1 and others) on Oswego Lake.
- **Cause:** the surface map (surface.png, one id per pixel) and the heightmap (height.png) were read back through a canvas. Safari 26 (in all browsing modes), Brave and Firefox with resistFingerprinting add small random changes to canvas reads as anti-fingerprinting. A change of 1 turns fairway (2) into rough (1) and rough (1) into out of bounds (0), and adds bumps to the heights. Simulating that noise in Chromium gave about 11,000 out-of-bounds pixels inside the course; desktop Chrome has no noise, which is why the playtests didn't show it. The course data itself was checked and is fine: no out of bounds inside the boundary except the practice range (by design, `driving_range_is_ob`), and hole 1's drawn fairway matches its physics map.
- **Fix:** `src/data/png.ts` decodes the PNG bytes directly (DecompressionStream plus the PNG row filters), so the values are exact in every browser; the canvas is kept only as a fallback for browsers without DecompressionStream. The loader also warns if the surface map has an id it doesn't know. Tests: the decoder against pngjs for every filter and colour type and on every course's images; a browser test that injects canvas noise and checks there is no out of bounds inside the course.
- **Practice range:** stays out of bounds (developer, 2026-10-19). It is the only out-of-bounds area inside the Oswego Lake boundary; everything else inside the course is in play.

## Course select by state, cards and logos (developer, 2026-10-18)

- **Play → choose a state → choose a course.** State buttons (A-Z, with a course count) lead to that state's courses as cards; a card loads its course and opens the new-round screen, which keeps a "change" button. The leaderboard uses the same two screens to switch courses (purpose "board": it only picks, nothing is loaded).
- **State:** a course's `state` field (postal code) in courses/index.json, or else the last part of its `location` ("..., Oregon" → OR). Course chats should add `state` to course_config.json and copy it through s10.
- **Cards:** a close crop of the course's own art around a signature green, with its trees and flag, drawn exactly as in the game at 2 px/m (`assets-src/course_cards.py` → `sprites/cards/<id>.png`; the hole per course is in `assets-src/course_cards.json`, else the green with the most sand and water around it). Oswego Lake uses hole 3, the pond green.
- **Logos:** original 32 x 32 pixel emblems from `assets-src/logos.py` → `sprites/logos/<id>.png`, chosen by the developer; never a club's real logo. Oswego Lake: blue anchor with a white outline. Prebuilt for courses not built yet (their course ids must match): highland_links (lighthouse with beam), langdon (red barn), east_potomac (domed columned memorial), langston (three-petalled orange wildflower), stone_creek (waterfall), waverley (green and white locomotive), eastmoreland (pink rhododendron), willamette_valley (glass of red wine), indian_island (flint arrowhead pointing right), gearhart (wrecked sailing ship, half sunk), tualatin (arched wooden footbridge), ogc (Oregon Golf Club: a great blue heron standing in tall golden grass), wannamoisett (a classic black hockey skate with a white tongue, stripe and laces, on a white holder and steel blade), franklin (Franklin Country Club: a green turtle walking right, domed shell with scutes over a gold rim). A course without a logo shows a lettered badge; without a card, a plain tile.
- **Card art loads in place** (2026-10-19): card pictures and logos are added to the cards on screen as they arrive instead of redrawing the list, so a tap can't land on a card that is being replaced. The browser test taps like a person (a 60 ms press, two frames after the screen redraws: objects made in a redraw only take input from the next frame) and retries a tap that gets no response; the test machine can run at about 5 frames a second.

## Phase 0 decisions (developer, 2026-10-18)

- **Name:** the game is called **Silver Swings Golf**.
- **Code:** one private GitHub repository shared by the design chat and the course-building chat (docs/COURSE_BUILD.md section 0.1).
- **Hosting:** Cloudflare Pages, built from the GitHub repo on every push (root `game`, build `npm run build`, output `dist`, Node 22 from `game/.node-version`). Chosen over Netlify because Netlify's free plan is credit-based (15 credits per deploy out of 300 a month, sites pause when they run out), which frequent updates would exhaust; Cloudflare Pages' free plan has no bandwidth charge and 500 builds a month.
- **Leaderboard:** shared between friends (an online leaderboard on the same Cloudflare account), keeping the local one as the offline copy.
- **9-hole courses** will be added, so the game must support them.
- **Title screen** shows the game name; the course is chosen on the new-round screen.
- **No anti-cheat on the shared leaderboard** (developer, 2026-10-18): anyone who can open the site can post a round. The server only checks that a round is well-formed, caps request size, and ignores ids it already has.

## Phase 0 implementation (session 2, 2026-10-18)

- **Course list:** `game/public/courses/index.json`, upserted by pipeline s10 (`update_registry`). The game loads it at boot, starts with the last course played (`settings.courseId`) or the first, and loads other courses on demand from the new-round screen. Switching stops the menu background, removes the old course's textures (`chunk_*`, `mini_*`, `green_*`, `overview`) and data, then loads the new one.
- **9-hole courses:** round lengths `9` and `9x2` (18 twice around). `cfg.holes` holds scorecard numbers (1-18); `Round.courseHole = ((n - 1) mod courseHoles) + 1` is used for everything that reads course data (tees, greens, putting views, minimaps). Front/back nine totals and the countback work unchanged.
- **Shared leaderboard:** Cloudflare Pages Function `game/functions/api/scores.ts` (logic in `src/server/scores.ts`, shared shape check in `src/save/entry.ts`) storing one row per round in D1 (`rounds`, created on first use; full round JSON in `data`). `GET ?ping=1` / `GET ?course=<id>` / `POST` (one round or up to 50, `INSERT OR IGNORE` by id). The client (`src/save/online.ts`) sends every local round the server hasn't acknowledged (tracked in storage key `uploaded`) at boot, after each round and after an import, so offline rounds and imported backups reach the board too. Without the server (Vite dev, claude.ai preview, no `DB` binding) the game shows only this device's board.
- **Storage keys unchanged** (`local-golf` IndexedDB store and `local-golf:` localStorage prefix), so rounds saved before the rename are kept.
- **Credits** list the current course's designers and data sources from `course.json`.

## Putting and swing camera fixes (2026-10-18, after the second playtest)

- **No driver off the deck.** The driver is only selectable for a tee shot (ball teed up on the tee box); from anywhere else, including the fairway, it's skipped by club selection.
- **Building walls fixed.** The renderer's wall-facing test had its direction flipped, so the walls facing the camera were never drawn and grass showed between roof and footprint. Fixed in s09 and s09b; the course and putting art were re-rendered.

- **Hole magnification removed.** The radial warp around the pin (below) made a ball passing near the hole slow down and then whip around it, and bent the aim line when it was moved off the hole. The drawing is now a straight map of the physics everywhere. The terrain was never changed.
- **Close-up putting view at 24 px/m** (pipeline s09b layer `close`, 48 m window, files `gNNc*`). Short putts use the closest of close (24 px/m), near (12 px/m) and far (6 px/m) in which ball and hole fit on screen. In the close-up the cup is drawn 4 texels across (about the real 10.8 cm hole plus its lip) and the ball 2 texels, so a ball that looks like it misses does miss. The near and far views keep the larger cup for visibility on long putts.
- **Slope marks** are at most ~0.7 m apart in the close-up (otherwise they crowd the screen).
- **Swing camera.** The first tap still starts the meter at once with no camera move. After the third tap, if the golfer is off screen, the camera pans back to him (about 1 s), shows the backswing, strikes, then follows the ball. If he is on screen the ball is struck immediately as before.

## After the second playtest (2026-10-18)

- **No pan to the golfer on the swing.** The first tap starts the meter at once and the camera stays where it is (replaces "the swing waits for the camera" below; the pan now happens after the third tap, see above).
- **Ball flight plays 1.3x faster** on screen (the physics and hang times are unchanged; only playback speeds up). Putts still play in real time.
- **Yellow misses curve more.** Outside the perfect zone the curve is `max(excess, 0.9 + 0.75 * min(excess, 1.2))` x the club's curve factor, so a yellow (good-band) miss bends at least 0.9-1.8 units instead of 0-1.2. Red misses (excess above about 3.6 % of the bar) are unchanged.
- **Putting graphics, not easier putting.** Physics and the cup size are unchanged. Instead:
  - two putting views per green from the pipeline (s09b): the 6 px/m view for long putts and a 12 px/m close-up for short ones; the camera zooms between them;
  - the ball is drawn smaller than the cup (ball 4 px with outline, cup 7 x 5 px) and the golfer turns see-through while lining up a putt when he would hide the ball;
  - (removed later, see above) the drawn cup is larger than the real one, so near the hole positions were magnified radially around the pin;
  - less clutter near the hole: the flag fades when the ball is within 4 m, slope chevrons and aim dots leave a clear ring around the cup.
- **Units.** With yards selected, putting distances are in whole feet everywhere (info panel, meter labels, putter scale). Putter scales are 12 / 24 / 48 / 80 ft (4 / 8 / 16 / 24 m). Meter labels are whole numbers.
- **Scorecard.** The score row is taller so circles (birdie, filled for eagle) and squares (bogey, filled for double) fit around the number.

## After the first playtest (2026-10-18)

- **Rendering at device resolution.** The canvas now renders at the screen's own resolution and every camera zooms by a whole number (one art pixel = Z x Z screen pixels), above about 4 megapixels at half resolution. The art stays pixel-exact, but the camera and the ball move in screen-pixel steps instead of whole art pixels. This fixes the shaky camera: Phaser's pixel rounding floored every sprite to a whole world pixel (0.5 m), so slow movement (putts, camera easing) stepped and jittered. The camera is a critically damped spring snapped to screen pixels (ui/cameraRig.ts).
- **Putting view.** On the green (putter in hand, ball inside the art window) the camera zooms 3x into a 120 m x 120 m high-resolution drawing of the green and its surroundings at 6 px/m, made by the pipeline (s09b) in the course's style, with its own high-resolution tree sprites. The camera stays still during a putt. Bigger ball and cup, the flag stays in (thins out when the ball is near), the ball visibly drops into the cup. Orange dots on the aim line mark 25/50/75/100 % of the putter scale.
- **Swing meter.** Slower (100 % takes 2.0 / 1.6 / 1.25 s on easy / normal / pro, was 1.2 / 1.0 / 0.8). The cursor starts at the centre of a symmetric accuracy zone (red-yellow-green-yellow-red) and returns through it, so the third tap can miss on either side. A miss left of centre sends the ball left (hook for a right-hander), right of centre sends it right (slice); the direction no longer flips for left-handers, only the name does. Reaching the right end of the bar is maximum power and the meter carries on for the third tap (it used to be a 30 % mishit). No third tap before the left end is the biggest miss to the left. Shanks are gone.
- **Putts take three taps too**; the third sets the start line (up to 6 degrees off, plus a little distance) and the putter's window is 1.4x a full swing's. A putting meter that reaches the end is a full-scale putt (it used to cancel).
- **Swing length.** Full clubs have full / 3/4 / 1/2 / 1/4 swings (the meter's 100 % is that much of the club). It is picked automatically so the needed power lands around 75-90 % of the meter, and can be changed with the scale button or P, like the putter scale.
- **The swing waits for the camera.** The first tap pans back to the golfer if needed; the cursor starts when the camera arrives.
- **Aiming.** A tap of an aim key or button moves the target 1 m sideways at the landing spot (putts: 5 cm at the hole); holding moves it continuously, 3 m/s ramping to 14 m/s (putts 0.25 to 1.2 m/s). It used to be 2 degrees a tap and 40 degrees a second. Dragging the landing marker (or the putt ring) aims; dragging anywhere else looks around the hole without moving the aim.
- **Default aim.** Straight down the hole or at the pin, as before, moved only as far as needed (up to 16 degrees) when a perfect shot down that line would hit a tree, finish in trees, water or out of bounds, or land behind a tree on screen. It does not look for the best line; the player still does that. The landing marker now accounts for elevation (it is where a perfect shot first touches the ground).
- **Wind.** One weather system per round: the speed starts inside the course's range (1-7 mph at Oswego Lake, `wind_mph` in course_config.json) and drifts at most 1.2 mph and 18 degrees from one hole to the next. Easy uses 60 % of the range. Gusts are +-8 % per shot.
- **Roll-out** is about 40 % longer for every club (driver 28 yd on a flat fairway, was 20).
- **Water is still** (no animation frames).
- **Hole fly-over** is slower (cruise 75 m/s, 2.8-7.5 s depending on the hole), eases in and out along the rounded centre line, and cuts back to the tee with a short fade.
- **Leaderboard backup is copy-and-paste text** (import also accepts a file) instead of a file download, because sandboxed frames such as the hosted artifact block downloads.
- **Sharing.** The developer decided that sharing the game with friends is fine as long as it is not monetised; the spec's "personal use only" note is updated.

## Highland Links (developer, 2026-10-18)

- **9-hole course, Blue tees only** (par 35, 2,753 yd). The printed card's back nine (White tees, different yardages, pars on 11 and 13, handicaps) is not built; "18 (2 x 9)" replays the Blue nine. The full card is kept in `data/highland_links/scorecard_full.csv`.
- **Rating/slope 67.2/116** from the club website (18-hole men's Blue/White); the printed card says 67.0/114.
- **Pars from the card:** holes 2 and 6 are par 5 (OSM tags them par 4).
- **Out of bounds = the course boundary only**; no internal OB posts are modelled. Roads inside the boundary give free relief (the card: "Free lift on all roads").
- **New `coastal` theme** (pitch pine, scrub oak, golden fescue, sand, ocean), from the developer's photos in `reference/highland_links/`.
- **Wind 3-14 mph** (`wind_mph`): the outer Cape is windier than Oswego's 1-7.
- **Tees:** hole 1 = T4 (w709063013), hole 2 = T12 (w1023655408, just south of the hole 1 green; the OSM hole-2 line starts at the back-nine White tee). Developer, 2026-10-18.
- **World 1,024 x 768 m** (course chat): the clipped NOAA lidar ends 96 m north of the course boundary, so the world is 768 m north-south (114 m of scenery south, 96 m north) instead of 1,024, keeping every tree measured. East-west it is 1,024 m (~120 m each side).
- **More tees and greens** (developer, 2026-10-18): hole 3 = T27 (w709143119), hole 4 = T19 (w720574022), hole 9 = T1 (w1023658086) played from the back of the box (tag `tee_pos=back`). Hole 9: OSM's 1,261 m2 "green" is the collar and the 254 m2 "fairway" inside it is the green (tags swapped in `edited/`). Pins at the centre of each green. All edits are applied by `data/highland_links/make_edited.py` from `raw/osm.geojson`, each with its reason, so they can be re-applied to a fresh extract.
- **Hole 9 two-tier green** (developer: "iconic two tiered green where the left side is lower and the right side is higher, about a three foot drop"; option A, a game change): a new `tiers` term in the analytic green model, a smooth step of `h` metres over `w` metres across a line, centred so the mean height is unchanged, evaluated identically in `game/src/systems/physics/terrain.ts` (`tierOffset`) and `pipeline/terrain.py` (`tier_offset`, also used by s09/s09b). Config `green_tiers`: hole 9, 0.91 m over 4 m, low side left of the line of play (north), the line through the green centre along the play direction. Steepest slope on the step 34 %. The pin is on the upper tier 5.6 m from the line; on a tiered green the pin's flat zone blends out over 1 m (3-4 m) instead of 3-9 m, so it doesn't level the step; no random undulations on that green. Unit tests in `tests/unit/tiers.test.ts`. The lidar agrees: the plane fitted to the DEM over that green tilts 9 % toward the right side (clamped to 2.5 % as usual, plus the step). The robot golfer in the tests doesn't read slopes: from the lower tier its putts roll back, so one seed in five picks up at 15 on hole 9 (a person has to hit about twice as hard to go up the step).
- **Out-of-bounds sand, surface 16 `ob_sand`** (developer: "feel free to add the new surface"): beach and cliff sand outside the boundary. Game: `SURF.obSand = 16`, bunker material, out of bounds, label "out of bounds" (`surfaces.ts`, `tests/unit/surfaces.test.ts`). Pipeline: OSM `natural=beach|sand` -> kind `sand`; s08 paints it outside the boundary and extends it over lidar ground connected to it that is below `beach_max_m` (4 m: the rest of the beach down to the water) or steeper than `cliff_sand_slope_pct` (45 %: the bare cliff face). Oswego Lake has no off-course sand, so only the id lists in its `course.json` / `surface_legend.json` change.
- **Ocean** = the hydro-flattened DEM below `lake_level_max_m` -1.5 m (flat at -2.13 m), drawn as off-course water like Oswego Lake.
- **Marshes keep their ground** (`flatten_wetlands: false`): the three DEP-mapped marshes off the course are vegetated, and flattening them to their 10th-percentile height left 4 m steps in the heightmap. Default stays true, so Oswego Lake is unchanged.
- **Tree type from the leaf-off lidar** (s00 + s05): per crown, the share of vegetation returns that were the last return of their pulse. In April 2021 the oaks were bare, so their branches let nearly every pulse through to the ground (share ~0), while pitch pine needles stop many. Split at Otsu's threshold (0.156): 1,830 of 6,099 crowns are conifers (30 %), in clusters, mostly in the woods west and south. Crown density per m2 was not usable (it doubles where flight lines overlap). 6,118 trees, 393 inside the course, median 9.9 m, max 22.5 m.
- **Coastal theme** (`assets-src/palettes/coastal.json`): the 29 `pnw` keys plus F0-F2 (golden-olive fescue); a theme can now remap a surface's tones (`"lut": {"rough": ["F0","F1","F2","F2"]}`), name the rough's tuft colour (`"aliases": {"TUFT": "G3"}`), recolour the minimaps (`minimap`, `minimap_trees`) and pick its tree painters (`"trees"`). Trees: pitch pine (bare reddish trunk, ragged flat-topped crown of needle tufts) and scrub oak (short trunk, broad olive crown) in `assets-src/trees.py`, built to `sprites/trees_coastal.png/json` + `trees_coastal_meta.json` by `make assets`; the `pnw` sheet and every other sprite are byte-identical. Side-by-side: `data/highland_links/proposed/theme_side_by_side.png`.
- **Mown rough band** (developer, 2026-10-19: "a thin layer of rough (often only like 2-3 yards) around every fairway and then it's fescue"): `rough_band_m` 2.3 in the config; s09/s09b draw rough pixels within that distance of a fairway in the theme's `rough_band` tones (coastal: G3-G5, a darker green than the fairway) without fescue tufts. Art only: the surface map keeps both as rough, so they play the same. The width drifts gently along each fairway (three seeded waves 14-50 m long, about +-35 %, kept within 0.6-1.6x, i.e. roughly 1.4-3.7 m) so it doesn't read as a ruled line; an earlier version with short waves looked too wavy (developer, 2026-10-19).
- **Highland Light** (developer, 2026-10-19: "there's a lighthouse to the left of the 7th hole between 7 and 8 ... an iconic part of the course"): the developer's GeoPackage (`raw/Highland_Links.gpkg`, now a second entry in `osm_sources`) carries the OSM `building:part` ways of the lighthouse building (tower 20 m, connector 1 level, keeper's house 2 levels). s01 reads them; s09/s10 split a building with parts into one piece per part (ids `<building>:<part>`, heights from `height` or levels x 3.2 + 2 m) and draw a part of a `man_made=lighthouse` building taller than 12 m as a white tapered tower with gallery, lantern and cap. Physics uses the real 20 m. The art draws the tower and its shadow at 2x its height (`LIGHTHOUSE_DRAW_SCALE`), because at the game's 1.4 px per metre it read no taller than the pines around it (developer: "much taller"). Buildings without parts (all of Oswego Lake) are unchanged.
- **Course card:** hole 9's green (the two-tier green in its collar), picked by the course chat from the contact sheet while the developer was asleep; one line in `assets-src/course_cards.json` to change. The logo is the design chat's lighthouse.
- **Data:** OSM from Overpass Turbo; USGS 3DEP 1 m DEM (MA_CentralEastern_2021_B21, tile x41y466); 2021 USGS lidar vegetation points (classes 4-5) clipped by the NOAA Data Access Viewer (job J1471981), flown leaf-off. The large downloads are kept as assets of the GitHub release `data-highland-links`, not in git.

## Langston Golf Course (developer and course chat, 2026-10-19)

- **Royal tees are the default** (developer: "Blue should be the default because it's such a short course otherwise"). The card calls the back tees Royal; the game uses the card's name. White is the second set. Gold and Wake-Robin are on the card, not built (their boxes are in neither OSM nor the lidar).
- **One out-of-bounds line across Kingman Lake** (developer: option A, "holes 10-13 being OB would be silly"). OSM maps the course as two polygons with the lake between them; the game's boundary is one polygon (s10 kept only the bigger part). New config key `join_boundary` (s02): the listed water polygons (Kingman Lake, relation 1870168), filled over their islands, cut to the convex hull of the boundary parts and minus the parts, become penalty areas and join the parts into one boundary polygon. The Anacostia east of the island and the lake south of Benning Road stay out of bounds.
- **Every water hazard is red** (developer). The lake and the creek on 3 are `lateral_water_hazard`.
- **Hole 10 back tee across the lake** (developer: "a teebox on the other side of the lake from the driving range, same side as the front nine ... I think it would be fun to have in the game"). The lidar shows raised pads on the west bank of the lake channel; `lidar_tee_59` measures 527 yd against 538 (-2.1 %) and is tagged `hole=10`, `tee_set=Royal` because it is 95 m off the OSM line. The tee shot carries about 70 m of water.
- **Ten tee boxes from the lidar** (course chat): OSM maps one box per hole, mostly the White tees. `propose_tees.py --wide=5,6,10` (new option: also search 250 m around the line start of the listed holes); pads within 8 % added through `edits.json`. Approved by the developer (2026-10-19: "i trust you finding the tee boxes from the lidar"). Royal 6 has no pad (the one candidate is an OSM bunker) and plays 351 yd vs 398 from the White box, accepted by the developer ("Let's stick with the 351 yd hole 6").
- **The creek on 3 is a penalty area from the lidar** (course chat; to confirm): OSM has only stream lines. New tool `propose_channels.py` follows each line and keeps the cells within 5 m of it that lie over 0.25 m below a 25 m running median of the DEM (about 4 m wide, 0.3-0.5 m deep). Tagged `flatten=no` (new s04 rule) because the bed falls 4 m; flattening it like a pond cut a 3 m trench.
- **Fairways run up to the greens** (developer: "the fairway is up to the hole on every hole (except holes like the par 3 where you hit over water)"): `connect_fairways: true`, 16 approaches; the par-3 4th and 13th have no fairway.
- **No rough left along the fairway joins** (developer, 2026-10-21: "there's left over residual rough in the fairways from when we made the fairways meet the green"). Since the rounded fairway corners (2026-10-20), s08 rounded each s02b approach and the fairway it extends on their own, so both pulled in at the shared edge and left a line of rough and notches: 108 pockets, 122 m2. `merge_touching_fairways: true` (East Potomac's fix, 2026-10-20) merges them before rounding: 3 single-pixel specks left (1 m2), as on courses without approaches. Config only; yardages, trees and `course.json` unchanged. Course test added (fails on the old map with 79 pockets).
- **Hole 13 two-tier green** (developer: "the front little bit of the green is like 4 or 5 feet below the back of the green. The back portion is bigger"). `green_tiers` now also takes `low_side` front/back (the step runs across the line of play) and `line_frac` (where the step sits, as a share of the green's depth from the low edge): hole 13 has a 1.37 m (4.5 ft) step over 5 m at 30 % of the depth, so the back tier holds about two thirds of the green. `pin: upper_tier` (s06) moves the pin from the OSM pin, which sat on the step, to the middle of the back tier. Pipeline only: the game's tier term already takes any line.
- **Trees on Kingman Lake's islands stay** (s05): trees inside a `join_boundary` penalty area are kept (open water has no canopy, so what the lidar finds there stands on the islands and banks); dropping them removed about 440 trees and left the islands bare. Trees over the creek channel (tag `flatten=no`) stay too: it runs under the woods.
- **New `anacostia` theme** (developer: "I'm super excited about the new anacostia theme. Remember that the Anacostia River is, unfortunately, not super blue"; no cherry blossoms as at East Potomac). Palette: the potomac turf with murky olive-green water (W0-W2 `#2e4436` `#435b46` `#7f9378`, minimap `#4c6450`). Trees (`assets-src/trees_anacostia.py`): loblolly / Virginia pine on the flat-topped pitch-pine shape, oak, sycamore and willow on the rounded shape, recoloured. Every other sprite sheet is byte-identical.
- **Driving range left alone** (developer: "Don't do anything regarding OB for the driving range"): `driving_range_is_ob: false`; the 690 m2 OSM strip plays as rough.
- **World 1,536 x 1,536 m** around the two-part boundary (1,287 x 1,323 m).
- **Data:** OSM Overpass Turbo export and club scorecard PDF (release `data-langston`); the DC lidar DEM and normalized surface model of East Potomac (release `data-washington-dc`), clipped to the world + 100 m.

## East Potomac Golf Links (course chat, 2026-10-19; developer asleep, so these are the course chat's calls, listed for review)

- **Three courses, one world.** East Potomac's Blue (18), White (9) and Red (9, par 3) courses share one island. They are built from one data folder (`data/east_potomac`) and one world (terrain, surface map, heights, trees, greens, art) and exported as three courses: `east_potomac_blue`, `east_potomac_white`, `east_potomac_red`. Each picks its holes by the OSM `leisure=golf_course` polygon they lie in. Every green on the island is shaped once, so the ground plays the same whichever course is chosen; greens of the other courses are wrong greens.
- **Choosing the course** works today through the course list: the three appear as separate entries ("East Potomac Blue Course", "East Potomac White Course", "East Potomac Red Course": short enough not to be cut off on the course cards) with `group`, `groupName` and `layout` fields in `index.json`. A proper "pick the place, then the course" step is a game change requested from the design chat (docs/requests/east_potomac_design_requests.md).
- **Default tees:** Blue on the Blue course (developer, 2026-10-19: "the Blue course plays the Blue tees"; the course chat had first picked White, 6,226 yd, as closest to 6,300); White on the White and Red courses. White tees are also built on the Blue course. The forward (Red) tees of the White and Red courses are not built (most boxes unmapped; three holes per course fail the 8 % check).
- **Out of bounds** = outside the union of the four OSM course polygons (Blue, White, Red, Practice Holes): Ohio Drive, the river, parking and the clubhouse area. The driving range is OB and is drawn as a range even where it lies outside the boundary (`paint_range_outside`).
- **Tees from lidar.** OSM maps only 33 tee boxes for 36 holes x 2 sets. `pipeline/propose_tees.py` finds raised, levelled pads on each hole's tee-shot axis in the 1 m DEM; 19 of them that match a card yardage within 8 % for a hole without a matching OSM tee are added through `edits.json`. They went into the overnight build before approval (a departure from COURSE_BUILD.md 1.1, because the developer asked for the build to go as far as possible); the developer approved them the next morning.
- **New `potomac` theme**: palette `assets-src/palettes/potomac.json` (warmer turf, grey-green river) and tree sheet `sprites/trees_potomac.*` (`assets-src/trees_potomac.py`): pines, oaks/elms, sycamores/willows, and **flowering cherries** (Yoshino pale pink, Kwanzan deep pink).
- **Cherry blossoms.** Deciduous trees up to 12 m outside the golf boundary, within 45 m of the river and 100 m of the boundary (the Ohio Drive / seawall ring) are cherries (`blossom` in course_config.json; 867 trees), plus 136 of the next most cherry-like trees to fill sprite slots. Without a game change, the game draws tree *i* with sprite variant *i* mod 3, so s05 orders `trees.json` to put cherries at indices with *i* mod 3 = 2 (conifers fill the rest of those slots; a conifer's variant 2 is an ordinary pine) and the potomac sheet draws deciduous variant 2 as a cherry. `trees.json` also marks them `c: 2` (the game reads anything but 1 as deciduous), so a later game change can use the flag directly.
- **Course cards** (`assets-src/course_cards.json`, course chat's picks for the developer to confirm): Blue 14, White 2 and Red 8, each a green with cherry trees in view. The prebuilt `east_potomac` logo is not shown yet: the game looks logos up by course id and the three ids are `east_potomac_<course>` (request 5 to the design chat).
- **Developer's calls, 2026-10-19 (morning):** Blue 13 plays from the back tee (the OSM line start moved back 100.2 m, `edits.json` `extend_start`; Blue 371 yd, White from the same tee, +4.8 %); Blue 15 (Blue tee) and Red 8 accepted for play; the 19 lidar tees approved.
- **Fairways meet the greens** (developer, 2026-10-19): on the real East Potomac courses every fairway runs up to its green, but in OSM 19 of the 36 holes had rough between the end of the fairway and the fringe. New step `s02b_approaches.py` (config `connect_fairways`), see Data and pipeline. This corrects mis-mapped OSM; it is not a rule for other courses, where a fairway that stops short of the green may be real.
- **No trees standing in fairways** (developer, 2026-10-19): config `trees_off_fairways_m: 2` drops a tree whose top is more than 2 m inside a fairway (8 trees). Edge trees stay.
- **Tee shots clear the trees** (developer, 2026-10-19: "if I aim at the dead center of the fairway on hole 1, the trees around the tee box get in my way"; then "it should just be the case", so it is part of every course build, not a setting). A perfect drive at the middle of the fairway must not touch a tree within 60 m of the tee, on every hole and tee set. Ten Blue-course tee shots failed: tees put at the back corner of a shared box for the Blue yardage sat under overhanging crowns, Blue 13's back tee (no mapped box) is in a stand of trees, and Blue 9 has two small trees beside the box. Fix in the CLAUDE.md 5.6 order: seven tees moved 1-8 m to the nearest clear spot in their own box with a yardage status no worse (all pass); then 6 trees removed on Blue 9 and 13. Oswego Lake hole 10 (a tree 18 m out on the line to the fairway) is left as it is: the developer calls it a unique dogleg (`keep_tee_trees: ["10"]` in its config). Every other Oswego Lake and Highland Links tee shot was already clear.
- **Wind 2-10 mph** (`wind_mph`): an open riverside site, windier than Oswego's 1-7.
- **Data:** OSM from the developer's Overpass Turbo export; DC GIS / OCTO 1 m lidar DEM and normalized surface model (release `data-washington-dc`), clipped to the world + 100 m (`pipeline/clip_raster.py`) so the 550 MB files stay out of git; scorecards from the club PDFs.
- **World 1,280 x 2,048 m** (the 2,048 m limit): the island is 1.9 km long, so only 45 m of scenery south and 74 m north; east-west it is mostly river.

## Indian Island (developer and course chat, 2026-10-19)

- **18 holes, Blue tees** (developer), par 72, 6,516 yd on the Suffolk County card (71.5/126, the county figures). Built: 6,396 yd (-1.8 %); holes 7, 13 and 15 are 3-5 % short (flags), none over 8 %. White is on the scorecard and in `tee_sets` as not playable, so propose_tees.py could compare pads against it.
- **Half the course was traced.** OSM maps holes 1-8 and hole 10's line and tee. The course chat traced hole 9, hole 10's green and fairway, and holes 11-18 from the NYS orthoimagery (2022-2025, 0.32 m, georeferenced from the developer's export) and the 2024 lidar DEM: greens from smooth turf, fairways from a classifier trained on the course's own OSM fairways, bunkers from bright sand, tee pads from the DEM, water from the hydro-flattened DEM (`pipeline/propose_trace.py`, inputs in `data/indian_island/trace_spec.json`). Google imagery and the routing screenshot were only looked at, never traced. Hole identity comes from the county card's map and yardages.
- **The developer corrected the traces in a tracing desk** (a claude.ai page over the NYS photo: drag points, redraw, add or delete shapes, mark the Blue tee with a live yardage readout against the card). The course chat reads the saved shapes back (`data/indian_island/desk/`) and `pipeline/desk_to_proposed.py` turns them into `proposed/approved.geojson`, which `edits.json` adds. Greens were smoothed into rounded shapes first (developer: "the greens you traced are looking very jagged"); the developer redrew greens 11, 12 and 18, extended several fairways and deleted misread bunkers.
- **Blue tees from the developer.** The first traced tees measured like the White card (6,049 yd vs White 6,077), and seven holes were more than 8 % short of Blue. The Blue back tees on several holes are at ground level, with no pad in the lidar. The developer chose Blue and marked all 18 Blue tee boxes in the tracing desk (tagged `hole` + `tee_set=Blue`, so s06 uses them).
- **Dogleg bends** on 12, 15 and 18 sit at the centre of the developer's fairway where it lies farthest from the tee-green chord (more than 30 m off it). That moved 12 and 18 to pass and 15 from -6.8 % to -4.7 %.
- **Penalty areas all red** (developer: "No yellow hazards on the course"), so the card's yellow stakes on 5, 6 and 7 are not modelled. The Peconic River / Flanders Bay strip within 100 m of the shore and the inlet pond (holes 7 and 9) are red penalty areas, and the course boundary was grown to include them.
- **Route 105 out of bounds** (developer) where it crosses the course, via the new config key `ob_highways`. Riverside Drive and the internal roads give free relief. The ranger station and park buildings inside the boundary are obstructions with free relief (developer: "hazard, not out of bounds"). The sewage plant is outside the boundary and stays out of bounds (developer).
- **`bayside` theme** (developer approved the side-by-side, then asked for the rough "a touch yellower/browner"): cooler bent/bluegrass turf, white Long Island sand, grey-blue-green estuary water, rough F0-F2. Trees are pitch pine (the coastal painter, recoloured), oak and maple (`assets-src/trees_bayside.py`). Every other sprite sheet is byte-identical.
- **Trees from the NYS 2024 Long Island lidar,** flown leaf-off on 25 March 2024 (from the points' GPS times). The project has no vegetation classes, so trees come from class 1 (unclassified; buildings are removed by OSM footprints). Conifer or deciduous comes from the leaf-off last-return share, as at Highland Links: 15,429 trees, 27 % pitch pine. The four tiles (1 GB of LAS) are in the release zip; `raw/laz/` holds them clipped to the world, class 1 only, as LAZ (27 MB, gitignored).
- **Wind 2-12 mph** (course chat): an open bay site, between Oswego's 1-7 and Highland's 3-14.
- **Course card:** hole 5, the signature par 3 on the point (course chat's pick; one line in `assets-src/course_cards.json`). The logo is the design chat's `indian_island` arrowhead.
- **Data:** OSM (developer's Overpass export), NYS DEM_2024_Long_Island 1 m (clipped, `raw/nys_dem_2024_1m_clip.tif`), NYS orthoimagery reprojected to the world grid (`raw/nys_ortho_032m.tif`, JPEG-compressed GeoTIFF, 5.5 MB), NYS 2024 lidar, county scorecard PDF. Originals are in the GitHub release `data-indian-island` (SHA-256 sums in `data/indian_island/DATA_REQUEST.md`).

## Stone Creek Golf Club (developer and course chat, 2026-10-19)

- **Blue tees only** (6,456 yd, 71.7/135; developer). Jacobsen, White and Gold are kept in `data/stone_creek/scorecard_full.csv`, not built.
- **Every water hazard red** (developer: "all hazards are red"): the three OSM ponds are tagged `golf=water_hazard` (yellow), so `edits.json` sets `penalty=red` on each; `penalty_default` is red.
- **Out of bounds = the OSM course boundary** (developer). The driving range south-east of hole 9 is not mapped in OSM and stays in play as rough (developer: "doesn't need to be made OB"); `driving_range_is_ob` is false.
- **The reed-bed wetland north of 12/13** (OSM `natural=wetland`, mostly outside the boundary) is flattened like Oswego's ponds (0.3 m from its median) and plays as woods inside the boundary, not as a penalty area (course chat; listed in the PR).
- **Hole 6 tee** (course chat): s06 uses the small box in front of the long back box (144 yd, -3.1 %). Assigning the long box as Blue gives 150 yd (+0.9 %) from its front edge, 6 m away; left as is and listed for the developer.
- **Developer, 2026-10-19 (PR #6): accepted** hole 6 at -3.1 %, the wetland playing as woods, hole 16's tee at the OSM line start, and the hole 17 course card.
- **World 1,280 x 1,280 m** (x0 533124, y0 5015660): the boundary box plus 134-157 m of scenery on each side.
- **Data:** OSM from the developer's Overpass Turbo export; DOGAMI DTM and CHM exportImage GeoTIFFs (1 m, EPSG:32610, feet), box x 533024-534504 / y 5015560-5017040; club scorecard image. Release `stone-creek-data`.

## Tualatin Country Club (developer and course chat, 2026-10-19)

- **Course id `tualatin`** (the existing logo), name "Tualatin Country Club" (21 characters, fits a course card), state OR, UTM 10N, theme `pnw`, wind 1-7 mph as Oswego Lake (developer).
- **Blue tees only** (developer): 6,370 yd on the GolfPass card, 6,385 yd built (+0.2 %); every hole passes (<= 3 %) except 8 and 10 (the developer's back tees, below), holes 5 and 15 after moving the virtual tee inside its box. No printed card is available; the rating/slope 70.4/130 is GolfPass's Member/Blue line (which says 6,340 yd).
- **Holes 8 and 10 from the back tees** (developer, 2026-10-19: "the 8th tee box should be pushed back to the back tee, as should 10"): boxes 24 and 25, assigned in `edits.json` (tags `hole`, `tee_set`) with the hole lines starting there. 377 yd on 8 (+8.9 % vs the Blue card's 346) and 166 yd on 10 (+7.0 % vs 155), measured from the front of each back box; accepted by the developer.
- **Routing from the developer.** OSM maps every tee, fairway and green but no golf=hole lines and no pins. The developer confirmed that greens A-R of `data/tualatin/proposed/osm_labelled.png` are holes 1-18. `data/tualatin/make_holes.py` draws each line from the hole's tee box (the box beside the previous green that fits the card) through the mapped fairway's centre line to the green centre, and puts the pin at the green centroid; `edits.json` adds them, so `make course` rebuilds them. The tee boxes, fairways and greens are all as mapped.
- **Dogleg bends in the landing zone.** A hole whose fairway axis (longest path through the medial axis of the mapped fairway) runs more than 12 m off the straight tee-green line gets one bend: the axis point 250 yd (229 m) from the tee, or 70 % of a shorter hole, as the USGA measures a dogleg through the scratch golfer's landing area. The first version bent at the axis point farthest from the straight line; on hole 11 that aimed the drive down the right edge of the tee chute into a row of 26-40 m trees (the East Potomac problem the developer warned about), and on hole 16 it put the bend in a corner of the fairway (+4.9 %).
- **All water is red, and the Tualatin River is a penalty area, not OB** (developer: in play on 7, 9 and 10, "should be considered red"). The river lies outside the OSM course boundary, so `red_water_osm` (config) makes the listed OSM water features red penalty areas wherever they lie (see Data and pipeline); land beyond the river stays out of bounds and drops must still be inside the boundary. The clubhouse swimming pool (w820800003, `natural=water` inside the boundary, otherwise drawn as rough) is in the same list so it is drawn as water.
- **Two firs removed on hole 13** (developer: "the trees on 13 look like they're blocking the green... should be removed, even if they actually exist"): the 41 m fir at the front right (crown over 60 m2 of the green) and the 43 m fir at the front left (crown to the edge of the green), via `drop_trees`. A 36 m fir just left of them stays.
- **Two trees removed in front of the hole 17 tee** (developer, 2026-10-22, with a screenshot of the two circled): the 30 m broadleaf at (940.5, 710.5) beside the pond and the 39 m fir at (957.5, 705.5), 28-31 m out, both crowns reaching the line of the drive; via `drop_trees`. The tee-shot check had moved the 17th tee 1 m to clear them; it now sits on the middle of its box (389 yd vs 380, +2.3 %).
- **Two broadleaves removed on hole 8** (developer, 2026-10-19: "remove the two trees on the right side of the cart path on number 8 (the side closest to hole 8), those are super in the way"): the 25 m trees at (418.5, 908.5) and (412.5, 905.5), between the end of the fairway and the green, also via `drop_trees`; one of them was the tree hole 8's approach clipped.
- **Tree checks** (developer: trees blocked drives at East Potomac): a unit test flies a perfect drive down the centre of every par 4 and 5 through the game's own flight model and fails on any canopy or trunk contact. It passes on all 14. After merging main, its every-course tee-shot check (s06/s06b) also passes: it moved hole 11's tee 0.6 m within its box and removed no trees. The only contact elsewhere was hole 8's approach from the fairway, clipping a 25 m broadleaf beside the green (since removed at the developer's request). No tree stands inside a fairway, so `trees_off_fairways_m` is not set.
- **Course card:** hole 9's green between its pond and the river (course chat's pick, as in the club's own photo; approved).
- **Approved** (developer, 2026-10-19): the hole lines and pins, the course card, keeping the two crowns at the back of hole 11's green, the GolfPass scorecard until a club card turns up; the optional conifer-crown request to the design chat is deferred; Highland Links' drift against main's tee-shot check was fixed on main by its own rebuild.
- **Data:** OSM from the developer's Overpass Turbo export (release `data-tualatin`; the GeoPackage has the same features and is not used); DOGAMI bare-earth DTM and canopy height model exported at 1 m in EPSG:32610 by the developer from the same image services as Oswego Lake (also in the release, and in `raw/`, 11 MB each).

## Eastmoreland Golf Course (course chat, 2026-10-19)

- **Developer's calls (2026-10-19):** Blue is the default tee (6,529 yd; White 6,106 also built); every hazard is red (Crystal Springs Lake, the pond between 16 and 18, Crystal Springs Creek); the card is the club's 7/2007 scorecard from the release (GolfPass lists a later card, an open item); the Crystal Springs Rhododendron Garden is painted in flower without a game change, and a flowering-shrub sprite is asked of the design chat.
- **Course id `eastmoreland`** (logo exists), state OR, theme `pnw`, wind 1-7 mph as Oswego Lake. Name "Eastmoreland Golf Course" (24 characters, fits the card).
- **World 1,280 x 2,048 m** (the 2,048 m limit binds): the boundary is 920 x 1,942 m, so 180 m of scenery east and west and 53 m north and south.
- **Data:** OSM from the developer's Overpass Turbo export (all 18 hole lines, pins, greens, 44 tee boxes); DOGAMI bare-earth DTM and canopy height model (exportImage, 1 m, feet; release files `exportImage.4.tiff` = DTM, `.5` = CHM, identified by their values: 47-188 ft ground vs 0-157 ft canopy, and by eye).
- **The lake is a penalty area.** OSM maps Crystal Springs Lake as natural=water, which the pipeline only paints outside the course; 90 % of it is inside the boundary. Its part inside the boundary is added as a red lateral hazard (`make_water.py` -> `proposed/water.geojson` -> `edits.json`). The pond (golf=water_hazard) is retagged red.
- **The creek from lidar.** Crystal Springs Creek is mapped only as stream lines; `propose_channels.py` (Langston's tool, unchanged) traced its channel in the DTM (2.8-6.3 m wide) as four red penalty areas, not flattened (`flatten=no`, Langston's s04 change, applied identically). Trees along the creek stay (main's s05 keeps trees on a `flatten=no` channel).
- **Hole 18 Blue tee from lidar** (`propose_tees.py`): OSM has nothing behind the White tee (386 yd vs 457); a raised pad 65 m back measures 457 yd and is assigned with `hole=18, tee_set=Blue` in `edits.json`, for the developer to confirm.
- **Hole 17 White fails** (+13.3 %: only the Blue box is mapped) and hole 13 Blue is a flag (-3.0 %); both left for the developer (validation report). Hole 11 Blue: s06b dropped two 30 m trees 38-44 m out on the tee shot.
- **Two-part boundary joined** (`join_boundary_parts`): OSM maps the course as two polygons either side of SE Bybee Blvd and the game takes one; without the join the whole front nine was out of bounds (the robot scored 16 with 8 penalties on every front-nine hole). See Data and pipeline.
- **Rhododendron garden** (`garden`, `pipeline/garden.py`): 3,164 flowering bushes, out of bounds, exported as trees.json `c: 3` and drawn from the design chat's shrub sprites (main chat, 2026-10-19: "export the garden bushes as c: 3, ordered so their colours come out right, and drop the flat paint"). Positions from the lidar shrub layer (0.6-7 m) and at half density under the garden's canopy; each bush's colour is drawn from config weights (pink 3, magenta 3, purple 2.5, pale pink 2, white 1.5, red 1.2, coral 1, leaves only 1) and the bush is placed at an index whose % 8 is that colour (all 3,164 placed). The first version painted the beds flat into the terrain art; that paint is gone.
- **Course card:** hole 17, the par 3 over the lake (confirmed by the developer).
- **Developer, 2026-10-19 (PR #7):** White 17 plays from the Blue box (+13.3 %, accepted); the hole 18 Blue lidar tee and the creek channel are approved; the two trees on hole 11's Blue tee shot stay removed; hole 17 is the course card. The build keeps the 2007 card (developer: "we'll stick with the build").

## Willamette Valley Country Club (developer and course chat, 2026-10-19)

- **Course id `willamette_valley`** (the existing logo), card name "Willamette Valley CC" (20 characters; the full name is 30), state OR, UTM 10N, theme `pnw`, wind 1-7 mph (developer).
- **Blue tees only** (developer): 6,513 yd built against 6,514 on the club card (10/2023); every hole within 3 %. Hole 16's virtual tee moved 15 m within its long box (step 2).
- **Hole 13 green "A"** (developer): OSM's line and pin end left of the pond with no green mapped; the 1,825 m2 green north-east of the pond is a practice area (striped, OSIP 2022 image) and stays a wrong green. The green was traced from the OSIP 2022 orthophoto by `data/willamette_valley/trace_h13.py` with propose_trace.py's green method (385 m2) and added through `edits.json`.
- **Hole 3 Blue tee** (developer: "on the green fairway that extends from the 2 green"): no box in OSM, no pad in the lidar. A 6 x 4 m box at the card's 162 yd on the open north end of that fairway (the first spot, on the hole line, sat 11 m from a 24 m tree and the game's tee shot clipped it); approved by the developer on the OSIP image.
- **Hole 9 and 14 fairways** are tagged `golf=tee` in OSM (228 x 36 m and 328 x 61 m); relabelled as fairways in `edits.json` after checking the OSIP image. Before that, the tee-shot test aimed hole 9's drive at another hole's fairway and into a tree.
- **Cart paths:** OSM's `golf=path` (the current tag) lines become `golf=cartpath` copies in `edits.json` (the pipeline reads only `golf=cartpath`). No pipeline change, so no regression run.
- **Not modelled** (developer): the maintenance no-play zone on 14-16 (a red penalty area on land); OB is the course boundary only. All five ponds red.
- **`tee_shot_margin_m` 0.5**, as at Stone Creek.
- **Course card:** hole 3, the par 3 over the pond (confirmed by the developer). The unrecorded lidar year is accepted; the developer archives the south-half OSIP image in the release.
- **Data:** OSM from the developer's Overpass Turbo export (release `willamette-valley-data`, `export.1.geojson`; the API `.osm` export there is not used); DOGAMI DTM and CHM (`exportImage.10/11.tiff`); OSIP 2022 orthophoto tiles exported by the developer (hole 13 and hole 3 tiles in `raw/`, the two 0.5 m halves used only for checking).

## Oregon Golf Club (developer and course chat, 2026-10-19)

- **World 1,280 x 2,304 m**, past the 2,048 m limit (developer: "you can increase the world size, I see that it's necessary"). The course boundary is 2,120 m north-south; the world adds about 90 m of scenery on every side, rounded to whole 256 m chunks.
- **Blue and White tees, Blue default** (developer), to match the other courses. GolfPass ratings: Blue 72.5/136, White 69.7/133. No printed scorecard is available (developer).
- **All water hazards are red** (developer), including the pond OSM tags `golf=water_hazard` (w865546390, retagged `penalty=red` in `edits.json`).
- **Driving range** (developer: it takes in target greens P3-P9, and "the actual driving range is rough at this course", so it must not look like fairway). OSM maps no range. The developer drew it in the tracing desk (2026-10-19): 2.9 ha around the seven targets (`data/ogc/desk/holerange.json`). It is out of bounds (`range` surface) and drawn as rough with white OB stakes along its edge and no range balls (`range_art`). The target greens, P3's mown collar and the hitting area are dropped through `edits.json`. A first edge from the OSM path loop (`data/ogc/tools/propose_range.py`, 6.1 ha) is superseded.
- **Developer's calls on the open items (2026-10-19):** the hole 7 fir in front of the green is removed (`drop_trees`: it hid the pin in the 3/4 view); the hole 16 White tee assignment is approved; the flags on 5 White (+3.8 %), 10 Blue (-4.9 %) and 10 White (+4.0 %) are accepted; the course card stays hole 8; the load time of the 1,280 x 2,304 m world is fine; the range balls are removed so the OB stakes are the only white marks on the range (`range_art: "rough"` now draws no balls); the parts of ponds W7 and W8 outside the boundary stay out of bounds.
- **Hole 9 fairway** (developer, tracing desk 2026-10-19): a third fairway (966 m2) joins the two OSM fairways along the line of play; the hole's OSM shapes are replaced by the saved ones (`edits.json`).
- **Tracing desk for an OSM course** (course chat): `desk_export.py --edit-osm <holes> --area range` offers OSM shapes and the range for editing over a lidar relief (`data/ogc/tools/desk_relief.py`; no orthophoto yet); `desk_to_proposed.py` writes the saves to `proposed/approved.geojson` and lists the OSM ids they replace. Indian Island's desk is unchanged.
- **Hole 16 White tee** (course chat, for review): box w865842632 (377 yd vs 383) lies 30 m off the OSM line, outside s06's search corridor, so it is assigned by tag in `edits.json`.
- **Power lines are not trees** (course chat): the DOGAMI canopy model holds the transmission lines across the course and the river; `remove_wires` (below) takes them out before the tree search.
- **Course card:** hole 8's green (creek, ponds, firs), the course chat's pick for the developer to confirm.
- **The creek on 13, 14 and 15** (developer, 2026-10-20: it runs in front of the 13th green, up the right side of 14 and between the 15th fairway and green, and was missing from the game). OSM maps it only as three stream lines (w984705476, w866033745, w984705479), which the pipeline does not build. `propose_channels.py` (Langston's tool, unchanged) traced the channel the lidar DTM shows along them: 4.7-7.1 m wide, about 0.5 m deep, 4,160 m2 in all. It is three red penalty areas in `edits.json`, tagged `flatten=no` because the bed falls 47 m from the 15th tee to the boundary east of the 13th green. It touches no green, tee or bunker and under 2 m2 of fairway edge. Upstream the creek continues into a ravine that is already out of bounds. Only the water changed: yardages, tees, trees and heights are as before. For the developer to confirm in the game.
- **Data:** OSM from the developer's Overpass Turbo export; DOGAMI bare-earth DTM and canopy height model exported at 1 m in EPSG:32610 (`exportImage.6/7.tiff` in release `ogc-data`, identified by their values: 57-730 ft ground, 0-277 ft canopy); scorecard from GolfPass.

## Franklin Country Club (developer and course chat, 2026-10-19)

- **Course id `franklin`** (logo: a turtle, made by the design chat), name "Franklin Country Club" (21 characters), state MA, UTM 19N, world 1,792 x 2,048 m (the boundary is 1,419 x 1,637 m; 186 m of scenery east and west, 205 m north and south).
- **Blue tees only** (developer): 6,602 yd on the card, 6,530 built (-1.1 %); every hole within 3 %. Holes 4, 8 and 15 play from the back of their OSM tee box (s06, step 2); hole 1 and 18's tees moved 0.2 and 3.5 m within their boxes to clear trees (s06).
- **Scorecard: Stymie** (unverified; the club website has no card). Chosen because it lists every tee set hole by hole and every row adds up. Stroke indexes for 10-18 differ in all three listings found, and OpenGolfAPI gives Blue 72.7/131 against Stymie's 72.3/128; Stymie is used, the others are listed in the report.
- **All water is red** (developer). The five OSM `golf=water_hazard` ponds get `penalty=red` in `edits.json` (the export reads `water_hazard` as yellow otherwise). Two ponds inside the boundary that OSM maps only as `natural=water` (w89790565, w1263089460) and Uncas Pond (w90968191, across the par-3 14th, outside the boundary) are red penalty areas through `red_water_osm`; the course chat added the two inside ponds, which would otherwise play as rough.
- **Uncas Brook modelled** (developer). OSM has stream lines only; `propose_channels.py` made penalty areas from the lidar channel along each segment (about 3-5 m wide, 0.3-0.4 m deep), tagged red with `flatten=no`; culverts are left as ground. **The unnamed stream across holes 7, 9 and 16 (and beside 13)** gets the same treatment (course chat: a clear channel 0.4-0.7 m deep; approved).
- **No internal out of bounds** (developer); the driving range is out of bounds as on every course.
- **Theme `bayside`** (developer). Wind 1-9 mph (course chat: inland and wooded).
- **Pins** at the green centres (`data/franklin/make_pins.py`; OSM's five pins are on the practice range).
- **Trees from the 2021 leaf-off lidar** (NOAA job J1472668, classes 3-5): 37,340 trees, 3,633 on the course, 34 % conifers by the leaf-off last-return share (Otsu threshold 0.27), p50 21 m, max 47 m. The most trees of any course so far; the game activates tree sprites per cell around the camera.
- **One tree removed on hole 18** (course chat, approved; `drop_trees`): a 21 m broadleaf 15 m left-front of the Blue tee whose crown reaches 0.5 m over the hole line. A perfect drive straight down the line clipped it (the rule the developer set at East Potomac and Tualatin). The default aim and s06b's fairway-middle check already cleared it.
- **Data:** OSM from the developer's openstreetmap.org export (`franklin.osm`), converted with osmtogeojson and `data/franklin/osm_to_geojson.py` (drops OSM metadata, writes `@id` like an Overpass Turbo export); the export box covers the whole world. USGS 3DEP 1 m DEM tiles x30y466 and x30y467 (MA_CentralEastern_2021_B21), mosaicked and clipped to the world + 100 m by `data/franklin/clip_dem.py` (committed, 9 MB); the tiles, the OSM file and the lidar zip are in the GitHub release `franklin-data`. The LAZ is in US survey feet both ways (`laz.units: "ft"`).
- **Course card:** hole 8's green behind its pond (approved).
- **Approved** (developer, 2026-10-19: "I agree with all of your decisions"): the unnamed stream and the two extra ponds as red penalty areas, the hole 18 tree removed, the Stymie scorecard until a printed card turns up, wind 1-9 mph, course card hole 8, the tree count and load time, pins at green centres.
- **No pipeline code changed**, so no regression check of the other courses was needed (COURSE_BUILD.md 3.4).

## Waverley Country Club (developer and course chat, 2026-10-19)

- **18 holes, Blue tees only** (developer), par 72, 6,338 yd on the club website's card (71.2/130). Built: 6,297 yd (-0.6 %). Black (par 71, hole 5 a par 4) and White are on the card, not built. Course id `waverley` (logo exists), name "Waverley Country Club" (21 characters, fits the card); OSM spells it "Waverly".
- **Every penalty area red; the Willamette is a red penalty area** (developer). The river lies outside the OSM boundary: a 60 m strip of it beside the course (from the hydro-flattened DEM, `propose_trace.py`) is a red penalty area and the boundary was grown to include it; the river beyond stays out of bounds. The pond by holes 11-13 (OSM natural=water) is red through `red_water_osm`.
- **No driving range** (developer: away from the course). The practice area south of the clubhouse is inside the boundary and plays as fairway and rough.
- **OSM had no holes.** It maps the boundary, 18 fairways, one pond and the clubhouse. The course chat traced greens, bunkers, tee pads and hole lines from the OSIP 2024 orthoimagery (open data, 1 ft, two exportImage halves from the developer, mosaicked by `data/waverley/make_ortho.py`) and the DOGAMI DEM, with green seeds picked by eye (`data/waverley/trace_spec.json`). Hole identity comes from the club's course layout map, fitted onto the lidar and photo (look only, nothing traced from it): hole 15 plays north from beside the 14 green, holes 9 and 10 share a tee area. Greens 1, 14 and 16 lie partly in tree shadow, which the texture trace cannot follow, so they started as ellipses placed by eye (`ellipse` in the spec).
- **The developer corrected 17 holes in the tracing desk** and marked the Blue tees (holes 12 and 13 have one tee box each, used as Blue). Hole 14 could not be opened in the desk; at the developer's request the course chat made its green complex (`data/waverley/make_hole14.py`): a smooth round green, the largest oval keeping 2.5 m from every bunker ("none of the bunkers should be touching the green, there should be fairway between"; "the green in reality is smooth and round"), the ring bunkers moved 1.5 m away from the green, and a fifth ring bunker seen in the tree shadow placed by eye. Approved from a preview; the developer then reshaped the green in the desk (smooth, 376 m2, 2.9-4.0 m from the bunkers). The developer confirmed the OSM fairways ("the white outline is the fairway") and drew fairways on 9 and 11.
- **Hole 17 plays 409 yd against 490 (-16.6 %)**, from the developer's Blue tee: accepted (developer, 2026-10-19: "I decided not to move back the tee on 17"). Holes 2 (+5.3 %), 4 (+5.1 %) and 18 (-3.5 %) are flags.
- **Bend points on 2, 8, 12 and 18** (centre of the hole's own OSM fairway where it lies farthest from the tee-green line, used over 30 m, as at Indian Island).
- **Hole 11's green slopes hard back to front** (developer): `green_tilt` caps it at 3.5 % (not 2.5 %) with no random undulations; the lidar plane tilts 6.5 %.
- **Theme `pnw_club`** (developer: "like pnw but make it a touch nicer: the sand just a smidge whiter. This is the nicest course in Portland"): the pnw palette with the mown turf (G5-G9) 6 % more saturated and 3 % brighter and whiter bunker sand (S0-S2); rough, woods, water and trees as pnw (tree sheet `trees_pnw_club`, identical to pnw's). Side-by-side: `data/waverley/proposed/theme_side_by_side.png`.
- **Trees:** 7,852 from the DOGAMI canopy height model (860 inside the course), types from crown shape (leaf-on flight); one removed on hole 18's tee shot (s06b).
- **Developer's fixes, 2026-10-21** (branch `course/waverley-tees`):
  - **Hole 10:** three trees in front of the tee removed ("trees right in front of the tee on the 10th hole... I would love them removed"; `drop_trees`). The lidar canopy model has them (22-23 m), the OSIP 2024 photo shows grass there. The tee no longer needs moving in its box.
  - **Hole 14's Blue tee** redrawn by the developer in the desk ("that's not where the tee is"): 137 yd, on the card. The game had used the course chat's traced box (278 m2, overlapping the trees beside the 17th green), because the earlier save marked no Blue tee. The traced bunker by the old box (`tr_bunker_53`) was dropped with it. s06b removes one 24 m tree 40 m out on the new tee shot (developer: "we can remove trees if we have to").
  - **Hole 17's Blue tee** moved back by the developer "to more closely reflect the real course": 475 yd vs 490 (-3.2 %, a flag), replacing the accepted 409 yd.
  - The rebuild under the current main pipeline also drops one tree on hole 3's tee shot (s06b: 28.8 m, 51.1 m out).
- **Course card:** hole 11, the green beside the pond (course chat's pick, developer to confirm).
- **Data:** OSM (developer's Overpass export), DOGAMI DTM and canopy height model, OSIP 2024 orthoimagery, the club website's scorecard. Originals in the GitHub release `waverley-data` (SHA-256 in `data/waverley/DATA_REQUEST.md`).

## Wannamoisett Country Club (developer and course chat, 2026-10-19)

- **Course id `wannamoisett`** (logo: the design chat's hockey skate), name "Wannamoisett Country Club" (25 characters, fits a course card), state RI, UTM 19N, world 1,024 x 1,280 m.
- **Blue (6,417) by default, Black (6,732) also built** (developer agreed with the course chat's recommendation: Blue is closest to the club distances in CLAUDE.md 7.1; the OSM tee positions are the 6,732 set). The developer's screenshot calls the 6,732 set "Blue"; the GolfPass card calls it Black and the 6,417 set Blue, and the club website's newest totals (Black 6,901, Blue 6,430) keep that order, so the game uses Blue/Black. Every hole of both sets is within 3 % after moving the virtual tee within its box (9 moves), except Black 12 (-7.4 %, no Black box in OSM or the lidar). Stroke index from the developer's screenshot (agrees with OSM on 1-9). Unverified: no club card.
- **Every penalty area red** (developer): the pond beside 14 and the pond crossed by 1 and 9. The hole-14 pond is an inner ring of the OSM course relation (cut out of the course, so it would have been out of bounds); `join_boundary` fills it, so it is a red penalty area inside the boundary.
- **Clubhouse as a building** (course chat): OSM maps it `golf=clubhouse` + `building=yes`, which s01 classifies by the golf key, so it was neither drawn nor an obstruction. Its OSM outline is added unchanged as a building through `edits.json` (`data/wannamoisett/propose_buildings.py`).
- **Pins** at the centre of each green (`data/wannamoisett/propose_pins.py`); OSM has none.
- **New `seekonk` theme** (developer: "a very early fall theme: some light yellowing/oranging of leaves, but not full fall"; after the side-by-side `data/wannamoisett/proposed/theme_side_by_side.png`: "you did an absolutely beautiful job"): the bayside turf a hair warmer, Ross white sand, grey-green ponds, olive rough with a hint of tan. Trees (`assets-src/trees_seekonk.py`): eastern white pine on the pnw conical shape; oaks in summer green (variants 0 and 2); maples starting to turn (variant 1): a ragged, seeded patch of yellow or orange over about 30 % of the crown, biased to the sunlit top, so about a third of the leafy trees show some colour and none is fully turned. Every other sprite sheet is byte-identical.
- **Trees from the 2022 USGS RI statewide lidar** (flown leaf-off 26-30 March 2022): class 1 (unclassified; the project has no vegetation class). Its points hold the roofs of the neighbourhood houses, which OSM doesn't map, and solid roofs stop every pulse, so the leaf-off conifer split read about 1,000 roofs as pines (30 % conifers). New config key `roof_last_share` (0.85): crowns whose returns are at least that share last returns are dropped as roofs (1,824; inside the course they all sit on the clubhouse and mapped buildings), and the conifer split runs on the rest (Otsu 0.29). 5,356 trees, 728 on the course; 15 % pines on the course, 26 % off it.
- **Wind 2-10 mph** (course chat): an inland site near the Seekonk River, between Oswego's 1-7 and Indian Island's 2-12.
- **Course card:** hole 12, the par-3 green beside its big flashed bunker with turning maples behind (confirmed by the developer).
- **Approved** (developer, 2026-10-19: "I accept all recommendations"): the GolfPass scorecard and Blue/Black naming until a club card turns up, Black 12 at -7.4 %, the hole 12 course card, pins at green centres, the lidar trees (roofs dropped; 26 % pines off the course), the amount of fall colour, and wind 2-10 mph.
- **Data:** OSM from the developer's Overpass Turbo export; USGS 3DEP 1 m DEM (RI_Statewide_D22, tile x30y464, clipped to the world + 100 m: `raw/ri_dem_2022_1m_clip.tif`); the 2022 lidar's nine LAZ tiles (in the release, gitignored under `raw/laz_src/`); GolfPass scorecard and the developer's screenshot. Release `data-wannamoisett`.

## Langdon Farms Golf Club (developer and course chat, 2026-10-19)

- **Course id `langdon`** (the existing logo), name "Langdon Farms Golf Club" (23 characters), state OR, UTM 10N, theme `pnw`. John Fought and Bob Cupp, 1995 (OGA, GolfPass).
- **Tee #7** (developer): 6,522 yd, 71.9/132 on GolfPass, whose tees are numbered #8-#1 without names; the name comes from the club card when it arrives. Hole 7 from GolfPass (558/512/...); the club's flyover page repeats hole 1's yardages there.
- **OR 551 splits the boundary in two** (OSM ways w30516492 and w30516571, 34 m apart). No hole plays across the highway; a cart path runs under it (developer). The game needs one boundary polygon, so the parts are to be joined with the highway strip out of bounds (pipeline change behind a config key, when the data arrives).
- **All water red** (developer).
- **Driving range in bounds** (developer: too hard to map otherwise): `driving_range_is_ob: false`, so it plays as rough.
- **Every hole traced:** OSM has the boundary, 12 bunkers, cart paths and two ponds, but no hole lines, tees, fairways, greens or pins (docs/COURSE_TRACING.md).
- **Routing** (developer, 2026-10-19, on `data/langdon/proposed/greens_labelled.jpg`): 1 I (in OSM), 2 D, 3 C, 4 A, 5 B, 6 F, 7 J, 8 P, 10 W, 11 R, 12 T, 13 V, 14 S, 15 X, 16 N, 17 Q; 9 and 18 share one double green that wraps around the north end of the clubhouse pond. E and G are nursery greens (spare turf), H and O are fairway, Y is a tee box (hole 10's, by the card distance), U is nothing. Each candidate hole checked against the card: the next tee lies by the previous green at about the card distance.
- **Double green 9/18:** one green round the north end of the clubhouse pond. Developer, 2026-10-20: "the pin for the 18th hole should always be on the left side of the lake and the pin for the 9th hole should always be on the right side" (the first split gave 18 the north end, so the game put an 18 pin east of the pond, outside 18's putting views: putting blind). Now both drawings are joined and cut by a north-south line through the pond's north tip (x 714; trace_spec `double_greens` `split` + `keep`, `desk_to_proposed.py`): 18 gets the west part, 9 the east part, each with its own centre and pins. 18 measures 514 yd (+2.5 %), 9 430 yd (+5.2 %, flag). A unit test checks every pin the game picks.
- **Trees in the pond on 18 removed** (developer, 2026-10-21: "there are trees in the pond on 18, those should be removed"): seven DOGAMI canopy tops inside the clubhouse pond (OSM `natural=water`, which s05 does not exclude, unlike golf water hazards), where the OSIP 2024 orthophoto shows open water, are in `drop_trees`. The trees on the banks stay. Changing s05 to drop trees in every `natural=water` would change other courses (Langston keeps trees on Kingman Lake's islands), so it is per course.
- **A tracing page for the 9/18 green** (developer, 2026-10-21: retrace both greens): `desk_export.py --area double` adds a "9/18 green" page to the tracing desk with the whole green as one outline at the photo's full resolution and the split line (x 714) drawn as a guide, with the area on each side. `desk_to_proposed.py` uses that page's outline for both holes (the hole pages' greens are then ignored) and cuts it along the line as before. Other courses have no `double_greens` and are unaffected. The developer traced it the same day (2,348 m², against 3,656 m² for the earlier per-hole drawings, which took in the collar): 9 now measures 421 yd (+3.0 %, pass), 18 502 yd (card 502). From the 9 side the 18 centre pin is across the pond's tip, so the design chat's 9/18 engine test putts round it via a dry spot on the 18 side. The page also takes a fairway shape: the developer traced the curtain of fairway 2-7 yd wide round the back of the green there (two pieces, each given to the hole whose side it lies on; their ids are listed in `edits.json`).
- **Tee 7 boxes** are marked by the developer in the tracing desk (the lidar pads are noisy here: tree bases and mounds); the traced hole lines start at first-guess points near the card distance.
- **OR 551 strip out of bounds:** main's `join_boundary_parts` (Eastmoreland) with `max_gap_m` 60, extended to boundaries mapped as separate features (see Data and pipeline): the two OSM course ways are joined across the 35-58 m strip holding the highway for the game's OB polygon; the strip stays out of bounds on the surface map, with stakes along both parts.
- **Red barns** (developer): the barn on the left of the 8th fairway (the side away from hole 9; OSM w324295601, 8 m tall) and the event barn by the 18th green (w324295657, the open-sided barn with flower beds south-west of the clubhouse) are drawn in barn red `#a3302a` (`building_colours`), a colour outside the `pnw` palette. The barn on 8 gives free relief (developer), which is what the game does for every building inside the boundary; the card's local rule makes it an integral object. A first guess at the 8th barn (an unmapped building north of the 8th tee) was wrong and is not used.
- **Creek on hole 7** (developer, 2026-10-20: "a creek on hole 7 that splits the two fairways", missed by the first build): not in OSM, so its line is taken from the lidar DEM channel (`data/langdon/make_creek_line.py`: the largest channel piece more than 0.25 m below the 25 m running median around hole 7, its main axis) and its red penalty area from the channel along that line, as OGC's and Langston's creeks (`propose_channels.py --lines`, new option; `flatten=no`). 267 m, 6.7 m wide, about 0.6 m deep; added through `edits.json`. A shallower dip beside the cart path upstream is left out (it runs along the path into a bunker). Confirmed by the developer (2026-10-20).
- **Driving range** stays in bounds (developer); OSM's internal out-of-bounds line along the range (w1569564855) is not used.
- **Merged into main 2026-10-20** (developer: "please merge any unmerged courses") by the design chat, after main had the centred tees and rounded fairways: Langdon rebuilt with them (`make course NAME=langdon`); the same five holes are flags (1 +6.7 %, 3 -4.0 %, 9 +4.7 %, 15 +3.4 %, 17 +4.3 %), total 6,568 yd vs 6,522. The pipeline changes are keyed or touch only a green whose centroid lies off it (Langdon's two 9/18 parts; no other course has one), so the other courses were not rebuilt. The smoke tests page through a state to their course (request 1). Open items stay in data/langdon/report_notes.md.

## Player improvements (developer approved 2026-10-20: items 2, 3, 4, 5, 7, 8, 9, 11)

From docs/reports/player_improvements.md ("for playability, let's do 2, 3, 4, 5, 7, 8, 9, and 11"). Branch `design/player`.

- **Share a scorecard picture (2):** "share" on the round summary makes a 1080 x 1350 PNG: the course's card art and logo, date, tees, length, level, the score, the friends' rank when known and the scorecard (birdie circles, bogey squares). Drawn at 270 x 338 texels with the game's own font and scaled 4x without smoothing. Phones get the share sheet, other browsers a download. The yards row is left out when the course isn't the loaded one. Any round on the leaderboard shares the same way (tap its row).
- **Install to the home screen (3), optional** (developer, 2026-10-20: "I don't want to scare off my friends"): nothing asks anyone to install. The browser's own install banner is held back (`beforeinstallprompt` is cancelled), so the game only installs when a player picks Add to Home Screen / Install from the browser menu; everyone else just opens the link as before, and the only difference is that courses they have played load faster.
- **How it works:** `manifest.webmanifest`, icons made from the trophy (`assets-src/title_art.py`), and `public/sw.js`. The page and app files come from the network first and from the device offline; course files from the device, in one cache per course version (`courses/versions.json`, a hash of each course's files written by `scripts/course-versions.mjs` at build time, so a rebuilt course is fetched again and the old copy dropped); `api/` is never cached. A new build waits until the player taps "update - tap to reload" on the title screen. Settings shows the kept courses and "free up space". The worker is registered only on the hosted site (https, top window, not claude.ai), so development, the tests (except the offline test, `?sw`) and the artifact are unaffected.
- **Daily round (4):** a "daily: <course>" button on the title. Courses take turns in a fixed order (sorted by a hash of the id, so a new course slots in without reshuffling the rest); 18-hole courses play the front nine on even days and the back nine on odd ones (the plan left 9 holes vs 18-hole weeks to the developer; nine holes every day was chosen as the shorter commitment). Normal difficulty, the course's default tees, stroke and distance for OB, no casual rules; wind and pins come from a seed made from the date, so everyone gets the same. The day is the player's own calendar day. One counted round per player code and day: the server keeps the first and stores any later one as an ordinary round (still on the course board); this device does the same by name. Leaderboard "daily": today (one round per player, lowest first) and this week (Monday to Sunday; each player's best five rounds to par, more rounds first). D1: `daily` and `tee` columns and indexes, added by the automatic migration (schema 3).
- **Practice ground (5):** "practice" on the title opens a made-up practice ground built through the pipeline like a course (`data/practice/make_practice.py` writes its shapes, ground and trees; `make course NAME=practice`): five range stalls with targets at 50, 100, 150, 200 and 250 yd (a pond and two bunkers out on the range), and four 23 m putting greens - flat, 1 %, 2 % and two tiers (0.6 m step, cup on the upper tier). It is not a real place, so CLAUDE.md hard rule 1 doesn't apply; it is not on the course list (`practice: true` in its config: s10 skips the registry). Nothing is scored or saved and no relief is taken: each ball goes back to the stall, or to the next spot of a ten-putt drill (5, 15 or 30 ft, each ball from a new side). After each range ball: carry, total and how far left or right; average carry per club for the session. Wind is off unless switched on. Pipeline: s07 takes an optional `min_tilt` in `green_tilt` (for the flat green); every other course is unchanged.
- **My golf (7):** stats (rounds, fairways, greens in regulation, putts and penalties per 18, the last ten rounds to par per 18 holes, and per course: rounds, averages for 18 and 9 holes, best), the passport (every course card, faded until played, stamped with the best score) and the milestones. From this device's rounds under the current name (and unnamed ones) plus the player code's rounds on the shared board (`GET /api/scores?owner=<key>`; the key is private, so only its owner can ask).
- **Friends' activity (8):** leaderboard "recent": the last 50 rounds on the shared board, newest first, with "best" (the player's best on that board so far) and "record!" (lower than anyone's before) badges, worked out in one query (`GET /api/recent`, kept 30 s). Casual rounds are listed without badges.
- **Replay (9):** "replay" (or R) on the hole-complete panel plays the holing shot again exactly (the physics is deterministic: `Round.replay()` re-runs the stroke with the same random stream), once at playing speed and then its last 2.6 s at 0.35x; a tap ends it. Only when the ball went in (not a gimme or a picked-up maximum).
- **Milestones (11):** first birdie, eagle and hole in one; a course's first round, birdie and eagle; breaking 100/90/80/70 (nine holes: 50/45/40/35) and level or under par at a course; every course in a state played; every course played. Worked out from the player's finished, non-casual rounds (`src/save/milestones.ts`), so nothing extra is stored. The summary shows those the round earned; "my golf" lists them all.
- **Title screen:** the extra buttons sit two to a row (my golf, practice, leaderboard, settings) so the menu fits a 270-texel-high screen. Credits moved into settings (developer, 2026-10-20); the title's footer says so.

## Course chats draw their own logos, themes and bushes (developer, 2026-10-20)

Course chats now design their course's logo, theme and special plants (Bandon
Dunes: a seal and gorse; Bandon Trails: a trail sign post). So that no two
chats edit one file: logos go in `assets-src/course_logos/<id>.py` (loaded by
`logos.py`, which writes one logo with `logos.py <id>`); a theme's tree and
bush painters in `assets-src/trees_<theme>.py`, named in its palette; a theme
can name a `"shrub"` painter, built into `sprites/shrubs_<theme>.png` and drawn
for trees.json `c: 3` on its courses (s10 writes `course.json` `"shrubs"`, the
game loads that sheet, s09b paints the putting views with it);
`build_assets.py --theme <t>` builds one theme's sheets without rewriting the
shared ones. `make regress --since` now rebuilds only the courses a change can
reach (a theme file: that theme's courses; logos, cards, docs: none). Courses
without a theme bush are unchanged.

## Logos: Chambers Bay and Gearhart (developer, 2026-10-20)

`chambers_bay`: the old concrete gravel-plant ruins on the course (a tower with a
sloping buttress wall either side, each on a thin leg with an open triangle under
its brace) on a dune of golden fescue, drawn from the developer's photos.
`gearhart`: a golf ball splashing into a glass stein of beer was drawn, then
dropped the same day (developer, 2026-10-20: keep the shipwreck); Gearhart keeps
its wrecked ship. Both in `assets-src/logos.py`.

## Rewatch a shot (developer, 2026-10-20)

The hole-complete panel's "replay" showed only the holing stroke. It is now
"rewatch": the hole's strokes in a list ("shot 2 · 7 iron · 148 yd",
"shot 5 · putter · 2 ft · holed"; two columns past seven, the last 16 kept),
any of which plays back exactly (`Round.strokes`, `replayStroke`; the physics
is deterministic). A hole of one stroke plays at once. A putt plays in the
putting view that fits it, other strokes on the course, the golfer at the spot
the stroke was played from; afterwards the list comes back, and "back" returns
to the panel. A mulligan takes its stroke off the list. The list is not saved,
so a hole resumed after closing the tab lists the strokes since.
## Faster course building (developer, 2026-10-20: recommendations 1-3 of docs/reports/course_creation_speedup.md)

- **Standing defaults** (docs/COURSE_BUILD.md 4.1): Blue tees, every penalty area
  red, OB = the course boundary, the range OB, game-made pins, trees in a
  fairway or a centre drive's path removed and listed, wind by region, the
  region's theme, the chat's pick of card hole. The chat sends one intake
  message: the data request, the defaults it will use, the genuinely open
  questions. Reason: the developer gave the same answers on every course.
- **No shared file in a course build.** `game/public/courses/index.json` and
  `game/public/sprites/title/index.json` are generated from each course's
  `course.json` (`game/scripts/course-lists.mjs`: at every Vite build, before
  the unit tests, at the end of s10, and `make lists`) and are no longer in git.
  A `course.json` with `"practice": true` stays off the list. Card picks moved
  from `assets-src/course_cards.json` to `assets-src/cards/<id>.json`. The course
  sections of CLAUDE.md (11.1-11.20) and their section 0 bullets moved to
  `docs/courses/<id>.md`; course chats write that file (facts, calls, open
  items, new keys, lessons) instead of CLAUDE.md, DECISIONS.md and
  COURSE_LESSONS.md, which the design chat updates after the merge. Reason:
  every course merge conflicted on those files.
- **Pipeline changes are config keys only**, with a default that changes
  nothing; a change to existing behaviour goes to the design chat.
  `make regress` (`pipeline/regress.py`) rebuilds every course (or the ones a
  diff can change, `--since <ref>`), compares with the committed files and
  prints one line per course. The committed files are the baseline instead of
  the report's `build_hashes.json`: git already holds them.
- **`make fetch`** (`pipeline/fetch_raw.py`): files not in git are listed in
  `data/<id>/release.json` (release asset, hash, where it goes, and outputs
  with hashes) and downloaded through `gh api`, resuming cut downloads.
  `make course` runs it first. Written for Franklin, Highland Links, Indian
  Island (`data/indian_island/make_laz.py` reproduces the clipped tiles
  byte for byte) and Wannamoisett; the other courses keep every input in git.

## Gorse plays penal; punch shots say so (developer, 2026-10-20)

- **Gorse** is its own surface (id 17, in bounds) and lie. The developer asked for
  "only 20-50 yards out of it" and "very small sweet spot and lots of red":
  every shot from gorse carries at most a distance drawn between 20 and 50 yd for
  that lie (not shown: the label just says "gorse"), lower and quicker; the green zone is 30 %
  of normal and the yellow band 0.35 % of bar instead of 1.2, so most taps are red;
  misses curve 1.8 x as much; no spin, no driver, no putter; the club picked for
  you is the shortest (a wedge to hack out). A ball landing in gorse stops almost
  where it lands. Numbers in `rules/lie.ts` `GORSE`.
- **Pipeline:** `course_config.json` `"gorse": {"ground": "gorse"}` paints the
  ground under the thickets (pipeline/gorse.py, Bandon Dunes) as surface 17;
  courses without it export exactly the ids they had (`surf_ids`). Oswego Lake,
  Highland Links and Eastmoreland rebuild unchanged.
- **Punch:** under a canopy the apex was always capped automatically (spec 7.4);
  the lie now reads "punch" there so the player can see it.
- **No percentages on lie labels** (developer, 2026-10-20: "cleaner and clear
  from the fact that your shot doesn't go as far"): the info panel shows the
  lie's name only ("rough", "rough flyer", "punch", "gorse"); the penalties
  themselves are unchanged.

## Courses of 13 and 19 holes, and clubs of three nines (developer, 2026-10-20; branch `design/hole-counts`, merged 2026-10-22)

- **Any size.** A course of N holes that isn't 9 or 18 offers "N holes"
  (`'all'`), played all at once; a 19-hole par-3 course too (developer: no
  first 18 or nines on a 19-hole course). The card cuts
  any round into nines ("out", "in", then "xtra" for a 19th).
- **Three or more nines** (`course.json` `nines`, from `course_config.json`
  via s10): rounds of two nines in rotation (a+b, b+c, c+a) and of one nine,
  stored as `nines:<a>+<b>` / `nines:<a>`. A round keeps the course hole of
  each slot (`RoundConfig.courseHoles`, `LeaderboardEntry.holes`) only when it
  differs from the usual one, so every existing round, snapshot and board is
  unchanged. Slots are 1-18 for the card and countback; holes are shown by
  their number in their nine ("white 3").
- **Boards and the server**: lengths are checked by pattern; up to 27 holes a
  round; an eagle at a club of nines is listed on the course hole it was made on.
- **Daily round**: a club of nines plays one of its nines (by the date); a
  course without a nine (13 or 19 holes) is left out of the rotation, so adding one
  doesn't shift the existing rotation.
- **Stats and milestones**: two nines count as a full round; 13- and 19-hole
  rounds count as rounds but not in the 18- or 9-hole averages or the
  "broke 80 / 40" milestones.
- **Merged with what came since (2026-10-22, developer: "please merge the 13 and 19 hole courses
  support"):** the scorecard shows only the nines a round plays (`cardBlocks(length, slots,
  shape)`); live matches are played on every course: 13 or 19 holes all at once (the server takes up to
  19 holes a match, and extra holes after them), and at a club of nines any pair or nine (the
  match keeps the course hole of each scorecard hole, `MatchConfig.courseHoles`, and its length;
  developer: "matches just work on every course"); handicaps count courses of 9 or 18 holes only (a 13- or 19-hole course has no
  rating for a nine or an 18; a club of nines is rated per pair, which the list doesn't keep); the
  daily rotation roster leaves out a course without a nine even when it is listed.

## Data and pipeline

- **Waverley pipeline additions** (course chat, 2026-10-19), each behind a key or option no other course uses, so every existing course rebuilds as committed: `green_tilt` in `course_config.json` (s07: a per-hole tilt cap and undulation count for a green known to be steep); course-chat tools: `propose_trace.py` spec keys `source`, `water.name`, `water.hazard_why`, `bunkers.max_exg`, a green `ellipse` (placed by eye where tree shadow hides the green), the inlet pond only with `pond_seed`, the fairway classifier only when holes are listed (Indian Island's proposals come out identical); `desk_export.py --traced` (start the desk from `proposed/traced.geojson` when OSM has no holes); `desk_to_proposed.py --traced-fallback` (a hole with no desk save keeps the traced shapes, tagged `approved=pending`).

- **Garden shrubs on a first build** (design chat, 2026-10-19, reported by the OGC course chat): `make course NAME=eastmoreland` from an empty `build/` failed because `garden.py` read `build/chm_local.npy` during s05, before s05 saves it. s05 now passes the canopy it is working on to `shrub_trees()`; the file is still read when the function is called without it. Eastmoreland's first build from an empty `build/` now succeeds and its export is byte-identical to the committed one; no other course has a garden.
- **`join_boundary` skips water already mapped as a penalty area** (s02; Wannamoisett): a piece of the joined water that an existing `water_hazard` / `lateral_water_hazard` polygon already covers only joins the boundary; no second penalty polygon is added over it (Wannamoisett's hole-14 pond is a mapped hazard cut out of the course relation as an inner ring). Langston's lake is plain `natural=water`, so it is unchanged. Regression check (2026-10-19): Oswego Lake, Highland Links, East Potomac, Langston, Indian Island, Stone Creek, Tualatin and Willamette Valley rebuild with no change to any committed file after merging main with Eastmoreland and Willamette Valley; after merging Oregon Golf Club and Franklin, those two and Eastmoreland (all from clean) rebuild unchanged too.
- **`join_boundary_parts`** (Eastmoreland, 2026-10-19): a course boundary mapped as several polygons that are all in play, separated by land that stays out of bounds (a road). Langston's `join_boundary` (s02) is the other case: parts separated by water that becomes a penalty area. `common.game_boundary()` joins them for course.json (the game's single OB polygon): between each part and the rest, the convex hull of the stretches of outline within `max_gap_m` (16) of each other is added, i.e. the strip of road between them. s08 still paints only the parts as course, so the strip is OB on the surface map, and the game calls a ball OB on an OB surface as well as outside the polygon. s09/s09b draw OB stakes along every part (`common.boundary_rings()`), and s09b keeps every part for its course mask. Without the key: the largest part, as before.
- **`garden`** (Eastmoreland, 2026-10-19; `pipeline/garden.py`): flowering shrubs inside listed OSM polygons outside the course, where the CHM shows the shrub layer (`shrub_min_m`-`shrub_max_m`) and at `understory_density` under taller canopy, on a seeded jittered grid. s05 appends them to the tree list as type `shrub` with a bloom colour drawn from `colours`, and `order_trees()` (s05, and s06b after its tee-shot drops) puts each at an index whose % 8 is its colour, since the game picks the shrub sprite variant from the index; the lidar trees fill the other indices. s10 exports them as `c: 3`; s09b draws them in the putting views with `assets-src/shrubs.py`. Not combinable with `blossom` (both order the list; s05 stops). Other courses: no key, no change.
- **`join_boundary_parts` with separate features** (Langdon Farms): `common.play_boundary()` returns the union of every boundary feature when the key is set and the course has more than one (Langdon's two `leisure=golf_course` ways either side of OR 551); with one feature (Eastmoreland's multipolygon) or without the key nothing changes.
- **`building_colours`** (s09; Langdon Farms): `{osm id: "#rrggbb"}` paints those buildings' walls and roof in their own colour (three shades), outside the theme palette. Courses without the key are unchanged.
- **`propose_channels.py --lines=<file>`** (Langdon Farms; a tool, not a `make course` step): take the stream lines from a proposals file instead of OSM, for a creek OSM doesn't map; its line comes from the DEM channel.
- **Tracing tools** (Langdon Farms; not `make course` steps): `propose_trace.py` takes Waverley's optional `source`/water/pond changes, plus a per-green `br_delta` (brightness within that of the seed; texture alone ran into the collar: IoU 0.37 -> 0.81 on the OSM hole 1 green), a `cut`/`keep` split for one hole's part of a double green, water now optional, bunkers searched inside every boundary part, and a fairway colour rule (`fairways.rule`: smoothed 2G-R-B, texture and G-R minimums) for a course with no mapped fairways to train the classifier on. `desk_export.py --traced` puts the traced shapes, lines and greens in the desk for holes OSM lacks entirely; trace_spec `desk` names the tee set to mark (`Tee 7`) and the card column beside it; the page labels follow it (Indian Island's data has no such fields and keeps "Blue").

- **`ob_highways`** (s08, course config; Indian Island `["trunk", "trunk_link"]`): roads of these OSM highway values inside the course boundary are painted `ob_road` (out of bounds) instead of rough or cart path, except over water. For a course whose boundary contains a public road that is out of bounds. Without the key nothing changes: Oswego Lake, Highland Links and the three East Potomac courses rebuild byte-identical (all 735 exported files).
- **Tracing tools** (course chat, not `make course` steps): `propose_trace.py` proposes greens, fairways, bunkers, tee pads, hole lines, water and a grown boundary from a georeferenced orthophoto + the DEM (seeds and parameters in `data/<id>/trace_spec.json`). `desk_export.py` writes the tracing desk's data (per-hole photo crops, editable shapes, reference outlines). `desk_to_proposed.py` turns the shapes the developer saved in the desk (`data/<id>/desk/hole<NN>.json`, including `bluetee` boxes) into `proposed/approved.geojson` for `edits.json`. The desk page itself is `pipeline/desk/index.html` (a claude.ai page with the `db` capability).
- **`tee_shot_margin_m`** (optional config key, default 0; Stone Creek 0.5): the tee-shot tree check in `pipeline/tee_shots.py` (s06 tee placement, s06b tree removal) keeps the ball that many metres above or below each crown and trunk top. At Stone Creek the check passed hole 15 by 0.1 m while the game's own physics clipped a 43 m fir 49 m out (the game's launch height differs from the pipeline's ground sample by a few centimetres). With 0.5 m, s06 moved hole 15's tee 1.1 m within its box. Courses without the key are unchanged (Oswego Lake, Highland Links, East Potomac, Langston and Indian Island rebuilt byte-identical).

- **Langston pipeline additions** (course chat, 2026-10-19), each behind a key or tag that no other course has, so Oswego Lake, Highland Links and East Potomac rebuild byte-identical: `join_boundary` (s02; s05 keeps trees in the joined penalty areas), tag `flatten=no` on a water feature (s04 keeps its lidar bed), `green_tiers` `low_side: front|back`, `line_frac` and `pin: upper_tier` (s07, s06), `propose_tees.py --wide=<holes>`, new tool `propose_channels.py`.
- **`red_water_osm`** (course_config.json, optional; Tualatin): OSM ids of water features that are red penalty areas wherever they lie. s08 paints them as `water` inside the boundary (with the other course layers, so s09b's putting views match) and outside it (except roads/bridges and buildings), and s10 exports each part (clipped to the world) in `water[]` as red. The game already checks water before out of bounds and keeps drops inside the boundary, so no game change. Without the key nothing changes: Oswego Lake, Highland Links and the three East Potomac courses rebuild byte-identical (every exported file and build JSON against a rebuild of main).
- **`remove_wires`** (course_config.json, optional; Oregon Golf Club): `{min_len_m, max_width_m, rise_m}`. A canopy model keeps every lidar hit, so power lines show as 1-3 m wide lines 10-30 m up, which the tree finder turned into rows of thin trees (and 70-82 m "conifers" where lines cross the Willamette). s05 marks cells standing more than `rise_m` (3) above the grey opening of the canopy (5 x 5 m window) that belong to a thin connected network whose skeleton is at least `min_len_m` (40) long and whose mean width is at most `max_width_m` (3), and gives them the opened height. At Oregon Golf Club: 42 networks, about 9.5 km of conductor, 1,254 false trees removed; the tallest tree went from 82.5 m to 59.4 m. Reported as `wires_removed` in trees_report.json. Without the key nothing changes (regression check with `range_art` below).
- **`range_art: "rough"`** (course_config.json, optional; Oregon Golf Club): a driving range that is rough on the ground is drawn as rough (s09 course art, s09b putting views, s10 minimaps), without mowing stripes or an edge line, without range balls (developer: they hid the stakes); s09/s09b add white OB stakes every 9 m along the range edge on its out-of-bounds side (`stake_lines`). The surface map is unchanged: the range stays `range` (out of bounds). Without either key nothing changes: after merging main (2026-10-19, with Stone Creek, Tualatin, Eastmoreland and Willamette Valley), every other course rebuilds byte-identical to its committed files (see the pull request).
- **`drop_trees`** (course_config.json, optional; Tualatin): `[{x, y, reason}]` in local metres; s05 removes the detected tree within 2 m of each point (error if none), lists it under `removed_by_developer` in trees_report.json, and clears the canopy under its crown (radius + 1 m) in `chm_local.npy` so s08 leaves no woods patch there. Without the key nothing changes (checked as above).

- **Course list order is kept** (s10 `update_registry`): an existing course is updated in place and a new one is appended, instead of sorting by name. The first course is the default for a new player; sorting put Highland Links (9 holes) first, which also broke the Playwright smoke test on main (it expects the 18-hole Oswego Lake's "front 9" button).
- **Validation report has no build date** (s06): the "Generated <date>" line made a rebuild on another day differ from the committed report. Oswego's report changes in that one line.
- **Layouts: several courses from one data folder** (course chat, 2026-10-19). `course_config.json` may list `layouts` (id, name, short, `boundary_osm`, scorecard file, tee sets, default tee). Then s03/s06/s09b/s10 work per layout (build files in `build/layouts/<id>/`, export to `courses/<id>/`), while s00-s05, s07-s09 build the shared world once (`courses/<data id>/`: terrain, surface, height, overview). A layout's `course.json` points at the shared files with `../<data id>/` paths; `trees.json` and `height.json` are copied into each layout folder because the game loads them from there by name. Hole lines belong to the layout whose `leisure=golf_course` polygon contains them (or a `layout=<id>` tag). The OB line is the union of all course polygons. Without `layouts` nothing changes: Oswego Lake rebuilds byte-identical (all 211 exported files, build JSONs and the report checked against a rebuild of the parent commit).
- **s02b_approaches.py** (new step after s02, only with `connect_fairways`; `true` for every hole or a list of holes, for courses where OSM leaves gaps that are not on the ground): adds a fairway "approach" per hole (convex hull of the last 20 m of fairway within a corridor along the hole line and the front half of the green, minus greens and tees) into `build/course_local.geojson`, so physics, art, stripes and putting views all get it. A playability edit of surface edges, larger than CLAUDE.md 5.6's 5 m per side where the OSM gap was larger (up to 11 m here); the developer asked for it.
- **s05 `trees_off_fairways_m`** (optional): drop trees whose top is that far inside a fairway.
- **Tee shots clear the trees: `pipeline/tee_shots.py`, s06, new step `s06b_tee_shots.py`** (every course, after s06; `keep_tee_trees` lists holes that keep their trees): the lowest tee shot a player can hit (driver at 110 %, the game's flight arc from sim.ts) aimed at the middle of the fairway where a drive lands (or the pin when a drive reaches it) must miss every crown (40-100 % of the tree's height, crown radius + 1 m) and trunk within 60 m. s06 moves a blocked tee to the nearest clear spot in its box whose yardage status is no worse (logged in adjustments.json, step 2); s06b drops the trees still in the way from s05's unordered list (`build/trees_all.json`) and orders the rest again for the cherry sprite slots. The game test checks it with the game's own physics. Oswego Lake (hole 10 kept) and Highland Links needed no change and rebuild byte-identical. Correction (design chat, 2026-10-19): with the enlarged Highland tee boxes (`tee_grow_m`, `tee_inset_m`) Highland hole 1's tee shot clipped a tree; the rebuild moves its tee 0.4 m within the box (259.6 yd, +3.8 %, still the accepted flag).
- **merge_edits.py `extend_start`**: moves a hole line's first point back along its first segment (a tee with no mapped box).
- **merge_edits.py** (new step after s01): builds `edited/course.geojson` from `raw/osm.geojson` plus `edits.json` (add features from `proposed/` files, retag, drop), each with a reason, so edits are rebuilt by `make course` instead of hand-kept. No `edits.json` = no-op.
- **propose_tees.py** and **clip_raster.py**: course-chat tools, not `make course` steps (see their docstrings).
- **s01:** a tag value with both quote marks (OSM `maxheight=13'9"`) made the GeoJSON writer store the whole tag dict as a string; the inch mark is now written as a double prime.
- **s05 `blossom` rule and tree order; s10 tree flag `c: 2`; s10 maps draw cherries pink; the potomac tree sheet is built by `make assets` through the palette's `"trees"` entry (`trees_potomac:conifer`, `trees_potomac:deciduous`; `theme_painters` in `assets-src/trees.py` now also accepts `module:function`), so s09b's putting views draw cherries too.**
- **Phase 0: pipeline generalised for a second course** (course chat, 2026-10-18; COURSE_BUILD.md 3.2). Oswego Lake rebuilds byte-identical except `height.json`, whose three check samples moved to 10/50/90 % of the grid (the game test reads them from the file).
  - **s00_prepare_rasters.py** (new, first in `make course`): puts the DTM and the canopy on the world grid (1 m, course EPSG, pixel edges on whole metres, world + 32 m), as `build/dtm_1m.tif` / `build/chm_1m.tif` in metres. A raster already on that grid is copied cell for cell (Oswego), anything else is warped bilinearly (Highland Links: NAD83 UTM 19N -> WGS84 UTM 19N). Canopy sources in order: `chm` raster, `dsm` - DTM, `laz` points (highest return of the vegetation classes per 1 m cell - DTM; read with laspy + lazrs, no PDAL needed), else none.
  - **s05 fallback** without any canopy source: OSM `natural=tree` points plus a seeded Poisson-disk fill of OSM woods (6 m spacing, random 6-14 m heights and type), reported as lower fidelity. Not used so far.
  - **s01 reads Overpass Turbo GeoJSON** (`*.geojson` in `osm_sources`) through the same `classify()` as the GeoPackages. Highland Links uses Overpass only: in the developer's GeoPackage 7 tee polygons were closed lines without an area tag, which GDAL's OSM driver leaves as lines.
  - **Hole count from `scorecard.csv`** (s03 audit, s06 checks that the OSM hole refs match the card).
  - **Theme and tee set:** s09/s09b load `palettes/<theme>.json`; mowing stripes follow `default_tee`'s centre lines (was hard-coded "Blue").
  - **s10:** attribution from `course_config.json` `attribution`; course-specific open items from `data/<id>/report_notes.md` (Oswego's text moved there unchanged); the tree section heading and species note come from s05 (`source`, `type_method`; Oswego's config `chm.label` = "DOGAMI canopy height model").
  - **Developer-assigned tees:** a tee polygon tagged `hole=<n>` and `tee_set=<name>` in `edited/course.geojson` is that hole's tee for that set, whatever its distance from the OSM hole line (s06; listed as an open item for the record). Needed at Highland Links, where the OSM line for hole 2 was drawn from the back-nine White tee.
- **`state` field** (design chat request, 2026-10-18): `course_config.json` has a two-letter `state` ("OR" for Oswego Lake, "MA" for Highland Links); s10 copies it into `course.json` and the course's entry in `game/public/courses/index.json`. Oswego regression check: the rebuild is byte-identical except the new `"state": "OR"` line in those two files; 95 unit tests and 2 Playwright tests pass.
- **OSM came from developer-supplied GeoPackages, not Overpass.** Overpass, Nominatim and the OSM API are blocked from Claude's sandbox (and robots-disallowed for the fetch tool). The developer uploaded two GDAL-style OSM extracts (`raw/osm_a.gpkg`, `raw/osm_b.gpkg`); `s01_osm.py` merges them (b first, then anything only in a). An Overpass GeoJSON dropped in as `raw/osm.geojson` would work too.
- **Elevation and trees from DOGAMI image services.** The developer downloaded two `exportImage` GeoTIFFs (1 m, EPSG:32610, feet): the bare-earth DTM and the canopy height model (CHM = highest hit − bare earth). Exact request URLs are in `data/oswego_lake/course_config.json` notes and the session log. NAIP imagery did not download, so tree type (conifer/deciduous) is inferred from crown shape only: narrow crowns (r/h < 0.17), tall narrow crowns (h > 28 m, r/h < 0.3) or pointed CHM profiles are conifers. Result: 44% conifers overall, 51% inside the course; nearly every tree over 30 m is a conifer.
- **World extent = course bounding box + ~120 m**, rounded to whole 512 px chunks (1536 × 1024 m), instead of +50 m. The extra ring is scenery (houses, roads, the lake, trees) so the camera never shows empty space near the boundary.
- **Heightmap.** 1 m vertex grid (1537 × 1025). The spec's 16-bit PNG is written to `data/<course>/build/heightmap.png`; the game reads `height.png`, an 8-bit RGB PNG with the 16-bit value split across R and G, because browsers cannot read 16-bit PNG channels exactly. A Gaussian σ = 1 m smooths lidar noise. Ponds are flattened to their 10th-percentile level and tee boxes are levelled (2 m blend).
- **Lake.** Oswego Lake is not in the OSM extract; it is taken from the DTM (flat area below 31 m connected to the minimum) and drawn as off-course water.
- **Greens are an analytic model**, evaluated identically in `pipeline/terrain.py` (art) and `game/src/systems/physics/terrain.ts` (physics): plane fitted to the DTM, tilt clamped to **1–2.5 %** (inside the spec's 1–3 % range; 3 % plus undulations produced spots above 10 %), 1–2 Gaussian undulations ≤ 1.5 %, a pin plateau ≤ 1.5 % within 3 m blending out by 9 m, and a 3 m smoothstep into the surrounding terrain. Max green slope is now 2.8–6.2 % (see `build/greens_report.md`).
- **Fringe is painted above fairway.** The spec's priority (fairway > fringe) erased the collar wherever a fairway touches a green. Every other priority is as specified.
- **Woods inside the course** = contiguous lidar canopy (CHM > 4 m) patches over 150 m²; single trees leave the ground as rough. Off-course woods use CHM > 6 m patches over 400 m² plus OSM `natural=wood/wetland`.
- **Driving range is out of bounds** (configurable with `driving_range_is_ob`).
- **Tee assignment.** Tees carry no colour tags in OSM, so the Blue tee for each hole is chosen by a joint assignment (Hungarian algorithm) over candidate boxes near the hole line: cost = |measured − card| % + 0.05 per metre off the line, boxes over 8 % excluded, one box per hole. This resolves holes 7 and 11, whose OSM lines start on each other's tee complexes.
- **Hole 3** has no mapped tee box near its Blue yardage; the virtual tee is the start of the OSM hole line (171 yd vs 166 on the card, +2.8 %). Open item.
- **Playability step 2 (tee inside its box)** applied to holes 10, 12, 16 and 17 (all were 3.3–3.9 % short from the box centre and are within 0.6 % after the move). Logged in `data/oswego_lake/adjustments.json`. Final Blue total 6,235 yd vs 6,279 on the card (−0.7 %); every hole passes (≤ 3 %).
- **Handicaps** use the GolfPass stroke index. OSM tags hole 18 with handicap 5 (GolfPass: 12); listed as an open item with the golfingrecord.com conflict.
- **Tree shadows and buildings are baked into the terrain art** (the spec makes them runtime sprites). Shadows lie on the ground beneath every object, so baking them is both faster and correctly layered; buildings are drawn in 3/4 view (south walls + two-tone roof) and only ever stand outside the playing lines. Trees themselves stay runtime sprites, depth-sorted.

## Physics

- **Roll-out calibration.** With the table's restitution and "horizontal speed kept" values, a driver landing at ~26 m/s rolled ~70 m. Each club now has a first-bounce retention factor found by bisection (`calibrate.ts`) so flat-fairway roll-out matches the club table exactly (unit-tested). Surface differences still come from the table's `kept` values. Later bounces keep 50 % + 50 % × `kept`.
- **Slope on a rolling ball uses 5/7 g sin θ** (a rolling solid sphere), not g sin θ.
- **A ball comes to rest** when its speed is below 0.05 m/s and the slope pull is below max(static friction, rolling deceleration). With static friction alone, balls crept forever down 10–20 % fairway slopes that grass would hold.
- **Flight progress eases** (`u = 1.3τ − 0.3τ²`), so the ball slows along its path while total flight time still equals the hang time and the apex stays at 55 % of carry.
- **Punch shots** (apex capped under a canopy) shorten hang time by √(capped apex / apex).
- **Canopy hits** have a 0.12 s cooldown so one branch doesn't register several times in consecutive steps.

## Gameplay

- **Putter scale.** The putting meter's 100 % is the active scale — 6, 12 or 25 m on a flat stimp-10 green — auto-picked as the smallest scale ≥ 1.6 × the distance (key P or the button to change). The spec's single 25 m scale gave too little control on short putts.
- **Auto club** picks the putter on the green and on the fringe within 15 m.
- **Mulligan, gimmes, max double par** are casual settings; any of them marks the round casual (separate leaderboard tab).
- **Hole intro and scorecard show the card yardage**; in-play distances are measured.

## Presentation

- **Scaling.** The integer zoom is chosen so the short side of the internal canvas is ~270 px, and the internal resolution then fills the window inside the phone's safe area (no letterbox). Portrait phones get a tall view (e.g. 293 × 633 at 4×). Settings → pixel size nudges the zoom ±1.
- **Drops use 2× camera zoom, putting 3× with its own art**; small sprites (golfer, ball, flag, markers) are drawn at 1/zoom scale so they keep their on-screen size and stay pixel-exact.
- **The camera pans back to the golfer when the swing starts** (tap 1; the meter waits for it) and then follows the ball; while aiming it follows the spec (frame ball + marker, or centre on the marker with an edge arrow to the ball).
- **The ball grows with height** (2 → 3 → 4 px, outlined) so it stays readable in flight.
- **Trees in front of the golfer or ball fade to 42 %.**
- **Slope arrows** are 3 × 3 chevrons every 1.5 m (1 m was unreadably dense at 2 px/m).
- **Swing meter** is the horizontal bar from section 6 (the art-style notes mention a circular arc; the detailed spec wins).
- **Wind arrows** are pre-rendered in 16 directions.

## Tooling

- TypeScript 6.0.3, Vite 8, Vitest 5, Phaser 3.90.0, Playwright 1.56.0 (matches the preinstalled Chromium build).
- `window.__autoplay` (src/dev/autoplay.ts) is a robot golfer used by the Playwright smoke test; it drives the real input path (`PlayScene.tap` with timestamps).

## Afternoon review fixes: engine (2026-10-20)

From the afternoon review; branch `fix/afternoon-engine`. Tests:
`tests/unit/afternoon_engine.test.ts`, `tests/unit/afternoon_snapshot.test.ts`.

- **Water beyond the boundary** (Round Lake at Bandon Trails 7, Neacoxie Creek at
  Gearhart 5-8: red penalty areas by the developer's choice). The reference point
  for relief was the last sample off the water, usually on the out-of-bounds bank
  between the boundary line and the water, so back-on-the-line and lateral drops had
  no valid spot. The reference is now the last dry sample inside the boundary
  (`round.ts waterReference`). A ball that crossed more than `WATER_BANK_M` (20 m,
  tune; the banks measure 0-20 m) of out-of-bounds ground before reaching water beyond
  the boundary went out of bounds first: stroke and distance, the OB banner. Every
  tee shot into that water at Gearhart 6 and Bandon Trails 7 now gets its drops.
- **Same notion of water for the reference and the drop check:** the reference point
  is the last sample that is off the mapped water *and* outside the penalty area's
  polygon (the outline can be wider than the mapped water). Lateral drops at Stone
  Creek 4 that had no valid spot now have one.
- **A ball against a trunk on a steep slope** rolled into the trunk, bounced back and
  repeated until the 45 s cap (Eastmoreland 13). A rolling ball that meets a trunk
  slower than 0.3 m/s (`sim.ts TRUNK_REST_SPEED`) now stops against it.
- **Touching greens are one putting surface** (Langdon's 9/18 double green, traced as
  two halves 0.00 m apart). Greens less than 0.5 m apart (`greenPartners`) are not
  each other's wrong green: an approach to 18 on the hole-9 half is on the green
  (putter, putts and green in regulation count; holing out unchanged). Langdon's are
  the only touching greens on any hole. The putting view needs no change: a ball
  outside the hole's view window gets the course view, as before.
- **Longer putter settings:** 120 and 160 ft (36 and 48 m) after 80 ft (24 m), so the
  far corners of big greens (Langdon, Chambers Bay, Bandon Trails) can be putted from;
  the automatic setting picks them. A setting is a distance, not a power (100 % of it
  rolls that far on a flat stimp-10 green), so the putt calibration is unchanged. The
  farthest half of Langdon's double green from the other pin (up to about 90 m) still
  needs a chip.
- **Gorse carry, one formula:** carry = min(club x lie x power factor(power x swing
  length), cap) (`outcome.ts shotCarry`), for the strike, the club's carry label, the
  meter readout and the automatic swing length (the labels had shown cap x swing x
  power, and the swing length was chosen from it).
- **Gorse looks and plays like a bad lie:** the info panel's lie is yellow for rough,
  punch, gorse and bunkers, or any lie that costs distance (`lie.ts lieIsPenal`; it was
  yellow only below full distance, so gorse and a rough flyer showed green); no topspin
  from gorse either (`spinFor`).
- **Meter readout** uses the overswing power factor (110 % reads +8 %, not +10 %).
- **A mulligan after a resume** takes back the penalty too: the state before the last
  stroke is saved in the round snapshot (`beforeShot`). Rounds saved before this keep
  the old behaviour (the stroke only) for that one shot.
- **Default aim in the wind:** the clear-line check now flies the perfect shot in the
  hole's steady wind (no gust) and also rejects a line that finishes on a wrong green.
  It still only turns the aim up to 16 degrees: into some winds no driver line on
  Eastmoreland 14 clears the creek, and the club is still the player's choice.

## The daily course stays put for the day (developer, 2026-10-20)

- The developer played the daily at Stone Creek in the morning; by the
  afternoon it showed East Potomac Red. The day's course was picked from the
  whole course list, so each course merged that day (Gearhart, Bandon Trails,
  Chambers Bay) moved it. Now only the courses in the daily rotation on that
  day count (`src/data/dailyRoster.ts`: course id and first day). The sixteen
  courses of 2026-10-20 start that day (so 2026-10-20 is Stone Creek again);
  the three merged that afternoon start 2026-10-21. When a course is merged,
  the design chat adds it from the next day (docs/COURSE_BUILD.md section 0).
  A course not listed is never the daily; a unit test checks every course is.
- **Text that ran out of its box:** the title's daily button now grows to fit
  the course name ("daily: east potomac red course"), and a course card's
  second line keeps to one line, dropping the town when it doesn't fit
  (Chambers Bay: "18 holes · par 72").

## Afternoon review fixes: screens (2026-10-20)

Branch `fix/afternoon-ui`, from the afternoon review of the screens and flow.

- **A round in progress is never thrown away without asking.** "tee off" on
  the new-round screen and the daily round (title, and the leaderboard's new
  "play today's round" on an empty day board) ask "you have a round in
  progress at <course>, hole N - start a new one and lose it?" (keep it /
  start new), in the style of the round menu's "quit this round?"
  (`ui/confirm.ts`, `flow.confirmDiscard`).
- **The name is obvious (developer: "it should be more obvious that players
  need to enter their name").** Without one the title shows "set your name for
  the leaderboard" (yellow, under play and the daily), the new-round screen's
  name row is orange ("your name: tap to enter it · for the boards"), and a new
  round or the daily asks once, with the reason ("rounds without a name stay on
  this device and never reach the shared boards") and a "skip" button. Skipped
  once, it is not asked again on that visit; "player" still plays. The summary's
  name button is orange while there is none.
- **Update offer only for an old page.** The page loads network-first, so after
  a deploy it is already new: the waiting worker now takes over quietly when the
  running bundle (index.html's module script) is the one the site serves, and
  the page fetches its files again so the new worker keeps them for offline
  play. Only a page older than the site (opened offline) is offered "update -
  tap to reload".
- **Layout:** the summary's name button sits over the note that explains it (it
  covered the end of the title on a desktop and sat on a two-line note on a
  phone), and the card moves up to clear it on a short screen; the scorecard's
  stats line wraps between items ("gir 6/9" stays together) and the panel grows
  with it (also on the share picture); phone scorecard cells are 19 texels (17:
  three-digit yardages touched); a long title menu moves up to clear the footer;
  the yes/no title no longer wraps into its text; the empty eagles / birdies
  boards say so under the column headers; on a phone the title's lines close up
  under the 1x course count.
- **In a round:** the relief and drop panels refresh the HUD (it showed the
  stroke before) and hide the shot controls; "back on the line outside the
  bunker" lost "(2 strokes)" (the button adds "(+2)"); the result banner moves
  to the top in a putting view (it covered the cup or golfer); a panel over the
  course (hole complete, menu, map) hides the banner; an approach that ends on
  the green reports its length in yards ("185 ft" for a 63-yd wedge), what is
  left in feet; the carry banner says "yd"; the off-screen ball arrow sits at
  the nearest point of the free screen edge, the right edge under the mini-map
  included (it floated mid-fairway); on a portrait screen the aim framing moves
  up 24 texels (its bottom controls are deeper); trees in front of the cup and
  flag fade in the course view too (six default pins were hidden); a back-nine
  round's card shows only the back nine; "pitching w" is "p wedge"
  ("pitching wedge" fills the club panel edge to edge and runs out of the
  two-column rewatch buttons).
- **Daily boards keep the day's own course:** rounds tagged with a day but
  played on another course (a daily started before the day's rotation was
  fixed) are left off that day's and the week's boards (`playsPlan`).

## Settings trimmed, rotating course cards, softer spin (developer, 2026-10-20)

- **Settings:** units, input latency and the OB rule are gone ("no one is going to
  mess around with input latency, they shouldn't have an option what OB rules to
  play, everyone is going to be using yards"). Saved settings are forced to yards,
  0 ms and stroke and distance when loaded (`save/store.ts`); the engine keeps the
  options for tests.
- **Course cards rotate up to four greens** ("so much water because it seems like
  the water hole got picked for every course"): `assets-src/course_cards.py` writes
  a strip of 208 x 128 frames per course. The course's own green ("hole" in
  `assets-src/cards/<id>.json`) comes first, then the three greens with the most sand
  and trees around them, at most one more where water fills the view, no
  neighbouring holes while others are left, and none whose flag a tree hides (checked
  on the rendered card). A course chat can list its own: `"holes": [n, ...]`. The
  card shows one frame at a time, changing every 30 s, neighbours 15 s apart (was 3 s: "they should change like every 30"). The title
  screen views still use "hole". Wide screens now show two rows of cards.
- **Spin** ("backspin and front spin are too powerful: their effectiveness should be
  cut down like 50% from currently and like 95% when you're hitting out of the rough
  or sand"): `spinEffect` gives 0.5 of the chosen spin from a clean lie and 0.05 from
  rough, under trees and both kinds of bunker (rough was 0.3, backspin only; topspin
  was full everywhere); gorse none. A wedge spins back at most 1 m (was 2 m) and only
  from a clean lie.

## Hide me from the leaderboards (developer, 2026-10-20)

- "There should be a setting to hide yourself from all leaderboards." Settings has
  "leaderboards: show me / hide me". Rounds and eagles are still uploaded (so "my
  golf" on another device with the player code still has them, and showing again
  needs no re-upload); the server keeps a `hidden` table of player keys and every
  shared list leaves those keys' rows out: course boards, the daily day and week,
  recent eagles, most birdies, friends' activity, and the record badges in the
  activity feed. The choice is sent on change and retried before each upload until
  the server confirms (`save/online.ts` `syncHidden`). This device's own board still
  shows the player's rounds. A hidden player isn't asked for a name, and the summary
  says the round stays off the shared boards. D1 schema 4 adds the table by itself.


## Player codes bring their rounds and name (developer, 2026-10-20)

- "I put my player code in on my phone and it only has 5 rounds, compared to 9 rounds on the
  computer." A device's rounds reach another device through the player code only when the
  server stored them with that code. Rounds sent before player keys existed (2026-10-19), or
  before a device had one, were stored without it, so "my golf" on the phone couldn't find
  them. Now every copy of the game sends its named rounds once more (`golf:resent-for-owner-1`),
  and the server gives a stored round with no key the sender's key when the sender holds the
  round's name. Rounds played as "player" (no name) never leave their device.
- "Once I put my player code in it still had me set my name": entering a player code now takes
  that code's name when the device has none yet.

## A stroke is saved the moment it is struck (developer, 2026-10-20)

- "If you refresh while a ball is in midair/the shot hasn't ended you get to take it again ...
  The shot should be locked in and saved the second it's hit." The round was saved when the ball
  came to rest (and with an open relief choice), not before. Now `PlayScene.launch` saves, at the
  strike, the round as it will be once the stroke has come to rest (`Round.whenSettled` resolves
  the already-simulated stroke on the round, takes the snapshot and puts every field back;
  `save/snapshot.ts` `saveStruck`). A reload mid-flight resumes after the stroke: the ball where
  it stops, the relief choice open if it went in water or out of bounds, or the next hole if it
  was holed.

## Height to the pin in the info panel (developer, 2026-10-20)

- Elevation changes carry a lot in the game (the ball lands where its flight meets the ground):
  10 ft below the tee adds about 6 yd to a driver, 4 to a 7-iron, 3 to a sand wedge, and the same
  is lost uphill. 107 of 333 holes change more than 16 ft tee to green, and par 3s such as
  Chambers Bay 9 (85 ft down) and Oswego Lake 8 (83 ft down) play one or two clubs shorter.
  Of three options (height only; also a "plays like" yardage and club; also a landing marker on
  the ground) the developer chose the first: the distance line shows an up or down arrow and the
  pin's height above or below the ball in feet ("178 yd ▼ 84 ft"), hidden when putting and within
  3 ft. The physics, the club pick and the landing marker are unchanged.

## Sharing a scorecard on a computer (developer, 2026-10-20)

- On a computer, "share" opened the system share window (Windows: contacts, Outlook, Teams...),
  which was confusing; on a phone the share sheet "works perfectly". Phones and tablets (touch
  first: `maxTouchPoints > 0` and a coarse pointer) keep the share sheet. A computer now shows the
  picture in a box with "copy picture" (to paste into a chat or message), "download", "more..."
  (the system share window, when the browser has one) and "close" (`ui/shareCard.ts`).

## Picking a day's daily by hand (developer, 2026-10-20)

- "Can you make the daily challenge for tomorrow the back 9 at Oswego Lake!" `DAILY_PICKS` in
  `src/data/dailyRoster.ts` sets a day's course, nine (and optionally tee) by hand; the rotation
  carries on around it. 2026-10-21: Oswego Lake, back nine, Blue tees. Add a pick before its day
  starts, never on the day (players would see the daily change).

## Handicaps (developer, 2026-10-20)

- Of four proposals the developer chose "WHS with a quick start", Normal rounds only for the
  shared index, and no net scores on the leaderboards; East Potomac Red (a par-3 course, no
  rating) doesn't count.
- `src/systems/game/handicap.ts`, pure: score differential = 113 / slope x (adjusted gross -
  course rating); each hole capped at net double bogey (par + 2 + strokes received by stroke
  index), or par + 5 before the player has an index; a nine is half a round, and two nines
  (oldest first, any courses) make one 18-hole differential, the sum of their nine-hole
  differentials (course rating halved; East Potomac White's 31.0 is already a nine-hole rating,
  Highland Links' 67.2 is for 18); index from the latest 20 differentials with the WHS table (3:
  lowest - 2.0 ... 20: best 8), and with 1 or 2 differentials the same lowest - 2.0 (provisional
  in WHS, not marked: see below); rounded to a tenth, at most 54.0. Rounds are taken in date order and
  each one's cap uses the index before it. Playing Conditions Calculation and the 2024
  expected-score treatment of a lone nine are left out (a lone nine waits for a partner).
- The course list carries each hole's par and stroke index and each tee's rating and slope
  (`scripts/course-lists.mjs`). `/api/handicaps` sends each shown player's latest 40 Normal,
  non-casual rounds cut to what the index needs (one query over the latest 3,000 rounds, kept a
  minute); the game works the indexes out. Leaderboard tab "handicap" (index, differentials
  counted of the record, change since a week ago), "my golf" tile, and the new-round screen
  ("handicap 3.6 · 3 strokes on these tees").

## Handicaps (developer, 2026-10-20)

- Of four proposals the developer chose "WHS with a quick start", Normal rounds only for the
  shared index, no net scores on the leaderboards, and no strokes shown ("no one is playing net
  golf"); East Potomac Red (a par-3 course, no rating) doesn't count.
- `src/systems/game/handicap.ts`, pure: score differential = 113 / slope x (adjusted gross -
  course rating); each hole capped at net double bogey (par + 2 + strokes received by stroke
  index), or par + 5 before the player has an index; a nine is half a round, and two nines
  (oldest first, any courses) make one 18-hole differential, the sum of their nine-hole
  differentials (course rating halved; East Potomac White's 31.0 is already a nine-hole rating,
  Highland Links' 67.2 is for 18); index from the latest 20 differentials with the WHS table (3:
  lowest - 2.0 ... 20: best 8), and with 1 or 2 differentials the same lowest - 2.0 (provisional
  in WHS, not marked: see below); rounded to a tenth, at most 54.0. Rounds are taken in date order and
  each one's cap uses the index before it. The Playing Conditions Calculation and the 2024
  expected-score treatment of a lone nine are left out (a lone nine waits for a partner).
- The course list carries each hole's par and stroke index and each tee's rating and slope
  (`scripts/course-lists.mjs`). `/api/handicaps` sends each shown player's latest 40 Normal,
  non-casual rounds cut to what the index needs (one query over the latest 3,000 rounds, kept a
  minute); the game works the indexes out. Leaderboard tab "handicap" (index, differentials
  counted of the record, change since a week ago), a "my golf" tile, and "handicap 3.6" on the
  new-round screen.
- **The handicap board needs 27 holes** (developer, 2026-10-20: "otherwise there will be lots of
  one off players that only played one round then never came back"): a player is listed once
  their counting rounds add up to three nines or an 18 and a nine (`BOARD_MIN_HOLES`). Their own
  index still starts at 18 holes ("my golf", the new-round screen).
- **One index per player, everywhere** (developer, 2026-10-20: "my golf" and the board showed
  different numbers). `/api/handicaps` groups rounds by player code, under the name of the code's
  latest round (rounds from before player codes stay grouped by name), as "my golf" already did;
  and "my golf" and the new-round screen leave out rounds played as "player" once the player has
  a name, since those never reach the board (`ownHcpRounds`). The board's "this device" tab still
  counts only this device's rounds.
- **No provisional mark** (developer, 2026-10-20: "it doesn't matter that a player's handicap is
  provisional"): no star after an index under 54 holes and no note on the board.
- **A little more of the record counts** (developer, 2026-10-21, after "2 of 7" on the board:
  "bump those handicap numbers down a smidge ... only count 8 when 20 scores are in"): the
  lowest 2 of 5-7 differentials, 3 of 8-10, 4 of 11-13, 5 of 14-16, 6 of 17-18, 7 of 19 and 8
  of 20 (WHS: 1 of 5, 2 of 6-8, 3 of 9-11, 4 of 12-14 ...); no adjustment from 5 (WHS takes
  1.0 off at 6). 1-4 as WHS.

## Rounds go up when they finish (developer, 2026-10-20)

- A friend's 63 at Oswego Lake (finished by 10:16 pm) wasn't in "recent": a finished round was sent only
  when the player left the summary, at the next start-up or when a leaderboard opened, so a tab closed on
  the summary kept it on the device. Now a named round is sent as soon as it finishes (an unnamed one
  still waits for its name on the summary), uploads use `keepalive` so they finish if the tab closes,
  every hide of the page (tab closed, app switched, phone locked) sends anything still waiting, and
  rounds the server lacks go before the one-time resend of older ones.

## Live match play: the clock, extra holes, results (developer, 2026-10-21; branch design/multiplayer)

Not merged (the developer will say when). Design note: docs/reports/multiplayer_live_match.md.

- **Match rounds don't count towards handicaps** (developer). Nor the course boards, "my golf"
  or the eagles: a match is not a round on the leaderboards.
- **A tied match goes to extra holes, the only way it ends** (developer: "Let's do extra holes as
  the only option"). Sudden death in the round's order (Rule 3.2a(4)): the 19th is the round's
  first hole with its pin, and so on, until a hole is won ("charlie won at the 19th"). The wind
  drifts on from hole to hole. After 36 extra holes, all halved, the match is halved: a limit
  nobody will reach, kept so the match's record and the scorecard stay bounded.
- **The move clock** (developer: stop "someone from just quitting on the last hole"; "5 minutes",
  "love the waiting player decides bit", "give the warning at 3:30", "a penalty stroke assessed at
  two minutes (that the waiting player) can decide not to enforce"). Per shot, on the server's time,
  starting 15 s after the move before (time to watch the ball):
  - 2:00: the waiting player may add one penalty stroke for slow play (Rule 5.6a), asked first. It
    is kept apart from the player's own count, so a stroke struck as the penalty goes still counts;
    a penalty sent after the shot was played is void ("moved"). It can decide a hole.
  - 3:30: the player on the clock gets a banner, a sound and a red line under the match bar.
  - 5:00: the waiting player may claim the match (won by forfeit), asked first.
  - Between holes (one player at the next tee, the other not) only the claim applies: a penalty
    stroke needs a hole to count on.
  - The clock runs whether or not either player is in the match (developer, 2026-10-21: "have the
    move clock run while the waiting player is away"). A first version stopped it while the
    waiting player was away more than 5 minutes; that rule is gone, and with it the record of who
    was there when (nothing is stored when a player comes or goes).
- **Results on "recent"** (developer: "kevin def. charlie 3&2 and then the course and date"). A game
  that sees its match end reports it; the site takes the result from the match's own server and
  lists it once ("kevin def. charlie at the 19th", "by forfeit", "(conceded)"). Names must be their
  players' on the boards, and a hidden player's matches stay off.
- **Quota** (developer: "I'm concerned with other traffic"): the whole match is one stored record,
  written once per move (it was three writes, plus an alarm each move), so the Durable Objects'
  100,000 writes a day allow about 450 full matches; HTTP polling (only when WebSockets fail) slows
  to 5 s after two quiet minutes, 8 s in a background tab, once a minute after 5 minutes out of
  sight, and stops after 30 minutes out of sight until the page is looked at again.
- **Merged names** (main's "merge names", merged into this branch 2026-10-21): a merge also moves
  the player's finished matches, so "recent" says the kept name, and a code merged in brings its
  matches (and "hide me" covers them).

## Merging names, and tips under the title (developer, 2026-10-21)

- "How to merge your scores if you've played under two names? And if that's not possible to merge
  them can you make it possible": it wasn't (only the handicap and "my golf" joined a player
  code's names; the boards and "recent" kept each name apart). Settings has a "name" row with
  **merge names**: the names this player code holds on the shared boards, to pick the one to
  keep, and an optional box for another device's player code, whose names, rounds and eagles join
  this code first (knowing a code is the proof, as for "use another"). The server
  (`/api/merge`, `handleMerge`) moves every round and eagle under the other names (and old rounds
  under them stored without a code) to the kept name, in its stored copy too; this device's own
  board and eagles follow (`renameAllLocal`). The other names stay this player's, so nobody else
  can take them up. Asked twice (the first tap says what will happen). The other device is told to
  use this player code; until it does, its next rounds meet "that name is taken - it's mine".
- The title's footer turns every 6 s between the map credit (first, as OpenStreetMap's licence asks;
  the full credits stay in settings) and three tips: merging names, a player code on another device,
  and "my golf". Each has a shorter form for a narrow phone.

## Chat in live matches (developer, 2026-10-22; branch design/chat)

- "Can you look into building a chat feature for the multiplayer": typed messages only (the
  developer's choice, over one-tap phrases or both). A chat button under the menu button in a
  match, also over the match panels (between holes is when players talk); T opens it on a
  keyboard. The panel is an HTML dialog (a real input: a phone's keyboard, emoji), with the
  history, a box and "send"; the other player's messages appear as they come.
- "I don't want the chat to distract players while they're hitting": while this player aims,
  swings, has a stroke on its way or in the air, or a drop to take, a new message shows nothing:
  no note, no sound, no count. It shows once the shot is over (the other player's turn, or
  between holes). Opening the panel stays the player's own choice (it stops a swing in progress,
  like the menu).
- A new message otherwise: a note under the match bar for 6 s (tap it to open the chat), a soft
  sound, and the count on the chat button, which turns orange; a background tab's title says it.
- "Can you put a little thing up at the start of the round that says press T to open chat":
  when a match's first hole starts (both players in, nothing played yet), a yellow line under the
  match bar for 8 s: "press t (or tap chat) to chat with <name>", or on a phone "tap chat (top
  right) to talk to <name>". Once per match on a device, and never again once the player has
  opened the chat.
- Filtered like names: each word the name filter refuses becomes stars (also a word spelt out in
  single letters). The server does it, so both players see the same text.
- Kept with the match on the server (its own storage key: one write per message, apart from the
  moves' record): the latest 100, at most 400 in a match, 5 per player in 10 s. A game coming back
  gets what it missed; what was read is kept per match on the device. Not for watchers.
- Quota: a message is one Durable Object write and one incoming WebSocket message (1/20 of a
  request); a chatty match of 50 messages adds about a quarter to its writes.
- A test found on main: online.test.ts's "hide me" test posted daily rounds dated 2026-10-20, which
  the server stops taking two days on; it uses today's date now.

## Scorecards from the daily and recent lists (developer, 2026-10-22; branch design/card-taps)

- "View people's scorecards when you click on their score on the daily and recents page like you
  can if you click on their score on the leaderboard": a tap on a round on "daily: today" and on
  "recent" shows its card, as on the course boards (the same picture, with copy / download on a
  computer and the share sheet on a phone). The card's box says whose it is ("sam's scorecard";
  it said "your scorecard" for anyone's).
- "Daily: this week" lists players, not rounds: a tap on one lists their daily rounds of the week
  (day, course, score) to pick one.
- The "recent" list carries scores only, so the card is fetched on the tap (`/api/scores?id=`, a
  hidden player's round isn't given). Matches on "recent" have no card (the server keeps their
  result, not the holes).
- The card's pictures (course art, logos) load through the scene's loader, which ignores a start
  while it is busy: the card now waits for it, and never longer than 8 s (a card without its art
  rather than none).


## Logos for the Muni and RedTail (developer, 2026-10-22)

- "Can you make two logos: a sailboat for the muni and a fox for redtail golf course", then "let's
  use your sailboat logo and fox logo" (the course chats had drawn their own to compare). The
  design chat's drawings are the ones to use:
  - `assets-src/course_logos/lake_oswego_muni.py`: a sailboat on the lake, white sails, a red hull
    with a white stripe, an orange pennant;
  - `assets-src/course_logos/redtail.py`: a red fox sitting in profile, its tail curled round
    behind with a white tip, black socks, white chin and bib.
- The course chats take these two files and their PNGs (`game/public/sprites/logos/<id>.png`) in
  place of their own. RedTail's course id is assumed to be `redtail`; if its chat builds it under
  another id, the two files are renamed to that id.

## Missed clicks (developer, 2026-10-22; branch fix/missed-clicks)

- "The game is occasionally missing clicks, it could be a hardware problem but can you look and see
  if there's anything that would cause that." Two causes in the game, both fixed:
  - **A swing tapped during a camera move was dropped.** The camera cuts (a fade, about 0.4 s) or
    zooms (the putting views, about 0.5 s) to a new shot, and the swing button is live and looks
    ready during it, but `PlayScene.tap` ignored taps until the move had finished. The tap is now
    kept and the meter starts when the camera gets there (only if it is still the same shot and
    nothing is open over it).
  - **A button let go a little off its edge didn't count.** Buttons act on release (all but the
    swing button, which acts on the press), and a press that slid off the button before the release
    was cancelled: a finger rolling on a phone or a mouse moving while clicking a small button
    (chat, map, menu, the club arrows) lost the click. A release within 6 game pixels of the button
    now counts; let go well away, it still doesn't (the way to change your mind).
- Not changed: a button made when a screen is redrawn takes input from the game's next frame
  (Phaser), about 16 ms; on a slow device right after a screen change a click can still be early.
- tests/e2e/clicks.spec.ts covers both; both tests fail on the old code.

## Logos for Shorty's and the Preserve (developer, 2026-10-22)

- "We'll need a logo for shorty's in bandon which is being made, maybe some kind of baby elk or
  deer? and maybe a salal plant for the preserve":
  - `assets-src/course_logos/shortys.py`: a spotted fawn (a young elk or deer) standing in dune
    grass, facing left;
  - `assets-src/course_logos/bandon_preserve.py`: a sprig of salal, broad glossy leaves on a red
    stem with a drooping stalk of pink-white bells, in a tuft of moss.
- The course ids `shortys` and `bandon_preserve` are assumed; if a course chat builds either under
  another id, its two files (script and PNG) are renamed to that id, and its chat uses these in
  place of a logo of its own.

## Closing a card no longer opens the one under it (developer, 2026-10-22; branch fix/dialog-clickthrough)

- "When I click close after clicking on someone's scorecard on recent it opens the scorecard under
  the close button and then gets stuck." Phaser listens for presses and releases on the whole
  window, not only on its canvas, so a click on a dialog's button also reached the game under it:
  the list row under "close" took the release as a tap and opened its card, whose "close" did the
  same, and so on.
- The HTML dialogs (cards, chat, names, merging names) keep their presses and releases to
  themselves (`openDialog`), and list rows and course cards act only on a press and a release on
  them, the same press (`onTap` in widgets.ts); a release alone no longer counts.
- tests/e2e/boards.spec.ts checks that the game hears nothing of a click on "close".

## RedTail lands; the stroke-index note names the scorecard (developer, 2026-10-22)

- RedTail Golf Center (PR #39, course chat) merged with: `redtail` in the daily rotation from
  2026-10-23 (`DAILY_ROSTER`), its course test moved to `game/tests/unit/redtail.test.ts`.
- s06's open item for an OSM handicap that differs from the card said "the GolfPass stroke index
  ... (see spec 11.4 item 1); using GolfPass" for every course (Oswego Lake's wording). It now
  says "the scorecard's stroke index ...; using the scorecard"; the report's header names the
  card's source. Other courses' reports change wording when they are next rebuilt.
- Later, from the RedTail chat: s01 could read a closed `golf=cartpath` way as a line unless it
  is tagged `area=yes` (RedTail's 2.5 km loop became 8.5 ha of cart path; fixed there with
  `make_edits.py`; needs `make regress`), and s05 could type crowns from an orthophoto (some
  Douglas firs are drawn as broadleaves). Not done yet.
- GitHub renamed the repository `chuckb2000/Silver-Swing`; the old name redirects
  (COURSE_BUILD.md 0.1).

## Open to a challenge (developer, 2026-10-22; branch design/challenge)

- "An 'open to a challenge' button next to 'play a friend' ... it would send a popup to everyone
  online's screens saying you're looking for someone to play against. You could choose what
  course you want to play or leave it blank and people could propose a course to you. Then
  they'll send the offer back to you and you can accept it or decline it. It would also stay up
  for like 15 minutes on the main page."
- **The lobby:** one Durable Object, the match Worker's object named `lobby` (a match code is six
  letters: it can't be one), reached at `/api/lobby/ws` and `/api/lobby/list` through the same
  `MATCH` binding, so nothing needs setting up on Cloudflare. Every open game keeps a WebSocket to
  it (hibernating; keep-alives answered without waking it). It keeps the open posts and the offers
  to them in one stored record, written on each change (`src/server/lobby.ts`;
  `src/systems/match/lobby.ts` has the messages).
- **Posting:** the title's "open to a challenge" asks for a name if there is none, then a course
  or "any course (they choose)". The post stays 15 minutes; one per player (a new one replaces
  it, at most every 20 s); the button then reads "looking: 12 min", or "1 offer for you" (tap: the
  offers, accept or not now each, and stop looking).
- **No popups, and the menu never moves** (developer, 2026-10-22: "the charlie wants a match button
  is gigantic ... buttons shouldn't be adding and losing buttons willy nilly"; "i don't want full
  screen pop ups at any point ... it should just show up for like a little bit and then go away"):
  - a **note** at the top of the screen (`src/ui/toast.ts`): nothing greyed out or blocked, gone
    after 7 s (a post, a "not now") or 12 s (an offer, an acceptance); a tap on it opens what it is
    about. One at a time; while a player is hitting they wait (in a round, for the hole to end; in a
    live match, someone else's post waits until it's over).
  - the title lists the others looking in a **box beside the menu** (name, minutes left, course; a
    tap: play them, or not now), placed clear of every button: beside the rows it fits next to, under
    the menu on a narrow phone, else a small "N looking for a match" tag in the top corner; "+ N
    more" opens the whole list. The "open to a challenge" button changes its label in place; the
    lobby never rebuilds the menu.
  - Settings "challenges: show a note / title only" turns the notes for posts off (the title still
    lists them).
- **Offering:** "play" (or "choose a course") goes to the new-match screen on that course
  ("challenge charlie"); "offer to charlie" makes the live match as "invite a friend" does and
  sends its code to the poster with the match line; the screen then waits ("challenge offered":
  "your match went to charlie", "take it back"). At most three offers out at once, one per post.
- **Answering:** the poster gets a note ("kevin offers you a match", the course, "front 9 · blue
  tees · normal"); a tap on it, or on the "1 offer for you" button: accept / not now. Accepting
  joins the match straight away (both on the first tee); the first offer accepted wins and the
  others hear "is playing someone else". Declined, withdrawn or a post that ends: the offer's match
  is forgotten on the offerer's device.
- Keys never leave the lobby; names are checked like the boards' (`tidyName`, `nameAllowed`, not
  "player").
- Tests: tests/unit/lobby.test.ts and lobby_client.test.ts; tests/e2e/match_challenge.spec.ts
  (two browsers, under wrangler).

## Music (developer, 2026-10-22; branch design/music)

- "A background song like 80% inspired by the US Open golf theme song and 20% by the Sunday Night
  Football NBC theme song, but appropriate for a golf game"; then "a 15 minute long version with
  substantial variations otherwise people are going to go absolutely insane hearing the same
  thing"; "during the menus and during the game", with the existing sound setting turning it off.
- **Original music, made in code** (no samples, no outside audio): `assets-src/music/` (additive
  synthesis of horns, trumpets, trombones, strings, harp, piano, winds, glockenspiel, xylophone,
  timpani, snare, cymbals; a synthetic hall). Its melodies and chords are new; the two broadcast
  themes set only the style (a stately golf anthem; a driving primetime section).
- **Nine movements, about 15 minutes**, on shared themes, each with its own key, tempo and
  instruments: dawn on the first tee, fairway march, waltz on the back nine, primetime, quiet
  green (piano), coastal wind (D dorian), birdie run, hymn at the turn, grand finale.
  `make music` renders them (about 15 min on two cores) and writes
  `game/public/music/<id>-<hash>.mp3` (96 kb/s, about 1.2 MB each, 11 MB in all) and
  `music/index.json`.
- **Playing** (`src/audio/music.ts`): from the first tap or key (browsers allow sound only after
  one); every movement once in a shuffled order, never the same one twice running
  (`src/audio/playlist.ts`); in the menus and in rounds, a little quieter in a round. It goes
  through the sound effects' master gain, so settings "volume" and "sound: muted" apply; muted or
  with the tab hidden it pauses and downloads nothing. Each movement is fetched whole as it's
  needed and the next one while it plays; the offline copy keeps them (`public/sw.js`, cache
  `music-1`; files a build no longer has are dropped).
- Tests: tests/unit/music.test.ts; tests/e2e/music.spec.ts (starts on the first tap, "muted"
  pauses it, "on" resumes it).

## The meter counts a tap where the cursor was drawn (developer, 2026-10-22)

- "I feel like it is not registering exactly where i click... usually in my favor somehow."
- Two causes, both fixed:
  - **Timing:** a tap counted at its own time, but the screen shows the cursor a frame or two
    late, so the tap landed ahead of what the player saw: on a full swing's way back about 2 %
    of the bar (the whole green zone is about ±2 %), and the stopped cursor jumped on after the
    tap. An early tap (right of centre) was moved toward the centre: in the player's favour. Now
    the screen tells the meter when it draws the cursor (`SwingMeter.drawn`) and a tap counts
    where it was last drawn before the tap (within 50 ms; else, a stalled screen or a scripted
    tap, its own time). The cursor turns back from that spot, so it moves on smoothly, and it
    stops exactly where it was seen. (The 30 ms allowance of 2026-10-19, removed on 2026-10-20
    because the cursor jumped back, guessed the lag; this uses the frame actually drawn.)
  - **Drawing:** the green and yellow bands left out their right-hand pixel while the cursor is
    drawn on its rounded pixel, so a tap just right of the green showed yellow and counted
    green. Each band now covers its edge pixels on both sides.
- Tests: tests/unit/meter_seen.test.ts.

## Pumpkin Ridge: a pumpkin for the club, short names inside it (developer, 2026-10-24)

- The club's card on the course screen shows a pumpkin (`assets-src/course_logos/pumpkin_ridge.py`,
  the group's own logo, which the card takes before its courses' logos). Witch Hollow and Ghost
  Creek keep their own logos.
- Inside a place, each course is named without the words it shares with the place
  (`registry.nameInGroup`): "Witch Hollow" and "Ghost Creek" in Pumpkin Ridge Golf Club,
  "Blue Course" (etc.) in East Potomac Golf Links. Full names everywhere else.
- Tests: tests/unit/name_in_group.test.ts.

## Waste sand: surface 18 (Cypress Point course chat, 2026-10-23; branch design/waste-sand)

- Cypress Point's dunes are sandy waste areas, not bunkers: no rake, no bunker rules. The course
  chat asked for a new surface rather than playing them as bunkers or rough.
- **Surface 18 `waste`** (`pipeline/common.py` `WASTE_SURF`, game `SURF.waste`). Nothing
  renumbered. Opt-in per course: `course_config.json` `"waste_sand": true` paints `golf=bunker`
  tagged `sand=waste` as waste sand at the bunkers' place in the paint order, and `natural=sand`
  inside the boundary as waste sand under everything else (outside the boundary it stays
  `ob_sand`). Without the key nothing changes; `make regress` showed every course unchanged.
- **Plays as** general area: distance x0.92, accuracy window x0.8, a bad lie (yellow in the info
  panel), no splash rule, the putter allowed, the driver not (never off the deck). Under a canopy
  it is a punch like any ground. Spin as from sand: a twentieth (my choice; the request didn't
  say). Not a hazard, no relief, no bunker options in the unplayable rules.
- **Ball:** restitution 0.10, horizontal speed kept 0.35, rolling deceleration 4.0 m/s²,
  static friction 0.35 g (between rough and bunker). Landing in it plays the sand sound.
- **Art:** the bunker's sand colours and speckle without the 1 px lip or the inner shadow, and a
  sparse scrub of 2 px grass tufts; the rough beside it takes the soft edge
  (`s09_render.waste_scrub`, also in the putting views). Minimap colour `#e2d3a6`. A theme can
  recolour it by name (`"waste"`).
- Tests: tests/unit/waste_sand.test.ts.

## Rebuild fixes: Chambers Bay's lidar clip and point tees (developer, 2026-10-24)

- **Chambers Bay:** `data/chambers_bay/make_laz.py` wrote today's date into the
  clipped LAZ header (laspy stamps the day it writes), so the clip's hash changed
  every day and `make fetch` rejected it. It now keeps the source file's creation
  date; the clip matches `release.json` again and the rebuild leaves every game
  file unchanged.
- **Point tees:** s05's tree preview drew every tee, green, fairway and bunker
  outline with `.exterior`, which a `golf=tee` mapped as a point doesn't have
  (Astoria). The preview now skips non-polygons. Checked by running Astoria
  s03-s08 with its point tee put back; Astoria keeps dropping it (a marker, not a
  tee box). Regress: Astoria unchanged.

## A random daily (developer, 2026-10-25)

"Make the daily course a bit more random. It's been East Potomac three days in
a row! Red then White then Blue. Change today also." The courses took turns in a
fixed order sorted by a hash of their ids, and the turn moved by one a day; East
Potomac's three courses happened to sit close together in that order, and each
course joining the rotation shifted it.

From 2026-10-25 (`RANDOM_DAILY_FROM` in `src/systems/game/daily.ts`) each day
is drawn from the date, so it is still the same for everyone:
- a course that came up in the last two thirds of a rotation's worth of days
  (22 days with 34 courses) sits out;
- a place that came up in the last five days sits out: a group (East Potomac's
  three, Pumpkin Ridge's two) or the town of the location (Bandon's five);
- the longer a course has waited, the likelier it is drawn (weight = days
  waited squared), so every course comes up within two rotations;
- a small rotation relaxes these in turn (another place than yesterday, then
  not yesterday's course, then anything);
- an 18-hole course plays a drawn nine.
Each day follows from the days before it, from 14 days before the change (the
old order), so the first draws don't repeat what came just before. Days before
2026-10-25 keep the old order, so their boards and the week board stand. Today
changes from East Potomac Blue to the back nine at Langston (then, at the
developer's request the same morning, to the front nine at Sandpines, an
Oregon course, set in `DAILY_PICKS`; the draws from 2026-10-26 follow on from
it); a daily round
already played on East Potomac Blue today keeps its place on the course board
but not on today's daily board. `DAILY_PICKS` still overrides a day.

## Logos from the logo concepts (developer, 2026-10-25; branch design/logo-concepts)

- The design chat drew two logos for each of the 29 courses then in the game
  (`assets-src/logo_concepts/<id>/`): Concept 1 redraws the existing logo, Concept 2 is a new
  subject from the course's history, landscape or town. Each folder's `notes.json` has the
  rationale and the facts with sources; `review.py` builds the review page.
- The developer's picks (2026-10-25):
  - **To a concept (15), now in the game** (plus RedTail's hawk and Waverley's trolley, below): Bandon Dunes 1 (the harbor seal's face), Bandon
    Preserve 1 (the plover), Bandon Trails 1 (the carved trail post), Old Macdonald 1 (cap and
    pipe), Oregon Golf Club 1 (the heron in still water), Oswego Lake 2 (the Oswego Iron
    Furnace), Pacific Dunes 1 (the whale's fluke), Sheep Ranch 1 (a black face in a fleece),
    Shorty's 1 (the bedded fawn), Stanford 1 (the arcade), Stone Creek 2 (a covered wagon:
    Oregon City, the end of the Oregon Trail), TPC Boston 1 (the lederhosen), Triggs 1 (the
    rooster's head), Tualatin 2 (the Tualatin mastodon), Willamette Valley 2 (a dahlia, for Canby).
  - **Unchanged (12):** Chambers Bay, East Potomac (all three), Eastmoreland, Franklin,
    Gearhart, Highland Links, Indian Island, Langdon, Langston, The Muni, Sandpines,
    Wannamoisett.
  - **RedTail goes to a red-tailed hawk** (developer: "we should definitely change to a hawk",
    but not Concept 2's soaring hawk). Of five more (`redtail/hawk_a` to `hawk_e`) the developer
    chose Hawk E, "Talons Out" ("Hawk E is SO COOL"): wings up, talons forward, red tail
    fanned. It is in the game; the fox stays in `course_logos/redtail.py` as `PREVIOUS`.
- **Why Waverley has a train** (developer): the club's Junior Clubhouse was the "Trolley
  House" (or "Over Links") stop on the old interurban Ardgour line across the property, and its
  back keeps the stop's original double doors (waverley.cc/golf/field-house-facilities,
  waverley.cc/story). The developer asked to see trolleys; of five (`waverley/trolley_a` to
  `trolley_e`: head-on in the line's maroon and cream or in Waverley green, side on over the
  turf, a "Golf Junction" roundel, the pole and spark) the developer chose Trolley C, "Along
  the Line": a green and cream car on rails laid across the turf. It is in the game through
  `course_logos/waverley.py`; the locomotive stays in `LOGOS["waverley"]`.
- **How a concept becomes the logo:** `assets-src/course_logos/<id>.py` sets
  `LOGO = concept_logo("<id>", "conceptN")` (new in `logos.py`), which reads the 32 px sprite
  `logo_concepts/lc.py` builds from the SVG, so `logos.py` and `make cards` need no SVG
  renderer. The old drawing stays in the course file as `PREVIOUS`, or in `LOGOS` for the five
  drawn in `logos.py` (Oswego Lake, Oregon Golf Club, Stone Creek, Tualatin, Willamette
  Valley). To change one: edit `conceptN.src.svg`, `pip install cairosvg`,
  `python3 assets-src/logo_concepts/lc.py build <id>`, then `python3 assets-src/logos.py <id>`.
  Every other logo rebuilds byte-identical.
- Courses merged after the concepts were drawn (Astoria, Cypress Point, Pumpkin Ridge,
  Wildwood) keep their course chats' logos and have no concepts.

## Faster course building, part 2 (developer, 2026-10-25)

"Every course requires a million regression checks and then adding that course adds
another regression check... I would love to be able to bang out courses more quickly."
The developer asked for all six proposals; branch `design/build-speed`.

1. **Pins.** Every course is built by the pipeline that built its committed files:
   `data/<id>/pipeline_pin.json` holds the git trees of `pipeline/` and `assets-src/`
   (content addresses, so a rebase doesn't break them), and `pipeline/build.py` (what
   `make course` runs) unpacks them into `.pins/` to build a pinned course. A change to
   the shared code changes no finished course, so the regression run over every course
   is gone; `regress.py --since` reaches only unpinned courses. A course chat may now
   change existing pipeline behaviour (COURSE_BUILD 3.4); updating a finished course is
   unpin, rebuild, look, pin. The design chat pinned every course to the trees of this
   branch after a full rebuild with them came out the same (section "Pinned" below).
2. **Skipping and speed.** `pipeline/stepcache.py` records what each step read (files
   through Python's audit hook plus rasterio and geopandas, folders, the config keys it
   looked at, its own code files and the library versions) and wrote; `build.py`
   replays the records and skips a step whose inputs are as they were (the replay
   handles steps that rewrite an earlier step's file). Checked against fresh builds of
   Sandpines for no change, a scorecard edit (s03 and s06 run), a late config key (s10),
   a tree drop (s05 on, s07 skipped), a layout edit and a code change (all identical).
   Faster steps with the same files: s09b draws its holes in parallel, PNG saves reuse
   the bytes of an identical image (`pngcache.py`), s05 finds the surface under each
   tree with an STRtree, s09 and s10 count colours as packed ints (s10 had sorted every
   image's pixels). Sandpines' full build: 214 s -> 95 s.
3. **One test of every course.** `game/tests/unit/course_play.test.ts` runs the
   every-course checks on every course in the list; what differs per course is
   `data/<id>/checks.json` (accepted yardage flags over 8 %, tee sets, skipped holes,
   opt-in checks, points, trees). The 25 per-course test files keep only what is
   special (about 1,780 lines, was about 5,000). The test leaves out the holes listed in
   `keep_tee_trees` (Oswego Lake 10's tree right of the tee is deliberate: it stops
   players cutting the dogleg down the 18th fairway; developer, 2026-10-25). The yardage
   line is now the 8 % fail line (3-8 % flags are in the validation reports).
4. **Intake.** `pipeline/intake.py` osm / ortho / laz / raster replace the per-course
   download scripts (checked against Sandpines' OSM file and orthophoto, the same
   features and pixels, and Indian Island's lidar), and `make intake` checks the
   downloads on arrival.
5. **Lessons into checks.** The 951-line COURSE_LESSONS.md is archived
   (`docs/archive/COURSE_LESSONS_full.md`); the new one holds the 35 lessons that need
   judgment (about 125 lines). Checkable lessons became intake checks, s03's "Checks
   from earlier courses" and course_play checks. COURSE_BUILD.md has a quick path at the
   top (a course chat reads it and the lessons, about 200 lines, and opens the rest as
   reference) and documents 14 config keys it lacked; `penalty_default` (read by
   nothing) is gone from it.
6. **Merging.** `make land NAME=<id>` adds the course to the daily rotation from
   tomorrow, checks its pin rebuilds the committed files, and runs its tests; CLAUDE.md
   no longer gets a line per course (section 11 points at `docs/courses/`). GitHub
   Actions couldn't be reached from the sandbox, so this is a command the design chat
   runs at the merge rather than a workflow.

## Rock Creek Park is not merged (developer, 2026-10-25)

"Rock Creek WILL NOT be merged... it's not up to my standards." PR #48 (`course/rock_creek`)
is closed with a note; the branch is kept. `pipeline/land.py` refuses `rock_creek`
(`NOT_TO_MERGE`), and `courses.test.ts` fails if a `rock_creek` course or data folder
appears on any branch.

## Card corrections for rounds already played (developer, 2026-10-26)

Chief Egan's holes 3 and 6 became par 3 (PR #81) a day after the course went live, and
the developer wanted the rounds already shot there rescored. `game/src/save/cardFixes.ts`
holds a list of corrections (course, course hole, new par, date, why). The server applies
it once (`applyCardFixes` in `src/server/scores.ts`, after the schema and backfill, ten
rounds per request, done when `meta.card_fixes` holds the list's key): each stored round
gets the new par, to par, totals and birdie count, and the course's eagles the new par, or
are deleted when they are no longer eagles (a 2 on a new par 3 is a birdie; an ace stays).
Rounds and eagles that arrive later from a copy with the old card are corrected on the way
in. Each device rewrites its board, eagles and saved round on load (`store.ts`,
`snapshot.ts`). Gross never changes, so no board's order does; on a hole that drops a par
the fairway is no longer counted and a green in regulation stays one only if the strokes
before the putts are within the new par minus two. Handicaps (Chief Egan isn't rated) and
matches are unaffected. A later correction is one more line in the list.

## The stats tab: putts made and hole-outs, with replays (developer, 2026-10-26)

The leaderboard's "birdies" tab is now "stats", with three lists across every course
(friends or this device, casual rounds left out):

- **hole-outs** (shown first): the longest hole-outs from off the green (a chip-in, a
  holed approach, an ace; not a putt from the fringe, which counts as a putt made:
  developer, 2026-10-26), longest
  first. Like an eagle, each goes on the shared list the moment the ball drops
  (`reportHoleout` in `save/eagleReport.ts`, `/api/holeouts`, D1 table `holeouts`), so an
  unfinished round counts. It carries its flight as the player's game simulated it (the
  live-match path encoding, `systems/match/path.ts`, a few KB), so a tap plays it again:
  `ReplayScene` loads its course, puts the golfer at the spot and plays the flight, then
  its end in slow motion ("again", "close"). Kept from the flight rather than simulated
  again, so later physics tuning never changes an old replay. The server drops a flight
  that doesn't read or doesn't end in the cup (the hole-out stays, without a replay).
- **putts made**: most feet of putts holed in a round (the holing stroke of each hole when
  it was played on the green), 9-hole rounds marked "(9)". Rounds carry this from now:
  each hole's score gets `made` (metres, start to cup) and `off` (started off the green);
  the server keeps the round's total in `rounds.made_m`. Rounds before 2026-10-26 have no
  distances and aren't on the list.
- **birdies**: most birdies or better in a round, as before.

D1 schema 6 (the `holeouts` table, `rounds.made_m`) migrates itself. Merging names and
"hide me" cover hole-outs too; a card correction (`cardFixes.ts`) sets their par.

## Swing taps anywhere once the meter runs (developer, 2026-10-26)

The developer suspected missed swing taps come from the mouse drifting off the swing button
after the first tap. Checked first: during a swing every HUD control beside the swing button is
hidden or disabled, so a press anywhere on the course already counted; only the menu and map
buttons took presses. Now, while the meter runs, a zone over the whole HUD takes every press as
the next tap (`HudScene.swingCatch`), apart from the menu button, which still opens the menu and
stops the swing; a press on the page just outside the game's canvas counts too
(`pointerdownoutside`). A press outside the browser window can't be seen by the page. The space
bar works as before.

## The daily par 3s, 4s and 5s (developer, 2026-10-27)

The developer asked for "a course" of nine random par 5s, and the same for par 3s and 4s,
from the real holes in the game, then made it a second daily: "Day 1 would be a random
selection of par 3s, then a random selection of par 4s, then a random selection of par 5s."

- **The day's round** (`systems/game/tour.ts` `tourPlan`): the par goes round 3, 4, 5 a day
  at a time from 2026-10-28 (par 3s). Nothing before that day: no title button, no board
  (developer: "it starts tomorrow"). Nine holes of that par from the courses in the daily
  rotation that day (`dailyRoster.ts`, so a course merged today joins tomorrow), one per
  course and one per place (East Potomac, Bandon and a town count as one place, as in the
  daily round), in a random order fixed by the date. A hole sits out the next rounds of its
  par for half the pool's worth of draws (`tourRest`: par 5s 144 holes, eight rounds, about
  24 days); the rules relax one at a time if the pool runs short. Each hole is played from
  its course's default tee (the tips on the courses built from the lidar release).
- **Same for everyone**, like the daily round: Normal difficulty, no casual rules, and each
  hole's wind (from its own course's wind range) and pin from the date and the slot.
- **Title:** "daily: par 5s" under the daily round. **Leaderboard:** the daily tab has "daily
  round" and "daily par 5s" (today, and this week's best five to par). Each counts once per
  player code and day, apart from the other (the server tells them by the board id:
  `par3s`, `par4s`, `par5s`). A second go goes on an all-time board of that id, which isn't
  shown anywhere but the summary's rank. Not counted for handicaps (no rating) or the
  passport (a hole isn't a round at its course).
- **Playing it:** a round's config carries its holes (`RoundConfig.tour`); the `Round` waits
  when a hole is on another course (`needsCourse`), the hole-complete panel hands over to a
  loading screen (`TourLoadScene`: "hole 2 of 9 · tpc boston · hole 12"), which loads the
  course and opens the hole. While a hole is played the next course is fetched in the
  background (`prefetchNextCourse`), so the service worker usually has it already. A
  closed tab resumes on the right course.
- **The card:** one nine with each hole's par and yards as played, and where each hole is
  listed under it ("4 newport 10"), but only once the round is over (developer, 2026-10-27:
  "the list of holes on the scorecard only shows up after the round and won't show up on the
  leaderboard unless you've already completed the daily"). Someone else's card from the
  leaderboard, or a shared picture, lists them only when this device has finished that day's
  round (a second go counts) or the day is over (`tourHolesOpen`). The hole intro and the
  loading screen still name the hole being played. The share card uses the first hole's course art. An eagle
  goes on the eagles list on its own course and hole.

## Bandon Dunes Golf Resort on the course list (developer, 2026-10-27)

"all the bandon courses could be put under a centralized 'bandon dunes resort' umbrella like
the east potomac and silvies valley and pumpkin ridge courses are." Those three share one data
folder each, and pipeline s10 writes their group into course.json. The Bandon courses each
have their own folder, pinned to the pipeline that built them, so the group is added when the
course list is made instead: `game/scripts/course-groups.json` names the place and its courses,
and `course-lists.mjs` gives each listed course the group. No course is rebuilt.

- Oregon shows one tile, "Bandon Dunes Golf Resort · 7 courses": Bandon Dunes, Pacific Dunes,
  Bandon Trails, Old Macdonald, Sheep Ranch, Bandon Preserve and Shorty's.
- The courses keep their full names inside it (`keepNames`), not "Trails" or "Dunes".
- Each keeps its own view on the title screen. A shared world like East Potomac shows one.
- **Logo:** Bennett's Gorse, the gorse sprig drawn as Bandon Dunes' second logo concept (Bandon
  Dunes kept its seal). The developer: "there was a little gorse flower logo made in another
  chat i liked" (`assets-src/course_logos/bandon_resort.py`).
- The daily round already counted the seven as one place (the town of Bandon); it still does.

## Cross-country golf, the bonus mode (developer, 2026-10-27)

The design in docs/reports/cross_country.md, with the developer's changes: "the minimum distance
between tee and green should be 85 yards. And you should always be allowed to play from the same
tee to the same green as on a real course ... All internal OB should be made in bounds (driving
ranges are no longer out of bounds). I don't want this polluting the main leaderboards, so there
should be a little tab next to the back in the my golf tab that says 'bonus mode' ... Exactly one
leg per tee and green. 85 yards minimum, 900 yards maximum. Rank by gross. I don't think par even
really needs to be calculated."

- **Rules** (`systems/game/crossCountry.ts`): one leg per hole; each tee and each green once. A leg
  is 85-900 yd in a straight line from the tee (the course's default tees) to the middle of the
  green, or a hole's own tee to its own green at any length. The planner only offers a green that
  still leaves a way to finish: a perfect matching of the tees and greens left (Kuhn's algorithm,
  instant at 27 holes). Because a hole's own pairing is always allowed, every course can be played,
  and a random route never gets stuck (tested on every course).
- **Out of bounds** only beyond the course boundary: inside it, out-of-bounds ground plays as
  rough, a driving range as fairway, a road as a cart path, water as a penalty area, woods as
  woods and buildings as buildings (`xcCourse`, a copy of the surface map, made once per course).
  The art isn't changed, so internal white stakes are still drawn. Other greens are wrong greens
  (relief), including the tee's own hole's.
- **No par shown**: the HUD shows the leg ("4 to 12"), the hole-complete panel the strokes, the
  card each leg's tee, green and yards. The round keeps a par from the leg's length internally,
  only for the tally's fairway and green stats. Normal difficulty, no casual rules.
- **Where:** "my golf" has a "bonus mode" button next to "back": the rules in five lines, the
  course ("course" picks another), "play", and a leaderboard (developer: "there should be a
  leaderboard within the cross country golf page"): "this course" ranks every cross-country round
  there by strokes (#, player, strokes, date); "all courses" gives each course's record, the most
  played first. Friends' (`/api/scores?length=xc`, with or without `course=`, so the course's other
  rounds never crowd it out) or this device's offline; the player's rows are green, and their best
  takes the last line when it's further down. A tap shares the card. The planner is the course
  overview cropped to the course: tap a tee, then a green; greens out of reach are small and grey,
  with the reason when tapped. The map zooms (developer: "you should be able to zoom in on the
  map"): pinch, the mouse wheel, the +/- buttons or keys, up to six times the fitted size; a drag
  moves it and a tap that doesn't move picks; the view is kept between legs.
- **Kept off everything else:** rounds have length `xc` and their legs. They are on no course
  board (the boards list their round lengths), and not in friends' activity, the stats lists,
  eagles or hole-outs (none are reported), handicaps, "my golf" stats, the passport or milestones.
  No schema change.
- A leg between two holes plays with a straight centre line from the tee to the green (fly-over,
  default aim, tee markers); its minimap is a crop of the overview; the putting views are the
  green's own.

## "Update - tap to reload" always reloads (developer, 2026-10-27)

"the tap to reload button doesnt seem to actual refresh my webpage". The button asked the waiting
service worker to take over and reloaded only when it had (`controllerchange`). When the worker had
already taken over from another tab, or a second deploy had replaced it with a newer one, that
never came and the tap did nothing. Now (`applyUpdate` in `src/save/offline.ts`) the worker still
waiting, if any, is asked to take over and the page reloads when it has or after 1.5 s; with none
waiting it reloads at once. The page loads network-first, so the reload is the new version.

## Downloads through GitHub Actions first (developer, 2026-10-29/30)

"You didn't tell me about GitHub Action! I've been downloading a bunch of files you can
download!" Then: "update any code in the repo to reflect the fact that Github action is to be
used as the first possible resource", with new starting instructions for course chats.

The sandbox's network allows only package registries and GitHub, and its proxy refuses the
GitHub Actions API (no starting a workflow, no reading a run). A push and a release are both
allowed, so: `.github/workflows/fetch-data.yml` runs on any push (not to `main`) that changes
`data/<id>/fetch.json`, and `pipeline/remote_fetch.py run` downloads each item on the runner
and attaches it to the release `data-<id>`, with `fetch-log-<id>.json` (each item ok or the
error, each file's size and sha256), which is all the sandbox can see of the run. Items:
`osm_box` (the standard export, `OSM_QUERY`, converted with osmtogeojson as Overpass Turbo
does), `overpass`, `url`, and `tnm` (USGS 3DEP 1 m DEM, 1/3" DEM, lidar LAZ; `list` first,
then `only` one project, since neighbouring projects' tiles touch any box). Items already in
the release are skipped, so pushing again fetches only what is new. In the sandbox: `new` writes
the request, `wait` prints the log, `pull` downloads into `data/<id>/incoming/` (ignored by git).

Tested 2026-10-29/30 (release `fetch-test`): Overpass for Oswego Lake (1,168 features; s01
reads it), a 3DEP listing, two 1 m DEM tiles (~300 MB) and LAZ tiles (USGS lidar is slow, about
15 MB a minute, and one host timed out: reported in the log, the rest kept going).

docs/COURSE_BUILD.md 5.0 is the procedure; the developer is asked only for what the workflow
can't get (sign-ins, emailed orders, screenshots, card photos). Rule 1.7 now says the workflow
is never a way round a refused or forbidden download: it is for public data the sandbox's
network can't reach. docs/COURSE_CHAT_START.md is the message that starts a course chat.

## The default tees are the longest set (developer, 2026-10-31)

Every course's default tees (`course.json` `defaultTee`, from `default_tee` in course_config)
are its longest set built. 45 of the 47 already were; TPC Boston went from Black to Gold and
Wannamoisett from Blue to Black (both rebuilt with their pinned pipelines; only `defaultTee`
and the files drawn from the default tee changed). `courses.test.ts` fails for a course whose
default isn't its longest set, so new courses follow (COURSE_BUILD 4.1: build the tips).
The daily of 2026-10-29 (TPC Boston, back nine) keeps the Black tees it was played from
(`DAILY_PICKS`), so that day's board stands. A device that remembered either course on its
old default goes to the longest set once (`OLD_DEFAULT_TEES` in `save/store.ts`); a set a
player chooses after that is kept.

## Overnight sweep, part 1: the play screen, the HUD and the menus (2026-11-13)

A review of the play screen, the HUD, the widgets and the menus (six read-throughs, a robot
that plays every hole of every course, and a script that opens every screen at phone, laptop
and "bigger pixels" sizes and looks for things that overlap or leave the screen). 46 fixes;
the pull request lists them. The ones that change what a player sees or does:

- **Rewatch:** the view comes back where it was under the hole-complete panel; a rewatched
  drive plays at flight speed with the following camera (it used the putter's while the putter
  was in hand); a hole given or picked up shows the ball where it lay, not in the cup.
- **A round opened on a green** cuts to the putting view once its art has loaded (it stayed in
  the course view until the next stroke).
- **The putt's aim line** reaches the hole on a long putt (the dots are spaced wider instead of
  running out).
- **Mouse wheel:** one club per notch (a trackpad swipe ran through the bag), nothing behind an
  open panel. ~~A tap within 0.35 s of the ball being struck is not a skip of the flight~~
  (undone the same day: "A tap skips the flight at once again").
- **Open panels are drawn again when the window changes size or a phone turns** (pause menu,
  quit question, overview, scorecard, the match's questions).
- **Settings** shows its rows a page at a time when the screen is too short for them all
  ("pixel size: bigger" on a laptop, a phone on its side).
- **Headings at 2x drop to 1x when they don't fit** (`fitHeading`), instead of wrapping over
  what is under them; a line that must fit takes the first of several wordings that does
  (`setTxtFit`).
- **"My golf" on a phone:** two rows of three stat boxes, columns placed from the right edge;
  the course names are the list names ("ghost creek", "east po red").
- **The summary's buttons are there at once** (they waited for the network), and "leaderboard"
  from a summary opens the board that round is on (its length, tees, casual or not).
- **The title's daily buttons follow the day** (a title left open past midnight started
  yesterday's round).
- **A course's pictures that fail to arrive are asked for twice more**; a course still missing
  one is not shown with a hole in it (the load fails and the reload offer shows).
- **The share picture's art takes the height the scorecard leaves** (a daily par round's list of
  holes ran off the bottom).

Left as it is, on purpose: a name dialog closed without a name still starts the round ("skip"),
and the outdoor ambience keeps playing in the menus after a round.

## Overnight sweep, part 2: rules, physics, saving, the shared board, live matches (2026-11-13)

28 more fixes, from the same review; the pull request lists them. What changes for a player:

- **The daily's pins are the same in every browser.** The pin sheet was shuffled with
  `sort(() => rng.next() - 0.5)`, which draws a different number of random numbers in Chrome
  and in Safari, so the two could get different sheets from one seed. It is a Fisher-Yates
  shuffle now. Pin sheets for a given seed change once with this (the day it is merged, players
  before and after the deploy can differ; rounds in progress keep the pins they started with).
- **A ball wedged against a building stops** (it bounced in place for the 45 s limit before the
  out-of-bounds or relief call: Stone Creek 8).
- **No drop is offered inside a tree trunk**; free relief from buildings is looked for out to
  90 m (40 m found none among a clubhouse's roofs).
- **"On the green" is read from the surface map**, like the lie (the green's outline and the
  map differ by part of a pixel: a ball there was fringe for its lie and green for its putt
  and green in regulation, or the other way round).
- **A punch shot drifts in the wind for the time it is in the air** (it drifted as a full
  flight of six seconds would), and a fast low ball can't pass through a trunk between steps.
- **Off the tee of a par 4 or 5, a shorter club is offered when the one for the distance can't
  be kept dry or in bounds on any line the default aim tries** (Needham 6: water across the
  fairway at driver length; the default drive went in every time). The driver stays in the
  bag. A judgement call: say if the default should stay the driver.
- **Casual "max 2x par"**: an unplayable ball that reaches the cap ends the hole there.
- **Saving:** each value's two copies (IndexedDB, localStorage) carry the time they were
  written and a read takes the newer (after one failed IndexedDB write, the next visit read
  the old copy: a finished round missing, a cleared round back).
- **The shared board:** a round the server couldn't store is sent again (it was marked as
  sent); a daily round sent up to a week late counts for the day it was played; a name changed
  on the summary reaches the board; the first request after a schema change asks the game to
  send again instead of running out of queries part-way; "hide me" follows a change of player
  code; an eagle or hole-out under a name another device holds no longer blocks the ones
  behind it; the daily par rounds get no "best"/"record" badge and don't crowd rounds out of
  the handicap list; a corrected card is never applied to a cross-country round.
- **Offline copy:** the sprites come from the network when it answers within 2.5 s (the first
  visit after a deploy ran the new code with the old sprite sheet), and a first visit is kept
  for offline use (only an update was).
- **Live matches:** accepting an offer waits for the lobby to say it was still there (an offer
  withdrawn meanwhile put the player alone in a match they could later claim); a post past its
  time no longer shows on its owner's title; a 19-hole match is recorded; a match with a full
  log can still be conceded or claimed; a result that failed to send is sent again.

## Langston 13's tier, flattened (developer, 2026-11-13)

The step between the 13th green's tiers was 1.37 m (4.5 ft) over 5 m: about 41 % at its
steepest, the steepest ground on any green but the dune greens at Bandon. The developer: "too
steep and needs to be flattened out a bit". It is now 1.0 m (3.3 ft) over 8 m (config
`green_tiers`: `drop_m` 1.0, `width_m` 8.0): about 19 % at its steepest, 12.5 % on average
across the step. Langston was rebuilt with its pinned pipeline; only hole 13 changed (its
green, the pin 0.8 m further onto the back tier, its putting views, its mini-map and one terrain
chunk). A putt from 6 m short of the step to the centre pin (61 ft) gets up from about 70 %
power; a weaker one rolls back down the step. Highland Links 9 stays as it is (developer).

## Integral objects: roads and walls played as they lie (Old Course chat, 2026-11-13)

The Old Course's local rules make the road and wall behind the 17th green integral parts of the
course, and so is Grannie Clark's Wynd across the 1st and 18th (developer, 2026-11-13: integral,
as with the road on 17); the Road Hole is the course's best-known hole. The game gave free relief from every cart path and
building. Now course.json may list `integral` areas (course_config `"integral"`: OSM features,
lines buffered into strips, and/or rings traced by hand; s10 clips them to the boundary). A ball
that stops on a cart path or building inside one plays as it lies (`Round.integralAt`): no relief
is offered, the lie reads "road" with the cart path's physics, and the unplayable-ball options
stay. Relief from an ordinary path beside one may end on it (an integral object isn't an
obstruction). A wall is mapped as a thin building, so the ball strikes it. No other course
changes: the list is opt-in, and finished courses are pinned to the pipeline that built them.

## Europe is one place on the course select (developer, 2026-11-13)

With courses coming in Scotland and Norway, the developer: the state selector's button for them
should be "europe". Every course whose `state` is `EU`, or a European country, or whose location
ends with one, goes under one "europe" button, after the states and provinces
(`registry.ts` `stateOf`, `EUROPE`). With it on offer the heading reads "choose where to play",
and the title counts "64 courses in 12 states and europe" (1x on a screen too narrow for that at
2x). A US postal code always wins ("DE" is Delaware). Course chats set `"state": "EU"`
(docs/COURSE_BUILD.md 12).

## Holiday themes (developer, 2026-11-13)

The developer: "A thanksgiving theme for the week of thanksgiving, christmas theme for
christmas ... Maybe for christmas there can be like ornaments in the trees". After the first
mock-up: Thanksgiving from the Saturday before to the Sunday after, Christmas 12-31 December,
no way for players to turn it off, the ball must show on snow, public-domain Christmas music
made like the suite, twinkling lights and string lights. Nothing here changes how a ball flies
or a round counts (`systems/game/holiday.ts` is pure and tested; the drawing is
`ui/holidayArt.ts`).

- **When:** Thanksgiving from the Saturday before the fourth Thursday of November to the Sunday
  after (nine days), and 12-31 December (`CHRISTMAS_FROM`, `CHRISTMAS_TO`), by the player's local
  date. No setting turns it off (developer). `?holiday=thanksgiving` or `?holiday=christmas`
  shows one on any other day (previews, screenshots); there is no `?holiday=off`.
- **Courses:** restyled when a course or a putting view loads, from the textures already there,
  so no course is rebuilt and every course gets it. Thanksgiving turns the broadleaf trees
  orange, red and gold (conifers stay green) and lays leaves on the rough under them;
  Christmas puts snow on the treetops, baubles, strings of lights and a star on most conifers
  in the trees, string lights along every roof (the clubhouse's and the houses' around the
  course), and snow in dithered patches on the rough and woods (never on fairways, greens, tees,
  sand, water or roofs). Hay, pumpkins and corn (Thanksgiving) or presents (Christmas) stand
  beside the tee, only where there is open grass.
- **Lights:** the trees' lights stay lit and steady: twinkling trees all over the course were
  too distracting (developer). The roofs' string lights chase round in threes, about three times
  a second (`HolidayFxScene` calls `twinkle()`: each roof picture redraws the few texels of its
  lights and is sent to the GPU again); the title's string of lights twinkles.
- **The ball on snow:** white on white couldn't be seen; on a snowy spot the ball at rest (and
  the other player's, and a replay's) is drawn with a dark outline (`ball_snow`).
- **Golfer and flag:** a pilgrim's hat or Santa's hat on the golfer and the portrait; an orange
  flag or a candy-cane pin.
- **Title:** "happy thanksgiving!" or "merry christmas!" under the course count (developer:
  just that); a turkey in the corner, or Santa's hat on the trophy and a string of lights along
  the top; leaves or snow falling over the menus and the course, drifting with the hole's wind
  (`HolidayFxScene`, under the HUD).
- **Music:** from 12 to 31 December six carols play instead of the suite (`music/christmas.json`,
  `assets-src/music/carols.py`, `make carols`): Jingle Bells (Pierpont, 1857), Deck the Halls
  (Welsh traditional), Silent Night (Gruber, 1818), We Wish You a Merry Christmas (English
  traditional), Joy to the World (Mason's "Antioch", 1839) and Good King Wenceslas (Piae
  Cantiones, 1582): every tune long out of copyright, arranged here and synthesized with the
  suite's instruments plus sleigh bells; about 11 minutes. The offline copy keeps both sets.
- **Notes on the hole-complete panel:** three birdies in a row is a "turkey" at Thanksgiving;
  an 8 is a "snowman" at Christmas; each with its picture and a sound.
- The original portrait had a dark line along its top (its outline wrapped round the image);
  fixed while adding the hats.

## Joined boundaries with layouts, double-green views, two steadier browser tests (Olympic Club chat, 2026-11-13)

- **Boundary parts with layouts:** `join_boundary_parts` was ignored on a course with `layouts`
  (the boundary was cut to its largest part), so the Olympic Club's Cliffs, across Skyline
  Boulevard from the Lake course, had to be a course of its own. `play_boundary` now keeps every
  part with the setting, as for a single layout, and `game_boundary` joins them across the road
  (the strip stays out of bounds on the surface map).
- **Double greens as one polygon:** when two holes of a layout end on the same green, each hole's
  putting views (s09b) centre on its own pin (they centred on the green's middle, so the Cliffs'
  OSM pins fell outside them and were dropped), and the game finds each hole's extra pins on its
  own half of the green, nearer its own pin than the other hole's (`pins.ts`). No course on main
  has such a green, so no pin sheet changes.
- **Browser tests:** "a reload while the ball is in the air" waited a fixed 300 ms for the save; it
  now waits for the saved stroke itself. The swing-length tap test waited frames and 300 ms
  after the first tap, so on a busy machine the cursor reached the end of the bar first; it now
  presses as soon as the cursor moves, on the easy (slowest) meter. Both passed 3-4 times in a
  row with the CPU kept busy.

## A tap skips the flight at once again (developer, 2026-11-13)

The overnight sweep ignored taps for 0.35 s after the ball was struck (a late third tap had
skipped the flight). The developer wants it as it was: a tap during the flight skips to where the
ball ends straight away, also while the camera is still going back to the golfer. The wait is
gone (`PlayScene.fastForward`).

## The passport shows a map of a few holes (developer, 2026-11-13)

The passport's pictures were a 104 x 52 crop from the middle of the course card, which since the
cards became strips of four green views (2026-10-20) fell on the seam between two of them: two
half pictures of trees, up close. The developer: "maybe it could be like a zoomed out view of a few
holes". Each course now has its own map (`assets-src/passport_maps.py` ->
`sprites/passport/<id>.png`): the overview map's look (surface colours, canopy blobs; the
hillshade in three flat bands) at 5 m a pixel, about 520 x 260 m, over the stretch with the most
golf in it (the holes' lines, tees and greens counted), with a small flag on each green. Drawn
from the course's own game files, so no course is rebuilt; `course_cards.py <id>` makes it for a
new course. A course without one shows the middle of its card's first green.


## The Olympic Club is one place (developer, 2026-11-13)

The Lake was a layout of `data/olympic_club` (group `olympic_club`, a group of one, so it showed
as its own course) and the Cliffs its own data folder with no group. The developer wants one
place with its courses under it, like Pumpkin Ridge, Bandon and the Reserve. The Cliffs joins
the Lake's group through `scripts/course-groups.json` (key `olympic_club`), so no course is
rebuilt: the course select shows "The Olympic Club" with "Lake" and "Cliffs". The title screen
keeps one view per shared world only for courses with a layout, so both keep their views. Both
join the daily rotation on 2026-11-14, so no past or current daily changes; from then on they
are one place there too.

## The putter's meter fits the putt, and goes both ways (developer, 2026-11-14)

"If I have a 16 footer it will open the 48 foot meter ... it only cycles up so you have to go up
to 160 to loop back down to 24." The automatic meter was the smallest at least 1.6 x the putt's
straight-line length, so a 16-footer (25.6 ft) got 48 ft. Now it is the smallest meter on which the
putt, as it plays, plus 10 % and 1 ft past the hole, needs no more than 85 %: a flat 16 or 17
footer gets 24 ft, 5 ft gets 12 ft, 30 ft gets 48 ft. "As it plays" counts the slope: the rise to
the hole x g / the green's rolling deceleration (9.81 / 0.55 = about 18 m of flat roll per metre of
rise), so a 16-footer 2 % uphill plays about 22 ft (48 ft meter) and 2 % downhill about 10 ft
(24 ft). With the putter, the scale button has a '-' at its left end and a '+' at its right: a tap
on its left half is one size smaller, on its right half one size bigger, stopping at the ends (12 and
160 ft). Keys: P bigger, O smaller.

Same day: the swing-length button had been given the '-' and '+' too; the developer wanted it as it
was, so with any other club it is again "full" and a tap anywhere goes round full, 3/4, 1/2, 1/4 (P
too). And the meter is never shorter than the putt ("I just had a 15 footer downhill and it came up
with the 12 foot meter"): the smallest meter that is at least the putt's length and has the room
above.

## The aim line shows the flight and warns of trees (developer, 2026-11-14)

"It's sometimes a little difficult to tell when a ball is going to go into the trees." The dotted
aim line was flat, on the ground, and blind to trees, and the 3/4 view draws a tree's crown above
its trunk while the part that stops a ball is a cylinder round the trunk (40 % of its height to the
top), so a line under a drawn crown could fly clear and one beside it could clip the branches. Three
mock-ups (a red line from the tree, the flight's arc, both); the developer chose both. While aiming,
`Round.previewFlight` flies a perfect stroke down the line until it comes down: its arc is drawn the
way the ball is drawn in flight (lifted by its height), the flat line under it is its shadow, and
from where it would first touch a tree both turn red with a red cross at the spot. Any pass through
a crown counts (a canopy hit is otherwise luck: 15 % a metre), so a white line is one a perfect
stroke never hits a tree on. Calm air, like the landing marker, so the arc ends on the marker and
reading the wind stays the player's (the wind is 1-7 mph; a 7 mph crosswind moves a drive about
6 yd by its landing). Shown whenever the landing marker is (Easy and Normal, not Pro).

## Course names in the lists (developer, 2026-11-14)

"The Country Club just shows up as 'the'" on the recent list: the short name dropped "country club"
and left the article. `shortName` now never leaves a bare "the" (The Country Club stays itself),
drops a place after a comma ("The Old Course, St Andrews" -> "the old course"), "golf and country
club" ("shaughnessy", "capilano"; they read "shaughnessy golf and"), "the ... course at"
("spruce peak", "aberdeen"), a dash and a trailing "course" after a name ("pronghorn nicklaus"),
and Marovitz is "marovitz". Lists cut names with `fitName`: a leading "the" goes first, then whole
words when that keeps most of the column, else the letters that fit (so the Bandon courses stay
apart in a narrow column: "bandon dun", "bandon pre"), never ending on a comma or a space.

Same day, later: the arc shows only when the line meets a tree (developer: "what if we changed it so
that the arc showing that you're going to hit the tree only shows up if you're aimed to hit a tree?
otherwise it's just a flat line"). A clear line is the plain flat dotted line, as before the warning.

## Cart paths cross water (developer, 2026-11-14)

"Another thing that annoys me is when water cuts off golf cart paths and creates it so the cart path
just goes into the water ... burlington cc had this issue and you did a good job fixing it." s08 paints
water after cart paths, so a bridge (OSM `bridge=yes` on most) was drawn as water and the path seemed
to end at the bank. `pipeline/bridge_paths.py <id>` does Burlington's fix (data/burlington_cc/
make_brook.py, developer 2026-10-31: the bridges are cart path, free relief, not water) in a course's
data: every penalty area the build paints has the cart paths (buffered 1.75 m) and paved roads over it
cut out, and two path ends that face each other across water within 25 m are joined by a straight
bridge. Each piece a cut leaves is its own penalty area (s10 writes only the largest piece of a
multi-part area into course.json's relief areas); course_config and checks.json ids follow. Overlaps
under 3 m2 (a path brushing a shore) are left alone. Not a build step, so pins don't move. Run on the
29 courses that had a path over water (one joining bridge: Heron Lakes); 80 places.

## Marshes are drawn as marsh, with red stakes (developer, 2026-11-14)

"Check that water hazards reflect what they actually look like. We just had a big issue with
Crosswater making hazards waaaaayy too big because it was like marshland." Every course's penalty
areas were compared with an aerial photo (the course's own, or NAIP / OSIP fetched through the
Actions workflow for the 17 that had none; the photos stay out of git). A smooth photo means open
water; grain at 2.5 m means reeds, grass, scrub or canopy; every textured area was then looked at.
34 areas on 11 courses were drawn as open water where the photo shows marsh, wet meadow, scrub or
wooded swamp: Aldarra 2, Aquidneck 1, Astoria 4, Cyprian Keyes 6, Eastward Ho 1, Fishers Island 2,
George Wright 4, Myopia 1, The Country Club 2, TPC Boston 9, Triggs 2. Most were OSM
`natural=wetland` listed in `red_water_osm`, some golf hazards drawn round a marsh. Ponds with reedy
edges or lily pads (Heron Lakes, Yale, Reserve, Aberdeen, Rose City, Wannamoisett), creeks under
trees (Gearhart's Neacoxie Creek is open water under the canopy), rivers and the sea were left alone.
Not changed, for a later look: Sea Ranch's w837523069 (scrub on the photo, perhaps a pond dry in
summer) and the small pool in Myopia's marsh (too much grain on the photo to trace).

The developer's choice between two fixes (mock-ups: the ground around it, as Crosswater; or a
penalty area drawn as marsh): **drawn as marsh inside the boundary, the ground outside it**, "and
there should be red stakes around it". course_config `marsh_water_osm` lists such features:

- inside the boundary (and outside it where a hole plays over or beside it: `marsh_outside_osm`,
  Astoria's 9th and Fishers Island's 16th) they stay red penalty areas (water in the surface map, the same relief), drawn
  as wet ground a shade darker and greener than the rough with clumps of reeds and a few glints of
  standing water, a dark rim and red stakes every 8 m on dry ground just outside the edge (s09, and
  the putting views in s09b); their ground is the lidar's, not flattened (s04), and the lidar's trees
  in them stay (s05);
- otherwise, outside the boundary they are not water: the ground the lidar shows, woods where the
  canopy is (s08; Aldarra's wet meadow beyond the 3rd); course.json lists only the penalty part,
  marked `"marsh": true`;
- `pipeline/marsh_pools.py <id>` traces the open water inside them from the photo (smooth, much
  darker than the ground round the marsh; tree shadows pass too, so only the features whose pools
  look right in its preview are kept: TPC Boston's two, The Country Club's ponds) into `proposed/marsh_pools.geojson` (`natural=water`, `marsh_pool=yes`, added via
  edits.json); s09 draws those as water (render only: the whole marsh is one penalty area);
- in the game a ball that ends in a marsh rustles into the reeds instead of splashing, and the
  relief panel says "in the marsh".

The minimaps still show marshes in the water colour: on a schematic map blue reads as "penalty area".
Each course was first rebuilt unchanged on the current pipeline, then given the key and pinned to it.
Crosswater (PR #162) keeps its own fix (developer).

## A private course from a drawing (developer, 2026-12-14)

The developer drew an eight-hole course on a sheet of lined paper and asked for it in the game,
"in test mode", then: "it can be in the game but you would have to enter a code in the bonus mode
area so it's basically private and it won't show up on any leaderboards". mysample1 (docs/courses/
mysample1.md) is built through the normal pipeline from the traced drawing; course_config
`"private": true` puts `"private": true` in its course.json.

- **Not listed:** `course-lists.mjs` leaves it out of `courses/index.json` (no course screen,
  daily, par days, cross-country, match, title view or card); `land.py` doesn't add it to the
  daily rotation.
- **A code in bonus mode:** a "code" button at the bottom of bonus mode opens a box; a right code
  (`src/data/privateCourses.ts`, kept as FNV-1a hashes so the script doesn't spell it out; mysample1's
  is "sketch") adds the course to `settings.unlocked` on this device, and bonus mode shows a button
  for each opened course. It goes to the new-round screen (tees, round length, difficulty); the
  course isn't remembered as the last course played. Private, not secret: the files can be fetched
  by name.
- **On no board:** a finished round on a private course goes to a short summary (the card, "a
  private course: this round is not kept on any leaderboard", title / bonus / play again) and is
  not saved to this device's board, so it is in no leaderboard, stats tab, "my golf", milestone or
  handicap, and never sent. Eagles and hole-outs on it are not recorded (`eagleReport.ts`), and the
  upload queues skip private course ids as well. A round in progress there is saved and resumed
  like any other. A match can't be set up on it (the new-round screen in match mode goes to the
  course list).
- **The tracer** (developer, 2026-12-14: the first trace "is not what my drawing looks like ...
  you need a better tracing system"): `pipeline/sketch_trace.py <id>` traces a drawn course along
  the centre of its pen lines, so each edge sits on the line drawn and touching shapes share it.
  Pen is what is darker than the paper less the darkness of long straight level lines (the ruled
  lines; a pen stroke crossing one is darker and stays) and of the red margin; stipple dots go;
  the pen's skeleton is cleaned (marks, spurs, ruled-line stubs), gaps are closed (two line ends
  pointing at each other, or an end running into a line close ahead; the page edge closes what
  runs off it), and each shape is the paper between the lines under its seeds or along its path
  (`data/<id>/sketch/seeds.json`; `erase` for hatching that touches an outline). It writes a
  photo-beside-trace sheet per quarter of the page to check every shape, and stops on a shape that
  runs out through a gap. mysample1 was retraced with it and checked shape by shape.
- `course_play.test.ts` runs the every-course checks on private courses too;
  `private_course.test.ts` and `tests/e2e/private_course.spec.ts` cover the code, the course and the
  summary (nothing kept, nothing sent).

## Line of Charm, an original course (developer, 2026-12-19)

The developer: "I want you to design a course for me as a private course like the course I
designed (requires a code). I want you to study great golf architecture, the best courses in
America, and what makes them great. Read literature on golf course design ... then come up with
your own golf course design, fulfilling what you learned in your study." Line of Charm
(docs/courses/line_of_charm.md) is the result: an original 18 on a made-up property, par 71,
6,723 yd from the Blue tees as first built (6,811 after the rework below), private like mysample1 (code "charm"; nothing on a board).

- **Built like the practice ground and mysample1:** `data/line_of_charm/design.py` is the whole
  design (routing, per-hole lines, tees, fairway widths, bunkers, waste, greens and features, each
  hole's idea and the course it comes from); `make_line_of_charm.py` makes the raw inputs (an
  Overpass-style GeoJSON, a made-up DTM and CHM, the card) and the normal pipeline builds it. No new
  pipeline keys or code; theme `pasatiempo`.
- **The design follows the study:** strategy over penalty (every hazard has a way round; the bold
  line, Max Behr's "line of charm", is shorter or opens the green), MacKenzie's principles (two
  loops of nine from the clubhouse, four par 3s of different lengths, two or three drive-and-pitch
  holes, heroic carries with an alternative), Macdonald and Raynor's ideal holes where they fit
  (Redan, Principal's Nose, Sahara, Road, Short, Punchbowl, Double Plateau, Leven, Cape), Jones's
  par 5s reachable by two excellent shots, a drivable par 4 after Thomas's 10th at Riviera.
- **Tuned in the game's physics, not on paper:** each hole's choice was played with perfect
  strikes in calm air and the design changed until it worked. The 18th's lake became a bay on the
  inside of the dogleg, with its shore on a diagonal and a corner bunker for the safe driver (the
  first version was a dogleg past the lake's tip, where carrying more water gained nothing); the
  ground round the bay was lowered and its bank kept short so a drive that clears the water
  stays up. Hell's Half Acre on 7 was moved past the reach of a driver. The Redan's tilt is 2.4 %
  (2.8 % gave nothing more and made putting harder). `private_course.test.ts` "Line of Charm: the
  bold lines pay" keeps these choices (18, 2, 5, 7, 3).
- **Trees** are kept off every line of play, approach and green surround, with one exception on
  purpose: the oak on the inside of 10's corner, which stymi

## Line of Charm, reworked after an audit (developer, 2026-12-19)

The developer had Line of Charm audited (an architectural and gameplay audit, 46 pages: 60 out of
100; strong craft, weak strategy and greens) and asked: "Please review this audit and make the
suggested changes. Please also complete a holistic review based on it and figure out what things
you should change and make those changes as well." docs/courses/line_of_charm.md "The audit and the
rework" lists every item; the decisions behind them:

- **The ground has to move the ball in the game's physics, not on paper.** A ball at rest on
  fairway grass only starts to roll on a slope over 20 % (rolling 5/7 g sin against 1.4 m/s2), and a
  rolling one slows on anything less. So the Punchbowl's walls rise at 27 % for 6.5 m before rounding
  over, the falls behind 11, left of 2 and in front of 13 are a steady 22 %, and the old blends that
  flattened the tops of those shapes were replaced by blends outside them. `private_course.test.ts`
  releases balls on the bowl's walls and pitches one short of 13's green to check.
- **Hazards are priced by what they cost in the game.** Waste sand costs little (a general-area lie),
  so the in-play part of each waste got gorse (a hack out) and the Sahara a cross bunker; Hell's
  Half Acre is gorse from 395 to 455 m, so after the game's drive only a full 3-wood clears it.
- **Water is level and never above the land beside it.** The creek's water is set last, at its bed
  but below the lowest land within 4 m, and both the creek and the lake have banks of 22 % at most
  (the old channel was a trench with a 1.4 m step at its edge, and the 13th's green surround had left
  a hollow below the creek's water). The 16th green is set low by the lake (`level`).
- **Not done:** White as the default tee (the standing rule is the longest set); a rough lie for a
  ball on a tee box (another hole's teeing area is general area; the crowding tees were moved
  instead); the 18th green within 50 m of the clubhouse (it would pull the clubhouse away from the
  1st tee and the 9th green, or crowd the 10th tee); a permanent strategy test with realistic misses
  (about five minutes a hole here; the developer asked to skip the remaining runs).
- **Game-wide items are a separate branch,** `design/par3-club`: the club the game suggests off a
  par 3's tee, and a pin rule (DECISIONS.md "The par-3 club holds; no cup by a tier"), so the course
  works with or without them.
- **Keys:** the generator's design keys are this course's own (green `shape: "square"`, `pin`,
  `tiers`, `bumps`, `nb`, `level`, `fall`; hole `short`, `gorse`, `trees`, `blobs`), and the pines
  are written as OSM tree points with `leaf_type` so s05 types them as conifers (`tree_types_osm`).
  One pipeline change, optional keys only: s07 takes explicit tier lines, several per hole, and
  `green_bumps` (designed rolls); other courses are pinned and unchanged.
es an approach from the right at
  165-180 m.
