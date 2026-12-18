// Render one shot of a code-first scene to video, frame by frame, with telemetry.
//
// Usage: node studio/renderer.mjs job.json
//
// The scene is an ES module whose default export has setup(ctx) -> {render(t) -> telemetry}.
// Time is virtual: the page never advances a clock of its own. A render starts a fresh page
// and draws frames in order from start_frame (the studio always uses 0), so frame N is the same
// image on every run on one machine; the shot key does not cover the machine, and a render made
// on another could differ slightly (EVALUATION.md, Honest limits). It is not a function of N alone: random draws and scene state carry over
// from frame to frame, so a render that starts later need not reproduce it. Each frame: VS.seek(t) renders, then the viewport is captured as PNG
// and piped into FFmpeg. Per-frame telemetry (camera, bodies, events, overlay boxes) is
// written as JSON lines for the physics and continuity checks.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';


const TYPES = {
  '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.html': 'text/html',
  '.json': 'application/json', '.ttf': 'font/ttf', '.otf': 'font/otf', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.svg': 'image/svg+xml',
};

export function resolveUrl(job, pathname) {
  // Longest matching route prefix wins; everything else is relative to the V40 root.
  const routes = Object.entries(job.routes || {}).sort((a, b) => b[0].length - a[0].length);
  let base = job.root, rest = pathname.slice(1);
  for (const [prefix, dir] of routes) {
    if (pathname.startsWith(prefix)) { base = path.resolve(job.root, dir); rest = pathname.slice(prefix.length); break; }
  }
  const file = path.resolve(base, decodeURIComponent(rest));
  if (file !== base && !file.startsWith(base + path.sep)) throw new Error(`path escapes its route: ${pathname}`);
  return file;
}

// A value as the page's script reads it: JSON in a string the page parses. Written as an object
// literal, a key "__proto__" set the object's prototype, so the scene did not see it, and a
// string holding "</script>" ended the page's script, so the scene never started (GPT's review
// R18-F2). JSON.parse keeps every key as the object's own, and "<" is written as \u003c, which
// HTML does not read and JavaScript reads as "<".
export function literal(v) {
  return `JSON.parse(${JSON.stringify(JSON.stringify(v)).replace(/</g, '\\u003c')})`;
}

// The scene's address on the page's server, as a string the page parses: its path was written
// into the script as it was, so a scene file named director's-cut.js ended the string and the
// page's script did not run (GPT's review R19-F4). Each part of the path is URL-encoded, so a
// name with # or ? or % is not read as the address's fragment, query or an escape; resolveUrl
// decodes it again.
export function sceneUrl(scene) {
  return '/' + String(scene).split('/').map(encodeURIComponent).join('/');
}

export function shell(job) {
  const ctx = { width: job.width, height: job.height, fps: job.fps, scale: job.scale ?? 1 };
  return `<!doctype html><html><head><meta charset="utf-8">
<script type="importmap">{"imports":{"three":"/three/three.module.js","three/addons/":"/three-addons/"}}</script>
<link rel="stylesheet" href="/library/base.css"></head>
<body><div id="stage"></div><div id="overlay"></div>
<script type="module">
import { install, mount } from '/library/vs.js';
// the seeded clock and generator first, then the scene: its modules may draw as they load
const params = ${literal(job.params || {})};
const clock = install(params);
import(${literal(sceneUrl(job.scene))})
  .then(m => mount(m.default, params, ${literal(ctx)}, clock))
  .catch(e => { window.VS_ERROR = String((e && e.stack) || e); });
</script></body></html>`;
}

function encoder(job) {
  const args = ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(job.fps), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', job.preset || 'medium', '-crf', String(job.crf ?? 12), '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-r', String(job.fps), job.out];
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  const enc = { ff, error: null };
  enc.done = new Promise((resolve, reject) => {
    ff.on('error', reject);
    ff.on('close', code => (code === 0 ? resolve() : reject(new Error(`ffmpeg exited with ${code}`))));
  });
  // FFmpeg can fail between frames, before anything awaits it: note the failure at once (an
  // unhandled rejection or pipe error would end the process before the browser is closed),
  // and let the next frame report it.
  enc.done.catch(e => { enc.error = enc.error || e; });
  ff.stdin.on('error', e => { enc.error = enc.error || new Error(`ffmpeg stopped reading frames: ${e.message}`); });
  return enc;
}

// A page call that does not return in ms fails the render. A scene stuck in a loop blocks the
// page, and without a limit the render, and every cut after it, would wait for ever.
function within(ms, what, p) {
  let timer;
  const late = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error(`${what} took longer than ${ms / 1000} s`)), ms); });
  return Promise.race([p, late]).finally(() => clearTimeout(timer));
}

async function write(enc, buf) {
  if (enc.error) throw enc.error;
  // a dead FFmpeg never drains, so wait for whichever comes first
  if (!enc.ff.stdin.write(buf)) await Promise.race([new Promise(r => enc.ff.stdin.once('drain', r)), enc.done]);
  if (enc.error) throw enc.error;
}

async function main() {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  // The studio runs a copy of this file, the bytes its cache key hashed; Playwright is found
  // from where the renderer lives (job.resolve_from), as when it runs in place.
  const { chromium } = createRequire(job.resolve_from || import.meta.url)('playwright');
  const launch = { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--font-render-hinting=none'] };
  if (process.env.VS_CHROMIUM) launch.executablePath = process.env.VS_CHROMIUM;
  const browser = await chromium.launch(launch);
  const errors = [];
  let enc = null;
  try {
    const page = await browser.newPage({ viewport: { width: job.width, height: job.height }, deviceScaleFactor: 1 });
    page.on('pageerror', e => errors.push(String(e.stack || e)));
    page.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    await page.route('http://vs.local/**', async route => {
      const url = new URL(route.request().url());
      if (url.pathname === '/__shell.html') return route.fulfill({ body: shell(job), contentType: 'text/html' });
      try {
        const file = resolveUrl(job, url.pathname);
        await route.fulfill({ body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
      } catch (e) {
        errors.push(`missing ${url.pathname}: ${e.message}`);
        await route.fulfill({ status: 404, body: '' });
      }
    });
    await page.goto('http://vs.local/__shell.html');
    // A module that fails to load or parse never reaches mount(), so poll for page errors
    // as well as for readiness instead of waiting out the whole timeout.
    const deadline = Date.now() + 120000;
    const ready = 'window.VS_READY === true || typeof window.VS_ERROR === "string"';
    while (!(await within(Math.max(1000, deadline - Date.now()), 'scene setup', page.evaluate(ready)))) {
      if (errors.length) throw new Error(`scene failed to load:\n${errors.join('\n')}`);
      if (Date.now() > deadline) throw new Error('scene setup timed out after 120 s');
      await new Promise(r => setTimeout(r, 100));
    }
    const setupError = await page.evaluate('window.VS_ERROR || null');
    if (setupError) throw new Error(`scene setup failed: ${setupError}`);
    if (errors.length) throw new Error(errors.join('\n'));

    enc = encoder(job);
    const tel = fs.openSync(job.telemetry, 'w');
    const start = job.start_frame || 0;
    const frameMs = (job.frame_timeout_s ?? 60) * 1000;
    for (let i = 0; i < job.frames; i++) {
      const frame = start + i;
      const t = frame / job.fps;
      const record = await within(frameMs, `frame ${frame}`, page.evaluate(([f, tt]) => window.VS.seek(f, tt), [frame, t]));
      if (errors.length) throw new Error(`frame ${frame}: ${errors.join('\n')}`);
      fs.writeSync(tel, JSON.stringify(record) + '\n');
      await write(enc, await page.screenshot({ type: 'png', timeout: frameMs }));
    }
    fs.closeSync(tel);
    enc.ff.stdin.end();
    await enc.done;
  } catch (e) {
    // FFmpeg is killed here, so its exit is expected; report the cause, not the kill
    if (enc) { enc.ff.stdin.destroy(); enc.ff.kill('SIGKILL'); }
    throw e;
  } finally {
    await browser.close();
  }
}

// run as a program (node renderer.mjs job.json); imported, as the tests do, it only defines
function invoked() {
  try {
    return Boolean(process.argv[1]) && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url));
  } catch {
    return false;
  }
}
if (invoked()) main().catch(e => { console.error(String(e.stack || e)); process.exit(1); });
