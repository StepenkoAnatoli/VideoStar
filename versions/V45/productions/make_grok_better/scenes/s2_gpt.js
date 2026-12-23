// Under the green machine: it wakes from the ground up, faster than the lens can climb.
import { filmStage, storm, water, rain, colossus, title, handheld, evs, JADE, lerp, clamp, minJerk, progress } from '/library/cinema.js';
import { person } from '/library/person.js';
export default { async setup(ctx) {
  const hor = [.022, .052, .056], S = filmStage(ctx, { exposure: 1.2, bloom: .55, streak: .4 }); S.grade.streakC.value.set(.35, 1.1, .85);
  const sky = storm(S, { horizon: hor }), sea = water(S, { horizon: hor }), rn = rain(S, ctx.rng, 1500, { color: [.10, .30, .25] });
  const g = colossus(S, 'gpt', { color: JADE, h: 270, horizon: hor }); g.G.position.set(0, 0, -150); g.G.rotation.y = .30;
  const ppl = [-3.4, -2.2, 5.2].map((x, i) => { const p = person(S, { rim: [.06, .34, .25] }); p.G.position.set(x, 0, -22 - i * 5); return p; });
  const hh = handheld(ctx.rng, .05), cap = title(ctx, 'gpt', 'BUY GPT.', { color: '#c9ffe9' });
  return { render(t) {
    const camT = S.frame(t, 2, T => {
      const r = clamp(.10 + 1.05 * minJerk(progress(T, -.15, 1.35))), k = minJerk(progress(T, -.5, 3.2)), h = hh(T); g.set(1, r);
      sky.u.pool.value.setRGB(.05 * r, .55 * r, .38 * r); sky.u.pdir.value.set(-.02, .95, -1);
      S.shot([lerp(-15, -9, k) + h[0], lerp(1.3, 4, k) + h[1], lerp(12, 4, k)], [-1, lerp(40, 128, k), -150], lerp(52, 58, k), -.05); rn.u.cam.value.copy(S.cam.position);
    });
    cap(t, .1, 2.42, .08); return { camera: camT, bodies: {}, events: evs([{ id: 'gpt', t: 0 }], t, ctx.fps) };
  } };
} };
