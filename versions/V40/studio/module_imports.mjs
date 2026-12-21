// The imports of each module, as engines read them. Static imports and re-exports are read by V8
// itself, the engine Chromium runs, so the key and the snapshot follow the imports the page loads.
// Hand-written readers took x++ / 2 for the start of a regular expression and missed the import
// after it, and missed `import from from './helper.js'` (GPT's review R24-F1 and R24-F2).
//
// Dynamic imports, import('./x.js'), are not ones V8 lists before a module runs, so they are read
// by acorn, the JavaScript parser Node itself ships (its REPL uses it; it is reached through
// --expose-internals, so no package is installed for it): a hand-written walk of the tokens took
// /import('\u{110000}')/ in a regular expression for an import, and failed on it (GPT's review
// R26-F1). Each import() whose argument is a string, or a template literal with no substitution,
// is listed. Where acorn is missing or cannot parse a module V8 can, "dynamic" is null and the
// studio falls back to its own walk.
//
// Files are decoded here too, by the Encoding Standard's own decoders (TextDecoder): a module as
// a module script is, always UTF-8, its byte-order mark taken away; a stylesheet as CSS Syntax
// Level 3 decodes it, by its byte-order mark, then an @charset rule at its very start, then the
// encoding of the sheet or page that refers to it, then UTF-8. Python's codecs of the same names
// map some bytes otherwise (Shift_JIS 87 40 is ① to the browser; GBK 80 is €), and an imported
// sheet with no @charset of its own takes its importer's encoding (GPT's review R27-F1 and F2).
//
// Reads a JSON list on stdin, each item {"js": text}, {"jsb": base64 bytes} or {"cssb": base64
// bytes, "env": label of the referring sheet's or page's encoding}; writes a JSON list, for each
// module, {"text", "imports": [specifier, ...], "dynamic": [specifier, ...] | null} in source order
// or {"text", "error": message}, and for each stylesheet {"text", "encoding"}. Nothing is run: a
// SourceTextModule is only parsed until it is linked. Needs node --experimental-vm-modules, and
// --expose-internals for acorn.
import vm from 'node:vm';
import fs from 'node:fs';
import { createRequire } from 'node:module';

let acorn = null, walk = null;
try {
  const require = createRequire(import.meta.url);
  acorn = require('internal/deps/acorn/acorn/dist/acorn');
  walk = require('internal/deps/acorn/acorn-walk/dist/walk');
} catch {
  acorn = walk = null;
}

function dynamic(src) {
  if (!acorn) return null;
  try {
    const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module', allowHashBang: true });
    const out = [];
    walk.full(ast, (n) => {
      if (n.type !== 'ImportExpression') return;
      const s = n.source;
      if (s.type === 'Literal' && typeof s.value === 'string') out.push(s.value);
      else if (s.type === 'TemplateLiteral' && s.expressions.length === 0 && typeof s.quasis[0].value.cooked === 'string')
        out.push(s.quasis[0].value.cooked);
    });
    return out;
  } catch {
    return null;
  }
}

// A module's static imports and re-exports, as acorn reads them: where the installed Node's V8 is
// older than the renderer's Chromium, it refuses syntax Chromium takes, such as a regular
// expression's modifiers, /(?i:a)/, in Node 22 (the break test of 0e91881); acorn, which tracks the
// language as it is published, reads them then. null where acorn is missing or cannot parse it.
function staticByAcorn(src) {
  if (!acorn) return null;
  try {
    const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module', allowHashBang: true });
    const out = [];
    for (const n of ast.body) {
      if ((n.type === 'ImportDeclaration' || n.type === 'ExportAllDeclaration' || n.type === 'ExportNamedDeclaration')
          && n.source && typeof n.source.value === 'string') out.push(n.source.value);
    }
    return out;
  } catch {
    return null;
  }
}

function module(src) {
  try {
    const m = new vm.SourceTextModule(src);
    const reqs = m.moduleRequests ? m.moduleRequests.map((r) => r.specifier) : m.dependencySpecifiers;
    return { text: src, imports: [...reqs], dynamic: dynamic(src) };
  } catch (e) {
    // V8 refused it: where acorn reads it, the module is taken as acorn reads it, since Chromium's
    // newer V8 may well load it; where neither can, it is refused with V8's message
    const imports = staticByAcorn(src);
    if (imports !== null) return { text: src, imports: [...new Set(imports)], dynamic: dynamic(src), by: 'acorn' };
    return { text: src, error: String((e && e.message) || e) };
  }
}

// A stylesheet's encoding, as CSS Syntax Level 3 and Chromium find it: its byte-order mark; else an
// @charset "label"; at its very start, within its first 1024 bytes, whose label Chromium knows as
// it is written (a label with white space around it, " windows-1252 ", is no label to Chromium,
// though TextDecoder would trim it: GPT's review R28-F1); else the encoding of the sheet or page
// that refers to it; else UTF-8. A sheet a module imports as a CSS module (with { type: 'css' })
// is always UTF-8, and its @import rules are not followed (R28-F5).
//
// So that a sheet is read as the browser that renders it reads it, any sheet that is not UTF-8,
// or whose encoding is a label Node alone cannot be trusted with, is decoded by that browser's
// own TextDecoder, in Chromium through Playwright, as the renderer launches it: Node's decoders
// differ from Chromium's (windows-1252 80 is U+0080 in Node 20 and € in Chromium; Big5 FF is
// U+F8F8 in Node 24 and U+FFFD in Chromium; Node 20 has no ISO-8859-16: GPT's review R28-F2). A
// sheet of ASCII bytes alone (and none of the three that ISO-2022-JP reads otherwise) reads the
// same in every encoding a label can name but UTF-16 and the replacement encoding, so it needs no
// browser. Where the browser cannot be launched, such a sheet is an error: it could not be
// rendered there either.
//
// A sheet's "encoding" is given as the list of what decides it, in order: "=name" for one known,
// or a label to look up, and the sheets it refers to take that list after their own label.
const UTF8 = new Set(['unicode-1-1-utf-8', 'unicode11utf8', 'unicode20utf8', 'utf-8', 'utf8', 'x-unicode20utf8']);
const UTF16 = new Set(['csunicode', 'iso-10646-ucs-2', 'ucs-2', 'unicode', 'unicodefeff', 'unicodefffe', 'utf-16',
                       'utf-16be', 'utf-16le']);
// the labels the Encoding Standard maps to its replacement encoding: such a sheet decodes to one
// U+FFFD, and TextDecoder refuses to be made for it
const REPLACEMENT = new Set(['csiso2022kr', 'hz-gb-2312', 'iso-2022-cn', 'iso-2022-cn-ext', 'iso-2022-kr', 'replacement']);

const CHARSET = Buffer.from('@charset "', 'latin1');

function charsetLabel(buf) {
  const head = buf.subarray(0, 1024);
  if (!head.subarray(0, CHARSET.length).equals(CHARSET)) return null;
  const q = head.indexOf(0x22, CHARSET.length);
  if (q < 0 || head[q + 1] !== 0x3b) return null;
  const label = head.subarray(CHARSET.length, q).toString('latin1');
  if (/^[\t\n\f\r ]|[\t\n\f\r ]$/.test(label) || label === '') return null;
  return label.toLowerCase();
}

// what Node may decide about one candidate: an encoding, or null where only the browser knows
function known(c) {
  if (c.startsWith('=')) return c.slice(1);
  if (UTF8.has(c) || UTF16.has(c)) return 'utf-8';      // an @charset of UTF-16 is read as UTF-8
  if (REPLACEMENT.has(c)) return 'replacement';
  return null;
}

function plain(buf) {
  for (const b of buf) if (b >= 0x80 || b === 0x1b || b === 0x0e || b === 0x0f) return false;
  return true;
}

function stylesheet(buf, env) {
  if (env === 'module') return { text: new TextDecoder('utf-8').decode(buf), encoding: ['=utf-8'] };
  let start = 0, chain;
  if (buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) [chain, start] = [['=utf-8'], 3];
  else if (buf[0] === 0xfe && buf[1] === 0xff) [chain, start] = [['=utf-16be'], 2];
  else if (buf[0] === 0xff && buf[1] === 0xfe) [chain, start] = [['=utf-16le'], 2];
  else {
    const label = charsetLabel(buf);
    chain = (label ? [label] : []).concat(env && env.length ? env : ['=utf-8']);
  }
  const body = buf.subarray(start);
  for (const c of chain) {
    const enc = known(c);
    if (enc === null) {
      if (plain(body)) return { text: body.toString('latin1'), encoding: chain };
      return { browser: true, b64: body.toString('base64'), chain };
    }
    if (enc === 'replacement') return { text: body.length ? '\ufffd' : '', encoding: ['=replacement'] };
    if (enc === 'utf-8') return { text: new TextDecoder('utf-8', { ignoreBOM: true }).decode(body), encoding: ['=utf-8'] };
    return { browser: true, b64: body.toString('base64'), chain: [c] };   // UTF-16 by its mark
  }
  return { text: new TextDecoder('utf-8', { ignoreBOM: true }).decode(body), encoding: ['=utf-8'] };
}

// in the page: each chain's first label the browser knows, and the bytes decoded by it
function decodeInPage([jobs, U8, U16, R]) {
  [U8, U16, R] = [new Set(U8), new Set(U16), new Set(R)];
  return jobs.map(({ b64, chain }) => {
    const bin = atob(b64), bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    let enc = 'utf-8';
    for (const c of chain) {
      if (c.startsWith('=')) { enc = c.slice(1); break; }
      if (R.has(c)) { enc = 'replacement'; break; }
      if (U8.has(c) || U16.has(c)) { enc = 'utf-8'; break; }   // an @charset of UTF-16 is UTF-8
      try { enc = new TextDecoder(c).encoding; break; } catch { /* not a label: the next one decides */ }
    }
    if (enc === 'replacement') return { text: bytes.length ? '\ufffd' : '', encoding: ['=replacement'] };
    return { text: new TextDecoder(enc, { ignoreBOM: true }).decode(bytes), encoding: ['=' + enc] };
  });
}

async function inBrowser(jobs) {
  if (!jobs.length) return [];
  let browser;
  try {
    const { chromium } = createRequire(import.meta.url)('playwright');
    browser = await chromium.launch(process.env.VS_CHROMIUM ? { executablePath: process.env.VS_CHROMIUM } : {});
  } catch (e) {
    const why = String((e && e.message) || e).split('\n')[0];
    return jobs.map(() => ({ error: `a stylesheet that is not UTF-8 is decoded by Chromium, as it renders it, and Chromium could not be launched: ${why}` }));
  }
  try {
    const page = await browser.newPage();
    return await page.evaluate(decodeInPage, [jobs, [...UTF8], [...UTF16], [...REPLACEMENT]]);
  } finally {
    await browser.close();
  }
}

const items = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = items.map((item) => {
  if ('js' in item) return module(item.js);
  if ('jsb' in item) return module(new TextDecoder('utf-8').decode(Buffer.from(item.jsb, 'base64')));
  return stylesheet(Buffer.from(item.cssb, 'base64'), item.env);
});
const waiting = out.filter((o) => o.browser);
const decoded = await inBrowser(waiting.map(({ b64, chain }) => ({ b64, chain })));
waiting.forEach((o, k) => { delete o.browser; delete o.b64; delete o.chain; Object.assign(o, decoded[k]); });
process.stdout.write(JSON.stringify(out));
