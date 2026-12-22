// Black, one breath, the ask.
import { THREE, filmStage, storm, title, evs, clamp, lerp } from '/library/cinema.js';
export default { async setup(ctx) {
  const S = filmStage(ctx, { exposure: 1, bloom: .6, streak: .9, threshold: .3 }); S.scene.background = new THREE.Color(0, 0, 0);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vUv; uniform float k; void main(){ float x=abs(vUv.x-.5)*2.; float y=abs(vUv.y-.5)*2.; gl_FragColor=vec4(vec3(1.,.92,.8)*k*exp(-x*18.)*(1.-smoothstep(.2,1.,y))*3.,1.); }' }));
  m.scale.set(.6, 5, 1); m.position.set(0, .2, -8); S.scene.add(m);
  const a = title(ctx, 'happen', 'MAKE IT HAPPEN.', { fontSize: '11rem', top: '41%' }), b = title(ctx, 'tag', '@elonmusk', { fontSize: '6.4rem', letterSpacing: '.04em', textIndent: '.04em', top: '58%', color: '#ffd9a0' });
  return { render(t) { const c = S.frame(t, 1, T => { m.material.uniforms.k.value = .9 * Math.exp(-T * 5); S.shot([0, 0, 0], [0, 0, -1], 40); }); a(t, 0, 3.6, .05, .3); b(t, 1.0, 3.6, .25, .3); return { camera: c, bodies: {}, events: evs([{ id: 'card', t: 0 }], t, ctx.fps) }; } };
} };
