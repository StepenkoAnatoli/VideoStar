// The amber machine from the air, the lens falling past its terraces.
import { filmStage, storm, water, rain, colossus, title, handheld, evs, AMBER, lerp, minJerk, progress } from '/library/cinema.js';
export default { async setup(ctx) {
  const hor = [.050, .034, .030], S = filmStage(ctx, { exposure: 1.2, bloom: .55, streak: .4 }); S.grade.streakC.value.set(1.2, .62, .3);
  const sky = storm(S, { horizon: hor }), sea = water(S, { horizon: hor, fog: 1000 }), rn = rain(S, ctx.rng, 1300, { color: [.34, .20, .12] });
  const g = colossus(S, 'claude', { color: AMBER, h: 270, horizon: hor }); g.G.position.set(0, 0, -430); g.G.rotation.y = -.42;
  const hh = handheld(ctx.rng, .35), cap = title(ctx, 'claude', 'OR CLAUDE.', { color: '#ffe3c8' });
  return { render(t) {
    const camT = S.frame(t, 2, T => {
      const k = progress(T, 0, 2.5), e = k * (1.25 - .25 * k), h = hh(T); g.set(1, 1); g.haze.material.uniforms.k.value = .8;
      sky.u.pool.value.setRGB(.62, .28, .10); sky.u.pdir.value.set(.0, .62, -1);
      S.shot([lerp(190, 40, e) + h[0], lerp(210, 48, e) + h[1], lerp(30, -40, e)], [lerp(-14, -4, e), lerp(120, 124, e), -430], 44, lerp(.10, -.03, e)); rn.u.cam.value.copy(S.cam.position);
    });
    cap(t, .1, 2.42, .08); return { camera: camT, bodies: {}, events: evs([{ id: 'claude', t: 0 }], t, ctx.fps) };
  } };
} };
