// A code for a private course (data/privateCourses.ts), typed in bonus mode: a right code opens
// the course on this device (settings.unlocked); a wrong one is refused in red.

import Phaser from 'phaser';
import { courseForCode, PrivateCourse } from '../data/privateCourses';
import { dialogInput, dialogText, openDialog } from './domDialog';

/** Ask for a course code; `done` gets the course it opens, or null if the player backed out. */
export function askCourseCode(scene: Phaser.Scene, done: (course: PrivateCourse | null) => void) {
  const dlg = openDialog(scene, 270, () => done(null));
  const input = dialogInput(24, 'code');
  input.autocapitalize = 'off';
  input.autocomplete = 'off';
  input.spellcheck = false;
  const msg = dialogText('', '#ff7a6a', 13);
  dlg.box.append(dialogText('course code'), dialogText('a code opens a private course on this device', '#9fb0bd', 13), input, msg);
  const [ok, cancel] = dlg.buttons(['open', 'cancel']);
  try { input.focus(); } catch { /* tapped instead (iOS) */ }
  const finish = (c: PrivateCourse | null) => {
    if (dlg.closed) return;
    dlg.close();
    done(c);
  };
  const submit = () => {
    if (dlg.closed) return;
    if (!input.value.trim()) { finish(null); return; }
    const c = courseForCode(input.value);
    if (!c) { msg.textContent = "that code doesn't open a course"; input.select(); return; }
    finish(c);
  };
  ok.addEventListener('click', submit);
  cancel.addEventListener('click', () => finish(null));
  input.addEventListener('input', () => { msg.textContent = ''; });
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') submit(); });
}
