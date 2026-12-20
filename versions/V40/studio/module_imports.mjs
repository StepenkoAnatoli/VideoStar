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
// Reads a JSON list of module sources on stdin; writes a JSON list, for each, either
// {"imports": [specifier, ...], "dynamic": [specifier, ...] | null} in source order or
// {"error": message}. Nothing is run: a SourceTextModule is only parsed until it is linked.
// Needs node --experimental-vm-modules, and --expose-internals for acorn.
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

const sources = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = sources.map((src) => {
  try {
    const m = new vm.SourceTextModule(src);
    const reqs = m.moduleRequests ? m.moduleRequests.map((r) => r.specifier) : m.dependencySpecifiers;
    return { imports: [...reqs], dynamic: dynamic(src) };
  } catch (e) {
    return { error: String((e && e.message) || e) };
  }
});
process.stdout.write(JSON.stringify(out));
