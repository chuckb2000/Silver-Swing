// Private courses (developer, 2026-12-14; src/data/privateCourses.ts): mysample1, the developer's
// drawing of an eight-hole course, is built like any course and served with the game, but it is
// not on the course list, a code in bonus mode opens it, and nothing from it goes on a board.
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { CourseJson } from '../../src/data/course';
import { codeHash, courseForCode, isPrivateId, PRIVATE_COURSES, unlockedCourses } from '../../src/data/privateCourses';
import { CLUBS } from '../../src/data/clubs';
import { isListedEagle } from '../../src/save/eagleReport';
import { Round } from '../../src/systems/game/round';
import { Rng } from '../../src/systems/physics/rng';
import { simulateShot } from '../../src/systems/physics/sim';
import { isWater, SURF } from '../../src/systems/physics/surfaces';
import { COURSES_DIR, loadCourseFiles, meterFor, registry, robotRound, roundCfg } from './helpers';

describe('private courses', () => {
  it('are not on the course list', () => {
    const listed = new Set(registry().map((c) => c.id));
    for (const c of PRIVATE_COURSES) expect(listed.has(c.id), c.id).toBe(false);
  });

  it('a code opens its course (spaces and capitals aside); another code opens nothing', () => {
    expect(courseForCode('sketch')?.id).toBe('mysample1');
    expect(courseForCode(' Sketch ')?.id).toBe('mysample1');
    expect(courseForCode('sketches')).toBeNull();
    expect(courseForCode('')).toBeNull();
    expect(courseForCode('   ')).toBeNull();
    expect(codeHash('sketch')).toBe(0x5488dd89);
    expect(courseForCode('Charm')?.id).toBe('line_of_charm');
    expect(codeHash('charm')).toBe(0x5fa96950);
  });

  it('the opened list keeps known courses only, in order', () => {
    expect(unlockedCourses(['gone', 'mysample1']).map((c) => c.id)).toEqual(['mysample1']);
    expect(unlockedCourses(undefined)).toEqual([]);
    expect(isPrivateId('mysample1')).toBe(true);
    expect(isPrivateId('oswego_lake')).toBe(false);
  });

  for (const pc of PRIVATE_COURSES) {
    describe(pc.id, () => {
      const base = resolve(COURSES_DIR, pc.id);
      const json = JSON.parse(readFileSync(resolve(base, 'course.json'), 'utf8')) as CourseJson;

      it('course.json is marked private and matches the code list', () => {
        expect(json.private).toBe(true);
        expect(json.id).toBe(pc.id);
        expect(json.name).toBe(pc.name);
        expect(json.holes.length).toBe(pc.holes);
        expect(json.par).toBe(pc.par);
      });

      it('has every file the game loads, and putting views for every hole', () => {
        const files = [json.height.file, json.surface.file, json.trees.file, json.maps.overview, 'height.json', ...json.maps.holes.map((m) => m.file)];
        for (let j = 0; j < json.terrain.rows; j++) for (let i = 0; i < json.terrain.cols; i++) {
          files.push(json.terrain.pattern.replace('{i}', String(i)).replace('{j}', String(j)));
        }
        for (const g of json.greenViews ?? []) for (const l of [g.far, g.near, g.close]) if (l) files.push(l.file, l.trees, l.treesImage);
        for (const f of files) expect(existsSync(resolve(base, f)), f).toBe(true);
        for (const h of json.holes) expect(json.greenViews?.some((g) => g.hole === h.number && g.far && g.near && g.close), `hole ${h.number}`).toBe(true);
      });

      it('the default tees are the longest set', () => {
        expect(json.defaultTee).toBe([...json.teeSets].sort((a, b) => b.totalYd - a.totalYd)[0].name);
      });

      const course = loadCourseFiles(pc.id);
      it('every tee stands on its tee box and every pin on its green', () => {
        for (const h of json.holes) {
          for (const ts of json.teeSets) {
            const t = h.tees[ts.name];
            expect(t, `hole ${h.number} ${ts.name}`).toBeTruthy();
            expect(course.terrain.surface(t.x, t.y), `hole ${h.number} ${ts.name} tee`).toBe(json.surface.ids.tee);
          }
          expect(course.greenPolys.get(h.greenId)!.contains(h.pin[0], h.pin[1]), `hole ${h.number} pin`).toBe(true);
        }
      });

      it('a robot golfer completes the round from each set of tees', () => {
        const holes = json.holes.map((h) => h.number);
        for (const ts of json.teeSets) {
          const r = robotRound(loadCourseFiles(pc.id, (j) => ({ ...j, defaultTee: ts.name })), holes);
          expect(r.scores).toHaveLength(holes.length);
          for (const s of r.scores) expect(s.strokes).toBeGreaterThanOrEqual(1);
        }
      });

      it('an eagle here is not one for the shared list', () => {
        const r = new Round(course, roundCfg(course, [4]));
        expect(isListedEagle(r, { hole: 4, par: 5, strokes: 3, putts: 1, penalties: 0, fairway: true, gir: true })).toBe(false);
      });
    });
  }
});

// The trees along mysample1's creek are made up (the drawing has none). The developer asked (2026-12-14)
// whether the ones between the end of 7's fairway and its green kept a player from reaching the green:
// from the right of the fairway's last 45 m every shot at it hit them, so they and three on the left of
// 4's crossing are in course_config.json drop_trees. A perfect strike, no wind, every brush of a crown
// a hit (the game's chance is 15 % a metre).
describe('mysample1: the creek trees leave the way open', () => {
  const course = loadCourseFiles('mysample1');
  const T = course.terrain;
  class AlwaysHit extends Rng { next(): number { return 0; } }
  const calm = { dir: 0, mph: 0, vx: 0, vy: 0 };
  const wet = (x: number, y: number) => [SURF.water, SURF.obWater].includes(T.surface(x, y) as never);
  const acrossCreek = (x: number, y: number, to: [number, number]) => {
    for (let k = 0; k <= 40; k++) if (wet(x + ((to[0] - x) * k) / 40, y + ((to[1] - y) * k) / 40)) return true;
    return false;
  };
  /** fairway spots in a box on the near side of the creek from a point of the hole line, not under a tree */
  const fairway = (x0: number, x1: number, y0: number, y1: number, near: [number, number]) => {
    const out: [number, number][] = [];
    for (let x = x0; x <= x1; x += 3) for (let y = y0; y <= y1; y += 3) {
      if (T.surface(x, y) !== SURF.fairway || acrossCreek(x, y, near) || course.obstacles.canopyOverhead(x, y)) continue;
      out.push([x, y]);
    }
    return out;
  };
  const clear = (r: Round, clubId: string, at: [number, number], scale: number) => {
    const aim = Math.atan2(at[1] - r.ball.y, at[0] - r.ball.x);
    const sim = simulateShot(T, course.obstacles, r.plan(clubId, aim, meterFor(1, 0, false), 0, scale).spec, new AlwaysHit(1));
    return !sim.events.some((e) => e.type === 'trunk' || e.type === 'canopy');
  };

  it("7: the club the game picks, at the middle of the green, clears the trees from anywhere on the fairway", () => {
    const r = new Round(course, roundCfg(course, [7]));
    r.startHole(0);
    r.wind = calm;
    const green: [number, number] = [r.hole.greenCenter[0], r.hole.greenCenter[1]];
    const spots = fairway(250, 345, 236, 400, [307.46, 396.15]);
    expect(spots.length).toBeGreaterThan(200);
    const blocked: string[] = [];
    for (const [x, y] of spots) {
      r.ball = { x, y, teedUp: false };
      r.refreshLie();
      const club = r.autoClub();
      if (!clear(r, club.id, green, r.autoSwingScale(club))) blocked.push(`${x},${y} ${club.id}`);
    }
    expect(blocked).toEqual([]);
  });

  it('4: from the left end of the first fairway a second shot crosses the creek clear of the trees', () => {
    const r = new Round(course, roundCfg(course, [4]));
    r.startHole(0);
    r.wind = calm;
    const second: [number, number][] = [[377, 260], [372.5, 237], [368.05, 213.65]]; // down the second fairway
    const spots = fairway(336, 380, 300, 440, [404.55, 400.9]);
    expect(spots.length).toBeGreaterThan(40);
    const blocked: string[] = [];
    for (const [x, y] of spots) {
      r.ball = { x, y, teedUp: false };
      r.refreshLie();
      const ok = second.some((t) => {
        const d = Math.hypot(t[0] - x, t[1] - y);
        const club = r.allowedClubs().filter((c) => c.kind !== 'putter').sort((a, b) => Math.abs(r.fullCarry(a) - d) - Math.abs(r.fullCarry(b) - d))[0];
        return clear(r, club.id, t, 1);
      });
      if (!ok) blocked.push(`${x},${y}`);
    }
    expect(blocked).toEqual([]);
  });
});

// Line of Charm (design chat, 2026-12-19) is an original eighteen after the classics, and its holes are
// built round choices (docs/courses/line_of_charm.md). Reworked after an audit the same day: with a
// perfect strike in calm air, the choices pay the way the design says, the hazards on the bold lines are
// real, and the ground (banks, walls, the water's edge) moves a ball the way it should.
describe('Line of Charm: the bold lines pay', () => {
  const course = loadCourseFiles('line_of_charm');
  const T = course.terrain;
  const calm = { dir: 0, mph: 0, vx: 0, vy: 0 };
  const deg = Math.PI / 180;
  const start = (n: number, at?: { x: number; y: number }) => {
    const r = new Round(course, { ...roundCfg(course, [n]), tee: 'Blue' });
    r.startHole(0);
    r.wind = calm;
    if (at) { r.ball = { x: at.x, y: at.y, teedUp: false }; r.refreshLie(); }
    return r;
  };
  const hit = (r: Round, clubId: string, aim: number, power = 1) => {
    const sim = simulateShot(T, course.obstacles, r.plan(clubId, aim, meterFor(power, 0, false), 0, 1).spec, new Rng(3));
    const g = r.hole.greenCenter;
    return { end: sim.end, surf: sim.restSurface, toGreen: Math.hypot(sim.end.x - g[0], sim.end.y - g[1]) };
  };
  const club = (id: string) => CLUBS.find((c) => c.id === id)!;
  const bearing = (b: number) => (90 - b) * deg; // compass bearing to the game's aim
  const atGreen = (r: Round) => Math.atan2(r.hole.greenCenter[1] - r.ball.y, r.hole.greenCenter[0] - r.ball.x);

  it('18, the Cape: the more of the bay carried, the shorter the second; round it, the corner bunker; the default aim is in the middle', () => {
    const safe = hit(start(18), 'dr', bearing(266));
    expect(safe.surf).toBe(SURF.fairway);
    expect(hit(start(18), 'dr', bearing(270)).surf).toBe(SURF.bunker);
    const bold = hit(start(18), 'dr', bearing(252)); // a carry of about 208 m over the bay
    expect(bold.surf).toBe(SURF.fairway);
    expect(bold.toGreen).toBeLessThan(safe.toGreen - 15);
    expect(hit(start(18), 'dr', bearing(246)).surf).not.toBe(SURF.fairway);
    const r = start(18);
    const aim = r.defaultAim(r.autoClub(), 1);
    const b = (((90 - aim / deg) % 360) + 360) % 360;
    expect(b).toBeGreaterThan(256);
    expect(b).toBeLessThan(266);
    expect(hit(r, r.autoClub().id, aim).surf).toBe(SURF.fairway);
  });

  it('2, the Cardinal: cutting the first corner over the waste gains 25 m or more', () => {
    const r = start(2);
    const line = r.defaultAim(club('dr'), 1);
    const straight = hit(r, 'dr', line);
    const cut = hit(start(2), 'dr', line - 8 * deg); // further right runs through the fairway into the rough
    expect(cut.surf).toBe(SURF.fairway);
    expect(cut.toGreen).toBeLessThan(straight.toGreen - 25);
  });

  it('5, Sahara: the driver carries the gorse and the cross bunker; a 3-wood at the green finds the bunker; round it to the right stays dry', () => {
    const dr = hit(start(5), 'dr', atGreen(start(5)));
    expect(dr.surf).toBe(SURF.fairway);
    expect(dr.toGreen).toBeLessThan(80);
    expect(hit(start(5), '3w', atGreen(start(5))).surf).toBe(SURF.bunker);
    expect(hit(start(5), '3w', atGreen(start(5)) - 9 * deg).surf).toBe(SURF.fairway);
  });

  it("7, Hell's Half Acre: after the game's drive only a full 3-wood clears the gorse; a lay-up leaves 160-190 m", () => {
    const r = start(7);
    const drive = hit(r, 'dr', r.defaultAim(club('dr'), 1));
    expect(drive.surf).toBe(SURF.fairway);
    const from = (c: string, p = 1) => { const q = start(7, drive.end); return hit(q, c, q.lineAim(club(c), 1), p); };
    expect(from('3w').surf).toBe(SURF.fairway);
    expect(from('3w', 0.94).surf).toBe(SURF.gorse);
    expect(from('5w').surf).toBe(SURF.gorse);
    const layUp = from('pw');
    expect(layUp.surf).toBe(SURF.fairway);
    expect(layUp.toGreen).toBeGreaterThan(160);
    expect(layUp.toGreen).toBeLessThan(190);
  });

  it('8, the Sand Cape: carrying the chain of bunkers leaves an approach 20 m shorter than the line down the fairway', () => {
    const r = start(8);
    const line = hit(r, 'dr', r.defaultAim(club('dr'), 1));
    const over = hit(start(8), 'dr', bearing(295));
    expect(line.surf).toBe(SURF.fairway);
    expect(over.surf).toBe(SURF.fairway);
    expect(over.toGreen).toBeLessThan(line.toGreen - 20);
  });

  it('11, the Road: the drive along the waste is 10 m nearer than the safe one on the left', () => {
    const r = start(11);
    const line = r.defaultAim(club('dr'), 1);
    const right = hit(r, 'dr', line - 6 * deg);
    const left = hit(start(11), 'dr', line + 6 * deg);
    expect(right.surf).toBe(SURF.fairway);
    expect(left.surf).toBe(SURF.fairway);
    expect(right.toGreen).toBeLessThan(left.toGreen - 10);
  });

  it('3, the Redan: a 7-iron holds, or an 8-iron landed short and right runs on; a 6-iron flown to the middle runs off', () => {
    expect(hit(start(3), '7i', atGreen(start(3))).surf).toBe(SURF.green);
    expect(hit(start(3), '8i', atGreen(start(3)) - 3 * 0.6 * deg).surf).toBe(SURF.green);
    expect(hit(start(3), '6i', atGreen(start(3))).surf).not.toBe(SURF.green);
  });

  it('13: the creek is 8-10 m in front of the green, and a pitch that comes up short rolls back into it', () => {
    const h = course.json.holes[12];
    const [gx, gy] = h.greenCenter;
    const cl = h.tees.Blue.centerline;
    const [px, py] = cl[cl.length - 2];
    const L = Math.hypot(gx - px, gy - py), ux = (gx - px) / L, uy = (gy - py) / L;
    let edge = 0;
    while (T.surface(gx - ux * edge, gy - uy * edge) === SURF.green) edge += 0.25;
    let w = edge;
    while (!isWater(T.surface(gx - ux * w, gy - uy * w))) w += 0.25;
    expect(w - edge).toBeGreaterThan(8);
    expect(w - edge).toBeLessThan(10.5);
    const at = { x: gx - ux * (edge + 90), y: gy - uy * (edge + 90) };
    const short = simulateShot(T, course.obstacles, start(13, at).plan('sw', Math.atan2(gy - at.y, gx - at.x), meterFor(1, 0, false), 0, 1).spec, new Rng(3));
    expect(short.inWater || isWater(short.restSurface)).toBe(true);
  });

  it('14, the Punchbowl: a ball released on the walls behind and beside the green runs down onto it', () => {
    const h = course.json.holes[13];
    const g = T.greens.find((m) => m.def.id === h.greenId)!;
    const [cx, cy] = h.greenCenter;
    const cl = h.tees.Blue.centerline;
    const [px, py] = cl[cl.length - 2];
    const front = Math.atan2(py - cy, px - cx); // the mouth, open to the approach
    let ok = 0, tot = 0;
    for (let k = 0; k < 16; k++) {
      const th = (k * Math.PI) / 8;
      if (Math.abs(Math.atan2(Math.sin(th - front), Math.cos(th - front))) < 50 * deg) continue;
      const ux = Math.cos(th), uy = Math.sin(th);
      let re = 0;
      while (g.poly.contains(cx + ux * re, cy + uy * re)) re += 0.25;
      for (const dg of [2, 4, 6]) {
        const x = cx + ux * (re + dg), y = cy + uy * (re + dg);
        if (T.surface(x, y) === SURF.bunker) continue;
        const sim = simulateShot(T, null, { x, y, z: T.z(x, y), aim: Math.atan2(cy - y, cx - x), rollSpeed: 0.02, pin: null }, new Rng(1));
        tot++;
        if (sim.restSurface === SURF.green) ok++;
      }
    }
    expect(tot).toBeGreaterThan(25);
    expect(ok / tot).toBeGreaterThan(0.9);
  });

  it('12 and the water: the creek 90-105 m from the Blue tee; no step at the water\'s edge; no tee crowding a green', () => {
    const h = course.json.holes[11];
    const [tx, ty] = h.tees.Blue.centerline[0];
    const [gx, gy] = h.greenCenter;
    const L = Math.hypot(gx - tx, gy - ty), ux = (gx - tx) / L, uy = (gy - ty) / L;
    let a = 0;
    while (!isWater(T.surface(tx + ux * a, ty + uy * a)) && a < L) a += 0.25;
    expect(a).toBeGreaterThan(90);
    expect(a).toBeLessThan(105);
    // the ground beside the lake and the creek: hardly a metre of it steeper than 40 %
    let steep = 0, near = 0;
    for (let y = 2; y < T.height - 2; y += 2) {
      for (let x = 2; x < T.width - 2; x += 2) {
        if (isWater(T.surface(x, y))) continue;
        let wet = false;
        for (let d = 2; d <= 6 && !wet; d += 2) wet = [[d, 0], [-d, 0], [0, d], [0, -d]].some(([dx, dy]) => isWater(T.surface(x + dx, y + dy)));
        if (!wet) continue;
        near++;
        if (Math.hypot(T.z(x + 0.5, y) - T.z(x - 0.5, y), T.z(x, y + 0.5) - T.z(x, y - 0.5)) > 0.4) steep++;
      }
    }
    expect(near).toBeGreaterThan(1000);
    expect(steep / near).toBeLessThan(0.01);
    for (const hole of course.json.holes) {
      for (const t of Object.values(hole.tees)) {
        const [x, y] = t.centerline[0];
        for (const gm of T.greens) if (gm.def.id !== hole.greenId) expect(gm.poly.contains(x, y) ? 0 : gm.poly.edgeDistance(x, y)).toBeGreaterThan(24);
      }
    }
  });
});
