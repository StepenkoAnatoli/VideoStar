// Runtime contract between a scene module and the renderer.
//
// A scene's default export is {setup(ctx) -> {render(t, frame) -> telemetry}}. install() replaces
// Math.random, Date.now and performance.now with deterministic versions driven by the virtual
// clock, so a scene cannot depend on wall time or unseeded randomness by accident. The renderer
// installs them before it imports the scene, so code a scene's modules run as they load is
// covered too; mount() then sets the scene up. The draws and any state the scene keeps carry
// over between seeks: frame N repeats on a run that seeks the same frames in the same order,
// not on a seek to frame N alone.
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const FONTS = ['700 10px "Space Grotesk"', '700 10px "Fraunces"'];

function opacityOf(el) {
  let o = 1;
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const s = getComputedStyle(e);
    if (s.display === 'none' || s.visibility === 'hidden') return 0;
    o *= parseFloat(s.opacity);
  }
  return o;
}

// Every element marked data-vs-text is reported each frame, so the checks can see where
// text sits, whether it is visible, what it says and how it is styled. The box is the text's
// own extent, not its element's: a long word that cannot wrap runs out of its box, and the
// element's box stayed inside the margins while the Holdshort URL reached the frame's edge.
// The extent is the union of the text nodes' own boxes, so a block child (which a range over
// the element would count whole) adds only its words.
function textRect(el) {
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    if (!n.textContent.trim()) continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    for (const q of range.getClientRects()) {
      if (!q.width && !q.height) continue;
      l = Math.min(l, q.left); t = Math.min(t, q.top); r = Math.max(r, q.right); b = Math.max(b, q.bottom);
    }
  }
  return l < Infinity ? { left: l, top: t, width: r - l, height: b - t } : el.getBoundingClientRect();
}

export function overlayBoxes() {
  const W = innerWidth, H = innerHeight;
  return [...document.querySelectorAll('[data-vs-text]')].map(el => {
    const r = textRect(el);
    const s = getComputedStyle(el);
    return {
      id: el.dataset.vsText, text: el.textContent.trim(),
      x: r.left / W, y: r.top / H, w: r.width / W, h: r.height / H,
      opacity: +opacityOf(el).toFixed(3),
      font_px: parseFloat(s.fontSize), stroke_px: parseFloat(s.webkitTextStrokeWidth || '0') || 0,
    };
  });
}

// Text drawn in the 3D scene, such as a label on a textured plane, reported like HTML text so
// the same safe-area and type-size checks apply to it. corners: the plane's four corners in
// world space; glyph: the font size as a fraction of the plane's height on its texture.
// A label with a corner behind the camera, or outside its near and far planes, cannot be read
// and projects to a meaningless box, so it is reported with opacity 0 and the checks skip it.
// world: true tells the checks that the camera moves this text, not only the scene.
export function worldTextBox({ id, text, corners, camera, glyph = 1, opacity = 1 }) {
  const xs = [], ys = [];
  let seen = true;
  for (const c of corners) {
    const p = c.clone().project(camera);
    if (!(p.z >= -1 && p.z <= 1)) seen = false;
    xs.push((p.x + 1) / 2); ys.push((1 - p.y) / 2);
  }
  const x = Math.min(...xs), y = Math.min(...ys), h = Math.max(...ys) - y;
  return { id, text, x, y, w: Math.max(...xs) - x, h, opacity: seen ? opacity : 0,
           font_px: h * glyph * innerHeight, stroke_px: 0, world: true };
}

export function install(params) {
  const clock = { now: 0, rng: mulberry32(params.seed ?? 1) };
  Math.random = clock.rng;
  Date.now = () => clock.now;
  performance.now = () => clock.now;
  return clock;
}

export async function mount(scene, params, ctx, clock = install(params)) {
  const rng = clock.rng;
  await Promise.all(FONTS.map(f => document.fonts.load(f)));
  const api = await scene.setup({
    ...ctx, params, rng,
    stage: document.getElementById('stage'),
    overlay: document.getElementById('overlay'),
  });
  await document.fonts.ready;
  window.VS = {
    seek(frame, t) {
      clock.now = t * 1000;
      const { world_text = [], ...tel } = api.render(t, frame) || {};
      return { frame, t: +t.toFixed(6), ...tel, overlay: [...overlayBoxes(), ...world_text] };
    },
  };
  window.VS_READY = true;
}
