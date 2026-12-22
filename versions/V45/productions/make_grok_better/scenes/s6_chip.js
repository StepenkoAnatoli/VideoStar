// The smallest thing in the film: one chip, close enough to touch, waking up. Then its row.
import { THREE, filmStage, storm, title, handheld, evs, lerp, clamp, smoothstep, minJerk, progress } from '/library/cinema.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export default { async setup(ctx) {
  const row = !!ctx.params.row, S = filmStage(ctx, { exposure: 1.2, bloom: .55, streak: .5, near: .02, far: 400 }); S.grade.streakC.value.set(1.1, .8, .5);
  S.scene.background = new THREE.Color(.004, .006, .009); S.scene.fog = new THREE.FogExp2(0x030507, row ? .035 : .02);
  const std = (c, r, m) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m });
  const N = row ? 27 : 7, D = row ? 60 : 9, cells = []; for (let i = 0; i < N; i++) for (let j = 0; j < D; j++) cells.push([(i - (N - 1) / 2) * 1.32, -(j - (row ? 4 : 4)) * 1.32]);
  const inst = (g, m, y) => { const q = new THREE.InstancedMesh(g, m, cells.length), M = new THREE.Matrix4(); cells.forEach(([x, z], i) => q.setMatrixAt(i, M.makeTranslation(x, y, z))); q.frustumCulled = false; S.scene.add(q); return q; };
  const board = new THREE.Mesh(new THREE.PlaneGeometry(90, 160), std(0x05090b, .55, .3)); board.rotation.x = -Math.PI / 2; S.scene.add(board);
  inst(new RoundedBoxGeometry(1.08, .07, 1.08, 2, .02), std(0x0b1512, .5, .2), .05);
  const lid = inst(new RoundedBoxGeometry(.80, .09, .80, 3, .03), std(0x8f979c, .30, 1), .13);
  // the die under a glass window, with its own circuits
  const u = { nz: S.nz, time: S.time, wave: { value: -99 }, k: { value: 1 } };
  const die = inst(new THREE.PlaneGeometry(.52, .52).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec2 vUv; varying vec2 c; void main(){ vUv=uv; vec4 p=instanceMatrix*vec4(position,1.); c=instanceMatrix[3].xz; gl_Position=projectionMatrix*modelViewMatrix*p; }',
    fragmentShader: `varying vec2 vUv,c; uniform float time,wave,k; float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
    void main(){ float a=smoothstep(0.,1.,(wave+c.y)*1.0+ (h(c)-.5)*1.6); vec2 g=vUv*vec2(26.,26.),id=floor(g),f=abs(fract(g)-.5); vec2 bl=floor(vUv*vec2(5.,4.)); vec2 bf=abs(fract(vUv*vec2(5.,4.))-.5);
      float cellv=step(max(f.x,f.y),.36)*(.25+.75*h(id+floor(time*9.)*.37)); float seam=step(.45,max(bf.x,bf.y)); vec3 col=mix(vec3(1.,.40,.10),vec3(1.,.82,.55),h(bl+c)); col=mix(col,vec3(.55,.8,1.),step(.86,h(bl*3.1+c)));
      float e=step(max(abs(vUv.x-.5),abs(vUv.y-.5)),.485); vec3 q=col*cellv*(.25+1.1*h(bl+2.+c))*(1.-seam*.8)*a*2.3*k; float fl=exp(-pow((wave+c.y-.8)*1.6,2.)); gl_FragColor=vec4((q+vec3(1.,.85,.6)*fl*1.7*k+vec3(.012,.016,.02))*e,1.); }` }), .181);
  // gold pads and tiny parts round each lid
  const parts = [], M = new THREE.Matrix4(); const nearC = cells.filter(([x, z]) => Math.abs(x) < 5 && z > -14); nearC.forEach(([x, z]) => { for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { parts.push([x + (i - 4) * .105, z + s * .475, .055, .05]); parts.push([x + s * .475, z + (i - 4) * .105, .05, .055]); } });
  const pads = new THREE.InstancedMesh(new THREE.BoxGeometry(1, .03, 1), std(0xc99a4a, .28, 1), parts.length); parts.forEach(([x, z, a, b], i) => pads.setMatrixAt(i, M.makeScale(a, 1, b).setPosition(x, .10, z))); pads.frustumCulled = false; S.scene.add(pads);
  const key = new THREE.DirectionalLight(0x9cc4ff, row ? .55 : 1.8); key.position.set(-4, row ? 7 : 3, row ? -3 : -7); S.scene.add(key); const warm = new THREE.PointLight(0xff9a4a, 0, 14, 1.6); S.scene.add(warm); const fill = new THREE.DirectionalLight(0xffd8b0, .35); fill.position.set(5, 6, 4); S.scene.add(fill);
  const hh = handheld(ctx.rng, .006), cap = row ? title(ctx, 'give', 'GIVE IT') : null; S.dofU.ap.value = (row ? 26 : 30) * S.W / 1920; S.dofU.mx.value = (row ? 15 : 20) * S.W / 1920;
  return { render(t) {
    const camT = S.frame(t, row ? 2 : 1, T => { const h = hh(T);
      if (!row) { const k = minJerk(progress(T, -.6, 2.1)); u.wave.value = T < .35 ? -9 : (T - .35) * 5.5 - .2; const lit = smoothstep(.35, .7, T); warm.position.set(0, .9, 0); warm.intensity = 7 * lit; const d = S.shot([lerp(-1.25, -.55, k) + h[0], lerp(.52, .74, k) + h[1], lerp(1.35, 1.75, k)], [0, .12, 0], 30, lerp(-.10, .02, k)); S.dofU.focus.value = d - .05; }
      else { u.wave.value = -4 + T * T * 16 + T * 9; warm.position.set(0, 1.4, -u.wave.value + 5); warm.intensity = 46; S.shot([lerp(-2.4, .4, T / 1.5) + h[0], lerp(.55, 1.5, T / 1.5) + h[1], lerp(6.4, 2.2, T / 1.5)], [lerp(.6, 0, T / 1.5), .1, lerp(-3, -9, T / 1.5)], 44, lerp(.09, 0, T / 1.5)); S.dofU.focus.value = lerp(5.5, 9, T / 1.5); }
    });
    if (cap) cap(t, .05, 1.5, .05, .01); return { camera: camT, bodies: {}, events: evs(row ? [{ id: 'row', t: 0 }] : [{ id: 'chip', t: .35 }], t, ctx.fps) };
  } };
} };
