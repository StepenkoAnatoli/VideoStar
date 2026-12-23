"""What the tests need from the machine. A test whose tool is missing is skipped, not failed."""
import functools, os, shutil, subprocess
from director import ROOT

MEDIA = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


@functools.cache
def can_render() -> bool:
    """Node, the installed three.js, and a Chromium that Playwright can start (VS_CHROMIUM's, where it is set)."""
    if not MEDIA or not shutil.which("node") or not os.path.isdir(os.path.join(ROOT, "node_modules", "three")):
        return False
    probe = ("const { chromium } = require('playwright'); (async () => { const x = process.env.VS_CHROMIUM;"
             "const b = await chromium.launch(x ? { executablePath: x } : {}); await b.close(); })().catch(() => process.exit(1));")
    try:
        return subprocess.run(["node", "-e", probe], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
