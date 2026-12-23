// GLSL (WebGL2 / GLSL ES 3.00) for the 2.5D engine. Written for software WebGL: few taps, low-res buffers.

export const HEAD = `precision highp float;
precision highp int;
`;

export const NOISE = `
float hash11(float p){ p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash21(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float vnoise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash21(i), hash21(i + vec2(1,0)), u.x), mix(hash21(i + vec2(0,1)), hash21(i + vec2(1,1)), u.x), u.y);
}
float fbm(vec2 p){
  float a = 0.5, s = 0.0;
  for (int i = 0; i < 4; i++){ s += a * vnoise(p); p = p * 2.03 + vec2(17.3, 9.1); a *= 0.5; }
  return s / 0.9375;
}
`;

// ---------------------------------------------------------------- layers (flat or mesh-deformed planes)
export const LAYER_VERT = HEAD + `
uniform mat4 modelViewMatrix, projectionMatrix;
in vec3 position; in vec2 uv; in float aShade;
out vec2 vUv; out float vShade;
void main(){ vUv = uv; vShade = aShade; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
`;

export const LAYER_FRAG = HEAD + `
uniform sampler2D map;
uniform int uMode;            // 0 colour, 1 silhouette mask, 2 light-ray source/occluder
uniform float uOpacity, uEmissive, uBlur, uFoldShade, uRaySource, uAdd;
uniform vec3 uTint, uRimColor, uWrapColor;
uniform vec2 uRimOff;         // uv offset towards the key light
uniform float uRim, uWrap;
in vec2 vUv; in float vShade;
out vec4 frag;
void main(){
  vec4 t = texture(map, vUv, uBlur);          // premultiplied, gamma
  float a = t.a * uOpacity;
  if (uMode == 1){ frag = vec4(a); return; }
  vec3 c = pow(t.rgb / max(t.a, 1e-4), vec3(2.2));
  if (uMode == 2){
    vec3 src = max(c - 0.35, 0.0) * 2.2 * uRaySource;
    frag = vec4(src * a, a); return;
  }
  c *= uTint * (1.0 + uFoldShade * vShade);
  if (uRim > 0.0){
    float e1 = texture(map, vUv + uRimOff, uBlur).a;
    float e2 = texture(map, vUv + uRimOff * 0.4, uBlur).a;
    float rim = clamp(t.a - e1, 0.0, 1.0) * 0.6 + clamp(t.a - e2, 0.0, 1.0) * 0.8;
    c += uRimColor * rim * uRim;
  }
  if (uWrap > 0.0){
    float soft = texture(map, vUv, 4.5).a;      // blurred coverage: low near any edge
    c += uWrapColor * uWrap * pow(clamp(1.0 - soft, 0.0, 1.0), 2.4);
  }
  c *= uEmissive;
  frag = vec4(c * a, a * (1.0 - uAdd));
}
`;

// ---------------------------------------------------------------- full-screen passes
export const FS_VERT = HEAD + `
in vec3 position; out vec2 vUv;
void main(){ vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

// 4x4 box downsample (4 bilinear taps) with optional bright-pass and firefly weighting
export const DOWN_FRAG = HEAD + `
uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uThreshold, uKnee, uKaris;
in vec2 vUv; out vec4 frag;
vec3 pre(vec3 c){
  if (uThreshold <= 0.0) return c;
  float l = max(c.r, max(c.g, c.b));
  float k = clamp((l - uThreshold + uKnee) / (2.0 * uKnee + 1e-4), 0.0, 1.0);
  float w = max(l - uThreshold, k * k * uKnee) / max(l, 1e-4);
  return c * w;
}
void main(){
  vec4 acc = vec4(0.0);
  for (int i = 0; i < 4; i++){
    vec2 o = vec2(i == 0 || i == 2 ? -1.0 : 1.0, i < 2 ? -1.0 : 1.0) * uTexel;
    vec3 c = pre(texture(tSrc, vUv + o).rgb);
    float w = uKaris > 0.0 ? 1.0 / (1.0 + max(c.r, max(c.g, c.b))) : 1.0;
    acc += vec4(c * w, w);
  }
  frag = vec4(acc.rgb / acc.a, 1.0);
}
`;

// separable 9-tap gaussian done with 5 bilinear taps
export const BLUR_FRAG = HEAD + `
uniform sampler2D tSrc; uniform vec2 uDir;
in vec2 vUv; out vec4 frag;
void main(){
  vec4 c = texture(tSrc, vUv) * 0.2270270270;
  c += (texture(tSrc, vUv + uDir * 1.3846153846) + texture(tSrc, vUv - uDir * 1.3846153846)) * 0.3162162162;
  c += (texture(tSrc, vUv + uDir * 3.2307692308) + texture(tSrc, vUv - uDir * 3.2307692308)) * 0.0702702703;
  frag = c;
}
`;

// radial blur towards the light: run twice with a shrinking step = 64 effective samples
export const RAYS_FRAG = HEAD + `
uniform sampler2D tSrc; uniform vec2 uLight; uniform float uStep, uDecay;
in vec2 vUv; out vec4 frag;
void main(){
  vec2 d = (uLight - vUv) * uStep;
  vec3 acc = vec3(0.0); float w = 1.0, tot = 0.0; vec2 p = vUv;
  for (int i = 0; i < 8; i++){ acc += texture(tSrc, p).rgb * w; tot += w; w *= uDecay; p += d; }
  frag = vec4(acc / tot, 1.0);
}
`;

// aura: flame noise wrapped around the blurred silhouette of the figure layers
export const AURA_FRAG = HEAD + NOISE + `
uniform sampler2D tMask;       // wide-blurred silhouette
uniform float uTime, uIntensity, uRise, uScale, uSpread, uAspect, uPulse;
uniform vec3 uC0, uC1, uC2;
in vec2 vUv; out vec4 frag;
void main(){
  vec2 p = vec2(vUv.x * uAspect, vUv.y) * uScale;
  float t = uTime * uRise;
  float reach = uIntensity * (0.86 + 0.14 * uPulse);
  // slow warp, then tongues: noise stretched upward and scrolling up fast
  vec2 w = vec2(vnoise(p * 1.4 + vec2(0.0, -t * 1.1)), vnoise(p * 1.4 + vec2(7.3, -t * 1.1 + 2.0))) - 0.5;
  float n = fbm(vec2(p.x * 2.4, p.y * 0.85) + w * 1.1 + vec2(0.0, -t * 2.3));
  float n2 = vnoise(vec2(p.x * 6.5, p.y * 2.1) + w * 1.8 + vec2(3.1, -t * 3.6));
  // sample the silhouette below the pixel so flames stand above the shape; taller where the noise is high
  float lift = uSpread * (0.15 + 1.35 * n) * (0.4 + 0.6 * reach);
  vec2 wob = vec2(w.x * uSpread * 0.7 / uAspect, 0.0);
  float mNear = texture(tMask, vUv + wob * 0.5 - vec2(0.0, lift * 0.22)).r;   // rim that hugs the body
  float mFar = texture(tMask, vUv + wob - vec2(0.0, lift)).r;                 // tongues standing above it
  float m0 = texture(tMask, vUv).r;
  float outside = smoothstep(0.8, 0.5, m0);                                  // nothing deep inside the figure
  float on = smoothstep(0.02, 0.2, reach);
  float tongues = smoothstep(0.5 - 0.3 * reach, 0.62, mFar + (n - 0.5) * 0.45);
  float rim = smoothstep(0.3, 0.55, mNear + (n2 - 0.5) * 0.25);
  // streaks inside the flame so it reads as licks, not as a flat halo; fade towards the tips
  float lick = 0.25 + 0.75 * smoothstep(0.25, 0.85, n2) ;
  float tip = smoothstep(0.0, 0.45, mFar);
  float v = (tongues * lick * (0.35 + 0.45 * tip) + rim * 0.55) * outside * on * (0.55 + 0.45 * reach);
  v = mix(v, floor(v * 4.0 + 0.5) / 4.0, 0.25);                                // slight cel banding
  vec3 c = mix(uC0, uC1, smoothstep(0.1, 0.55, v));
  c = mix(c, uC2, smoothstep(0.62, 1.05, v));
  vec3 outc = c * v * 1.25 + uC0 * smoothstep(0.0, 0.6, m0) * outside * 0.3 * reach;
  frag = vec4(outc, v);
}
`;

export const AURA_DRAW_FRAG = HEAD + `
uniform sampler2D tAura; uniform float uGain;
in vec2 vUv; out vec4 frag;
void main(){ vec4 a = texture(tAura, vUv); frag = vec4(a.rgb * uGain, 0.0); }
`;

// ---------------------------------------------------------------- sparks: closed-form motion, streak = motion blur
export const SPARK_VERT = HEAD + `
uniform mat4 viewMatrix, projectionMatrix;
uniform float uTime, uT0, uT1, uStream, uBurstDur, uShutter, uGravity, uDrag, uSize, uFocal, uTurb;
uniform vec2 uLife, uSpeed, uRes;
uniform vec3 uOrigin, uArea, uWind;
uniform float uAngle, uSpreadAng;
in vec2 corner; in vec4 aSeed;
out vec2 vQ; out float vFade; out float vHeat; out float vLen;
vec3 posAt(float age, vec3 o, vec3 v0){
  float k = max(uDrag, 1e-3);
  float e = (1.0 - exp(-k * age)) / k;
  vec3 p = o + v0 * e + uWind * age;
  p.y -= uGravity * age * age * 0.5;
  p.x += sin(age * (5.0 + 7.0 * aSeed.x) + aSeed.y * 40.0) * uTurb * age;
  p.y += cos(age * (4.0 + 6.0 * aSeed.z) + aSeed.w * 31.0) * uTurb * 0.6 * age;
  return p;
}
void main(){
  float life = mix(uLife.x, uLife.y, aSeed.x);
  float age;
  bool alive;
  if (uStream > 0.5){
    age = mod(uTime - uT0 + aSeed.y * life, life);
    float born = uTime - age;
    alive = born >= uT0 && born <= uT1;
  } else {
    age = uTime - (uT0 + aSeed.y * aSeed.y * uBurstDur);
    alive = age >= 0.0 && age <= life;
  }
  float ang = uAngle + (aSeed.z - 0.5) * uSpreadAng;
  float sp = mix(uSpeed.x, uSpeed.y, aSeed.w * aSeed.w);
  vec3 v0 = vec3(cos(ang), sin(ang), (fract(aSeed.x * 91.7) - 0.5) * 0.9) * sp;
  vec3 o = uOrigin + (vec3(fract(aSeed.y * 57.3), fract(aSeed.z * 73.1), fract(aSeed.w * 39.7)) - 0.5) * uArea;
  vec4 c1 = projectionMatrix * viewMatrix * vec4(posAt(age, o, v0), 1.0);
  vec4 c0 = projectionMatrix * viewMatrix * vec4(posAt(max(age - uShutter, 0.0), o, v0), 1.0);
  vec2 s1 = c1.xy / c1.w * 0.5 * uRes, s0 = c0.xy / c0.w * 0.5 * uRes;   // pixels
  float wpx = uSize * (0.45 + 0.9 * fract(aSeed.w * 13.3)) * uFocal / c1.w;
  vec2 d = s1 - s0; float len = length(d);
  vec2 dir = len > 1e-3 ? d / len : vec2(1.0, 0.0);
  vec2 nrm = vec2(-dir.y, dir.x);
  vec2 ppx = mix(s0 - dir * wpx, s1 + dir * wpx, corner.x) + nrm * wpx * corner.y;
  float k = age / life;
  vFade = alive ? smoothstep(0.0, 0.06, k) * pow(1.0 - k, 1.5) : 0.0;
  vFade *= 0.7 + 0.3 * sin(uTime * 40.0 * (0.5 + aSeed.x) + aSeed.z * 50.0);
  vFade *= pow(clamp((2.0 * wpx) / (len + 2.0 * wpx), 0.0, 1.0), 0.45);   // longer streak, less light per pixel
  vHeat = 1.0 - k;
  vLen = len / max(wpx, 1e-3);
  vQ = vec2(mix(-1.0, vLen + 1.0, corner.x), corner.y);
  gl_Position = alive ? vec4(ppx / (0.5 * uRes), 0.0, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}
`;

export const SPARK_FRAG = HEAD + `
uniform vec3 uColor, uColorHot; uniform float uGain;
in vec2 vQ; in float vFade; in float vHeat; in float vLen;
out vec4 frag;
void main(){
  float dx = vQ.x < 0.0 ? -vQ.x : max(vQ.x - vLen, 0.0);       // capsule around the path travelled during the shutter
  float d = clamp(1.0 - sqrt(dx * dx + vQ.y * vQ.y), 0.0, 1.0);
  float tail = mix(0.25, 1.0, clamp(vQ.x / max(vLen, 1e-3), 0.0, 1.0));
  float a = d * d * (3.0 - 2.0 * d) * tail * vFade;
  vec3 c = mix(uColor, uColorHot, vHeat * vHeat);
  frag = vec4(c * a * uGain, 0.0);
}
`;

// ---------------------------------------------------------------- kinetic lettering (screen-space glyph quads)
export const GLYPH_VERT = HEAD + `
uniform vec2 uRes; uniform vec4 uRect;   // centre x,y and size w,h in frame pixels
uniform vec2 uRot;                        // cos, sin
uniform vec2 uSkew;
in vec3 position; out vec2 vUv; out vec2 vFrame;
void main(){
  vUv = position.xy * 0.5 + 0.5;
  vec2 l = position.xy * 0.5 * uRect.zw;
  l.x += uSkew.x * l.y;
  vec2 p = uRect.xy + vec2(l.x * uRot.x - l.y * uRot.y, l.x * uRot.y + l.y * uRot.x);
  vFrame = p;
  gl_Position = vec4(p.x / uRes.x * 2.0 - 1.0, 1.0 - p.y / uRes.y * 2.0, 0.0, 1.0);
}
`;

export const GLYPH_FRAG = HEAD + `
uniform sampler2D map; uniform float uAlpha, uGain, uSweepX, uSweepW, uSweepGain;
uniform vec3 uFillTop, uFillBot, uStroke;
in vec2 vUv; in vec2 vFrame; out vec4 frag;
void main(){
  vec4 t = texture(map, vec2(vUv.x, 1.0 - vUv.y));
  float fill = t.r, stroke = t.g, shadow = t.b;
  vec3 c = mix(uFillBot, uFillTop, smoothstep(0.2, 0.8, 1.0 - vUv.y)) * uGain;
  float sw = exp(-pow((vFrame.x + (vFrame.y * 0.35) - uSweepX) / uSweepW, 2.0));
  c += vec3(1.0, 0.97, 0.9) * sw * uSweepGain;
  float a = max(max(fill, stroke), shadow * 0.55);
  vec3 col = mix(vec3(0.0), uStroke, stroke);
  col = mix(col, c, fill);
  frag = vec4(col * a * uAlpha, a * uAlpha);
}
`;

// ---------------------------------------------------------------- final composite
export const COMPOSITE_FRAG = HEAD + NOISE + `
uniform sampler2D tScene, tB1, tB2, tB3, tB4, tRays, tMask;
uniform vec2 uRes, uCenter, uLight;
uniform float uFrame, uTime, uAspect;
uniform float uBloom, uRays, uChroma, uChromaImpact, uBarrel;
uniform float uShockR, uShockW, uShockAmp;
uniform float uLines, uLineCount, uLineSeed, uFlash, uImpactFrame, uImpactInvert;
uniform float uVignette, uGrain, uExposure, uSaturation, uContrast;
uniform vec3 uRaysColor, uFlashColor, uShadowTint, uHighTint, uLineColor;
in vec2 vUv; out vec4 frag;

vec3 shoulder(vec3 x){ const float a = 0.62; vec3 h = a + (1.0 - a) * tanh((x - a) / (1.0 - a)); return mix(x, h, step(a, x)); }

void main(){
  vec2 uv = vUv;
  vec2 cc = uv - 0.5;
  uv = 0.5 + cc * (1.0 + uBarrel * (dot(cc, cc) - 0.5));
  // shockwave ring: push the image outward around the ring
  vec2 dc = (uv - uCenter) * vec2(uAspect, 1.0);
  float r = length(dc);
  vec2 rdir = r > 1e-4 ? dc / r : vec2(0.0);
  float ring = exp(-pow((r - uShockR) / max(uShockW, 1e-3), 2.0)) * uShockAmp;
  uv -= rdir * ring * vec2(1.0 / uAspect, 1.0);

  // chromatic edge: grows with distance from the centre, plus an even split on impact
  vec2 cdir = uv - uCenter;
  vec2 off = cdir * (uChroma * dot(cdir, cdir) * 4.0 + uChromaImpact * (0.35 + 1.3 * length(cdir))) + rdir * ring * 0.35 * vec2(1.0 / uAspect, 1.0);
  vec3 col;
  if (uChroma + uChromaImpact + uShockAmp > 1e-5){
    col.r = texture(tScene, uv + off).r;
    col.g = texture(tScene, uv).g;
    col.b = texture(tScene, uv - off).b;
  } else {
    col = texture(tScene, uv).rgb;
  }
  vec3 bloom = texture(tB1, uv).rgb * 0.34 + texture(tB2, uv).rgb * 0.30 + texture(tB3, uv).rgb * 0.22 + texture(tB4, uv).rgb * 0.26;
  col += bloom * uBloom;
  // light rays, with slow streak shimmer around the light
  vec2 ld = (uv - uLight) * vec2(uAspect, 1.0);
  float lang = atan(ld.y, ld.x);
  float shimmer = 0.72 + 0.28 * vnoise(vec2(lang * 9.0, uTime * 0.35)) + 0.18 * vnoise(vec2(lang * 31.0 + 4.0, uTime * 0.6));
  col += texture(tRays, uv).rgb * uRaysColor * uRays * shimmer;
  col += ring * 0.9 * vec3(0.6, 0.85, 1.0);

  // speed lines, redrawn on twos like inked lines
  float lineAmt = 0.0, lineSign = 1.0;
  if (uLines > 0.001){
    float ang = atan(dc.y, dc.x);
    float seg = (ang + 3.14159265) / 6.2831853 * uLineCount;
    float id = floor(seg), f = fract(seg);
    float r1 = hash11(id * 1.37 + uLineSeed * 19.19), r2 = hash11(id * 3.11 + uLineSeed * 7.7 + 4.0), r3 = hash11(id * 5.71 + uLineSeed * 3.3 + 9.0);
    float keep = step(0.3, r1);
    float halfw = mix(0.1, 0.5, r2 * r2);
    float inner = mix(0.36, 0.78, r3) - 0.22 * uLines;
    float taper = smoothstep(inner, inner + 0.5, r);          // thin at the tip, wide at the edge
    float wdt = halfw * taper;
    lineAmt = keep * smoothstep(wdt, wdt * 0.55, abs(f - 0.5)) * smoothstep(inner, inner + 0.06, r) * uLines;
    lineSign = step(0.3, r3 + r1 * 0.2);
  }

  col *= uExposure;
  col += uFlashColor * uFlash;
  vec3 ldr = shoulder(max(col, 0.0));
  // grade: split tone, saturation, contrast
  float l = dot(ldr, vec3(0.2126, 0.7152, 0.0722));
  ldr = mix(vec3(l), ldr, uSaturation);
  ldr *= mix(uShadowTint, uHighTint, smoothstep(0.0, 0.75, l));
  ldr = clamp((ldr - 0.5) * uContrast + 0.5, 0.0, 1.0);
  ldr = pow(ldr, vec3(1.0 / 2.2));

  // impact frame: hard two-tone ink version of the picture (figure as a paper cut-out, the rest black)
  if (uImpactFrame > 0.001){
    float m = texture(tMask, uv).r;
    float fig = smoothstep(0.35, 0.65, m);
    vec3 sc = pow(shoulder(max(texture(tScene, uv).rgb, 0.0)), vec3(1.0 / 2.2));
    float lg = dot(sc, vec3(0.299, 0.587, 0.114));
    float detail = smoothstep(0.17, 0.23, lg);                 // inside the figure: light areas stay paper, dark become ink
    float hot = smoothstep(0.8, 0.9, lg);                      // outside: only light sources survive
    float v = mix(hot, detail, fig);
    float edge = smoothstep(0.15, 0.35, m) * (1.0 - smoothstep(0.5, 0.7, m));
    v = max(v, edge);
    v = mix(v, 1.0 - v, uImpactInvert);
    vec3 two = mix(vec3(0.012, 0.01, 0.035), vec3(0.97, 0.985, 1.0), v);
    ldr = mix(ldr, two, uImpactFrame);
  }
  ldr = mix(ldr, mix(vec3(0.02, 0.02, 0.06), uLineColor, lineSign), lineAmt);

  float vig = smoothstep(0.35, 1.05, length(cc * vec2(1.0, 0.82)) * 1.25);
  ldr *= 1.0 - uVignette * vig;
  float g = hash21(gl_FragCoord.xy + vec2(uFrame * 37.0, uFrame * 91.0)) - 0.5;
  ldr += g * uGrain * (1.0 - 0.5 * l);
  frag = vec4(clamp(ldr, 0.0, 1.0), 1.0);
}
`;
