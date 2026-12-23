#!/usr/bin/env node
// Renders a scene JSON to JPEG frames and an MP4, frame by frame, in headless Chromium with software WebGL.
//   node render.mjs [--scene scene/shot.json] [--out out/shot.mp4] [--frames 0-107 | 10,60,61] [--stills out/frames] [--scale 1]
// Needs playwright (PLAYWRIGHT_PATH or a global install) and ffmpeg. No network, no GPU.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const sceneRel = arg('scene', 'scene/shot.json'), outFile = arg('out', null), stills = arg('stills', null), framesArg = arg('frames', null);
const quality = +arg('quality', 0.93);

const require = createRequire(import.meta.url);
let chromium;
for (const p of [process.env.PLAYWRIGHT_PATH, 'playwright', '/opt/npm-tools/node_modules/playwright'].filter(Boolean)) { try { ({ chromium } = require(p)); break; } catch {} }
if (!chromium) { console.error('playwright not found: set PLAYWRIGHT_PATH'); process.exit(2); }

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.otf': 'font/otf', '.ttf': 'font/ttf', '.jpg': 'image/jpeg' };
const server = http.createServer((req, res) => {
  const p = path.normalize(path.join(here, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  if (!p.startsWith(here) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-store' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const launch = { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--font-render-hinting=none', '--disable-lcd-text'] };
if (process.env.VS_CHROMIUM) launch.executablePath = process.env.VS_CHROMIUM;
else if (fs.existsSync('/usr/bin/google-chrome')) launch.executablePath = '/usr/bin/google-chrome';
const browser = await chromium.launch(launch);
const page = await browser.newPage({ viewport: { width: 540, height: 960 } });
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.error('[page]', m.text().slice(0, 600)); });
page.on('pageerror', (e) => console.error('[pageerror]', String(e).slice(0, 800)));
await page.goto(`http://127.0.0.1:${port}/index.html?norender=1&scene=${encodeURIComponent(sceneRel)}`);
await page.waitForFunction('window.VS_READY === true', null, { timeout: 120000 });
const info = await page.evaluate(() => ({ frames: VS.frames, fps: VS.fps, w: VS.width, h: VS.height, hdr: VS.hdr }));

let list = [];
if (!framesArg) list = Array.from({ length: info.frames }, (_, i) => i);
else for (const part of framesArg.split(',')) { const [a, b] = part.split('-').map(Number); for (let i = a; i <= (b ?? a); i++) list.push(i); }

let ff = null;
if (outFile) {
  fs.mkdirSync(path.dirname(path.resolve(outFile)), { recursive: true });
  ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(info.fps), '-c:v', 'mjpeg', '-i', '-',
    '-vf', 'zscale=min=170m:rin=full:m=709:r=limited,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-movflags', '+faststart', outFile], { stdio: ['pipe', 'inherit', 'inherit'] });
}
if (stills) fs.mkdirSync(stills, { recursive: true });

const lumas = [], times = [];
const t0 = Date.now();
for (const f of list) {
  const r = await page.evaluate(([f, q]) => {
    const a = performance.now();
    VS.renderFrame(f);
    const url = document.getElementById('c').toDataURL('image/jpeg', q);   // forces the frame to finish
    return { url, ms: performance.now() - a, luma: VS.meanLuma() };
  }, [f, quality]);
  const buf = Buffer.from(r.url.slice(r.url.indexOf(',') + 1), 'base64');
  if (ff && !ff.stdin.write(buf)) await new Promise((res) => ff.stdin.once('drain', res));
  if (stills) fs.writeFileSync(path.join(stills, `f${String(f).padStart(4, '0')}.jpg`), buf);
  lumas.push(r.luma); times.push(r.ms);
}
const wall = (Date.now() - t0) / 1000;
if (ff) { ff.stdin.end(); await new Promise((r) => ff.on('close', r)); }
await browser.close(); server.close();

// flash check: a flash is a pair of opposing changes in mean relative luminance of 0.1 or more
// where the darker state is below 0.8 (WCAG 2.3.1 general flash). Limit: 3 in any one second.
let flashes = [], dir = 0, ext = lumas[0];
for (let i = 1; i < lumas.length; i++) {
  const d = lumas[i] - ext;
  if (dir >= 0 && d <= -0.1 && Math.min(lumas[i], ext) < 0.8) { if (dir > 0) flashes.push(list[i]); dir = -1; ext = lumas[i]; }
  else if (dir <= 0 && d >= 0.1 && Math.min(lumas[i], ext) < 0.8) { if (dir < 0) flashes.push(list[i]); dir = 1; ext = lumas[i]; }
  else if ((dir > 0 && lumas[i] > ext) || (dir < 0 && lumas[i] < ext) || dir === 0 && false) ext = lumas[i];
}
let worst = 0;
for (const f of flashes) worst = Math.max(worst, flashes.filter((g) => g >= f && g < f + info.fps).length);
const sorted = [...times].sort((a, b) => a - b);
const report = { scene: sceneRel, frames: list.length, hdr: info.hdr, wallSeconds: +wall.toFixed(1), secondsPerFrame: +(wall / list.length).toFixed(3),
  renderMsMedian: +sorted[sorted.length >> 1].toFixed(0), renderMsMax: +sorted[sorted.length - 1].toFixed(0), flashFrames: flashes, maxFlashesPerSecond: worst,
  flashCheck: worst <= 3 ? 'ok' : 'TOO MANY', luma: lumas.map((l) => +l.toFixed(4)) };
if (outFile) fs.writeFileSync(outFile.replace(/\.mp4$/, '') + '.report.json', JSON.stringify(report));
console.log(JSON.stringify({ ...report, luma: undefined }));
if (worst > 3) process.exit(3);
