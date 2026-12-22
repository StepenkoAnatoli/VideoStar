// One continuous take: GPT and Claude lock onto Grok, what they know flows into it, and then
// ten million chips light up around it while the camera pulls back and the tower grows.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { createStage } from '/library/stage.js';
import { clamp, lerp, progress, smoothstep, minJerk } from '/library/motion.js';

const W = 3.6, H = 9, D = 2.4;                       // one slab
const X0 = 4.75, Z0 = 1.6;                           // where GPT and Claude start
const T_SLIDE = 2.4, T_LOCK = 4.0;                   // slide in, lock on
const T_IGNITE = 5.7;                                // Grok's name comes on
const T_WAVE = 6.9, T_FULL = 12.3;                   // chips light outward
const T_END = 12.5;                                 // all lit
const T_REV = [13.3, 13.85, 14.4], T_SCAN0 = 14.5, T_SCAN1 = 16.4;   // three outside reviewers, then the scan
const CHIPS = 1e7;
const LEAD = 1.4;                                    // the film opens this far into the story
// Share of the grid that holds chips: every 12th column, every 24th row and a 6-wide road each 120.
const DENSITY = (11 / 12) * (23 / 24) * (114 / 120) ** 2;
const R0 = 13, R1 = Math.sqrt(CHIPS / (Math.PI * DENSITY));
const S1 = 15;                                       // how much the tower grows
const COOL = new THREE.Color(0x7fd4ff), GREEN = new THREE.Color(0x2fe0a5), CORAL = new THREE.Color(0xff7a4a), WHITE = new THREE.Color(0xfff4e2);

const radius = T => { if (T < T_WAVE) return 0; const u = progress(T, T_WAVE, T_FULL); return R0 * (R1 / R0) ** (u * (1.35 - 0.35 * u)); };
const lit = T => Math.min(CHIPS, Math.PI * DENSITY * radius(T) ** 2);
const grow = T => S1 ** minJerk(progress(T, 6.6, 12.7));

const DUSK = new THREE.Color(0.125, 0.057, 0.022);
const UP = new THREE.Vector3(0, 1, 0);
function nameTexture(text, size) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 384;
  const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 384);
  g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
  g.font = `700 ${size}px "Space Grotesk"`;
  g.fillText(text, 512, 270);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}

const FACE_V = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`;
// Rows of status lights. side: -1 GPT, 0 Grok, 1 Claude. The light drains toward Grok (drain),
// fills Grok from both edges, then comes back over the whole tower as one white machine (unite).
const FACE_F = `
varying vec2 vUv; uniform float side,spark,drain,fill,unite,time,level; uniform vec3 own,green,coral,white;
float sq(float x){ return x*x; }
float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float dots(vec2 uv, vec2 n){
  vec2 g=uv*n, id=floor(g), f=abs(fract(g)-.5), w=fwidth(g);
  vec2 a=clamp((vec2(.31,.22)-f)/max(w,vec2(1e-4))+.5,0.,1.);
  float z=side*37.+40.; float on=.35+.65*smoothstep(-.25,.55,sin(time*(1.5+4.*h(id+7.+z))+6.283*h(id+z)));
  float gone=smoothstep(.35,.9,max(w.x,w.y));
  return mix(a.x*a.y*on*(.45+.55*h(id+3.+z)), .10, gone);
}
void main(){
  float l0=floor(level), k=smoothstep(.25,.75,level-l0);
  vec2 n=vec2(12.,44.)*exp2(l0);
  float d=mix(dots(vUv,n),dots(vUv,n*2.),k);
  // leave a calm band for the name
  float band=smoothstep(.60,.62,vUv.y)*(1.-smoothstep(.86,.88,vUv.y));
  float edge=step(.05,vUv.x)*step(vUv.x,.95)*step(.03,vUv.y)*step(vUv.y,.97);
  float inward = side<0. ? vUv.x : 1.-vUv.x;
  vec3 c; float a;
  if(side==0.){
    float e=min(vUv.x,1.-vUv.x)*2.;
    a=mix(.05,1.,1.-smoothstep(fill*1.25-.25,fill*1.25+.001,e));
    c=mix(mix(green,coral,smoothstep(.3,.7,vUv.x)),white,smoothstep(.75,1.,fill));
    a=max(a,spark*step(h(floor(vUv*vec2(3.,11.))+floor(time*14.)),.35+.65*spark)); c=mix(c,white,step(.02,spark));
  } else {
    a=smoothstep(drain*1.3-.3,drain*1.3+.001,inward);
    a+=1.6*exp(-sq((inward-drain*1.15)*9.))*step(.001,drain)*(1.-smoothstep(.85,1.,drain));
    a=max(a,.42); c=own;
  }
  float up=smoothstep(vUv.y-.15,vUv.y+.02,unite*1.2);
  c=mix(c,white,up*unite); a=mix(a,1.,up);
  float cl=.35+.95*h(floor(vUv*vec2(4.,14.)*exp2(l0))+11.+side*19.+20.);
  float v=d*edge*(1.-band)*a*mix(1.5,1.25*cl,up);
  gl_FragColor=vec4(c*v,1.);
}`;

const GROUND_V = `varying vec3 wp; void main(){ vec4 p=modelMatrix*vec4(position,1.); wp=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }`;
const GROUND_F = `
varying vec3 wp; uniform float R,time,glowG,glowC,xs,dist,fr,up; uniform vec3 green,coral,horizon,cam;
float sq(float x){ return x*x; }
float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
// box-filtered pulse train: 1 where fract(x) is in [a,b]
float I(float x,float a,float b){ return floor(x)*(b-a)+clamp(fract(x)-a,0.,b-a); }
float pulse(float x,float w,float a,float b){ w=max(w,1e-3); return clamp((I(x+w*.5,a,b)-I(x-w*.5,a,b))/w,0.,1.); }
// lamps on a grid whose cell doubles with distance, so they stay points and never blur to grey
float lamps(vec2 p, float cell, float w){
  vec2 g=p/cell, id=floor(g), f=abs(fract(g)-.5); float e=w/cell;
  vec2 a=clamp((.24-f)/max(e,1e-3)+.5,0.,1.);
  float b=h(id+cell*1.7); return a.x*a.y*(.10+3.4*b*b*b*b);
}
void main(){
  vec2 p=wp.xz, w=max(fwidth(p),vec2(1e-4));
  float r=length(p);
  float chip=pulse(p.x,w.x,.14,.86)*pulse(p.y,w.y,.14,.86);
  float core=pulse(p.x,w.x,.27,.73)*pulse(p.y,w.y,.27,.73);
  float aisle=pulse(p.x/12.,w.x/12.,1./12.,1.)*pulse(p.y/24.,w.y/24.,1./24.,1.);
  float rx=pulse(p.x/120.+.5,w.x/120.,.475,.525), rz=pulse(p.y/120.+.5,w.y/120.,.475,.525);
  float road=1.-(1.-rx)*(1.-rz);
  float dais=step(max(abs(p.x)-15.,abs(p.y)-10.),0.);
  float has=aisle*(1.-road)*(1.-dais);
  float far=smoothstep(.3,1.2,max(w.x,w.y));
  float rnd=mix(.25+2.2*pow(h(floor(p)),2.5),.88,far);
  float block=.12+1.75*pow(h(floor(p/vec2(12.,24.))+.5),2.);
  block=mix(block,.7,smoothstep(6.,24.,max(w.x,w.y)));
  float big=.7+.6*h(floor(p/120.+.5)+9.);
  float edge=R*.05+1.5;
  float on=(1.-smoothstep(R-edge,R,r))*step(.01,R)*up;
  float front=exp(-sq((r-(R-edge*.5))/(edge*.9)))*step(.01,R)*up;
  vec3 warm=mix(vec3(1.,.34,.07),vec3(1.,.66,.30),h(floor(p/vec2(12.,24.))+3.));
  vec3 base=vec3(.010,.014,.019)+vec3(.016,.021,.027)*chip*has;
  float a1=glowG/(1.+.05*dot(p-vec2(-xs,4.),p-vec2(-xs,4.))), a2=glowC/(1.+.05*dot(p-vec2(xs,4.),p-vec2(xs,4.)));
  base+=(green*a1+coral*a2)*(.05+.10*chip*has);
  vec3 c=base;
  float light=mix(core*1.9,core*.9,far);
  c+=warm*light*has*on*rnd*block*big*.9*(1.-far*.86);
  float mw=max(w.x,w.y), lv=max(0.,log2(mw*3.2)), l0=floor(lv), lk=smoothstep(.2,.8,lv-l0);
  float pts=mix(lamps(p,exp2(l0),mw),lamps(p,exp2(l0+1.),mw),lk);
  c+=warm*pts*has*on*(.35+.9*block)*big*1.5*smoothstep(.12,.5,mw);
  c+=vec3(1.,.95,.88)*(core*has*2.2+.12)*front*fr;
  // light running along the roads toward the tower
  float along=rx>rz?abs(p.y):abs(p.x);
  float run=pow(max(0.,.5+.5*sin(along*.052+time*7.)),8.);
  c+=vec3(1.,.80,.52)*road*(1.-dais)*on*(.03+.75*run)*smoothstep(0.,60.,r);
  float d=length(wp-cam); float k=mix(.42,1.25,pow(max(dot(normalize(wp.xz-cam.xz),normalize(-cam.xz)),0.),34.));
  c=mix(c,horizon*k,1.-exp(-sq(d/(dist*3.0+200.))));
  gl_FragColor=vec4(clamp(c,0.,12.),1.);
}`;
const SKY_F = `
varying vec3 wp; uniform vec3 horizon,cam; uniform float glow;
void main(){ vec3 v=normalize(wp-cam); float y=max(v.y,0.);
  vec3 c=mix(vec3(.007,.016,.034),vec3(.002,.004,.010),smoothstep(.05,.8,y));
  float k=mix(.42,1.25,pow(max(dot(normalize(v.xz+1e-5),normalize(-cam.xz)),0.),34.));
  c+=(horizon*k-vec3(.007,.016,.034))*(.55*exp(-y*30.)+.45*exp(-y*9.)); gl_FragColor=vec4(c,1.); }`;

function caption(ctx, id, html, style) {
  const el = document.createElement('div');
  el.dataset.vsText = id; el.innerHTML = html;
  Object.assign(el.style, { position: 'absolute', left: '7%', right: '7%', top: '8.2%', whiteSpace: 'nowrap', fontSize: '8.4rem', lineHeight: '1.02',
    letterSpacing: '-0.025em', textShadow: '0 0 1.6rem rgba(3,6,12,.75)', color: '#fff8ec', opacity: '0', ...style });
  ctx.overlay.appendChild(el); return el;
}

export default {
  async setup(ctx) {
    const t0 = ctx.params.t0 ?? 0;
    const st = createStage(ctx, { exposure: 1.15, shadows: false, bloom: { strength: 0.34, radius: 0.45, threshold: 0.8 } });
    const { scene } = st;
    const pm = new THREE.PMREMGenerator(st.renderer);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.16;
    const horizon = new THREE.Color(0.018, 0.035, 0.055);

    // ground: every chip out to the horizon
    const gu = { R: { value: 0 }, time: { value: 0 }, glowG: { value: 1 }, glowC: { value: 1 }, xs: { value: X0 }, fr: { value: 1 }, up: { value: 0 }, dist: { value: 20 },
      green: { value: GREEN }, coral: { value: CORAL }, horizon: { value: horizon }, cam: { value: new THREE.Vector3() } };
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(16000, 16000), new THREE.ShaderMaterial({ uniforms: gu, vertexShader: GROUND_V, fragmentShader: GROUND_F }));
    ground.rotation.x = -Math.PI / 2; scene.add(ground);
    const su = { horizon: { value: horizon }, cam: gu.cam, glow: { value: 0 } };
    const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({ uniforms: su, vertexShader: GROUND_V, fragmentShader: SKY_F, side: THREE.BackSide, depthWrite: false }));
    sky.renderOrder = -1; scene.add(sky);

    // the nearest chips as solid parts, on the same grid as the ground's
    const cells = [];
    for (let x = -44; x < 44; x++) for (let z = -50; z < 30; z++) {
      const m = (a, n) => ((a % n) + n) % n;
      if (m(x, 12) === 0 || m(z, 24) === 0) continue;
      if (Math.abs(x + .5) < 3 || Math.abs(z + .5) < 3) continue;
      if (Math.abs(x + .5) < 15 && Math.abs(z + .5) < 10) continue;
      cells.push([x + .5, z + .5]);
    }
    const near = new THREE.Group(); scene.add(near);
    const body = new THREE.InstancedMesh(new THREE.BoxGeometry(.74, .12, .74), new THREE.MeshStandardMaterial({ color: 0x1b242b, roughness: .55, metalness: .3 }), cells.length);
    const lid = new THREE.InstancedMesh(new THREE.BoxGeometry(.48, .08, .48), new THREE.MeshStandardMaterial({ color: 0x59636b, roughness: .5, metalness: .6 }), cells.length);
    const m4 = new THREE.Matrix4();
    cells.forEach(([x, z], i) => { body.setMatrixAt(i, m4.makeTranslation(x, .06, z)); lid.setMatrixAt(i, m4.makeTranslation(x, .16, z)); });
    // each lid glows once the wave has passed it
    const ru = { value: 0 };
    lid.material.onBeforeCompile = s => {
      s.uniforms.R = ru; s.uniforms.up = gu.up;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 cc;').replace('#include <begin_vertex>', '#include <begin_vertex>\ncc=vec2(instanceMatrix[3][0],instanceMatrix[3][2]);');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 cc; uniform float R,up; float hh(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n float rr=length(cc); float o=(1.-smoothstep(R-2.,R,rr))*step(.01,R); totalEmissiveRadiance+=mix(vec3(1.,.34,.07),vec3(1.,.66,.30),hh(floor(cc)))*o*(.25+1.9*pow(hh(floor(cc)+5.),2.5))+vec3(1.,.95,.88)*2.*exp(-((rr-R+1.5)/1.6)*((rr-R+1.5)/1.6))*step(.01,R); totalEmissiveRadiance*=up;');
    };
    near.add(body, lid);
    const dais = new THREE.Mesh(new RoundedBoxGeometry(29.4, .4, 19.4, 3, .12), new THREE.MeshStandardMaterial({ color: 0x141b21, roughness: .6, metalness: .3 }));
    dais.position.y = .1; near.add(dais);
    for (const z of [-1.0, 1.0]) {
      const rail = new THREE.Mesh(new THREE.BoxGeometry(27, .06, .1), new THREE.MeshStandardMaterial({ color: 0x55626c, roughness: .3, metalness: .9 }));
      rail.position.set(0, .32, z); near.add(rail);
    }

    // the three slabs
    const tower = new THREE.Group(); scene.add(tower);
    const metal = new THREE.MeshStandardMaterial({ color: 0x1a2025, roughness: .78, metalness: .15 });
    const slab = (side, text, own, size) => {
      const g = new THREE.Group();
      const b = new THREE.Mesh(new RoundedBoxGeometry(W, H, D, 4, .1), metal); b.position.y = H / 2; g.add(b);
      const u = { side: { value: side }, spark: { value: 0 }, drain: { value: 0 }, fill: { value: 0 }, unite: { value: 0 }, time: gu.time, level: { value: 0 },
        own: { value: own }, green: { value: GREEN }, coral: { value: CORAL }, white: { value: WHITE } };
      const f = new THREE.Mesh(new THREE.PlaneGeometry(W - .2, H - .2), new THREE.ShaderMaterial({ uniforms: u, vertexShader: FACE_V, fragmentShader: FACE_F, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
      f.position.set(0, H / 2, D / 2 + .012); g.add(f);
      const nm = new THREE.MeshBasicMaterial({ map: nameTexture(text, size), color: own.clone(), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false });
      const n = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 1.275), nm);
      n.position.set(0, H * .735, D / 2 + .03); g.add(n);
      tower.add(g);
      return { g, u, n, nm, own };
    };
    const gpt = slab(-1, 'GPT', GREEN, 300), claude = slab(1, 'Claude', CORAL, 270), grok = slab(0, 'Grok', WHITE, 300);

    const lg = new THREE.PointLight(GREEN, 60, 40, 1.6), lc = new THREE.PointLight(CORAL, 60, 40, 1.6), lw = new THREE.PointLight(WHITE, 0, 60, 1.5);
    scene.add(lg, lc, lw);
    const key = new THREE.DirectionalLight(0x9fc4e8, .9); key.position.set(-6, 10, 8); scene.add(key);
    const rim = [-1, 1].map(q => { const l = new THREE.DirectionalLight(0xff9a45, 0); l.position.set(q * 10, 2.5, -2.5); scene.add(l); return l; });
    const seam = [-1, 1].map(s => { const m = new THREE.Mesh(new THREE.PlaneGeometry(.09, H - .3), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0 })); m.position.set(s * W / 2, H / 2, D / 2 + .04); tower.add(m); return m; });

    const caps = [
      { el: caption(ctx, 'ask', 'Elon, buy<br>GPT or Claude.'), a: -1, b: 3.7 },
      { el: caption(ctx, 'learn', 'Let Grok train on it<br>and get better.', { fontSize: '8rem' }), a: 4.0, b: 6.75 },
      { el: caption(ctx, 'chips', 'Give it millions<br>of chips.'), a: 7.0, b: 12.95 },
      { el: caption(ctx, 'review', 'Get it reviewed.<br>Independently.'), a: 13.0, b: 16.8 },
      { el: caption(ctx, 'end', 'Make it happen.<br>Make Grok better.'), a: 17.1, b: 99 },
      { el: caption(ctx, 'tag', '@elonmusk', { top: 'auto', bottom: '4%', fontSize: '6.4rem', color: '#ffd9a0' }), a: 17.5, b: 99 },
    ];
    // the reviewers: three stations that stand apart from the tower, each with its own light and
    // its own part to inspect
    const turn14 = (x, z) => { const a = 13 * Math.PI / 180; return [x * Math.cos(a) + z * Math.sin(a), -x * Math.sin(a) + z * Math.cos(a)]; };
    const stations = [[-6.5, 6.0], [0, 7.6], [6.5, 6.0]].map(([bx, bz], i) => {
      const [x, z] = turn14(bx, bz), from = new THREE.Vector3(x, 1.75, z);
      const u = { on: { value: 0 }, col: { value: COOL } };
      const beam = new THREE.Mesh(new THREE.CylinderGeometry(1.15, .13, 1, 40, 1, true), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        vertexShader: 'varying vec2 vUv; varying vec3 n,e; void main(){ vUv=uv; vec4 v=modelViewMatrix*vec4(position,1.); n=normalize(normalMatrix*normal); e=normalize(-v.xyz); gl_Position=projectionMatrix*v; }',
        fragmentShader: 'varying vec2 vUv; varying vec3 n,e; uniform float on; uniform vec3 col; void main(){ float f=pow(clamp(abs(dot(normalize(n),normalize(e))),1e-4,1.),1.6); float y=clamp(vUv.y,0.,1.); gl_FragColor=vec4(col*f*on*mix(.55,.10,sqrt(y))*(1.-smoothstep(.93,1.,y)),1.); }' }));
      const spot = new THREE.Mesh(new THREE.PlaneGeometry(3.5, 3.5), new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
        fragmentShader: 'varying vec2 vUv; uniform float on; uniform vec3 col; void main(){ float r=length(vUv-.5)*2.; float d=1.-smoothstep(.60,.72,r); float ring=exp(-(r-.66)*(r-.66)*900.); gl_FragColor=vec4(col*on*(d*.15+ring*1.25),1.); }' }));
      const post = new THREE.Group(), mt = new THREE.MeshStandardMaterial({ color: 0x6d8698, roughness: .6, metalness: .1, emissive: 0x2c4454 });
      const box = (w, h, d, y) => { const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 2, .05), mt); m.position.y = y; post.add(m); };
      box(1.5, .3, 1.5, .15); box(.28, 1.4, .28, .9); box(1.0, .62, .8, 1.75);
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(.34, 20, 12), new THREE.MeshBasicMaterial({ color: 0 })); lamp.position.set(0, 1.75, .42); post.add(lamp);
      post.position.set(x, 0, z);
      const grp = new THREE.Group(); grp.add(beam, spot, post); scene.add(grp);
      const label = caption(ctx, `reviewer_${i + 1}`, `Reviewer ${i + 1}`, { left: '0', right: 'auto', top: '0', fontSize: '4.3rem', letterSpacing: '-0.01em', color: '#d8f2ff' });
      return { grp, u, lamp, beam, spot, from, label, foot: new THREE.Vector3(x, -.2, z), px: [-W, 0, W][i], ph: i * 2.1 };
    });
    const scrim = document.createElement('div');
    Object.assign(scrim.style, { position: 'absolute', left: 0, right: 0, bottom: 0, height: '30%', background: 'linear-gradient(to top, rgba(4,7,12,.66) 0%, rgba(4,7,12,.3) 45%, rgba(4,7,12,0) 100%)' });
    ctx.overlay.prepend(scrim);
    const count = caption(ctx, 'count', '', { top: 'auto', bottom: '7%', fontSize: '7rem', fontVariantNumeric: 'tabular-nums' });

    const EVENTS = [
      { id: 'slide', t: T_SLIDE, sound: false }, { id: 'lock', t: T_LOCK, sound: true }, { id: 'ignite', t: T_IGNITE, sound: true },
      { id: 'wave', t: T_WAVE, sound: true }, ...T_REV.map((t, i) => ({ id: `review_${i + 1}`, t, sound: true })), { id: 'scan', t: T_SCAN0, sound: false }, { id: 'full', t: T_END, sound: true },
    ];

    return {
      render(t) {
        const T = t0 + t + LEAD, S = grow(T);
        gu.time.value = T;
        // slide: a push that keeps gaining speed until the slabs hit
        const u = progress(T, T_SLIDE, T_LOCK), s = u * u * (1.6 * u + .4) / 2;
        const x = lerp(X0, W, s), z = Z0 * (1 - minJerk(progress(T, T_SLIDE - .5, T_LOCK - .25)));
        gpt.g.position.set(-x, .3, z); claude.g.position.set(x, .3, z); grok.g.position.set(0, .3, 0);
        const turn = .2 * (1 - minJerk(progress(T, T_SLIDE - .5, T_LOCK - .25)));
        gpt.g.rotation.y = turn; claude.g.rotation.y = -turn;
        const drain = minJerk(progress(T, 4.2, 5.5)), fill = minJerk(progress(T, 4.7, T_IGNITE)), unite = minJerk(progress(T, 6.1, 7.2));
        for (const k of [gpt, claude, grok]) { k.u.drain.value = drain; k.u.fill.value = fill; k.u.unite.value = unite; k.u.level.value = 0; }
        const gone = lerp(1, .55, smoothstep(4.5, 5.3, T)) * (1 - smoothstep(6.2, 6.8, T));
        for (const k of [gpt, claude]) { k.nm.color.copy(k.own).multiplyScalar(1.5 * gone); k.n.visible = gone > 0; }
        const ig = T < T_IGNITE ? 0 : 1 + .9 * Math.exp(-(T - T_IGNITE) * 3.2);
        const ff = T - LEAD, sputter = ff < 1.3 ? [[.12, .1], [.34, .07], [.62, .14], [1.02, .08]].reduce((a, [q, d]) => a + Math.exp(-(((ff - q) / d) ** 2)), 0) * 1.0 : 0;
        grok.u.spark.value = Math.min(1.1, sputter);
        grok.nm.color.copy(WHITE).multiplyScalar(lerp(.34 + sputter, 1.0, clamp((T - T_IGNITE) / .06)) * (ig || 1) * (1 + .35 * smoothstep(16.6, 18, T)));
        grok.n.scale.setScalar(lerp(1, 1.95, minJerk(progress(T, 6.3, 7.8))));
        const hit = T < T_LOCK ? 0 : Math.exp(-(T - T_LOCK) * 4.5);
        for (const m of seam) m.material.opacity = Math.max(hit, .75 * smoothstep(4.0, 4.4, T) * (1 - smoothstep(5.6, 6.6, T)));
        tower.scale.set(S, S * lerp(1, 1.75, minJerk(progress(T, 7, 12.7))), S);
        grok.n.scale.y = grok.n.scale.x / (tower.scale.y / S);

        const R = radius(T); gu.R.value = ru.value = R;
        gu.xs.value = x; gu.glowG.value = gu.glowC.value = 1 - drain;
        lg.position.set(-x, 5, 5.5); lc.position.set(x, 5, 5.5); lg.intensity = 26 * (1 - drain); lc.intensity = 40 * (1 - drain);
        lw.position.set(0, 6, 7); lw.intensity = 45 * fill * (1 - smoothstep(6.4, 7.6, T)) + 60 * hit;

        for (const l of rim) l.intensity = 2.6 * smoothstep(8, 12, T);

        // camera: a slow push, then one long pull back and up that keeps the tower in frame
        const p = minJerk(progress(T, 6.4, 12.9)), push = minJerk(progress(T, 0, 4.4));
        const hero = minJerk(progress(T, 16.3, 18.6)), settle = 1 - .04 * hero;
        const dist = lerp(31, 26.5, push) * S ** 1.03 * lerp(1, 1.5, p) * settle;
        const el = lerp(lerp(lerp(4, 7, push), 15, p), 9.5, hero) * Math.PI / 180;
        const az = (lerp(-9, 5, minJerk(progress(T, 0, 6.6))) + lerp(0, 9, minJerk(progress(T, 6.0, 13.2))) - 14 * hero) * Math.PI / 180;
        const shake = T < T_LOCK ? 0 : .09 * Math.exp(-(T - T_LOCK) * 6) * Math.sin((T - T_LOCK) * 46);
        const ty = lerp(6.3, 10.6, p) * S;
        const pos = [Math.sin(az) * Math.cos(el) * dist, Math.max(1.1, Math.sin(el) * dist + 1.2) + shake, Math.cos(az) * Math.cos(el) * dist];
        st.camera.near = dist * .03; st.camera.far = 12000; st.camera.updateProjectionMatrix();
        st.setCamera({ pos, target: [0, ty + shake, 0], fov: 40 });
        gu.cam.value.set(...pos); gu.dist.value = dist;
        sky.position.set(...pos); sky.scale.setScalar(9000);
        horizon.setRGB(.018, .035, .055).lerp(DUSK, smoothstep(8, 12.5, T));
        gu.up.value = smoothstep(T_WAVE, T_WAVE + .3, T);
        gu.fr.value = 1 - .92 * smoothstep(8.2, 10.6, T);
        near.visible = dist < 210;

        stations.forEach((q, i) => {
          const since = T - T_REV[i], leave = 1 - smoothstep(16.25, 16.7, T), on = clamp(since / .1) * leave * (1 + .6 * Math.exp(-Math.max(0, since) * 5));
          q.grp.scale.setScalar(S); q.grp.visible = since > -.4 && T < 16.75;
          q.u.on.value = on; q.lamp.material.color.copy(COOL).multiplyScalar(.1 + 2.2 * Math.min(1.4, on));
          // each light works its way over its own panel
          const go = Math.max(0, since), yy = lerp(8.6, 3.0, .5 - .5 * Math.cos(go * [1.9, 1.35, 2.4][i] + [0, 2.4, 1.1][i])), to = new THREE.Vector3(q.px + .55 * Math.sin(go * 2.2 + q.ph), yy, D / 2 + .08);
          const len = q.from.distanceTo(to);
          q.beam.position.copy(q.from).lerp(to, .5); q.beam.scale.set(1, len, 1); q.beam.quaternion.setFromUnitVectors(UP, to.clone().sub(q.from).normalize());
          q.spot.position.copy(to);
        });
        for (const c of caps) c.el.style.opacity = Math.min(clamp((T - c.a) / .25), clamp((c.b - T) / .2, 0, 1)).toFixed(3);
        const N = lit(T);
        count.textContent = `${Math.round(N).toLocaleString('en-US')} chips`;
        count.style.opacity = Math.min(clamp((T - T_WAVE - .1) / .25), clamp((12.95 - T) / .2)).toFixed(3);
        for (const [i, q] of stations.entries()) {
          const v = q.foot.clone().multiplyScalar(S).project(st.camera);
          q.label.style.transform = `translate(${[19, 50, 81][i].toFixed(3)}vw, 90vh) translateX(-50%)`;
          q.label.style.opacity = Math.min(clamp((T - T_REV[i]) / .2), clamp((16.6 - T) / .2)).toFixed(3);
        }
        scrim.style.opacity = smoothstep(6.9, 7.5, T).toFixed(3);
        st.render();
        const events = EVENTS.filter(e => e.t >= T - 1e-9 && e.t < T + 1 / ctx.fps - 1e-9).map(e => ({ id: e.id, sound: e.sound, dt: +(e.t - T).toFixed(6) }));
        return { camera: st.cameraTelemetry(), bodies: {}, events, story: { lit: Math.round(N), scale: +S.toFixed(4), slide: +s.toFixed(4) } };
      },
    };
  },
};
