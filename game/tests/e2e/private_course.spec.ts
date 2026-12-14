import { expect, Page, test } from '@playwright/test';

// A private course (developer, 2026-12-14; src/data/privateCourses.ts): bonus mode's "code" box opens
// mysample1 on this device, its button goes to the new-round screen, a round is played there, and
// the summary keeps it off every board: nothing on this device's board, nothing sent.

declare global {
  interface Window { __game: any; __golf: any; __autoplay: any }
}

const buttonAt = ([scene, re]: [string, string]) => {
  const g = window.__game;
  const s = g?.scene.getScene(scene);
  if (!s || !s.sys.isActive() || !s.cameras?.main) return null;
  const rx = new RegExp(re);
  const find = (list: any[]): any => {
    for (const o of list) {
      if (o.label && rx.test(o.label.text) && o.visible !== false) return o;
      if (o.list) { const f = find(o.list); if (f) return f; }
    }
    return null;
  };
  const o = find(s.children.list);
  if (!o) return null;
  const canvas = g.canvas.getBoundingClientRect();
  const k = s.cameras.main.zoom * (canvas.width / g.canvas.width);
  const m = o.getWorldTransformMatrix();
  return { x: canvas.left + (m.tx + o.bw / 2) * k, y: canvas.top + (m.ty + o.bh / 2) * k };
};

async function press(page: Page, scene: string, re: string, done: () => unknown) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    const f0 = await page.evaluate(() => window.__game.loop.frame);
    await page.waitForFunction((f) => window.__game.loop.frame >= f + 2, f0, { polling: 20 });
    const h = await page.waitForFunction(buttonAt, [scene, re] as [string, string], { polling: 100, timeout: 30_000 });
    const pos = (await h.jsonValue()) as { x: number; y: number };
    await page.mouse.click(pos.x, pos.y, { delay: 60 });
    try { await page.waitForFunction(done, null, { polling: 100, timeout: 30_000 }); return; } catch { /* again */ }
  }
  throw new Error(`${scene} /${re}/ never took effect`);
}

test('private course: a code in bonus mode, a round, and nothing on the boards', async ({ page }) => {
  test.setTimeout(600_000);
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const sent: string[] = [];
  page.on('request', (r) => { if (r.method() === 'POST') sent.push(`${r.url()} ${r.postData() ?? ''}`); });
  await page.goto('/?autoplay');
  await page.waitForFunction(() => window.__game?.scene.isActive('title'), null, { timeout: 60_000 });
  await page.evaluate(() => { window.__golf.settings.playerName = 'robot'; });
  await press(page, 'title', '^my golf$', () => window.__game.scene.isActive('mygolf'));
  await press(page, 'mygolf', '^bonus mode$', () => window.__game.scene.isActive('bonus'));
  // no private course yet: only "code"
  await page.waitForTimeout(600);
  expect(await page.evaluate(buttonAt, ['bonus', '^mysample1$'] as [string, string])).toBeNull();
  await press(page, 'bonus', '^code$', () => !!document.querySelector('input'));
  await page.fill('input', 'nope');
  await page.keyboard.press('Enter');
  await expect(page.getByText("that code doesn't open a course")).toBeVisible();
  await page.screenshot({ path: 'test-results/private-code.png' });
  await page.fill('input', 'Sketch');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !document.querySelector('input'));
  expect(await page.evaluate(() => window.__golf.settings.unlocked)).toEqual(['mysample1']);
  await page.waitForFunction(buttonAt, ['bonus', '^mysample1$'] as [string, string], { timeout: 10_000 });
  await page.screenshot({ path: 'test-results/private-bonus.png' });
  // its button: the new-round screen on the course (not remembered as the last course: it isn't listed)
  await press(page, 'bonus', '^mysample1$', () => window.__game.scene.isActive('setup'));
  expect(await page.evaluate(() => window.__golf.course.json.id)).toBe('mysample1');
  expect(await page.evaluate(() => window.__golf.settings.courseId)).not.toBe('mysample1');
  await page.waitForTimeout(600);
  await page.screenshot({ path: 'test-results/private-setup.png' });
  await press(page, 'setup', '^tee off$', () => window.__game.scene.isActive('play'));
  expect(await page.evaluate(() => window.__golf.round.cfg.holes)).toHaveLength(8);
  // one hole is enough to reach the summary
  await page.evaluate(() => { window.__golf.round.cfg.holes = [1]; });
  await page.waitForFunction(() => ['intro', 'aim'].includes(window.__game.scene.getScene('play').state), null, { timeout: 60_000 });
  await page.waitForTimeout(800);
  await page.screenshot({ path: 'test-results/private-hole1.png' });
  for (const t0 = Date.now(); Date.now() - t0 < 300_000;) {
    const st = await page.evaluate(() => window.__game.scene.getScene('play').state);
    if (st === 'holed') break;
    if (st === 'aim') await page.evaluate(() => window.__autoplay.shot(0));
    else if (st !== 'settle' && st !== 'swing') await page.evaluate(() => window.__autoplay.step());
    await page.waitForTimeout(60);
  }
  await press(page, 'hud', '^finish round$', () => window.__game.scene.isActive('summary'));
  await page.waitForTimeout(800);
  await page.screenshot({ path: 'test-results/private-summary.png' });
  await page.waitForFunction(buttonAt, ['summary', '^play again$'] as [string, string]);
  expect(await page.evaluate(buttonAt, ['summary', '^leaderboard$|^board$'] as [string, string])).toBeNull();
  // nothing kept: not on this device's board, no eagles or hole-outs, no saved round; nothing sent
  // (the store keeps every value in localStorage too: src/save/store.ts)
  const kept = await page.evaluate(() => {
    const get = (k: string) => { try { return JSON.parse(localStorage.getItem(`local-golf:${k}`) ?? 'null'); } catch { return null; } };
    const on = (k: string) => ((get(k) as { course: string }[] | null) ?? []).filter((e) => e.course === 'mysample1').length;
    return { board: on('leaderboard'), eagles: on('eagles'), holeouts: on('holeouts'), snap: get('round-in-progress') };
  });
  expect(kept.board).toBe(0);
  expect(kept.eagles + kept.holeouts).toBe(0);
  expect(kept.snap ?? null).toBeNull();
  expect(sent.filter((s) => s.includes('mysample1'))).toEqual([]);
  // "play again": the new-round screen on the same course
  await press(page, 'summary', '^play again$', () => window.__game.scene.isActive('setup'));
  expect(await page.evaluate(() => window.__golf.course.json.id)).toBe('mysample1');
  expect(errors).toEqual([]);
});
