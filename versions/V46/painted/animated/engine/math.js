// Deterministic maths for the 2.5D engine: easings, springs, hash noise, keyframe tracks.
// Everything is a pure function of time in seconds; nothing reads a clock or Math.random.

const c1 = 1.70158, c3 = c1 + 1;
export const EASE = {
  linear: (x) => x,
  step: (x) => (x < 1 ? 0 : 1),
  inQuad: (x) => x * x,
  outQuad: (x) => 1 - (1 - x) * (1 - x),
  inOutQuad: (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2),
  inCubic: (x) => x * x * x,
  outCubic: (x) => 1 - Math.pow(1 - x, 3),
  inOutCubic: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  inQuart: (x) => x * x * x * x,
  outQuart: (x) => 1 - Math.pow(1 - x, 4),
  inOutQuart: (x) => (x < 0.5 ? 8 * x * x * x * x : 1 - Math.pow(-2 * x + 2, 4) / 2),
  inQuint: (x) => Math.pow(x, 5),
  outQuint: (x) => 1 - Math.pow(1 - x, 5),
  inOutQuint: (x) => (x < 0.5 ? 16 * Math.pow(x, 5) : 1 - Math.pow(-2 * x + 2, 5) / 2),
  inExpo: (x) => (x === 0 ? 0 : Math.pow(2, 10 * x - 10)),
  outExpo: (x) => (x === 1 ? 1 : 1 - Math.pow(2, -10 * x)),
  inOutExpo: (x) => (x === 0 ? 0 : x === 1 ? 1 : x < 0.5 ? Math.pow(2, 20 * x - 10) / 2 : (2 - Math.pow(2, -20 * x + 10)) / 2),
  inBack: (x) => c3 * x * x * x - c1 * x * x,
  outBack: (x) => 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2),
  // camera moves: slow start, fast middle, long settle (the "smooth" of Manim, steeper)
  cine: (x) => { const s = (v) => 1 / (1 + Math.exp(-v)); const k = 9; return (s(k * (x - 0.5)) - s(-k / 2)) / (s(k / 2) - s(-k / 2)); },
  // spring that arrives at 1 with overshoot, as a 0..1 curve (damped harmonic, Motion/Remotion style)
  spring: (x) => 1 - Math.exp(-6.5 * x) * Math.cos(11 * x),
  springSoft: (x) => 1 - Math.exp(-5 * x) * (Math.cos(6 * x) + (5 / 6) * Math.sin(6 * x)),
};

export function bezierEase(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
  const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  return (x) => {
    let t = x;
    for (let i = 0; i < 8; i++) {
      const f = ((ax * t + bx) * t + cx) * t - x;
      const d = (3 * ax * t + 2 * bx) * t + cx;
      if (Math.abs(d) < 1e-6) break;
      t -= f / d;
    }
    return ((ay * t + by) * t + cy) * t;
  };
}

export function ease(name) {
  if (Array.isArray(name)) return bezierEase(...name);
  return EASE[name] || EASE.inOutCubic;
}

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smoothstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// integer hash -> [0,1)
export function hash(n, seed = 0) {
  let h = (Math.imul(n | 0, 374761393) + Math.imul(seed | 0, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

// 1D value noise, quintic interpolation, range [-1,1]
export function noise1(x, seed = 0) {
  const i = Math.floor(x), f = x - i;
  const u = f * f * f * (f * (f * 6 - 15) + 10);
  return lerp(hash(i, seed), hash(i + 1, seed), u) * 2 - 1;
}
export const fbm1 = (x, seed = 0) => noise1(x, seed) * 0.6 + noise1(x * 2.13 + 7.1, seed + 1) * 0.28 + noise1(x * 4.7 + 3.3, seed + 2) * 0.12;

// keyframe track: number (constant) or [{t, v, ease}] where ease shapes the segment arriving at that key
export function track(tr, t, def = 0) {
  if (tr === undefined || tr === null) return def;
  if (typeof tr === 'number') return tr;
  if (!tr.length) return def;
  if (t <= tr[0].t) return tr[0].v;
  for (let i = 1; i < tr.length; i++) {
    if (t < tr[i].t) {
      const a = tr[i - 1], b = tr[i];
      const k = ease(b.ease)((t - a.t) / (b.t - a.t));
      return a.v + (b.v - a.v) * k;
    }
  }
  return tr[tr.length - 1].v;
}

export function inWindows(wins, t) {
  if (!wins) return false;
  for (const [a, b] of wins) if (t >= a && t < b) return true;
  return false;
}

// decaying burst used for gusts, shakes, flashes: 0 before t0, fast attack, exponential release
export function burst(t, t0, decay, attack = 0.04) {
  const x = t - t0;
  if (x <= 0) return 0;
  return Math.min(1, x / attack) * Math.exp(-decay * Math.max(0, x - attack));
}

export function hexToLinear(hex) {
  const h = hex.replace('#', '');
  const v = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  return v.map((c) => Math.pow(c, 2.2));
}
