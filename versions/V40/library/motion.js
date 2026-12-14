// Motion with weight. Heavy things start slowly and stop slowly: positions follow the
// minimum-jerk profile, whose velocity and acceleration are both zero at the ends.
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const progress = (t, t0, t1) => (t1 <= t0 ? (t >= t1 ? 1 : 0) : clamp((t - t0) / (t1 - t0)));
export const smoothstep = (e0, e1, x) => { const u = progress(x, e0, e1); return u * u * (3 - 2 * u); };
export const minJerk = u => { u = clamp(u); return u * u * u * (10 - 15 * u + 6 * u * u); };
export const minJerkVel = u => { u = clamp(u); return 30 * u * u * (1 - u) * (1 - u); };

// Distance covered while a body travels at cruise speed v and then brakes to a stop over
// [tStop0, tStop1] with a minimum-jerk speed ramp. Integrated analytically so the speed
// is continuous and the distance is exact at every frame.
export function cruiseThenStop(t, v, tStop0, tStop1) {
  const T = tStop1 - tStop0;
  if (t <= tStop0) return v * t;
  const u = progress(t, tStop0, tStop1);
  // speed = v * (1 - minJerk(u)); distance over the ramp = v*T*∫(1 - minJerk) du
  const integ = u - (2.5 * u ** 4 - 3 * u ** 5 + u ** 6); // ∫0^u (1 - minJerk(x)) dx
  return v * tStop0 + v * T * integ;
}

// Starting from rest at tGo and reaching cruise speed v by tGo + T, then cruising.
export function startThenCruise(t, v, tGo, T) {
  if (t <= tGo) return 0;
  const u = progress(t, tGo, tGo + T);
  const integ = 2.5 * u ** 4 - 3 * u ** 5 + u ** 6; // ∫0^u minJerk(x) dx
  return t < tGo + T ? v * T * integ : v * T * 0.5 + v * (t - tGo - T);
}

// Keyed moves with holds between them: one camera move at a time, then hold still.
// keys: [{t0, t1, from, to}] where from/to are objects of numbers or arrays of numbers.
export function keyed(keys, t) {
  let state = keys[0].from;
  for (const k of keys) {
    if (t < k.t0) break;
    state = mix(k.from, k.to, minJerk(progress(t, k.t0, k.t1)));
  }
  return state;
}

function mix(a, b, u) {
  if (typeof a === 'number') return lerp(a, b, u);
  if (Array.isArray(a)) return a.map((x, i) => lerp(x, b[i], u));
  const o = {};
  for (const k of Object.keys(a)) o[k] = mix(a[k], b[k], u);
  return o;
}

// Seeded smooth noise for handheld drift: a sum of sines with fixed random phases.
export function drift(rng, amp = 1, rate = 0.3, octaves = 3) {
  const ph = Array.from({ length: octaves * 3 }, () => rng() * Math.PI * 2);
  return t => [0, 1, 2].map(ax => {
    let s = 0;
    for (let o = 0; o < octaves; o++) s += Math.sin(t * rate * (o + 1) * 2 * Math.PI + ph[ax * octaves + o]) / (o + 1);
    return s * amp;
  });
}
