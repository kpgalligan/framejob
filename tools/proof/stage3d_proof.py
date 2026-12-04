#!/usr/bin/env python3
"""Road map "stage-3d" ST1 — the `smooth` action curve (format 44, spec §11 ST-9).

    python3 tools/proof/stage3d_proof.py [--only SM1,SM2,…] [--mutant NAME] [--app PATH]

Media are made under `tools/proof/work/stage3d/media/` with ffmpeg: `pattern.mov`, a 640 × 360
`testsrc` movie with a 440 Hz sine, 10 s at 30 fps. Every app fixture is a saved 640 × 360,
30 fps package on a black canvas, made by MCP steps on one launch (`proof_app.binary()`,
`RC_PROOF_APP`, or `--app`) on a scratch `CFFIXED_USER_HOME`; each document is closed (discarded)
after its rows. A value "read by split" is the second half's base after `split {clips, at}`,
read through `get_project`, then `undo` — no MCP tool answers `clip_state`.

**App rows** over MCP:
- SM1 a text clip with three abutting actions [0, 1 s), [1 s, 3.5 s), [3.5 s, 5 s) and a fourth
  after a gap, [6 s, 7 s), each made by `add_action`, `set_action {curve: smooth}` and
  `set_action_end` moving `video.x` and `video.scale`: at nine frame times inside each action
  the split-read `x` and `scale` equal this script's own PCHIP oracle (interior tangents the
  weighted harmonic mean, 0 at a chain's ends and at the gap) ± 1e-9.
- SM2 a lone smooth action [1 s, 2 s) on a text clip moving `video.x`, `video.scale` and
  `text.color`, then the same action re-curved `ease_in_out` by `set_action`: the
  `render_frame` PNGs byte-equal at every frame of it.
- SM3 smooth 0 → 300 then smooth 300 → 100, and linear 0 → 300 then smooth 300 → 100, on
  `video.x`: no split-read value above 300 at any frame of the two actions.
- SM4 `set_transition_style {curve: smooth}` answers the core's sentence.
- SM5 the three Speed doors — `set_action {curve: smooth}` on an `add_speed_ramp` action,
  `set_action_end {speed}` on a smooth action, `add_speed_ramp {curve: smooth}` — each answer
  the core's `SMOOTH_SPEED_REFUSAL`.
- SM6 one fixture with no smooth action — a media clip and a shape clip each with actions at
  the four curves, a transition into a second media clip and a speed ramp on it — built by the
  same MCP steps on the tree's app and on the base's (`tree_copy.default_base()`, built whole
  by `make_base_copy` and `build_app` in the chosen configuration): every `render_frame` PNG
  byte-equal. A base that will not build is a scored FAIL.
- Z1 the launch's `grep "Frame Job: "` prints nothing.

`--mutant NAME` (seven, each in `core/`): edits a copy of `core/` (beside a link to `graphic/`)
and runs `cargo test --release --test smooth_curve`, CAUGHT when a named test fails. CAUGHT exits
1, SURVIVED exits 0, a control that could not be performed exits 2.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/stage3d"
HOME = WORK / "home"
# The base's tree, built whole for SM6; outside WORK, which each run empties.
BASE_COPY = ROOT / "tools/proof/work/stage3d-base"
KEEP = {"media"}
SEC = 600_000
FRAME = 20_000
CW, CH = 640, 360
CALL_BOUND = 600
BUILD_BOUND = 1500
APP_ROWS = ["SM1", "SM2", "SM3", "SM4", "SM5", "SM6"]
ROWS = ["Z1"] + APP_ROWS
TRANSITION_REFUSAL = "smooth is an action's curve: a transition has no neighboring keys"
SPEED_REFUSAL = ("a Speed action eases by linear, ease_in, ease_out or ease_in_out: its rate map "
                 "is solved in closed form")

SMOOTH_RS = "core/src/actions_smooth.rs"
STYLE_RS = "core/src/edit_transition_style.rs"
# name → (test-name prefixes, [(path, anchor, replacement)])
MUTANTS = {
    "order-neighbours": (["a_gap_ends_the_chain"], [(
        SMOOTH_RS, "    let after = ordered.iter().filter(other).find(|a| a.start == end);\n",
        "    let after = ordered.iter().filter(other).find(|a| a.start >= end);\n")]),
    "no-limiter": (["a_peak_is_held"], [(
        SMOOTH_RS, "    let (m1, m2) = (limited(m1, d), limited(m2, d));\n",
        "    let (m1, m2) = (m1, m2);\n")]),
    "uniform-spacing": (["a_four_key_chain_matches_the_pchip_oracle"], [(
        SMOOTH_RS, "    let (w1, w2) = (2.0 * hr + hl, hr + 2.0 * hl);\n",
        "    let (w1, w2) = (2.0 * hr + hr, hr + 2.0 * hr);\n")]),
    "ease-out-factor-one": (["a_non_smooth_neighbour_gives_its_own_velocity"], [(
        SMOOTH_RS, "                Curve::EaseOut => 2.0 * d2,\n",
        "                Curve::EaseOut => d2,\n")]),
    "transition-refusal-dropped": (["the_transition_door_refuses_smooth"], [(
        STYLE_RS, "        if curve == Some(Curve::Smooth) {\n", "        if false {\n")]),
    "chain-end-from-segment": (["a_lone_smooth_action_is_ease_in_out"], [
        (SMOOTH_RS, "    let m1 = match before {\n        None => 0.0,\n",
         "    let m1 = match before {\n        None => d,\n"),
        (SMOOTH_RS, "    let m2 = match after {\n        None => 0.0,\n",
         "    let m2 = match after {\n        None => d,\n")]),
    "blend-progress-linear": (["the_one_progress_blends_rest_at_a_chain_end"], [(
        SMOOTH_RS, "        (false, false) => ease(Curve::Smooth, u),\n"
        "        (true, true) => u,\n"
        "        (false, true) => 2.0 * u * u - u * u * u,\n"
        "        (true, false) => u + u * u - u * u * u,\n",
        "        _ => u,\n")]),
}

results = {}
selected = set(ROWS)


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def attempt(body, *names):
    try:
        return body()
    except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
        for name in names:
            check(name, False, f"{type(error).__name__}: {error}")
        return None


def t(seconds):
    return int(round(seconds * SEC))


# ---- the oracle ----------------------------------------------------------------------------

def hermite(a, b, m1, m2, h, u):
    """The cubic Hermite from `a` to `b` over `h` ticks, tangents per tick, in the
    h00/h10/h01/h11 basis."""
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1
    h10 = u ** 3 - 2 * u ** 2 + u
    h01 = -2 * u ** 3 + 3 * u ** 2
    h11 = u ** 3 - u ** 2
    return h00 * a + h10 * h * m1 + h01 * b + h11 * h * m2


def pchip(dl, dr, hl, hr):
    if dl * dr <= 0:
        return 0.0
    w1, w2 = 2 * hr + hl, hr + 2 * hl
    return (w1 + w2) / (w1 / dl + w2 / dr)


def chain(keys, at):
    """The chain through `keys` [(tick, value)] at tick `at`: PCHIP inside, 0 at its ends."""
    n = len(keys)

    def slope(k):
        return (keys[k + 1][1] - keys[k][1]) / (keys[k + 1][0] - keys[k][0])

    def length(k):
        return keys[k + 1][0] - keys[k][0]

    def tangent(k):
        if k in (0, n - 1):
            return 0.0
        return pchip(slope(k - 1), slope(k), length(k - 1), length(k))

    k = next(k for k in range(n - 1) if keys[k][0] <= at < keys[k + 1][0])
    h = length(k)
    return hermite(keys[k][1], keys[k + 1][1], tangent(k), tangent(k + 1), h, (at - keys[k][0]) / h)


def nine(start, duration):
    """Nine frame times inside `[start, start + duration)`, near u = 0.1 … 0.9."""
    return sorted({start + round(duration * i / 10 / FRAME) * FRAME for i in range(1, 10)})


def frames(start, end):
    return list(range(start, end, FRAME))


# ---- media, a document ---------------------------------------------------------------------

def media():
    folder = WORK / "media"
    folder.mkdir(parents=True, exist_ok=True)
    movie = folder / "pattern.mov"
    if not movie.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        f"testsrc=size={CW}x{CH}:rate=30:duration=10", "-f", "lavfi", "-i",
                        "sine=frequency=440:duration=10", "-c:v", "libx264", "-preset",
                        "ultrafast", "-pix_fmt", "yuv420p", "-g", "30", "-c:a", "aac",
                        "-shortest", str(movie)],
                       check=True, timeout=600, env=bounded.child_env())
    return {"movie": movie}


class Doc:
    """One saved 640 × 360, 30 fps package on a black canvas with two tracks."""

    def __init__(self, client, name):
        self.client = client
        self.path = WORK / f"{name}.framejob"
        self.close()
        if self.path.exists():
            shutil.rmtree(self.path)
        client.call("new_project", path=str(self.path))
        try:
            try:
                self.call("set_canvas", width=CW, height=CH, fps=[30, 1],
                          background=[0, 0, 0, 1])
            except mcp.ToolError as error:
                if "made no change" not in str(error):
                    raise
            self.call("save_project")
            while len(self.state()["tracks"]) < 2:
                self.call("add_track")
            self.tracks = [tr["id"] for tr in self.state()["tracks"]]
        except Exception:
            self.close()
            raise

    def call(self, tool, **arguments):
        return self.client.call_with(tool, {"project": str(self.path), **arguments})

    def state(self):
        return self.call("get_project")["project"]

    def clip(self, clip_id):
        return next(c for c in self.state()["clips"] if c["id"] == clip_id)

    def text_clip(self, seconds=10):
        return self.call("add_text_clip", track=self.tracks[1], at=0, duration=t(seconds),
                         text={"content": "Smooth"})["new_clips"][0]

    def action(self, clip, start, duration, curve, end):
        """An action by `add_action`, re-curved by `set_action` and given its end."""
        made = self.call("add_action", clip=clip, at=start, duration=duration)
        action = made["new_actions"][0]
        if curve != "linear":
            self.call("set_action", clip=clip, action=action, curve=curve)
        self.call("set_action_end", clip=clip, action=action, patch=end)
        return action

    def split_read(self, clip, at):
        """The second half's base `video` after splitting `clip` at `at`, then undone."""
        before = {c["id"] for c in self.state()["clips"]}
        self.call("split", clips=[clip], at=at)
        try:
            tail = next(c for c in self.state()["clips"]
                        if c["id"] not in before and c["start"] == at)
            return tail.get("video") or {}
        finally:
            self.call("undo")

    def render(self, at, label):
        out = WORK / f"{self.path.stem}-{label}-{at}.png"
        if out.exists():
            out.unlink()
        self.call("render_frame", t=at, path=str(out))
        if not out.exists():
            raise RuntimeError(f"render_frame at {at} wrote no picture")
        return out.read_bytes()

    def close(self):
        try:
            self.client.call("close_project", project=str(self.path), discard=True)
        except mcp.ToolError:
            pass


def refusal(call, sentence):
    """(ok, detail): `call()` answered `sentence`, as an error or in its answer."""
    try:
        answer = call()
    except mcp.ToolError as error:
        return sentence in str(error), str(error)
    return sentence in str(answer), f"answered {answer}"


# ---- the rows ------------------------------------------------------------------------------

# Every end key is fractional: two whole ends are an integral pair, which the evaluator keeps
# integral under every curve (`number_between`), and the app writes 400.0 as 400.
X_KEYS = [(0, 0.0), (t(1), 100.5), (t(3.5), 400.25), (t(5), 450.75)]
SCALE_KEYS = [(0, 1.0), (t(1), 1.5), (t(3.5), 2.05), (t(5), 1.2)]
GAP_X = [(t(6), 450.75), (t(7), 600.5)]
GAP_SCALE = [(t(6), 1.2), (t(7), 1.05)]


def sm1(client):
    doc = Doc(client, "sm1")
    try:
        clip = doc.text_clip()
        spans = [(0, t(1), 100.5, 1.5), (t(1), t(2.5), 400.25, 2.05),
                 (t(3.5), t(1.5), 450.75, 1.2), (t(6), t(1), 600.5, 1.05)]
        for start, duration, x, scale in spans:
            doc.action(clip, start, duration, "smooth", {"video": {"x": x, "scale": scale}})
        worst, misses = 0.0, []
        for index, (start, duration, _, _) in enumerate(spans):
            x_keys, scale_keys = (GAP_X, GAP_SCALE) if index == 3 else (X_KEYS, SCALE_KEYS)
            for at in nine(start, duration):
                video = doc.split_read(clip, at)
                for name, keys, default in (("x", x_keys, 0.0), ("scale", scale_keys, 1.0)):
                    got, want = video.get(name, default), chain(keys, at)
                    worst = max(worst, abs(got - want))
                    if abs(got - want) > 1e-9:
                        misses.append(f"{name} at {at}: {got} against {want}")
        check("SM1", not misses, f"36 split reads of x and scale; worst |error| {worst:.3g}"
              + (f"; {misses[:4]}" if misses else ""))
    finally:
        doc.close()


def sm2(client):
    doc = Doc(client, "sm2")
    try:
        clip = doc.text_clip()
        action = doc.action(clip, t(1), t(1), "smooth",
                            {"video": {"x": 120, "scale": 1.6}, "text": {"color": [1, 0, 0, 1]}})
        times = frames(t(1), t(2))
        smooth = [doc.render(at, "smooth") for at in times]
        doc.call("set_action", clip=clip, action=action, curve="ease_in_out")
        eased = [doc.render(at, "eased") for at in times]
        differ = [at for at, a, b in zip(times, smooth, eased) if a != b]
        moved = len({hash(png) for png in smooth}) > 1
        check("SM2", not differ and moved,
              f"{len(times)} frames; {len(differ)} differ {differ[:4]}; the picture moves {moved}")
    finally:
        doc.close()


def sm3(client):
    for first in ("smooth", "linear"):
        doc = Doc(client, f"sm3-{first}")
        try:
            clip = doc.text_clip()
            doc.action(clip, 0, t(1), first, {"video": {"x": 300}})
            doc.action(clip, t(1), t(1), "smooth", {"video": {"x": 100}})
            values = [(at, doc.split_read(clip, at).get("x", 0.0)) for at in frames(FRAME, t(2))]
            over = [(at, x) for at, x in values if x > 300 + 1e-9]
            check("SM3", not over, f"{first} then smooth: {len(values)} frames, highest "
                  f"{max(x for _, x in values):.6f}" + (f"; over 300 {over[:4]}" if over else ""))
        finally:
            doc.close()


def sm4(client):
    doc = Doc(client, "sm4")
    try:
        clip = doc.text_clip()
        ok, detail = refusal(lambda: doc.call("set_transition_style", clip=clip, curve="smooth"),
                             TRANSITION_REFUSAL)
        check("SM4", ok, detail)
    finally:
        doc.close()


def sm5(client, files):
    doc = Doc(client, "sm5")
    try:
        movie = doc.call("import_media", path=str(files["movie"]))["media"]
        clip = doc.call("add_clip", track=doc.tracks[0], media=movie, at=0)["new_clips"][0]
        doc.call("trim_end", clip=clip, to=t(5))
        ramp = doc.call("add_speed_ramp", clip=clip, shape="ramp_up", rate=2.0, **{"from": 0},
                        to=t(2))["new_actions"][0]
        ok, detail = refusal(lambda: doc.call("set_action", clip=clip, action=ramp,
                                              curve="smooth"), SPEED_REFUSAL)
        check("SM5", ok, f"set_action: {detail}")
        smooth = doc.action(clip, t(3), t(1), "smooth", {"video": {"x": 10}})
        ok, detail = refusal(lambda: doc.call("set_action_end", clip=clip, action=smooth,
                                              patch={"speed": 2}), SPEED_REFUSAL)
        check("SM5", ok, f"set_action_end: {detail}")
        ok, detail = refusal(lambda: doc.call("add_speed_ramp", clip=clip, shape="ramp_up",
                                              rate=2.0, curve="smooth", **{"from": t(4)},
                                              to=t(5)), SPEED_REFUSAL)
        check("SM5", ok, f"add_speed_ramp: {detail}")
    finally:
        doc.close()


SM6_TIMES = list(range(0, t(9), 10 * FRAME))


def sm6_build(client, files):
    """The fixture with no smooth action; its renders, in SM6_TIMES order."""
    doc = Doc(client, "sm6")
    try:
        movie = doc.call("import_media", path=str(files["movie"]))["media"]
        first = doc.call("add_clip", track=doc.tracks[0], media=movie, at=0)["new_clips"][0]
        doc.call("trim_end", clip=first, to=t(5))
        second = doc.call("add_clip", track=doc.tracks[0], media=movie,
                          at=t(5))["new_clips"][0]
        doc.call("trim_end", clip=second, to=t(9))
        doc.call("add_transition", clip=second, kind="wipe", duration=t(0.5))
        shape = doc.call("add_shape_clip", track=doc.tracks[1], at=0, duration=t(6),
                         shape={"kind": "rectangle", "width": 200, "height": 100})["new_clips"][0]
        curves = ["linear", "ease_in", "ease_out", "ease_in_out"]
        for index, curve in enumerate(curves):
            doc.action(first, t(index), t(1), curve,
                       {"video": {"x": 40 * (index + 1), "scale": 1 + 0.1 * index}})
            doc.action(shape, t(index), t(1), curve,
                       {"video": {"y": -30 * (index + 1), "rotation": 10 * (index + 1)}})
        second_now = next(c for c in doc.state()["clips"]
                          if c["track"] == doc.tracks[0] and c["id"] != first)
        doc.call("add_speed_ramp", clip=second_now["id"], shape="ramp_up", rate=1.5,
                 **{"from": t(1)}, to=t(2))
        return [doc.render(at, "sm6") for at in SM6_TIMES]
    finally:
        doc.close()


def launch_and(binary, log, body):
    launched = mcp.launch(str(binary), [],
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(HOME)}),
                          log_path=str(log), timeout=CALL_BOUND)
    try:
        if launched.client is None:
            raise RuntimeError(f"{binary} did not listen")
        print(f"  instance PID {launched.child.pid} ({binary})", flush=True)
        return body(launched.client)
    finally:
        launched.stop()


def base_renders(files):
    """SM6's renders on the base's own app, or raises naming why there are none."""
    sha, rule = tree_copy.default_base()
    if sha is None:
        raise RuntimeError(f"no base: {rule}")
    print(f"  SM6's base: {sha} ({rule}), a {proof_app.config()} build", flush=True)
    made, _, why = tree_copy.make_base_copy(str(BASE_COPY), sha)
    if made is None:
        raise RuntimeError(why)
    try:
        app, why = tree_copy.build_app(Path(made), BUILD_BOUND)
        if app is None:
            raise RuntimeError(f"the base app ({sha[:8]}) did not build: {why}")
        return sha, launch_and(proof_app.executable(app), WORK / "base-instance.log",
                               lambda client: sm6_build(client, files))
    finally:
        tree_copy.remove_tree(str(BASE_COPY))


def with_instance(binary, files):
    log = WORK / "instance.log"
    tree = {}

    def rows(client):
        for row, body in (("SM1", lambda: sm1(client)), ("SM2", lambda: sm2(client)),
                          ("SM3", lambda: sm3(client)), ("SM4", lambda: sm4(client)),
                          ("SM5", lambda: sm5(client, files))):
            if row in selected:
                attempt(body, row)
        if "SM6" in selected:
            tree["renders"] = attempt(lambda: sm6_build(client, files), "SM6")

    try:
        launch_and(binary, log, rows)
    except RuntimeError as error:
        for row in set(APP_ROWS) & selected:
            check(row, False, str(error))
        return
    try:
        lines = [line.strip() for line in open(log, errors="replace") if "Frame Job: " in line]
    except OSError:
        lines = [f"{log} could not be read"]
    check("Z1", not lines, f"{log.name}: grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")
    if "SM6" in selected and tree.get("renders") is not None:
        def sm6():
            sha, base = base_renders(files)
            differ = [at for at, a, b in zip(SM6_TIMES, tree["renders"], base) if a != b]
            check("SM6", not differ and len(base) == len(tree["renders"]),
                  f"{len(SM6_TIMES)} frames against the base {sha[:8]}'s app; "
                  f"{len(differ)} differ {differ[:4]}")
        attempt(sm6, "SM6")


# ---- mutants -------------------------------------------------------------------------------

def edited(name, root):
    for path, anchor, replacement in MUTANTS[name][1]:
        target = root / path
        text = target.read_text()
        if text.count(anchor) != 1:
            return f"the anchor occurs {text.count(anchor)} times in {path}"
        target.write_text(text.replace(anchor, replacement))
    return None


def run_mutant(name):
    named = MUTANTS[name][0]
    print(f"ST1 — the {name} MUTANT ({', '.join(named)} must FAIL)", flush=True)
    copy = WORK / "mutant-core"
    if copy.exists():
        tree_copy.remove_tree(str(copy))
    copy.mkdir(parents=True)
    shutil.copytree(ROOT / "core", copy / "core", ignore=shutil.ignore_patterns("target"))
    os.symlink(ROOT / "graphic", copy / "graphic")
    why = edited(name, copy)
    if why:
        print(f"mutant {name}: the control could not be performed — {why}")
        return 2
    env = bounded.child_env({"CARGO_TARGET_DIR": str(WORK / "mutant-target")})
    try:
        run = subprocess.run(["cargo", "test", "--release", "--test", "smooth_curve"],
                             cwd=copy / "core", capture_output=True, text=True,
                             timeout=BUILD_BOUND, env=env)
    except subprocess.TimeoutExpired:
        print(f"mutant {name}: the control could not be performed — cargo test ran past "
              f"{BUILD_BOUND} s")
        return 2
    (WORK / f"mutant-{name}.log").write_text(run.stdout + run.stderr)
    failed = [line.split()[1] for line in run.stdout.splitlines()
              if line.startswith("test ") and line.endswith("FAILED")]
    if run.returncode != 0 and not failed:
        print(f"mutant {name}: the control could not be performed — cargo test did not run "
              "the tests (see the log)")
        return 2
    caught = [f for f in failed if any(f.startswith(p) for p in named)]
    print(f"failing tests: {failed or 'none'}")
    print(f"MUTANT {name} {'CAUGHT' if caught else 'SURVIVED'}: {', '.join(named)} "
          f"{'failed' if caught else 'passed'}")
    return 1 if caught else 0


# ---- main ----------------------------------------------------------------------------------

def main():
    global selected
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    if args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        unknown = selected - set(ROWS)
        if unknown:
            print(f"unknown rows: {sorted(unknown)}")
            return 2
        if selected & set(APP_ROWS):
            selected.add("Z1")
    if WORK.exists():
        for child in WORK.iterdir():
            if child.name not in KEEP:
                tree_copy.remove_tree(str(child)) if child.is_dir() else child.unlink()
    HOME.mkdir(parents=True, exist_ok=True)
    if args.mutant:
        return run_mutant(args.mutant)
    files = media()

    print(f"ST1 — the smooth action curve ({proof_app.config()} build)", flush=True)
    binary = Path(args.app) if args.app else proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    with_instance(binary, files)

    failed = [name for name, runs in results.items() if not all(ok for ok, _ in runs)]
    passed = [name for name in results if name not in failed]
    print(f"\n{len(passed)}/{len(results)} rows passed" + (f"; failed {failed}" if failed else ""))
    return 0 if not failed and results else 1


if __name__ == "__main__":
    sys.exit(main())
