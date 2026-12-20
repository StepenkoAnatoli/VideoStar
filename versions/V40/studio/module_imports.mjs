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

function module(src) {
  try {
    const m = new vm.SourceTextModule(src);
    const reqs = m.moduleRequests ? m.moduleRequests.map((r) => r.specifier) : m.dependencySpecifiers;
    return { text: src, imports: [...reqs], dynamic: dynamic(src) };
  } catch (e) {
    return { text: src, error: String((e && e.message) || e) };
  }
}

// The labels the Encoding Standard maps to its "replacement" encoding: such a sheet decodes to one
// U+FFFD, and TextDecoder refuses to be made for it
const REPLACEMENT = new Set(['csiso2022kr', 'hz-gb-2312', 'iso-2022-cn', 'iso-2022-cn-ext', 'iso-2022-kr', 'replacement']);

function encoding(label) {
  const l = String(label).replace(/^[\t\n\f\r ]+|[\t\n\f\r ]+$/g, '').toLowerCase();
  if (REPLACEMENT.has(l)) return 'replacement';
  try {
    return new TextDecoder(l).encoding;
  } catch {
    return null;
  }
}

const CHARSET = Buffer.from('@charset "', 'latin1');

function fallback(buf, env) {
  // @charset "label"; at the very start, within the first 1024 bytes, each label byte not a quote
  const head = buf.subarray(0, 1024);
  if (head.subarray(0, CHARSET.length).equals(CHARSET)) {
    const q = head.indexOf(0x22, CHARSET.length);
    if (q >= 0 && head[q + 1] === 0x3b) {
      const e = encoding(head.subarray(CHARSET.length, q).toString('latin1'));
      if (e === 'utf-16be' || e === 'utf-16le') return 'utf-8';
      if (e) return e;
    }
  }
  const e = env ? encoding(env) : null;
  return e || 'utf-8';
}

function stylesheet(buf, env) {
  let enc = null, start = 0;
  if (buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) [enc, start] = ['utf-8', 3];
  else if (buf[0] === 0xfe && buf[1] === 0xff) [enc, start] = ['utf-16be', 2];
  else if (buf[0] === 0xff && buf[1] === 0xfe) [enc, start] = ['utf-16le', 2];
  else enc = fallback(buf, env);
  if (enc === 'replacement') return { text: buf.length ? '\ufffd' : '', encoding: enc };
  return { text: new TextDecoder(enc, { ignoreBOM: true }).decode(buf.subarray(start)), encoding: enc };
}

const items = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = items.map((item) => {
  if ('js' in item) return module(item.js);
  if ('jsb' in item) return module(new TextDecoder('utf-8').decode(Buffer.from(item.jsb, 'base64')));
  return stylesheet(Buffer.from(item.cssb, 'base64'), item.env);
});
process.stdout.write(JSON.stringify(out));
