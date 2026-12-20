// Render a V40-style scene to video, frame by frame, without the V40 studio.
//
// Usage: node render_scene.mjs job.json
//
// A stand-in for V40's studio/renderer.mjs (on PR #32) so the Lottie proof runs on main. It keeps
// the same scene contract: the page's clock and random numbers are replaced before the scene
// loads, setup(ctx) runs once, then render(t, frame) is called for frames 0, 1, 2 … in order,
// the viewport is captured as PNG and FFmpeg encodes it. Telemetry is one JSON line per frame.
// When ../V40 exists the tests use V40's own renderer instead.
//
// job: {root, routes: {"/prefix/": dir}, scene, params, width, height, fps, frames, out, telemetry}
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const TYPES = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
                '.css': 'text/css', '.html': 'text/html', '.ttf': 'font/ttf', '.png': 'image/png', '.svg': 'image/svg+xml' };

function resolveUrl(job, pathname) {
  const routes = Object.entries(job.routes || {}).sort((a, b) => b[0].length - a[0].length);
  let base = path.resolve(job.root), rest = pathname.slice(1);
  for (const [prefix, dir] of routes) {
    if (pathname.startsWith(prefix)) { base = path.resolve(job.root, dir); rest = pathname.slice(prefix.length); break; }
  }
  const file = path.resolve(base, decodeURIComponent(rest));
  if (file !== base && !file.startsWith(base + path.sep)) throw new Error(`path escapes its route: ${pathname}`);
  return file;
}

const literal = v => `JSON.parse(${JSON.stringify(JSON.stringify(v)).replace(/</g, '\\u003c')})`;

function shell(job) {
  const ctx = { width: job.width, height: job.height, fps: job.fps, scale: 1 };
  return `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#000}
#stage,#overlay{position:absolute;inset:0}</style></head>
<body><div id="stage"></div><div id="overlay"></div>
<script type="module">
const params = ${literal(job.params || {})};
// the seeded generator and the virtual clock first, as in V40's library/vs.js
let a = (params.seed ?? 1) >>> 0;
const rng = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const clock = { now: 0 };
Math.random = rng; Date.now = () => clock.now; performance.now = () => clock.now;
import('/${job.scene}').then(async m => {
  const api = await m.default.setup({ ...${literal(ctx)}, params, rng,
    stage: document.getElementById('stage'), overlay: document.getElementById('overlay') });
  await document.fonts.ready;
  window.VS = { seek(frame, t) { clock.now = t * 1000; return { frame, t: +t.toFixed(6), ...(api.render(t, frame) || {}) }; } };
  window.VS_READY = true;
}).catch(e => { window.VS_ERROR = String((e && e.stack) || e); });
</script></body></html>`;
}

async function main() {
  const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const { chromium } = createRequire(import.meta.url)('playwright');
  const launch = { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--font-render-hinting=none'] };
  if (process.env.VS_CHROMIUM) launch.executablePath = process.env.VS_CHROMIUM;
  const browser = await chromium.launch(launch);
  const errors = [];
  try {
    const page = await browser.newPage({ viewport: { width: job.width, height: job.height }, deviceScaleFactor: 1 });
    page.on('pageerror', e => errors.push(String(e.stack || e)));
    await page.route('http://vs.local/**', async route => {
      const url = new URL(route.request().url());
      if (url.pathname === '/__shell.html') return route.fulfill({ body: shell(job), contentType: 'text/html' });
      try {
        const file = resolveUrl(job, url.pathname);
        await route.fulfill({ body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
      } catch (e) { errors.push(`missing ${url.pathname}: ${e.message}`); await route.fulfill({ status: 404, body: '' }); }
    });
    await page.goto('http://vs.local/__shell.html');
    await page.waitForFunction('window.VS_READY === true || typeof window.VS_ERROR === "string"', null, { timeout: 120000 });
    const err = await page.evaluate('window.VS_ERROR || null');
    if (err || errors.length) throw new Error(`scene setup failed: ${err || errors.join('\n')}`);
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(job.fps), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', job.preset || 'medium', '-crf', String(job.crf ?? 12), '-pix_fmt', 'yuv420p',
      '-r', String(job.fps), job.out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const done = new Promise((ok, bad) => ff.on('close', c => (c === 0 ? ok() : bad(new Error(`ffmpeg exited with ${c}`)))));
    const tel = fs.openSync(job.telemetry, 'w');
    for (let frame = 0; frame < job.frames; frame++) {
      const rec = await page.evaluate(([f, t]) => window.VS.seek(f, t), [frame, frame / job.fps]);
      if (errors.length) throw new Error(`frame ${frame}: ${errors.join('\n')}`);
      fs.writeSync(tel, JSON.stringify(rec) + '\n');
      const png = await page.screenshot({ type: 'png' });
      if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
    }
    fs.closeSync(tel);
    ff.stdin.end();
    await done;
  } finally {
    await browser.close();
  }
}

main().catch(e => { console.error(String(e.stack || e)); process.exit(1); });
