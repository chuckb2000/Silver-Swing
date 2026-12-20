// Private courses (developer, 2026-12-14): built like any course and served with the game,
// but not on the course list. A code typed in bonus mode opens one on this device (kept in
// settings.unlocked); its rounds are played like any other but kept off every leaderboard,
// list and stat (course.json `private`, Round.isPrivate). The codes are kept as hashes, so the
// game's script doesn't spell them out; "basically private", not secret (anyone can fetch
// the course's files by name).

export interface PrivateCourse {
  id: string;
  name: string;
  holes: number;
  par: number;
  /** FNV-1a of the code, tidied (codeHash) */
  code: number;
}

export const PRIVATE_COURSES: PrivateCourse[] = [
  // the developer's drawing of an eight-hole course (data/mysample1)
  { id: 'mysample1', name: 'mysample1', holes: 8, par: 30, code: 0x5488dd89 },
  // an original 18 holes designed for the developer after the classics (data/line_of_charm)
  { id: 'line_of_charm', name: 'Line of Charm', holes: 18, par: 71, code: 0x5fa96950 },
];

/** A typed code, tidied: no spaces, lower case. */
export const tidyCode = (s: string) => s.normalize('NFKC').replace(/\s+/g, '').toLowerCase();

/** 32-bit FNV-1a of the tidied code. */
export function codeHash(s: string): number {
  let h = 0x811c9dc5;
  for (const ch of tidyCode(s)) {
    h ^= ch.codePointAt(0)!;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** The private course a code opens, or null. */
export function courseForCode(code: string): PrivateCourse | null {
  if (!tidyCode(code)) return null;
  const h = codeHash(code);
  return PRIVATE_COURSES.find((c) => c.code === h) ?? null;
}

export const privateCourse = (id: string) => PRIVATE_COURSES.find((c) => c.id === id) ?? null;
export const isPrivateId = (id: string) => PRIVATE_COURSES.some((c) => c.id === id);

/** The private courses this device has opened, in the order they were opened. */
export function unlockedCourses(unlocked: readonly string[] | undefined): PrivateCourse[] {
  return (unlocked ?? []).map(privateCourse).filter((c): c is PrivateCourse => !!c);
}
