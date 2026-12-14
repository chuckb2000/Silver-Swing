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
import { COURSES_DIR, loadCourseFiles, registry, robotRound, roundCfg } from './helpers';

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
