// Private courses (developer, 2026-12-14; src/data/privateCourses.ts): mysample1, the developer's
// drawing of an eight-hole course, is built like any course and served with the game, but it is
// not on the course list, a code in bonus mode opens it, and nothing from it goes on a board.
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { CourseJson } from '../../src/data/course';
import { codeHash, courseForCode, isPrivateId, PRIVATE_COURSES, unlockedCourses } from '../../src/data/privateCourses';
import { isListedEagle } from '../../src/save/eagleReport';
import { Round } from '../../src/systems/game/round';
import { Rng } from '../../src/systems/physics/rng';
import { simulateShot } from '../../src/systems/physics/sim';
import { SURF } from '../../src/systems/physics/surfaces';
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
