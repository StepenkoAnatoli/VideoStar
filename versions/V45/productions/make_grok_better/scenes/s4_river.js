// What they know runs across the plain to the dark machine, and the lens chases it.
import { THREE, filmStage, storm, water, rain, colossus, title, handheld, evs, WHITE, JADE, AMBER, lerp, clamp, smoothstep, progress } from '/library/cinema.js';
export default { async setup(ctx) {
  const S = filmStage(ctx, { exposure: 1.2, bloom: .6, streak: .45 });
  const sky = storm(S), sea = water(S), rn = rain(S, ctx.rng, 1500, { color: [.26, .30, .34] });
  const g = colossus(S, 'grok', { color: WHITE, h: 270 }); g.G.position.set(0, 0, -900);
  // two braided currents of light, laid just over the water
  const mk = (side, col) => { const pts = []; for (let i = 0; i <= 90; i++) { const z = 60 - i * 10.6, q = clamp(i / 90); pts.push(new THREE.Vector3(side * (lerp(7.5, 1.0, q ** .8) + 1.5 * Math.sin(i * .45 + side)), .32 + .2 * Math.sin(i * .9 + side), z)); }
    const c = new THREE.CatmullRomCurve3(pts), u = { col: { value: col }, head: { value: 0 }, time: S.time }; const grp = new THREE.Group();
    for (let j = 0; j < 4; j++) { const off = pts.map((p, i) => p.clone().add(new THREE.Vector3(.75 * Math.sin(i * .8 + j * 1.6), .20 * Math.cos(i * .8 + j * 1.6) + .12, 0)));
      grp.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(off), 420, .055 + .03 * (j % 2), 5), new THREE.ShaderMaterial({ uniforms: { ...u, ph: { value: j * 1.7 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: 'varying float z; void main(){ z=position.z; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
        fragmentShader: 'varying float z; uniform vec3 col; uniform float head,time,ph; void main(){ float d=z-head; float on=smoothstep(-.5,.5,d); float p=.45+1.5*pow(max(0.,.5+.5*sin(z*.14+time*17.+ph)),6.); float tip=exp(-max(d,0.)*.10)*4.; gl_FragColor=vec4(mix(col,vec3(1.),.18)*on*(p*2.0+tip),1.); }' }))); }
    S.scene.add(grp); return u; };
  const uj = mk(-1, JADE), ua = mk(1, AMBER);
  // steel pylons flash past for speed
  const pm = new THREE.MeshBasicMaterial({ color: 0x04070a }), pl = new THREE.InstancedMesh(new THREE.BoxGeometry(.5, 11, .7), pm, 72), tl = new THREE.InstancedMesh(new THREE.BoxGeometry(.7, .16, .9), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.9, 2.4) }), 72), M = new THREE.Matrix4();
  for (let i = 0; i < 72; i++) { const s = i % 2 ? 1 : -1, z = 40 - (i >> 1) * 25; pl.setMatrixAt(i, M.makeTranslation(s * 13, 5.5, z)); tl.setMatrixAt(i, M.makeTranslation(s * 13, 11, z)); } S.scene.add(pl, tl);
  const hh = handheld(ctx.rng, .10), cap = title(ctx, 'learn', 'LET GROK LEARN.');
  return { render(t) {
    const camT = S.frame(t, 3, T => {
      const k = T / 4, z = 48 - 700 * k * k * (.55 + .45 * k), h = hh(T * 1.6); uj.head.value = ua.head.value = z - lerp(20, 170, k ** .7);
      const near = smoothstep(2.6, 4, T); g.set(near * .7, .03 + .05 * near); sky.u.pool.value.setRGB(.10, .13, .16); sky.u.pdir.value.set(0, .3, -1);
      S.shot([1.6 * Math.sin(T * 1.1) + h[0], lerp(1.7, 4.6, smoothstep(0, 3.5, T)) + h[1] * .5, z], [0, lerp(8, 66, smoothstep(1.2, 4, T)), z - 240], lerp(50, 66, k), .07 * Math.sin(T * 1.1 + 1.2)); rn.u.cam.value.copy(S.cam.position);
    });
    cap(t, .15, 3.9); return { camera: camT, bodies: {}, events: evs([{ id: 'river', t: 0 }], t, ctx.fps) };
  } };
} };
