// A film camera for code scenes (HDR, bloom, wide streaks, lens blur, motion blur, grain, 2.39:1) and
// what a night epic needs in front of it: storm sky, lightning, black water, rain, colossal towers,
// fields of chips, torn cloud and titles. The people are in person.js. Start with filmStage(ctx);
// productions/make_grok_better has a scene for each part. Sizes are in metres.
import * as THREE from 'three';
import { clamp, lerp, progress, smoothstep, minJerk } from '/library/motion.js';
export { THREE, clamp, lerp, progress, smoothstep, minJerk };
export const JADE = new THREE.Color(0x25e8a2), AMBER = new THREE.Color(0xff7a2e), WHITE = new THREE.Color(0xfff1dc), ICE = new THREE.Color(0x9fd0ff);

const NOISE = `
uniform sampler2D nz;
float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return texture2D(nz,(i+f+.5)/256.).r; }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*n2(p); p=mat2(1.6,1.2,-1.2,1.6)*p+17.3; a*=.5; } return s; }
float fb3(vec2 p){ float a=.55,s=0.; for(int i=0;i<3;i++){ s+=a*n2(p); p=mat2(1.6,1.2,-1.2,1.6)*p+9.1; a*=.5; } return s; }`;

function noiseTexture(rng) {
  const d = new Float32Array(256 * 256 * 4);
  for (let i = 0; i < 256 * 256; i++) { const v = rng(); d[i * 4] = v; d[i * 4 + 1] = rng(); d[i * 4 + 2] = rng(); d[i * 4 + 3] = 1; }
  const t = new THREE.DataTexture(d, 256, 256, THREE.RGBAFormat, THREE.FloatType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

const VS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
const quad = (fs, u) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: fs, depthTest: false, depthWrite: false });

export function filmStage(ctx, o = {}) {
  const W = ctx.width, H = Math.round(ctx.width * 804 / 1920 / 2) * 2;   // 2.39:1 inside the 16:9 frame
  const R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  R.setPixelRatio(1); R.setSize(W, H, false); R.toneMapping = THREE.NoToneMapping; R.outputColorSpace = THREE.LinearSRGBColorSpace; R.autoClear = true;
  ctx.stage.appendChild(R.domElement);
  Object.assign(R.domElement.style, { position: 'absolute', left: '0', width: '100%', height: `${100 * H / ctx.height}%`, top: `${50 * (1 - H / ctx.height)}%` });
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(35, W / H, .1, 9000), tgt = new THREE.Vector3(), mirror = cam.clone();
  const nz = { value: noiseTexture(ctx.rng) }, time = { value: 0 };
  const HF = { type: THREE.HalfFloatType };
  const main = new THREE.WebGLRenderTarget(W, H, { ...HF, samples: 4 }); main.depthTexture = new THREE.DepthTexture(W, H, THREE.UnsignedIntType);
  const refl = new THREE.WebGLRenderTarget(W >> 1, H >> 1, { ...HF, samples: 2 });
  const rt = (d, k = 1) => new THREE.WebGLRenderTarget(Math.max(2, Math.round(W / d)), Math.max(2, Math.round(H / (d * k))), HF);
  const acc = [rt(1), rt(1)], b1 = rt(4), b1b = rt(4), b2 = rt(12), b2b = rt(12), st = rt(4, 2), stb = rt(4, 2), dofT = rt(1);
  const ps = new THREE.Scene(), pc = new THREE.Camera(), pq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); pq.frustumCulled = false; ps.add(pq);
  const pass = (m, to) => { pq.material = m; R.setRenderTarget(to); R.render(ps, pc); };
  const T = () => ({ value: null });
  const add = quad('varying vec2 vUv; uniform sampler2D a,b; uniform float k; void main(){ gl_FragColor=vec4(mix(texture2D(a,vUv).rgb,min(texture2D(b,vUv).rgb,vec3(40.)),k),1.); }', { a: T(), b: T(), k: { value: 1 } });
  const bright = quad('varying vec2 vUv; uniform sampler2D a; uniform vec2 px; uniform float th; void main(){ vec3 c=vec3(0.); for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++){ vec3 s=min(texture2D(a,vUv+vec2(x,y)*px).rgb,vec3(14.)); c+=s*smoothstep(th*.6,th*1.6,max(s.r,max(s.g,s.b))); } gl_FragColor=vec4(c/9.,1.); }', { a: T(), px: { value: new THREE.Vector2(1.4 / W, 1.4 / H) }, th: { value: o.threshold ?? .8 } });
  const blur = quad('varying vec2 vUv; uniform sampler2D a; uniform vec2 d; void main(){ vec3 c=vec3(0.); float w=0.; for(int i=-9;i<=9;i++){ float g=exp(-float(i*i)/28.); c+=texture2D(a,vUv+d*float(i)).rgb*g; w+=g; } gl_FragColor=vec4(c/w,1.); }', { a: T(), d: { value: new THREE.Vector2() } });
  const dof = quad(`varying vec2 vUv; uniform sampler2D a,z; uniform vec2 px; uniform float near,far,focus,ap,mx;
    float lin(vec2 u){ float d=texture2D(z,u).r; return near*far/(far-d*(far-near)); }
    float coc(float d){ return clamp(abs(1./focus-1./d)*ap*focus,0.,mx); }
    void main(){ float d0=lin(vUv), c0=coc(d0); vec3 c=texture2D(a,vUv).rgb; float w=1.; vec2 hq=fract(gl_FragCoord.xy*vec2(.7548777,.5698403)); float an=fract(hq.x+hq.y+52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))*6.2832;
      for(int i=1;i<=30;i++){ an+=2.39996; float r=sqrt((float(i)-.5+.5*sin(an))/30.)*mx; vec2 u=vUv+vec2(cos(an),sin(an))*r*px; float d=lin(u), k=coc(d); if(d>d0) k=min(k,c0*1.6+.4); float q=smoothstep(r-1.2,r+1.2,k); vec3 s=min(texture2D(a,u).rgb,vec3(12.)); float b=1.+max(s.r,s.g)*.25; c+=s*q*b; w+=q*b; }
      gl_FragColor=vec4(c/w,1.); }`, { a: T(), z: T(), px: { value: new THREE.Vector2(1 / W, 1 / H) }, near: { value: .1 }, far: { value: 1 }, focus: { value: 10 }, ap: { value: 0 }, mx: { value: 18 * W / 1920 } });
  const grade = quad(`varying vec2 vUv; uniform sampler2D a,g1,g2,s; uniform float t,ex,fade,flash,bloomK,streakK; uniform vec3 streakC; uniform vec2 res;
    float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
    vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
    void main(){ vec2 q=vUv-.5; float r2=dot(q*vec2(1.,.55),q*vec2(1.,.55));
      vec2 ca=q*r2*.012; vec3 c=vec3(texture2D(a,vUv+ca).r,texture2D(a,vUv).g,texture2D(a,vUv-ca).b);
      c+=(texture2D(g1,vUv).rgb*.55+texture2D(g2,vUv).rgb*.75)*bloomK+texture2D(s,vUv).rgb*streakC*streakK;
      c*=ex*(1.-r2*1.9); c+=flash; c=aces(c);
      float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,1.1);
      c+=mix(vec3(-.004,.006,.016),vec3(.020,.006,-.014),smoothstep(.12,.75,l))*(1.-l)*smoothstep(.0,.05,l);
      c=pow(max(c,0.),vec3(1./2.2)); c=mix(c,c*c*(3.-2.*c),.28);
      vec2 gp=gl_FragCoord.xy+vec2(floor(t*24.+.5)*37.,floor(t*24.+.5)*71.); vec3 p3=fract(vec3(gp.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); float gr=fract((p3.x+p3.y)*p3.z)-.5; c+=gr*.050*(1.-l*.6);
      gl_FragColor=vec4(c*fade,1.); }`, { a: T(), g1: T(), g2: T(), s: T(), t: time, ex: { value: o.exposure ?? 1 }, fade: { value: 1 }, flash: { value: 0 }, bloomK: { value: o.bloom ?? .5 }, streakK: { value: o.streak ?? .35 }, streakC: { value: new THREE.Vector3(.45, .7, 1.25) }, res: { value: new THREE.Vector2(W, H) } });
  const api = {
    R, scene, cam, nz, time, refl, W, H, hideInMirror: [], water: null, grade: grade.uniforms, dofU: dof.uniforms,
    shot(pos, target, fov, roll = 0) {
      cam.position.set(...pos); tgt.set(...target); cam.up.set(Math.sin(roll), Math.cos(roll), 0); cam.fov = fov;
      const d = cam.position.distanceTo(tgt); cam.near = o.near ?? .15; cam.far = o.far ?? 6000; cam.lookAt(tgt); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
      return d;
    },
    // draw one film frame: subs moments inside the open shutter, averaged
    frame(t, subs, place) {
      const n = subs, sh = .5 / ctx.fps;
      for (let i = 0; i < n; i++) {
        const ti = t + (n > 1 ? (i / n) * sh : 0); time.value = ti; place(ti);
        if (api.water) {
          mirror.copy(cam); mirror.position.y *= -1; mirror.up.set(-cam.up.x, cam.up.y, 0); mirror.lookAt(tgt.x, -tgt.y, tgt.z); mirror.updateMatrixWorld();
          api.water.visible = false; for (const m of api.hideInMirror) m.userData.v = m.visible, m.visible = false;
          R.setRenderTarget(refl); R.clear(); R.render(scene, mirror);
          api.water.visible = true; for (const m of api.hideInMirror) m.visible = m.userData.v;
        }
        R.setRenderTarget(main); R.clear(); R.render(scene, cam);
        add.uniforms.a.value = acc[1].texture; add.uniforms.b.value = main.texture; add.uniforms.k.value = 1 / (i + 1);
        pass(add, acc[0]); acc.reverse();
      }
      let src = acc[1];
      if (dof.uniforms.ap.value > 0) { Object.assign(dof.uniforms.near, { value: cam.near }); dof.uniforms.far.value = cam.far; dof.uniforms.a.value = src.texture; dof.uniforms.z.value = main.depthTexture; pass(dof, dofT); src = dofT; }
      const bl = (from, to, x, y) => { blur.uniforms.a.value = from.texture; blur.uniforms.d.value.set(x, y); pass(blur, to); };
      bright.uniforms.a.value = src.texture; pass(bright, b1);
      // The streak is wide, so it is blurred three times, each with samples no further apart than the
      // pass before has already smoothed. Two passes with wide gaps left vertical bars.
      bl(b1, st, 1 / 480, 0); bl(st, stb, 4 / 480, 0); bl(stb, st, 17 / 480, 0);
      bl(b1, b1b, .9 / b1.width, 0); bl(b1b, b1, 0, .9 / b1.height);
      bl(b1, b2, 1.5 / b2.width, 0); bl(b2, b2b, 0, 1.5 / b2.height); bl(b2b, b2, 2.2 / b2.width, 0); bl(b2, b2b, 0, 2.2 / b2.height);
      Object.assign(grade.uniforms.a, { value: src.texture }); grade.uniforms.g1.value = b1.texture; grade.uniforms.g2.value = b2b.texture; grade.uniforms.s.value = st.texture;
      time.value = t; pass(grade, null);
      const p = cam.position;
      return { pos: [p.x, p.y, p.z], target: [tgt.x, tgt.y, tgt.z], fov: cam.fov, aspect: cam.aspect, near: cam.near, far: cam.far };
    },
  };
  return api;
}

// storm sky: moonlit cloud deck, lightning inside it, and a pool of light where a machine lights it
export function storm(S, o = {}) {
  const u = { nz: S.nz, time: S.time, flash: { value: 0 }, fdir: { value: new THREE.Vector3(.2, .3, -1).normalize() }, pool: { value: new THREE.Color(0, 0, 0) }, pdir: { value: new THREE.Vector3(0, .5, -1).normalize() }, pw: { value: 9 }, hor: { value: new THREE.Color(...(o.horizon ?? [.030, .048, .070])) }, lift: { value: o.lift ?? 1 }, cam: { value: new THREE.Vector3() } };
  const m = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: u,
    vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position.z=gl_Position.w*.99999; }',
    fragmentShader: `varying vec3 d; uniform float time,flash,lift,pw; uniform vec3 fdir,pool,pdir,hor; ${NOISE}
    void main(){ vec3 v=normalize(d); float y=max(v.y,0.); vec2 p=v.xz/(y+.16)*1.5+vec2(time*.012,time*.006);
      float w=fb3(p*.7+3.); float n=fbm(p+vec2(w*1.7,w*1.1)); float n2_=fbm(p*1.02+vec2(w*1.7,w*1.1)+vec2(.10,-.14));
      float edge=clamp((n-n2_)*5.+.35,0.,1.6); float dens=smoothstep(.30,.72,n);
      vec3 c=mix(vec3(.010,.017,.028),vec3(.055,.082,.115),edge*dens)*lift*(.45+.9*smoothstep(0.,.5,y));
      float fd=max(dot(v,normalize(fdir)),0.); float inner=pow(fd,26.)*2.4+pow(fd,5.)*.35;
      c+=vec3(.62,.76,1.)*flash*inner*(.25+1.5*dens*edge);
      float pd=max(dot(v,normalize(pdir)),0.); c+=pool*(pow(pd,pw*7.)*1.4+pow(pd,pw)*.34)*(.25+1.3*edge*dens);
      c=mix(hor*(1.+flash*.8)+pool*.05*pow(pd,3.),c,smoothstep(0.,.20,y)); gl_FragColor=vec4(c,1.); }` }));
  m.renderOrder = -10; m.frustumCulled = false; S.scene.add(m); return { m, u };
}

// black water: mirrors the scene, broken by wind and rain, smeared toward the lens
export function water(S, o = {}) {
  const u = { nz: S.nz, time: S.time, tex: { value: S.refl.texture }, rough: { value: o.rough ?? 1 }, hor: { value: new THREE.Color(...(o.horizon ?? [.030, .048, .070])) }, fogD: { value: o.fog ?? 1100 }, k: { value: o.k ?? .85 }, extra: { value: new THREE.Color(0, 0, 0) }, res: { value: new THREE.Vector2(S.W, S.H) }, rain: { value: o.rain ?? 1 } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(12000, 12000), new THREE.ShaderMaterial({ uniforms: u,
    vertexShader: 'varying vec3 wp; void main(){ vec4 p=modelMatrix*vec4(position,1.); wp=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
    fragmentShader: `varying vec3 wp; uniform sampler2D tex; uniform float time,rough,fogD,k,rain; uniform vec3 hor,extra; uniform vec2 res; ${NOISE}
    void main(){ vec3 V=wp-cameraPosition; float d=length(V); vec2 s=gl_FragCoord.xy/res; s.y=1.-s.y;
      float near=exp(-d*.035);
      vec2 g=vec2(fb3(wp.xz*vec2(.55,.9)+time*vec2(.35,.5))-fb3(wp.xz*vec2(.55,.9)+vec2(.35,0.)+time*vec2(.35,.5)), fb3(wp.xz*vec2(.16,.30)-time*.25)-.48);
      vec2 r=(vec2(n2(wp.xz*9.+floor(time*24.)*7.3),n2(wp.xz*9.+floor(time*24.)*3.1+40.))-.5)*near*rain;
      vec2 o=vec2(g.x*.045+r.x*.018, g.y*.075+r.y*.03)*rough;
      vec3 c=vec3(0.); float w=0.; for(int i=0;i<7;i++){ float f=float(i)-2.; float q=exp(-f*f*.12); c+=min(texture2D(tex,clamp(s+o*(1.+.25*f)+vec2(0.,f*.011*rough),.002,.998)).rgb,vec3(9.))*q; w+=q; }
      c/=w; float fr=.10+.90*pow(1.-clamp(-V.y/d,0.,1.),4.);
      c=c*fr*k+vec3(.003,.005,.008)+extra*fr*.1; c=mix(c,hor,1.-exp(-d*d/(fogD*fogD))); gl_FragColor=vec4(c,1.); }` }));
  m.rotation.x = -Math.PI / 2; S.scene.add(m); S.water = m; return { m, u };
}

// rain in a box that travels with the lens
export function rain(S, rng, n = 2600, o = {}) {
  const box = o.box ?? [34, 20, 40], v = [], a = [], q = [];
  for (let i = 0; i < n; i++) { const x = (rng() - .5) * box[0], y = rng() * box[1], z = -rng() * box[2]; const l = .5 + rng() * .6; v.push(x, y, z, x + .05 * l, y + l, z); const b = .35 + rng() * .65; a.push(b, b * .1); q.push(0, 0, 0, .05 * l, l, 0); v.splice(-3, 3, x, y, z); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setAttribute('off', new THREE.Float32BufferAttribute(q, 3)); g.setAttribute('b', new THREE.Float32BufferAttribute(a, 1));
  const u = { time: S.time, cam: { value: new THREE.Vector3() }, col: { value: new THREE.Color(...(o.color ?? [.20, .26, .34])) }, box: { value: new THREE.Vector3(...box) } };
  const m = new THREE.LineSegments(g, new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'attribute float b; attribute vec3 off; varying float vb; uniform float time; uniform vec3 cam,box; void main(){ vec3 p=position; float y=position.y-time*19.; float len=0.; float cy=cam.y; p.y=cy-box.y*.5+mod(y-cy,box.y); p.x=cam.x+mod(position.x-cam.x+box.x*.5,box.x)-box.x*.5; p.z=cam.z+mod(position.z-cam.z,box.z)-box.z*.82; p+=off; vb=b*.8; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); vb*=smoothstep(.4,3.,gl_Position.w)*(1.-smoothstep(16.,34.,gl_Position.w)); }',
    fragmentShader: 'varying float vb; uniform vec3 col; void main(){ gl_FragColor=vec4(col*vb,1.); }' }));
  m.frustumCulled = false; S.scene.add(m); S.hideInMirror.push(m); return { m, u };
}

// concrete and steel with panel seams, streaks of wet, fog, and light spilling from its own core
function shell(S, o) {
  const u = { nz: S.nz, time: S.time, core: { value: o.color.clone() }, on: { value: 0 }, flash: { value: 0 }, L: { value: new THREE.Vector3(-.5, .5, .6).normalize() }, hor: { value: new THREE.Color(...(o.horizon ?? [.030, .048, .070])) }, fogD: { value: o.fog ?? 1100 }, amb: { value: 1 }, H: { value: o.h }, base: { value: new THREE.Vector3() }, win: { value: o.windows ?? 1 }, fill: { value: 0 } };
  const m = new THREE.ShaderMaterial({ uniforms: u,
    vertexShader: 'varying vec3 wp,n,lp; void main(){ vec4 q=vec4(position,1.); vec3 nn=normal;\n#ifdef USE_INSTANCING\n q=instanceMatrix*q; nn=mat3(instanceMatrix)*nn;\n#endif\n lp=q.xyz; vec4 p=modelMatrix*q; wp=p.xyz; n=normalize(mat3(modelMatrix)*nn); gl_Position=projectionMatrix*viewMatrix*p; }',
    fragmentShader: `varying vec3 wp,n,lp; uniform vec3 core,L,hor; uniform float on,flash,fogD,amb,H,time,win,fill; ${NOISE}
    float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
    void main(){ vec3 N=normalize(n), V=normalize(cameraPosition-wp); vec2 f=abs(N.x)>.6?lp.zy:(abs(N.y)>.6?lp.xz:lp.xy);
      float d=length(cameraPosition-wp);
      vec2 pc=f/vec2(5.,3.); vec2 e=abs(fract(pc)-.5); vec2 w=fwidth(pc); float seam=max(smoothstep(.5-w.x*1.2-.012,.5,e.x),smoothstep(.5-w.y*1.2-.02,.5,e.y))*(1.-smoothstep(.25,.8,max(w.x,w.y)));
      float tone=.72+.35*h(floor(pc))*(1.-smoothstep(.3,1.,max(w.x,w.y)))+.4*(fb3(f*vec2(.09,.02))-.45);
      vec3 al=vec3(.050,.058,.068)*tone*(1.-.65*seam);
      float dif=max(dot(N,normalize(L)),0.); float rim=pow(1.-max(dot(N,V),0.),3.);
      vec3 c=al*(vec3(.36,.48,.64)*(.18+.85*dif)*amb+vec3(.7,.85,1.2)*flash*(.35+1.7*dif)+fill*vec3(1.,.93,.82)*(.25+.75*max(dot(N,V),0.)));
      c+=rim*vec3(.10,.14,.19)*(.25+flash)*amb*.35;
      // spill from the core slit near x=0 on the front
      float sp=exp(-abs(lp.x)*.13)*step(.3,N.z)+.28*exp(-abs(lp.x)*.07)*step(.5,abs(N.x));
      c+=core*on*sp*tone*.30*(1.-.6*seam);
      // tiny lit rooms, for scale
      vec2 wc=f/vec2(1.25,1.5), id=floor(wc), q=abs(fract(wc)-.5); vec2 ww=fwidth(wc); float far=smoothstep(.35,1.2,max(ww.x,ww.y));
      float lit=step(.965,h(id+3.))*step(.35,fb3(id*.07)); float dot_=mix(step(max(q.x-.2,q.y-.24),0.),.22,far);
      c+=mix(vec3(1.,.62,.28),vec3(.7,.86,1.),step(.5,h(id+9.)))*lit*dot_*.75*win*step(abs(N.y),.5)*step(3.,lp.y);
      float low=exp(-max(wp.y,0.)*.028)*.75; float fg=1.-exp(-d*d/(fogD*fogD)); fg=max(fg,low*(1.-exp(-d/260.)));
      c=mix(c,hor*(1.+flash*1.4)+core*on*.05*exp(-abs(lp.x)*.015),fg); gl_FragColor=vec4(c,1.); }` });
  return { m, u };
}

// the light inside a machine: rises from the ground when fed
function coreMat(S, o) {
  const u = { nz: S.nz, time: S.time, col: { value: o.color.clone() }, rise: { value: 1 }, on: { value: 1 }, H: { value: o.h } };
  return { u, m: new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec3 lp; void main(){ lp=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 lp; uniform vec3 col; uniform float time,rise,on,H; ${NOISE}
    void main(){ float y=lp.y/H; float up=1.-smoothstep(rise-.05,rise+.002,y); float head=exp(-pow(abs((y-rise)*26.),1.5))*step(rise,.999);
      float f=.55+.9*fb3(vec2(lp.x*.4,lp.y*.09-time*1.6)); float band=.72+.28*smoothstep(-.4,.6,sin(lp.y*1.15-time*9.));
      vec3 c=mix(col,vec3(1.),.22)*(f*band*up*3.0+head*7.)*on; gl_FragColor=vec4(c+vec3(.004,.006,.009),1.); }` }) };
}

// style: 'gpt' two leaning blades, 'claude' stepped terraces with an open arch, 'grok' a split monolith
export function colossus(S, style, o = {}) {
  const color = o.color, h = o.h ?? 270, G = new THREE.Group();
  const sh = shell(S, { ...o, color, h }), co = coreMat(S, { color, h });
  const box = (w, hh, d, x, y, z, rz = 0, ry = 0) => { const g = new THREE.BoxGeometry(w, hh, d); g.rotateZ(rz); g.rotateY(ry); g.translate(x, y, z); G.add(new THREE.Mesh(g, sh.m)); };
  const wedge = (pts, d, z) => { const s = new THREE.Shape(pts.map(p => new THREE.Vector2(...p))); const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: .5, bevelThickness: .5, bevelSegments: 1 }); g.translate(0, 0, z); G.add(new THREE.Mesh(g, sh.m)); };
  let cw = 3.4;
  if (style === 'grok') {
    wedge([[-27, 0], [-2.2, 0], [-2.2, h], [-12, h * .985], [-24, h * .86]], 30, -15);
    wedge([[2.2, 0], [29, 0], [24, h * .70], [13, h * .765], [2.2, h * .80]], 30, -15);
    for (const [x, hh] of [[-34, .30], [36, .22], [-41, .14], [44, .11]]) box(9, h * hh, 20, x, h * hh / 2, -2);
    for (let i = 0; i < 5; i++) { box(1.1, h * (.80 - i * .03), 2.2, -6.5 - i * 4, h * (.40 - i * .015), 16); box(1.1, h * (.66 - i * .03), 2.2, 6.5 + i * 4, h * (.33 - i * .015), 16); }
  } else if (style === 'gpt') {
    cw = 4.6;
    wedge([[-30, 0], [-3, 0], [-3, h * .95], [-7, h], [-14, h * .93]], 22, -11);
    wedge([[3, 0], [30, 0], [14, h * .93], [7, h], [3, h * .95]], 22, -11);
    for (let i = 1; i < 9; i++) box(46 - i * 3.4, 1.6, 25, 0, h * i / 9.6, 0);
    box(80, 10, 34, 0, 5, 0);
  } else {
    cw = 5.2;
    [[86, .16, 40], [68, .34, 34], [52, .53, 28], [38, .73, 23], [25, 1, 18]].forEach(([w, f, d]) => { const q = (w - 7) / 2; box(q, h * f, d, -(3.5 + q / 2), h * f / 2, 0); box(q, h * f, d, 3.5 + q / 2, h * f / 2, 0); });
    box(26, 9, 19, 0, h - 4.5, 0);
    for (let i = 0; i < 7; i++) for (const s of [-1, 1]) box(1.6, h * (.9 - i * .11), 3, s * (6 + i * 4.6), h * (.45 - i * .055), 12 + (6 - i) * .6 + (i > 4 ? 5 : 3));
  }
  const cg = new THREE.PlaneGeometry(cw, h * (style === 'grok' ? .985 : .955)); cg.translate(0, h * .485, style === 'grok' ? 4 : 5); const core = new THREE.Mesh(cg, co.m); G.add(core);
  const back = new THREE.BoxGeometry(cw + .4, h * .97, 2); back.translate(0, h * .485, style === 'grok' ? 2.6 : 3.6); G.add(new THREE.Mesh(back, sh.m));
  // a soft sheet of light in the damp air in front of the slit
  const hz = new THREE.Mesh(new THREE.PlaneGeometry(150, h * 1.25), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { col: { value: color }, on: co.u.on, rise: co.u.rise, k: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 vUv; uniform vec3 col; uniform float on,rise,k; void main(){ float x=abs(vUv.x-.5)*2.; float y=vUv.y*1.25; float g=exp(-x*7.)*.20+exp(-x*2.6)*.05*(1.-x); g*=(1.-smoothstep(rise-.12,rise+.10,y))*(1.-smoothstep(.95,1.25,y)); gl_FragColor=vec4(col*g*on*k,1.); }' }));
  hz.position.set(0, h * .625, 20); G.add(hz);
  const beacon = new THREE.Mesh(new THREE.SphereGeometry(1.0, 10, 8), new THREE.MeshBasicMaterial({ color: 0 })); beacon.position.set(style === 'grok' ? -11 : 0, h + 1.5, 0); G.add(beacon);
  S.scene.add(G);
  return { G, shell: sh.u, core: co.u, haze: hz, beacon, set(on, rise, flash = 0) { co.u.on.value = on; co.u.rise.value = rise; sh.u.on.value = Math.min(on, 1.1) * .72 * Math.min(1, rise * 1.3); sh.u.flash.value = flash; beacon.material.color.setRGB(3.2 * (Math.sin(S.time.value * 3.1) > .55 ? 1 : .04), .1, .08); } };
}

// one jagged stroke of lightning
export function bolt(S, rng, from, to, w = 1.2) {
  let pts = [new THREE.Vector3(...from), new THREE.Vector3(...to)], amp = pts[0].distanceTo(pts[1]) * .16;
  for (let k = 0; k < 6; k++) { const n = []; for (let i = 0; i < pts.length - 1; i++) { const m = pts[i].clone().lerp(pts[i + 1], .5); m.x += (rng() - .5) * amp; m.y += (rng() - .5) * amp * .4; n.push(pts[i], m); } n.push(pts[pts.length - 1]); pts = n; amp *= .54; }
  const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'centripetal', .1), 180, w, 4), mt = new THREE.MeshBasicMaterial({ color: 0, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const m = new THREE.Mesh(g, mt); S.scene.add(m); return { m, set(v) { m.visible = v > .01; mt.color.setRGB(7 * v, 9 * v, 14 * v); } };
}
// a strike: a hit, a gap, a stronger return, then a smooth fade. Two flashes and no more: over three in a
// second can cause a seizure, so keep a second strike at least a second away
export const strike = (t, t0) => { const d = t - t0; if (d < 0 || d > .9) return 0; return Math.max(d < .05 ? .7 : 0, d > .09 ? 1.25 * Math.exp(-(d - .09) * 6.5) : .12); };

// trailer lettering: wide capitals that drift apart very slowly
export function title(ctx, id, text, s = {}) {
  const el = document.createElement('div'); el.dataset.vsText = id; el.textContent = text;
  Object.assign(el.style, { position: 'absolute', left: '0', right: '0', textAlign: 'center', whiteSpace: 'nowrap', top: '72%', fontSize: '9rem', lineHeight: '1', letterSpacing: '.16em', textIndent: '.16em', color: '#f6efe2', opacity: '0', textShadow: '0 0 3rem rgba(0,0,0,.75), 0 0 .8rem rgba(0,0,0,.55)', ...s });
  ctx.overlay.appendChild(el);
  const base = parseFloat(s.letterSpacing ?? '.16');
  return (t, a, b, fin = .12, out = .15) => { const o = Math.min(clamp((t - a) / fin), clamp((b - t) / out)); el.style.opacity = o.toFixed(3); const g = clamp((t - a) / 4); el.style.transform = `scale(${(1 + .035 * g).toFixed(5)})`; };
}
export const handheld = (rng, amp = 1) => { const ph = Array.from({ length: 9 }, () => rng() * 6.283); return t => [0, 1, 2].map(k => amp * (Math.sin(t * 1.1 + ph[k]) + .5 * Math.sin(t * 2.3 + ph[k + 3]) + .22 * Math.sin(t * 4.7 + ph[k + 6]))); };
export const evs = (list, t, fps) => list.filter(e => e.t >= t - 1e-9 && e.t < t + 1 / fps - 1e-9).map(e => ({ id: e.id, sound: e.sound ?? true, dt: +(e.t - t).toFixed(6) }));

// the chip fields: every square is one chip, lit once the wave reaches it
export function chipfield(S, o = {}) {
  const u = { nz: S.nz, time: S.time, R: { value: 1 }, glow: { value: 1 }, hor: { value: new THREE.Color(...(o.horizon ?? [.09, .052, .030])) }, fogD: { value: o.fog ?? 2600 }, cell: { value: o.cell ?? 1 } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(14000, 14000), new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec3 wp; void main(){ vec4 p=modelMatrix*vec4(position,1.); wp=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
    fragmentShader: `varying vec3 wp; uniform float time,R,glow,fogD,cell; uniform vec3 hor; ${NOISE}
    float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
    float lamps(vec2 p,float c,float w){ vec2 g=p/c,id=floor(g),f=abs(fract(g)-.5); float e=w/c; vec2 a=clamp((.24-f)/max(e,1e-3)+.5,0.,1.); float b=h(id+c*1.7); return a.x*a.y*(.10+3.6*b*b*b*b); }
    void main(){ vec2 p=wp.xz/cell,w=max(fwidth(p),vec2(1e-4)); float r=length(wp.xz), mw=max(w.x,w.y);
      float lv=max(0.,log2(mw*3.)),l0=floor(lv),lk=smoothstep(.2,.8,lv-l0); float pts=mix(lamps(p,exp2(l0),mw),lamps(p,exp2(l0+1.),mw),lk);
      vec2 b=floor(p/vec2(16.,32.)); float bl=.15+1.7*pow(h(b),2.); bl=mix(bl,.75,smoothstep(8.,30.,mw));
      vec2 rd=abs(fract(p/vec2(128.,128.)+.5)-.5)*128.; float road=1.-smoothstep(2.2,2.2+mw,min(rd.x,rd.y)); float along=rd.x<rd.y?p.y:p.x; float run=pow(max(0.,.5+.5*sin(along*.045-time*6.*sign(along))),7.);
      float on=1.-smoothstep(R*.93-3.,R,r); float fr=exp(-pow((r-R*.96)/(R*.035+3.),2.))*step(r,R*1.1);
      vec3 wc=mix(vec3(1.,.36,.09),vec3(1.,.74,.42),h(b+3.)); wc=mix(wc,vec3(.62,.82,1.),step(.90,h(b+7.)));
      vec3 c=vec3(.006,.009,.013)+wc*pts*bl*on*(1.-road)*1.55*glow+vec3(1.,.72,.42)*road*on*(.07+1.4*run)*glow+vec3(1.,.9,.75)*fr*.8*(.15+pts);
      float d=length(wp-cameraPosition); c=mix(c,hor,1.-exp(-d*d/(fogD*fogD))); gl_FragColor=vec4(c,1.); }` }));
  m.rotation.x = -Math.PI / 2; S.scene.add(m); return { m, u };
}
// torn low cloud the lens flies through
export function wisps(S, rng, n, area, y, size, col) {
  const u = { nz: S.nz, col: { value: new THREE.Color(...col) }, k: { value: 1 }, time: S.time }, g = new THREE.Group();
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...u, s: { value: rng() * 90 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; vec4 c=modelViewMatrix*vec4(0.,0.,0.,1.); vec2 s=vec2(length(modelMatrix[0].xyz),length(modelMatrix[1].xyz)); c.xy+=position.xy*s; vUv=uv; gl_Position=projectionMatrix*c; }',
    fragmentShader: `varying vec2 vUv; uniform vec3 col; uniform float s,k,time; ${NOISE} void main(){ vec2 q=(vUv-.5)*2.; float f=fbm(vUv*vec2(3.4,2.2)+s+time*.05); float a=smoothstep(.36,.80,f)*pow(max(0.,1.-dot(q,q)),1.4); gl_FragColor=vec4(col*(.5+f),a*.62*k); }` }));
    m.position.set((rng() - .5) * area[0], y + (rng() - .5) * area[2], (rng() - .5) * area[1]); const z = size * (.6 + rng() * .9); m.scale.set(z * 2.1, z, 1); g.add(m); }
  S.scene.add(g); return { g, u };
}
