// The static imports and re-exports of each module, as V8 itself parses it: the engine Chromium
// runs, so the key and the snapshot follow the imports the page loads. Hand-written readers took
// x++ / 2 for the start of a regular expression and missed the import after it, and missed
// `import from from './helper.js'` (GPT's review R24-F1 and R24-F2).
//
// Reads a JSON list of module sources on stdin; writes a JSON list, for each, either
// {"imports": [specifier, ...]} in source order or {"error": message}. Nothing is run: a
// SourceTextModule is only parsed until it is linked. Needs node --experimental-vm-modules.
import vm from 'node:vm';
import fs from 'node:fs';

const sources = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = sources.map((src) => {
  try {
    const m = new vm.SourceTextModule(src);
    const reqs = m.moduleRequests ? m.moduleRequests.map((r) => r.specifier) : m.dependencySpecifiers;
    return { imports: [...reqs] };
  } catch (e) {
    return { error: String((e && e.message) || e) };
  }
});
process.stdout.write(JSON.stringify(out));
