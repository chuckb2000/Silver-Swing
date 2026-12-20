// The club the game suggests off a par 3's tee (round.ts holdingClub, design chat 2026-12-19, after an
// audit of Line of Charm): of the clubs that carry about the distance, the one whose perfect full stroke
// at the pin, in calm air, finishes nearest the hole. By carry alone, a perfect stroke with the
// suggested club stayed on the green at 43 % of the par-3 pins on the courses (it lands by the pin and
// runs on); by where it finishes, 90 %.
import { describe, expect, it } from 'vitest';
import { CLUBS } from '../../src/data/clubs';
import { coursePins } from '../../src/systems/game/pins';
import { Round } from '../../src/systems/game/round';
import { Rng } from '../../src/systems/physics/rng';
import { simulateShot } from '../../src/systems/physics/sim';
import { isWater } from '../../src/systems/physics/surfaces';
import { loadCourseFiles, meterFor, roundCfg } from './helpers';

const calm = { dir: 0, mph: 0, vx: 0, vy: 0 };

describe('the suggested club off a par 3 holds the green', () => {
  it('on the par 3s of six courses, a perfect stroke with it finishes on the green, nearer than the club for the carry', () => {
    let n = 0, held = 0, heldByCarry = 0, wet = 0;
    for (const id of ['oswego_lake', 'aberdeen', 'langston', 'highland_links', 'cypress_point', 'east_potomac_blue']) {
      const course = loadCourseFiles(id);
      const pins = coursePins(course, course.json.defaultTee);
      for (const h of course.json.holes) {
        if (h.par !== 3) continue;
        for (const s of pins[h.number - 1]) {
          const r = new Round(course, { ...roundCfg(course, [h.number]), pins: [[s.x, s.y]] });
          r.startHole(0);
          r.wind = calm;
          const d = r.distToPin();
          let byCarry = CLUBS[0], err = Infinity;
          for (const c of r.allowedClubs()) if (c.kind !== 'putter' && Math.abs(r.fullCarry(c) - d) < err) { err = Math.abs(r.fullCarry(c) - d); byCarry = c; }
          const aim = Math.atan2(s.y - r.ball.y, s.x - r.ball.x);
          const end = (id2: string) => simulateShot(course.terrain, course.obstacles, r.plan(id2, aim, meterFor(1, 0, false), 0, 1).spec, new Rng(3));
          const got = end(r.autoClub().id), old = end(byCarry.id);
          n++;
          held += +r.onHoleGreen(got.end);
          heldByCarry += +r.onHoleGreen(old.end);
          wet += +(got.inWater || isWater(got.restSurface));
        }
      }
    }
    expect(n).toBeGreaterThan(60);
    expect(held / n).toBeGreaterThan(0.8); // 84 % on these six; 90 % over every course's par-3 pins (43 % by carry)
    expect(held).toBeGreaterThan(heldByCarry);
    expect(wet).toBe(0);
  }, 120_000);

  it('only off a par 3 tee: a par 4 tee and a par 3 played from the fairway keep the club for the carry', () => {
    const course = loadCourseFiles('oswego_lake');
    // the longest par 4: the driver is the club for the distance
    const len = (h: (typeof course.json.holes)[number]) => {
      const cl = h.tees[course.json.defaultTee].centerline;
      let L = 0;
      for (let i = 1; i < cl.length; i++) L += Math.hypot(cl[i][0] - cl[i - 1][0], cl[i][1] - cl[i - 1][1]);
      return L;
    };
    const par4 = course.json.holes.filter((h) => h.par === 4).reduce((a, h) => (len(h) > len(a) ? h : a));
    const r4 = new Round(course, roundCfg(course, [par4.number]));
    r4.startHole(0);
    r4.wind = calm;
    expect(r4.autoClub().id).toBe('dr');
    const par3 = course.json.holes.find((h) => h.par === 3)!;
    const r3 = new Round(course, roundCfg(course, [par3.number]));
    r3.startHole(0);
    r3.wind = calm;
    // the same spot, no longer on the tee: the club whose full carry is nearest the distance
    r3.ball = { x: r3.ball.x, y: r3.ball.y, teedUp: false };
    r3.refreshLie();
    const d = r3.distToPin();
    const best = r3.allowedClubs().filter((c) => c.kind !== 'putter').reduce((a, c) => (Math.abs(r3.fullCarry(c) - d) < Math.abs(r3.fullCarry(a) - d) ? c : a));
    expect(r3.autoClub().id).toBe(best.id);
  });
});
