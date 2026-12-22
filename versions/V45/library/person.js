// A person in a long coat, seen from behind: a drawn figure with folds, a lit edge, and cloth
// that moves in the wind. look: { hair: 'short' | 'bun' | 'long', w: build, coat: hem height }
import * as THREE from 'three';
export function person(S, o = {}) {
  const K = 900, W = 900, H = 1760, c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d'), k = o.w ?? 1, hem = o.coat_hem ?? .34, X = x => W / 2 + x * K * k, HX = x => W / 2 + x * K, Y = y => H - 20 - y * K * .98;
  const path = (pts) => { g.beginPath(); g.moveTo(...pts[0]); for (let i = 1; i < pts.length; i += 3) g.bezierCurveTo(...pts[i], ...pts[i + 1], ...pts[i + 2]); g.closePath(); };
  g.fillStyle = '#808080';
  // legs and shoes, weight on the right leg
  for (const [a, b, f, kn] of [[-.135, -.02, -.105, -.010], [.015, .135, .085, .004]]) { path([[X(a), Y(.62)], [X(a - .004), Y(.45)], [X(f - .052 + kn), Y(.28)], [X(f - .046), Y(.075)], [X(f - .015), Y(.06)], [X(f + .02), Y(.06)], [X(f + .046), Y(.075)], [X(f + .058 + kn), Y(.28)], [X(b + .004), Y(.45)], [X(b), Y(.62)]]); g.fill();
    g.beginPath(); g.ellipse(X(f), Y(.038), .056 * K, .040 * K, 0, 0, 7); g.fill(); }
  // coat, shoulders and arms in one outline; hands are in front of the body
  const L = s => [[X(s * .052), Y(1.525)], [X(s * .075), Y(1.485)], [X(s * .15), Y(1.468)]];
  g.beginPath(); g.moveTo(X(-.052), Y(1.545)); g.lineTo(X(.052), Y(1.545));
  g.bezierCurveTo(X(.066), Y(1.505), X(.10), Y(1.482), X(.150), Y(1.462)); g.bezierCurveTo(X(.205), Y(1.440), X(.232), Y(1.405), X(.240), Y(1.345)); g.bezierCurveTo(X(.252), Y(1.25), X(.276), Y(1.15), X(.284), Y(1.055)); g.bezierCurveTo(X(.286), Y(1.000), X(.262), Y(.955), X(.226), Y(.915)); g.bezierCurveTo(X(.222), Y(.80), X(.236), Y(.62), X(.252), Y(hem + .015));
  g.bezierCurveTo(X(.17), Y(hem - .022), X(.08), Y(hem - .004), X(.012), Y(hem - .014)); g.lineTo(X(.004), Y(hem + .20)); g.lineTo(X(-.010), Y(hem - .006)); g.bezierCurveTo(X(-.09), Y(hem - .028), X(-.17), Y(hem - .010), X(-.238), Y(hem + .008));
  g.bezierCurveTo(X(-.226), Y(.62), X(-.214), Y(.80), X(-.220), Y(.925)); g.bezierCurveTo(X(-.258), Y(.965), X(-.279), Y(1.005), X(-.276), Y(1.065)); g.bezierCurveTo(X(-.268), Y(1.16), X(-.247), Y(1.26), X(-.236), Y(1.350)); g.bezierCurveTo(X(-.228), Y(1.408), X(-.200), Y(1.444), X(-.148), Y(1.466)); g.bezierCurveTo(X(-.10), Y(1.486), X(-.066), Y(1.508), X(-.052), Y(1.545)); g.closePath(); g.fill();
  // head, ears, neck
  const hd = (o.hair === 'bun' || o.hair === 'long') ? .94 : 1, hy = 1.668;
  g.fillRect(HX(-.050), Y(1.60), .100 * K, .10 * K);
  g.beginPath(); g.moveTo(HX(0), Y(hy + .122)); g.bezierCurveTo(HX(.062 * hd), Y(hy + .124), HX(.086 * hd), Y(hy + .070), HX(.081 * hd), Y(hy + .005)); g.bezierCurveTo(HX(.078 * hd), Y(hy - .055), HX(.058 * hd), Y(hy - .092), HX(.040), Y(hy - .108)); g.lineTo(HX(-.040), Y(hy - .108)); g.bezierCurveTo(HX(-.058 * hd), Y(hy - .092), HX(-.078 * hd), Y(hy - .055), HX(-.081 * hd), Y(hy + .005)); g.bezierCurveTo(HX(-.086 * hd), Y(hy + .070), HX(-.062 * hd), Y(hy + .124), HX(0), Y(hy + .122)); g.fill();
  if (!o.hair || o.hair === 'short') for (const s of [-1, 1]) { g.beginPath(); g.ellipse(HX(s * .083), Y(hy - .012), .011 * K, .028 * K, s * .15, 0, 7); g.fill(); }
  if (o.hair === 'bun') { g.beginPath(); g.ellipse(HX(.004), Y(hy + .098), .042 * K, .040 * K, 0, 0, 7); g.fill(); }
  if (o.hair === 'long') { path([[HX(-.082), Y(hy + .03)], [HX(-.104), Y(hy - .10)], [HX(-.100), Y(hy - .20)], [HX(-.084), Y(hy - .29)], [HX(-.03), Y(hy - .315)], [HX(.03), Y(hy - .315)], [HX(.086), Y(hy - .285)], [HX(.102), Y(hy - .20)], [HX(.104), Y(hy - .10)], [HX(.082), Y(hy + .03)]]); g.fill(); }
  const mask = g.getImageData(0, 0, W, H);
  // cloth: seams, folds, sleeves, collar, over the flat shape only
  g.globalCompositeOperation = 'source-atop'; g.lineCap = 'round';
  const line = (pts, w, col, bl = 0) => { g.filter = bl ? `blur(${bl}px)` : 'none'; g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(X(pts[0][0]), Y(pts[0][1])); g.bezierCurveTo(X(pts[1][0]), Y(pts[1][1]), X(pts[2][0]), Y(pts[2][1]), X(pts[3][0]), Y(pts[3][1])); g.stroke(); };
  g.filter = 'blur(26px)'; g.fillStyle = 'rgba(0,0,0,.55)'; g.fillRect(0, Y(.60), W, 700); g.fillStyle = 'rgba(255,255,255,.34)'; g.beginPath(); g.ellipse(X(0), Y(1.445), .19 * K, .040 * K, 0, 0, 7); g.fill(); g.fillStyle = 'rgba(0,0,0,.35)'; g.beginPath(); g.ellipse(X(0), Y(1.05), .10 * K, .16 * K, 0, 0, 7); g.fill();
  for (const s of [-1, 1]) { line([[s * .186, 1.38], [s * .180, 1.25], [s * .196, 1.10], [s * .205, .95]], 15, 'rgba(0,0,0,.75)', 7); line([[s * .235, 1.32], [s * .232, 1.22], [s * .252, 1.12], [s * .258, 1.04]], 14, 'rgba(255,255,255,.26)', 9); line([[s * .125, .92], [s * .14, .78], [s * .15, .60], [s * .175, .42]], 18, 'rgba(0,0,0,.6)', 9); line([[s * .085, .95], [s * .095, .8], [s * .10, .62], [s * .115, .43]], 16, 'rgba(255,255,255,.20)', 10); line([[s * .20, .90], [s * .20, .75], [s * .212, .6], [s * .222, .45]], 14, 'rgba(255,255,255,.18)', 9); }
  line([[0, 1.46], [.003, 1.2], [-.002, .9], [.004, .62]], 5, 'rgba(0,0,0,.8)', 1.5); line([[.008, 1.46], [.011, 1.2], [.006, .9], [.012, .62]], 5, 'rgba(255,255,255,.16)', 2);
  line([[-.17, 1.005], [-.06, .985], [.06, .985], [.17, 1.005]], 20, 'rgba(0,0,0,.45)', 4); line([[-.17, 1.022], [-.06, 1.002], [.06, 1.002], [.17, 1.022]], 5, 'rgba(255,255,255,.28)', 2);
  line([[-.082, 1.512], [-.04, 1.488], [.04, 1.488], [.082, 1.512]], 16, 'rgba(0,0,0,.75)', 4); line([[-.070, 1.548], [-.03, 1.532], [.03, 1.532], [.070, 1.548]], 6, 'rgba(255,255,255,.35)', 2);
  g.filter = 'blur(5px)'; g.fillStyle = 'rgba(0,0,0,.62)'; g.beginPath(); g.ellipse(HX(0), Y(hy + .015), .095 * K, .125 * K, 0, 0, 7); g.fill(); g.filter = 'blur(3px)';
  for (let i = 0; i < 26; i++) { const a = (i / 25 - .5) * 2; g.strokeStyle = `rgba(255,255,255,${.05 + .07 * ((i * 7) % 5) / 4})`; g.lineWidth = 3; g.beginPath(); g.moveTo(HX(a * .02), Y(hy + .115)); g.quadraticCurveTo(HX(a * .085), Y(hy + .08), HX(a * .074), Y(hy - .06)); g.stroke(); }
  g.filter = 'none'; const shade = g.getImageData(0, 0, W, H);
  const b = document.createElement('canvas'); b.width = W; b.height = H; const h = b.getContext('2d', { willReadFrequently: true }); h.putImageData(mask, 0, 0); const b2 = document.createElement('canvas'); b2.width = W; b2.height = H; const h2 = b2.getContext('2d'); h2.filter = 'blur(9px)'; h2.drawImage(b, 0, 0); const soft = h2.getImageData(0, 0, W, H);
  const d = new Uint8Array(W * H * 4); for (let i = 0; i < W * H; i++) { const y = H - 1 - ((i / W) | 0), j = (y * W + i % W) * 4, q = i * 4; d[j] = shade.data[q]; d[j + 1] = soft.data[q + 3]; d[j + 2] = 0; d[j + 3] = mask.data[q + 3]; }
  const tx = new THREE.DataTexture(d, W, H, THREE.RGBAFormat); tx.magFilter = THREE.LinearFilter; tx.minFilter = THREE.LinearMipmapLinearFilter; tx.generateMipmaps = true; tx.anisotropy = 4; tx.needsUpdate = true;
  const u = { t: { value: tx }, time: S.time, rimC: { value: new THREE.Color(...(o.rim ?? [.10, .15, .21])) }, rimK: { value: 1 }, flash: { value: 0 }, body: { value: new THREE.Color(...(o.body ?? [.020, .025, .032])) }, wind: { value: o.wind ?? 1 }, dir: { value: new THREE.Vector2(...(o.from ?? [.35, .95])).multiplyScalar(.010) }, ph: { value: o.ph ?? 0 } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(W / K, H / K / .98, 20, 60).translate(0, H / K / .98 / 2 - 20 / K, 0), new THREE.ShaderMaterial({ uniforms: u, transparent: true, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; uniform float time,wind,ph; void main(){ vUv=uv; vec3 p=position; float lo=smoothstep(1.0,.35,p.y)*smoothstep(.30,.42,p.y); p.x+=wind*lo*(.020*sin(time*4.2+p.y*7.+ph)+.012*sin(time*7.3+p.x*9.+ph)+.012); p.x+=.004*sin(time*1.3+ph)*p.y; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }',
    fragmentShader: 'varying vec2 vUv; uniform sampler2D t; uniform vec3 rimC,body; uniform float rimK,flash; uniform vec2 dir; void main(){ vec4 s=texture2D(t,vUv); if(s.a<.01) discard; float e=clamp((s.g-texture2D(t,vUv+dir*vec2(1.,.5)).g)*1.7,0.,1.); float hi=smoothstep(.18,.9,vUv.y); vec3 c=body*(.25+1.9*s.r*s.r)*(.5+.8*hi)+rimC*rimK*pow(e,1.5)*(.35+.65*hi)+vec3(.7,.85,1.2)*flash*(.03+.05*s.r+.30*e*e); gl_FragColor=vec4(c,s.a); }' }));
  m.renderOrder = 5; const G = new THREE.Group(); G.add(m); G.scale.setScalar(o.scale ?? 1); S.scene.add(G); return { G, u };
}
