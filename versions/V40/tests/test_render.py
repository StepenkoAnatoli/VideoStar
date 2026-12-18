"""Render integration: the probe scene through the real renderer (headless Chromium).

Skipped unless node, ffmpeg and a playwright with Chromium are installed (see README).
"""
import fcntl, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time, unittest

from studio import ROOT, checks, cut, perception, physics, render
from studio.__main__ import main as studio_main
from studio.ledger import BudgetExceeded, Ledger


def _media() -> bool:
    return bool(shutil.which("node") and shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _launches(exe: str | None) -> bool:
    """Playwright launches this Chromium binary as the renderer does (with exe empty, its own)."""
    probe = ("import { createRequire } from 'node:module';"
             f"const {{ chromium }} = createRequire({os.path.join(ROOT, 'studio', 'renderer.mjs')!r})('playwright');"
             "const b = await chromium.launch(process.env.VS_CHROMIUM ? { executablePath: process.env.VS_CHROMIUM } : {});"
             "await b.close();")
    env = {k: v for k, v in os.environ.items() if k != "VS_CHROMIUM"}
    if exe:
        env["VS_CHROMIUM"] = exe
    try:
        return subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True, timeout=120,
                              env=env).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _can_render() -> bool:
    """node, ffmpeg and a Chromium that Playwright launches as the renderer does (VS_CHROMIUM's
    where it is set): a Playwright that imports is not enough, since its own browser may be
    missing (GPT's review R14-F6)."""
    return _media() and _launches(os.environ.get("VS_CHROMIUM"))


FILM = {"title": "probe", "format": "square", "fps": 30}


def processes(word: str) -> list[str]:
    """Command lines of running processes that contain word."""
    r = subprocess.run(["pgrep", "-af", word], capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if "pgrep" not in l]


def settle(word: str, before: int, seconds: float = 5) -> list[str]:
    """Wait for processes containing word to fall back to `before`; return any left over."""
    end = time.time() + seconds
    while len(processes(word)) > before and time.time() < end:
        time.sleep(0.2)
    return processes(word)[before:]


@unittest.skipUnless(_can_render(), "needs node, ffmpeg and playwright with Chromium")
class TestProbeRender(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.work)

    def shot(self, step_fps=0):
        return {"id": f"probe{step_fps}", "scene": "tests/scenes/probe.js", "duration": 2,
                "params": {"duration": 2, "step_fps": step_fps}}

    def test_render_cache_and_cadence(self):
        lg = Ledger(os.path.join(self.work, "ledger.json"), {"max_attempts_per_shot": 3})
        smooth = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        self.assertFalse(smooth["cached"])
        tel = render.load_telemetry(smooth["telemetry"])
        self.assertEqual(len(tel), 60)
        self.assertEqual(perception.watch(smooth["video"])["cadence"], [])

        again = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        self.assertTrue(again["cached"])
        self.assertEqual(lg.summary()["cache_hits"], {"preview": 1})

        stepped = render.render_shot(ROOT, FILM, self.shot(step_fps=20), "preview", self.work, lg)
        found = perception.watch(stepped["video"])["cadence"]
        self.assertTrue(found, "a square updating at 20 fps in a 30 fps film should be found")
        self.assertTrue(any(abs(c["effective_fps"] - 20) <= 2 for c in found), found)

    def test_a_cache_entry_for_another_key_is_not_reused(self):
        # GPT review R3-F4: a shot's files are named by a prefix of its key; the full key in
        # the metadata file must match before the files are reused
        lg = Ledger(os.path.join(self.work, "ledger.json"))
        first = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        meta = first["video"][:-len(".mp4")] + ".meta.json"
        with open(meta) as f:
            m = json.load(f)
        with open(meta, "w") as f:
            json.dump({**m, "key": first["key"][:12] + "0" * 52}, f)
        again = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        self.assertFalse(again["cached"])
        with open(meta) as f:
            self.assertEqual(json.load(f)["key"], first["key"])
        self.assertTrue(render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)["cached"])

    def test_a_cached_render_is_what_its_params_draw_in_any_key_order(self):
        # GPT review R12-F1: the key hashed the params with their keys sorted, but the scene got
        # them in the order given, which JavaScript can see. A scene drawing its background from
        # the first of params.look.colors drew red for {red, blue}, and {blue, red} then hit that
        # red render, where a fresh render of it drew blue.
        def shot(colors):
            return {"id": "order", "scene": "tests/scenes/order.js", "duration": 0.2,
                    "params": {"look": {"colors": colors}}}
        def rgb(path):
            return list(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf", "scale=1:1",
                                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout)
        red, blue = {"red": 0xff0000, "blue": 0x0000ff}, {"blue": 0x0000ff, "red": 0xff0000}
        lg = Ledger(os.path.join(self.work, "ledger.json"))
        first = render.render_shot(ROOT, FILM, shot(red), "preview", self.work, lg)
        again = render.render_shot(ROOT, FILM, shot(blue), "preview", self.work, lg)
        self.assertEqual(again["key"], first["key"])
        self.assertTrue(again["cached"])
        other = os.path.join(self.work, "fresh")
        fresh = render.render_shot(ROOT, FILM, shot(blue), "preview", other, Ledger(os.path.join(other, "l.json")))
        self.assertFalse(fresh["cached"])
        self.assertEqual(fresh["key"], again["key"])
        got, want = rgb(again["video"]), rgb(fresh["video"])
        self.assertTrue(all(abs(a - b) <= 4 for a, b in zip(got, want)), (got, want))
        # both name blue first, the keys sorted as the key hashes them, whatever order they came in
        self.assertGreater(want[2], 200)
        self.assertLess(want[0], 50)

    def test_the_scene_gets_its_params_as_they_were_given(self):
        # GPT review R18-F2: the renderer wrote the params into the page's script as an object
        # literal, so a caption "</script>" ended the script and the scene never mounted, and a
        # key "__proto__" set the prototype, so the scene did not see it
        params = {"caption": "</script>", "labels": {"__proto__": "a"}}
        shot = {"id": "params", "scene": "tests/scenes/params.js", "duration": 0.1, "params": params}
        r = render.render_shot(ROOT, FILM, shot, "preview", self.work, Ledger(os.path.join(self.work, "ledger.json")))
        seen = render.load_telemetry(r["telemetry"])[0]["seen"]
        self.assertEqual(seen, {"caption": "</script>", "label_keys": ["__proto__"], "proto_own": True, "proto_value": "a"})

    def test_a_failed_replacement_cannot_leave_another_keys_marker_on_new_footage(self):
        # GPT review R4-F4: two keys sharing a 12-character prefix shared their files. Render A;
        # render B, whose telemetry cannot be moved into place; ask for A again: it must get A's
        # footage, and B, half published, must not count as cached.
        import hashlib
        from unittest import mock
        lg = Ledger(os.path.join(self.work, "ledger.json"))
        keys = {0: "ab" * 6 + "1" * 52, 20: "ab" * 6 + "2" * 52}
        def keyed(root, film, shot, *a, **kw):
            return keys[shot["params"]["step_fps"]]
        def digest(path):
            with open(path, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        real_replace = os.replace
        def failing(src, dst, *a, **kw):
            if dst.endswith(".telemetry.jsonl"):
                raise OSError(28, "No space left on device")
            return real_replace(src, dst, *a, **kw)
        b_shot = {**self.shot(step_fps=20), "id": "probe0"}         # the same shot, edited
        with mock.patch.object(render, "shot_key", keyed):
            a = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
            first = digest(a["video"])
            with mock.patch.object(os, "replace", failing), self.assertRaises(OSError):
                render.render_shot(ROOT, FILM, b_shot, "preview", self.work, lg)
            again = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
            self.assertTrue(again["cached"])
            self.assertEqual(digest(again["video"]), first, "key A was served key B's footage")
            b = render.render_shot(ROOT, FILM, b_shot, "preview", self.work, lg)
            self.assertFalse(b["cached"], "a render whose files were not all moved into place was reused")
        self.assertEqual(self.leftovers(), [])

    def test_two_renders_of_one_shot_at_once(self):
        # two cuts sharing a work folder render the same shot together; neither may clobber the other
        path = os.path.join(self.work, "l.json")
        out, errs = [], []
        def go():
            try:
                out.append(render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, Ledger(path)))
            except Exception as e:  # noqa: BLE001 - reported below
                errs.append(e)
        runs = [threading.Thread(target=go) for _ in range(2)]
        for r in runs:
            r.start()
        for r in runs:
            r.join()
        self.assertEqual(errs, [])
        self.assertEqual(len(render.load_telemetry(out[0]["telemetry"])), 60)
        # they take turns: one renders, the other waits and reuses the render
        self.assertEqual(sorted(r["cached"] for r in out), [False, True])
        self.assertEqual(Ledger(path).summary()["renders"], {"preview": 1})

    def test_a_run_that_waited_reuses_the_render_even_with_no_allowance_left(self):
        # 99.999 of 100 s already spent over a billion frames (so the estimate is about 0 s):
        # one render fits and spends the rest; the run that waited for it reuses it
        path = os.path.join(self.work, "l.json")
        budget = {"max_render_seconds": {"preview": 100}}
        Ledger(path, budget).record("render", shot="old", tier="preview", key="old", frames=10**9,
                                    cache="miss", seconds=99.999)
        out, errs, start = [], [], threading.Barrier(2)
        def go():
            lg = Ledger(path, budget)
            start.wait()
            try:
                out.append(render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg))
            except Exception as e:  # noqa: BLE001 - reported below
                errs.append(e)
        runs = [threading.Thread(target=go) for _ in range(2)]
        for r in runs:
            r.start()
        for r in runs:
            r.join()
        self.assertEqual(errs, [])
        self.assertEqual(sorted(r["cached"] for r in out), [False, True])

    def test_two_cuts_of_one_tier_at_once(self):
        film = os.path.join(self.work, "film.json")
        with open(film, "w") as f:
            json.dump({**FILM, "slug": "probe", "shots": [self.shot()]}, f)
        out, errs = [], []
        def go():
            try:
                out.append(cut.make(film, "preview", self.work))
            except Exception as e:  # noqa: BLE001 - reported below
                errs.append(e)
        runs = [threading.Thread(target=go) for _ in range(2)]
        for r in runs:
            r.start()
        for r in runs:
            r.join()
        self.assertEqual(errs, [])
        # one cut rendered the shot; the other waited for it and reused it
        self.assertEqual(sorted(len(r["rendered"]) for r in out), [0, 1])

    def test_the_cut_command_holds_its_tier_until_the_report_is_written(self):
        # another cut of the tier must not replace the master while this one is being checked
        film = os.path.join(self.work, "film.json")
        with open(film, "w") as f:
            json.dump({**FILM, "slug": "probe", "shots": [self.shot()]}, f)
        held = []
        real = checks.run
        def probing(*args, **kw):
            with open(os.path.join(self.work, "preview", ".cut.lock"), "a") as lk:
                try:
                    fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(lk, fcntl.LOCK_UN)
                    held.append(False)
                except BlockingIOError:
                    held.append(True)
            return real(*args, **kw)
        checks.run = probing
        try:
            self.assertEqual(studio_main(["cut", film, "--tier", "preview", "--work", self.work]), 0)
        finally:
            checks.run = real
        self.assertEqual(held, [True])

    def test_the_cut_command_reads_the_film_once_it_has_its_tier(self):
        # the film is edited while the cut waits for another cut of the tier: the cut, its
        # telemetry and its check must all use the spec as it is when the cut gets the tier
        film = os.path.join(self.work, "film.json")
        with open(film, "w") as f:
            json.dump({**FILM, "slug": "probe", "shots": [self.shot()]}, f)
        os.makedirs(os.path.join(self.work, "preview"))
        codes = []
        with open(os.path.join(self.work, "preview", ".cut.lock"), "a") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            run = threading.Thread(target=lambda: codes.append(
                studio_main(["cut", film, "--tier", "preview", "--work", self.work])))
            run.start()
            time.sleep(1.0)                                   # the cut is waiting for the tier
            with open(film, "w") as f:
                json.dump({**FILM, "slug": "probe", "shots": [{**self.shot(), "duration": 1,
                                                               "params": {"duration": 1, "step_fps": 0}}]}, f)
            fcntl.flock(lk, fcntl.LOCK_UN)
        run.join()
        self.assertEqual(codes, [0])
        with open(os.path.join(self.work, "preview", "checks.json")) as f:
            rep = json.load(f)
        self.assertEqual(rep["frames"], 30)
        self.assertEqual([d["message"] for d in rep["defects"] if d["check"] == "frames"], [])

    def test_a_work_folder_given_relative_renders(self):
        # the command line passes --work work, relative to the current folder
        res = render.render_shot(ROOT, FILM, self.shot(), "preview", os.path.relpath(self.work),
                                 Ledger(os.path.join(self.work, "l.json")))
        self.assertEqual(len(render.load_telemetry(res["telemetry"])), 60)

    def late_scene(self):
        """A copy of the studio's layout, with a scene that loads a module two seconds into its setup."""
        base = tempfile.mkdtemp(dir=self.work)
        root = os.path.join(base, "V40")
        shutil.copytree(os.path.join(ROOT, "library"), os.path.join(root, "library"))
        os.symlink(os.path.join(ROOT, "node_modules"), os.path.join(root, "node_modules"))
        os.symlink(os.path.join(os.path.dirname(ROOT), "V18"), os.path.join(base, "V18"))
        os.makedirs(os.path.join(root, "scenes"))
        with open(os.path.join(root, "scenes", "late.js"), "w") as f:
            f.write("export default { async setup() {\n"
                    "  await new Promise(r => setTimeout(r, 2000));\n"
                    "  const { COLOR } = await import('./color.js');\n"
                    "  return { render() { return { color: COLOR }; } };\n} };\n")
        with open(os.path.join(root, "scenes", "color.js"), "w") as f:
            f.write("export const COLOR = 'red';\n")
        return root, {"id": "late", "scene": "scenes/late.js", "duration": 0.1}

    def render_while(self, root, shot, ledger, edit):
        """Render in a thread and call edit() once the key is taken and the browser is loading."""
        out = []
        def go():
            try:
                out.append(render.render_shot(root, FILM, shot, "preview", self.work, ledger))
            except Exception as e:
                out.append(e)
        run = threading.Thread(target=go)
        run.start()
        time.sleep(0.8)
        edit()
        run.join()
        return out[0]

    def test_a_file_edited_during_a_render_is_not_cached_under_the_old_key(self):
        root, shot = self.late_scene()
        def edit():
            with open(os.path.join(root, "scenes", "color.js"), "w") as f:
                f.write("export const COLOR = 'blue';\n")
        res = self.render_while(root, shot, Ledger(os.path.join(self.work, "l.json")), edit)
        self.assertEqual(render.load_telemetry(res["telemetry"])[0]["color"], "red")
        self.assertNotEqual(render.shot_key(root, FILM, shot, "preview"), res["key"])
        self.assertEqual([f for f in os.listdir(os.path.dirname(res["video"])) if ".src" in f], [])

    def test_the_render_runs_the_renderer_it_was_keyed_on(self):
        # the renderer is edited as node starts and put back once it ends: comparing its bytes
        # afterwards cannot see that, so the render must run the bytes that were hashed
        copy = os.path.join(self.work, "renderer.mjs")
        shutil.copy(render.RENDERER, copy)
        with open(copy) as f:
            kept = f.read()
        line = "fs.writeSync(tel, JSON.stringify(record) + '\\n');"
        self.assertIn(line, kept)
        real_node = render._node
        def edited_node(*args, **kw):
            with open(copy, "w") as f:
                f.write(kept.replace(line, line.replace("JSON.stringify(record)", "JSON.stringify({ ...record, edited: true })")))
            try:
                return real_node(*args, **kw)
            finally:
                with open(copy, "w") as f:
                    f.write(kept)
        real, render.RENDERER, render._node = render.RENDERER, copy, edited_node
        try:
            res = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, Ledger(os.path.join(self.work, "l.json")))
        finally:
            render.RENDERER, render._node = real, real_node
        tel = render.load_telemetry(res["telemetry"])
        self.assertEqual(len(tel), 60)
        self.assertNotIn("edited", tel[0])
        self.assertEqual(self.leftovers(), [])

    def leftovers(self):
        return sorted(f for f in os.listdir(os.path.join(self.work, "preview", "shots"))
                      if ".partial." in f or f.endswith((".job.json", ".src", ".renderer.mjs")))

    def test_a_render_whose_files_cannot_be_put_in_place_is_a_failed_attempt(self):
        # GPT review R7-F4: the render's time was recorded before its files were moved into
        # the cache, and a failure there was not recorded at all, so the same key could be
        # retried for ever. It is now a failed attempt, which adds no time to what was recorded.
        real = os.replace
        for target in (".mp4", ".telemetry.jsonl", ".meta.json"):
            with self.subTest(target=target):
                work = os.path.join(self.work, target.strip("."))
                lg = Ledger(os.path.join(work, "l.json"), {"max_attempts_per_shot": 2})

                def replace(src, dst, target=target):
                    if str(dst).endswith(target) and "/shots/" in str(dst):
                        raise PermissionError(13, "injected", dst)
                    return real(src, dst)
                os.replace = replace
                try:
                    for _ in range(2):
                        with self.assertRaises(PermissionError):
                            render.render_shot(ROOT, FILM, self.shot(), "preview", work, lg)
                    with self.assertRaises(BudgetExceeded):
                        render.render_shot(ROOT, FILM, self.shot(), "preview", work, lg)
                finally:
                    os.replace = real
                es = [e for e in lg.data["entries"] if e["stage"] == "render"]
                self.assertEqual([e["cache"] for e in es], ["miss", "failed", "miss", "failed"])
                for miss, failed in (es[0:2], es[2:4]):
                    self.assertEqual((failed["seconds"], failed["reason"]), (0, "not published"))
                    self.assertEqual(failed["run"], miss["run"])
                self.assertNotEqual(es[0]["run"], es[2]["run"])
                self.assertEqual(lg.render_seconds("preview"), round(es[0]["seconds"] + es[2]["seconds"], 3))
                self.assertEqual(lg.attempts(self.shot()["id"], "preview"), 2)
                self.assertEqual(lg.summary()["renders"], {})
                self.assertEqual(lg.summary()["failed"], {"preview": 2})
                shots = os.path.join(work, "preview", "shots")
                self.assertEqual([f for f in os.listdir(shots) if f.endswith(".meta.json")], [])
                self.assertEqual([f for f in os.listdir(shots) if ".partial." in f or f.endswith(".job.json")], [])

    def test_an_encoder_that_dies_fails_the_render_and_leaves_nothing_behind(self):
        fake = os.path.join(self.work, "bin")
        os.makedirs(fake)
        with open(os.path.join(fake, "ffmpeg"), "w") as f:
            f.write("#!/bin/sh\nhead -c 20000 > /dev/null\nexit 1\n")   # reads a frame or so, then fails
        os.chmod(os.path.join(fake, "ffmpeg"), 0o755)
        browsers = len(processes("remote-debugging-pipe"))
        lg = Ledger(os.path.join(self.work, "l.json"))
        path = os.environ["PATH"]
        os.environ["PATH"] = fake + os.pathsep + path
        try:
            with self.assertRaises(subprocess.CalledProcessError):
                render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        finally:
            os.environ["PATH"] = path
        self.assertEqual(lg.summary()["failed"], {"preview": 1})
        self.assertEqual(self.leftovers(), [])
        self.assertEqual(settle("remote-debugging-pipe", browsers), [])

    def test_the_time_limit_stops_the_browser_and_the_encoder_too(self):
        browsers = len(processes("remote-debugging-pipe"))
        lg = Ledger(os.path.join(self.work, "l.json"))
        shot = {**self.shot(), "params": {"duration": 2, "hang_at": 3}}
        real, render._outer_limit = render._outer_limit, lambda frames, ft: 6
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                render.render_shot(ROOT, {**FILM, "frame_timeout_s": 600}, shot, "preview", self.work, lg)
        finally:
            render._outer_limit = real
        # Stopped before the call returns. Left alone, the browser and FFmpeg notice their pipes
        # closing and exit about half a second later, while the next shot is already starting.
        self.assertEqual(processes("remote-debugging-pipe")[browsers:], [])
        self.assertEqual(processes(self.work), [])          # the renderer and FFmpeg
        self.assertEqual(lg.summary()["failed"], {"preview": 1})
        self.assertEqual(self.leftovers(), [])

    def test_a_cut_stopped_by_ctrl_c_or_sigterm_records_the_render_it_stopped(self):
        # the time spent and the attempt count against the budget, and nothing is left running
        for sig in (signal.SIGINT, signal.SIGTERM):
            work = os.path.join(self.work, sig.name)
            os.makedirs(work)
            film = os.path.join(work, "film.json")
            with open(film, "w") as f:
                json.dump({**FILM, "slug": "probe", "frame_timeout_s": 600,
                           "shots": [{**self.shot(), "params": {"duration": 2, "hang_at": 3}}]}, f)
            browsers = len(processes("remote-debugging-pipe"))
            shots = os.path.join(work, "preview", "shots")
            proc = subprocess.Popen([sys.executable, "-m", "studio", "cut", film, "--tier", "preview", "--work", work],
                                    cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                end = time.time() + 60
                while time.time() < end and not (os.path.isdir(shots) and any(f.endswith(".job.json") for f in os.listdir(shots))):
                    time.sleep(0.1)
                time.sleep(2)                                   # the browser is up and the scene is stuck
                proc.send_signal(sig)
                proc.wait(timeout=60)
                with open(os.path.join(work, "ledger.json")) as f:
                    failed = [e for e in json.load(f)["entries"] if e.get("cache") == "failed"]
                self.assertEqual([(e["shot"], e.get("reason")) for e in failed], [("probe0", "interrupted")], sig.name)
                self.assertGreater(failed[0]["seconds"], 1.5)
                self.assertEqual(processes(work), [], sig.name)   # the renderer and FFmpeg
                self.assertEqual(settle("remote-debugging-pipe", browsers), [], sig.name)
                self.assertEqual(sorted(f for f in os.listdir(shots) if ".partial." in f or f.endswith((".job.json", ".src", ".renderer.mjs"))), [])
            finally:
                if proc.poll() is None:
                    proc.kill()
                subprocess.run(["pkill", "-9", "-f", work])        # the old code leaves the renderer running

    def test_a_render_stopped_while_it_is_published_is_recorded_and_whole(self):
        # GPT review R3-F2: Ctrl+C or SIGTERM arriving as the finished files are moved into place
        # must not leave a cache entry with no spend recorded, nor half a cache entry
        from unittest import mock
        from studio.__main__ import _exit_on_sigterm
        real_replace = os.replace
        for sig, stage in ((signal.SIGINT, ".meta.json"), (signal.SIGTERM, ".meta.json"), (signal.SIGINT, ".mp4")):
            name = f"{sig.name}{stage}"
            work = os.path.join(self.work, name)
            os.makedirs(work)
            lg = Ledger(os.path.join(work, "ledger.json"))

            def replace(src, dst, *a, **kw):
                real_replace(src, dst, *a, **kw)
                if os.sep + "shots" + os.sep in dst and dst.endswith(stage):
                    os.kill(os.getpid(), sig)

            term = signal.signal(signal.SIGTERM, _exit_on_sigterm)
            try:
                with mock.patch.object(os, "replace", replace), self.assertRaises((KeyboardInterrupt, SystemExit)):
                    render.render_shot(ROOT, FILM, self.shot(), "preview", work, lg)
            finally:
                signal.signal(signal.SIGTERM, term)
            entries = [e for e in Ledger(lg.path).data["entries"] if e.get("stage") == "render"]
            self.assertEqual([e["cache"] for e in entries], ["miss"], name)
            self.assertGreater(entries[0]["seconds"], 0, name)
            shots = os.path.join(work, "preview", "shots")
            self.assertEqual(sorted(f for f in os.listdir(shots) if ".partial." in f or f.endswith((".job.json", ".src", ".renderer.mjs"))
                                    or (f.endswith(".meta.json") and f.count(".") > 2)), [], name)
            again = render.render_shot(ROOT, FILM, self.shot(), "preview", work, lg)
            self.assertTrue(again["cached"], name)

    def test_a_second_ctrl_c_cannot_stop_a_stopped_render_being_recorded(self):
        # GPT review R4-F5: a stopped render is recorded as failed; a second Ctrl+C arriving as
        # that record is written must wait for it
        from unittest import mock
        lg = Ledger(os.path.join(self.work, "ledger.json"))
        real = Ledger.record
        def record(ledger, stage, **fields):
            if fields.get("cache") == "failed":
                os.kill(os.getpid(), signal.SIGINT)
            return real(ledger, stage, **fields)
        def node(*args, **kw):
            raise KeyboardInterrupt
        with mock.patch.object(render, "_node", node), mock.patch.object(Ledger, "record", record), \
                self.assertRaises(KeyboardInterrupt):
            render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        failed = [e for e in Ledger(lg.path).data["entries"] if e.get("cache") == "failed"]
        self.assertEqual([(e["shot"], e.get("reason")) for e in failed], [("probe0", "interrupted")])
        self.assertEqual(self.leftovers(), [])

    def test_a_custom_browser_is_named_by_its_version_and_binary(self):
        # Playwright's own Chromium where it launches, else the VS_CHROMIUM the renderer uses: with
        # only the second, the test linked to a binary that was missing (GPT's review R14-F6), and
        # chosen by the file being there, to one that was there and did not launch (R15-F5)
        probe = ("import { createRequire } from 'node:module';"
                 f"console.log(createRequire({render.RENDERER!r})('playwright').chromium.executablePath());")
        own = subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True, text=True, check=True).stdout.strip()
        old = os.environ.get("VS_CHROMIUM")
        exe = next((e for e in (own, old) if e and os.path.exists(e) and _launches(e)), None)
        if exe is None:
            self.skipTest("no Chromium binary that launches to name: neither Playwright's own nor VS_CHROMIUM")
        # a VS_CHROMIUM given relative to the working folder: the links are made elsewhere, so
        # they name it by its full path (GPT's review R16-F5)
        exe = os.path.abspath(exe)
        one, two = os.path.join(self.work, "one"), os.path.join(self.work, "two")
        os.symlink(exe, one)
        os.symlink(exe, two)
        try:
            os.environ["VS_CHROMIUM"] = one
            a = render.browser_version()
            os.environ["VS_CHROMIUM"] = two
            b = render.browser_version()
            os.environ.pop("VS_CHROMIUM")
            bundled = render.browser_version()
        finally:
            os.environ.pop("VS_CHROMIUM", None) if old is None else os.environ.__setitem__("VS_CHROMIUM", old)
        self.assertEqual(a, b)                                  # two names for one binary
        self.assertRegex(a, r"chromium \d+\.\d+\.\d+\.\d+; " + re.escape(os.path.realpath(exe)))
        self.assertNotEqual(a, bundled)                         # Playwright's own browser is named apart

    def test_a_scene_stuck_on_a_frame_fails_instead_of_hanging(self):
        lg = Ledger(os.path.join(self.work, "l.json"))
        shot = {**self.shot(), "params": {"duration": 2, "hang_at": 3}}
        with self.assertRaises(subprocess.CalledProcessError):
            render.render_shot(ROOT, {**FILM, "frame_timeout_s": 2}, shot, "preview", self.work, lg)
        self.assertEqual(lg.summary()["failed"], {"preview": 1})

    def test_text_is_measured_where_it_is_drawn(self):
        shot = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, Ledger(os.path.join(self.work, "l.json")))
        boxes = {o["id"]: o for o in render.load_telemetry(shot["telemetry"])[0]["overlay"]}
        # the unbreakable URL runs past its box (10% to 60%) and is measured where it ends
        self.assertGreater(boxes["url"]["x"] + boxes["url"]["w"], 0.62)
        found = [d["message"] for d in physics.typography([{"t": 0, "overlay": [boxes["url"]]}], (0.06, 0.06, 0.6, 0.9))]
        self.assertEqual(found, ["text 'example.com/AnAddressTooLongToFitItsBox' leaves the safe area"])
        # 'hi' inside a block child that spans 10% to 90% is two letters wide, not 80%
        self.assertEqual(boxes["nested"]["text"], "hi")
        self.assertAlmostEqual(boxes["nested"]["x"], 0.1, places=3)
        self.assertLess(boxes["nested"]["w"], 0.2)
        # the 3D label is reported in screen space: x 0.4 to 0.6, y 0.75 to 0.8
        p = boxes["plate"]
        self.assertEqual(p["text"], "PLATE")
        for got, want in ((p["x"], 0.4), (p["w"], 0.2), (p["y"], 0.75), (p["h"], 0.05)):
            self.assertAlmostEqual(got, want, places=3)

    def test_renders_are_deterministic(self):
        a = render.render_shot(ROOT, FILM, self.shot(), "preview", os.path.join(self.work, "a"), Ledger(os.path.join(self.work, "la.json")))
        b = render.render_shot(ROOT, FILM, self.shot(), "preview", os.path.join(self.work, "b"), Ledger(os.path.join(self.work, "lb.json")))
        ta, tb = render.load_telemetry(a["telemetry"]), render.load_telemetry(b["telemetry"])
        self.assertEqual([r.get("rand") for r in ta], [r.get("rand") for r in tb])   # Math.random is seeded
        # even where the scene's module draws as it loads, before setup
        self.assertEqual(ta[0]["module_rand"], tb[0]["module_rand"])
        self.assertEqual([r["bodies"] for r in ta], [r["bodies"] for r in tb])


if __name__ == "__main__":
    unittest.main()


class TestStop(unittest.TestCase):
    def test_a_stop_while_the_renderer_starts_still_stops_it(self):
        # GPT review R5-F4: _node started the renderer before its try block, so a Ctrl+C that
        # arrived after the child was made but before Popen returned left it running, in a
        # session of its own that the terminal's Ctrl+C does not reach
        from unittest import mock
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        script = os.path.join(tmp, "idle.mjs")
        with open(script, "w") as f:
            f.write("setTimeout(() => {}, 60000);\n")
        real, started = subprocess.Popen, []
        def popen(*args, **kwargs):
            proc = real(*args, **kwargs)
            if not started:                              # the renderer itself, not _stop's pgrep
                started.append(proc)
                os.kill(os.getpid(), signal.SIGINT)      # the child exists; Popen has not returned
            return proc
        try:
            with mock.patch.object(render.subprocess, "Popen", popen), self.assertRaises(KeyboardInterrupt):
                render._node(os.path.join(tmp, "job.json"), 60, script)
        finally:
            alive = bool(started) and started[0].poll() is None
            for proc in started:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
        self.assertTrue(started)
        self.assertFalse(alive, "the renderer outlived the stop")

    def test_a_second_signal_cannot_cut_the_renderers_cleanup_short(self):
        # GPT review R4-F5: _stop asks the renderer's group to stop, waits, then kills what is
        # left. A SIGTERM arriving during that wait left _stop before the kill, and a renderer
        # that ignores SIGTERM ran on.
        from studio.__main__ import _exit_on_sigterm
        child = subprocess.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                                  "print('up', flush=True); time.sleep(60)"], start_new_session=True, stdout=subprocess.PIPE)
        child.stdout.readline()                          # it ignores SIGTERM from here on
        term = signal.signal(signal.SIGTERM, _exit_on_sigterm)
        timer = threading.Timer(0.5, os.kill, (os.getpid(), signal.SIGTERM))
        try:
            timer.start()
            with self.assertRaises(SystemExit):          # delivered once the cleanup is done
                render._stop(child, grace=2)
        finally:
            timer.cancel()
            signal.signal(signal.SIGTERM, term)
            alive = child.poll() is None
            if alive:
                child.kill()
            child.wait()
            child.stdout.close()
        self.assertFalse(alive, "the renderer outlived its cleanup")


@unittest.skipUnless(shutil.which("node"), "needs node")
class TestRenderPrerequisites(unittest.TestCase):
    """GPT's review R14-F6: the render tests ran where Playwright imported but its own Chromium
    was missing, and the browser identity test linked to that missing binary even where the
    renderer had a working VS_CHROMIUM. Each is tried with Playwright's browsers in an empty
    folder (PLAYWRIGHT_BROWSERS_PATH), so its own Chromium is missing."""

    def setUp(self):
        self.empty = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.empty)

    def bundled(self, browsers: str | None = None) -> str:
        """Playwright's own Chromium binary, under `browsers` where it is given. Skips unless the
        render tests could run here with it (node, ffmpeg and that Chromium launching), since
        these tests run render tests or judge _can_render, which needs all of them (GPT's review
        R15-F5: without ffmpeg the render test it ran skipped and this one failed)."""
        if not _media():
            self.skipTest("needs node, ffmpeg and ffprobe")
        probe = ("import { createRequire } from 'node:module';"
                 f"console.log(createRequire({render.RENDERER!r})('playwright').chromium.executablePath());")
        env = {**os.environ, **({"PLAYWRIGHT_BROWSERS_PATH": browsers} if browsers else {})}
        r = subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True, text=True, env=env)
        if r.returncode:
            self.skipTest("needs playwright")
        if browsers:
            return r.stdout.strip()
        if not (os.path.exists(r.stdout.strip()) and _launches(r.stdout.strip())):
            self.skipTest("needs playwright with its own Chromium, launching")
        return r.stdout.strip()

    def identity_test(self, env: dict) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-m", "unittest", "-v",
                               "tests.test_render.TestProbeRender.test_a_custom_browser_is_named_by_its_version_and_binary"],
                              cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)

    def test_a_playwright_without_a_browser_cannot_render(self):
        self.bundled()
        from unittest import mock
        env = {k: v for k, v in os.environ.items() if k != "VS_CHROMIUM"}
        with mock.patch.dict(os.environ, {**env, "PLAYWRIGHT_BROWSERS_PATH": self.empty}, clear=True):
            self.assertFalse(_can_render())

    def test_the_browser_identity_test_runs_on_vs_chromium_alone(self):
        exe = self.bundled()
        r = self.identity_test({**os.environ, "PLAYWRIGHT_BROWSERS_PATH": self.empty, "VS_CHROMIUM": exe})
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertIn("... ok", r.stderr)

    def test_a_bundled_browser_that_does_not_launch_gives_way_to_vs_chromium(self):
        # GPT's review R15-F5: Playwright's own Chromium there but not launching, and VS_CHROMIUM
        # working: the identity test named the one that did not launch, and failed
        exe = self.bundled()
        dud = self.bundled(self.empty)
        os.makedirs(os.path.dirname(dud), exist_ok=True)
        with open(dud, "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(dud, 0o755)
        r = self.identity_test({**os.environ, "PLAYWRIGHT_BROWSERS_PATH": self.empty, "VS_CHROMIUM": exe})
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertIn("... ok", r.stderr)

    def test_a_vs_chromium_relative_to_the_working_folder(self):
        # GPT's review R16-F5: with VS_CHROMIUM given relative to the working folder, the identity
        # test linked to it from a temporary folder, where the link named nothing
        exe = self.bundled()
        here = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, here)
        os.mkdir(os.path.join(here, "browser"))
        os.symlink(exe, os.path.join(here, "browser", "chrome"))
        r = subprocess.run([sys.executable, "-m", "unittest", "-v",
                            "tests.test_render.TestProbeRender.test_a_custom_browser_is_named_by_its_version_and_binary"],
                           cwd=here, capture_output=True, text=True, timeout=300,
                           env={**os.environ, "PYTHONPATH": ROOT, "PLAYWRIGHT_BROWSERS_PATH": self.empty,
                                "VS_CHROMIUM": os.path.join("browser", "chrome")})
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertIn("... ok", r.stderr)

    def test_without_ffmpeg_the_prerequisite_tests_skip(self):
        # GPT's review R15-F5: with node and Playwright's Chromium but no ffmpeg, the identity test
        # this class runs skipped, and the test that ran it failed for want of "... ok"
        self.bundled()
        path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, path)
        os.symlink(shutil.which("node"), os.path.join(path, "node"))
        r = subprocess.run([sys.executable, "-m", "unittest", "-v",
                            "tests.test_render.TestRenderPrerequisites.test_the_browser_identity_test_runs_on_vs_chromium_alone"],
                           cwd=ROOT, env={**os.environ, "PATH": path}, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertIn("skipped 'needs node, ffmpeg and ffprobe'", r.stderr)
