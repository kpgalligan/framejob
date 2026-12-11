#!/usr/bin/env python3
"""A one-frame render at an open-GOP file's leading pictures (#685, spec §11 #685; road map
"feature-videos" FV3g): `render_frame`, a GIF's frames and Save Frame draw the picture asked for,
and a read that never returns is stopped and refused while the agent socket keeps answering.

    python3 tools/proof/leading_frames_proof.py [--only L1,H1,…] [--app PATH] [--expect-red]
                                                [--mutant NAME] [--fore]
    RC_PROOF_APP=release python3 tools/proof/leading_frames_proof.py
    RC_PROOF_APP=release python3 tools/proof/leading_frames_proof.py --fore --only S1

The built app (`proof_app`'s choice, or `--app`) on a scratch `CFFIXED_USER_HOME` under
`work/leading-frames/`. The fixtures are made here, so ffmpeg with libx265 is needed at proof
time: 640×360, 30 fps, 4 s, HEVC Main 10 (`hvc1`), x265 `keyint=32:min-keyint=32:scenecut=0:
open-gop=1:bframes=3:b-adapt=0`, so every keyframe but the first is a CRA followed in decode
order by three pictures that present before it; every picture presents 1/600 s after its frame
time (`-output_ts_offset`, a 600 track timescale), as an iPhone clip's do, so the time that shows
a GOP's last leading picture holds its CRA inside the frame after it — the read that never
returned. Source frame n is black with a white bar 5 px wide at x = 5n; the time a row asks for
is the first frame time that shows it, and a frame is RIGHT when the bar found in its picture is
at 5 × the source frame it shows. `bt709.mov` is tagged BT.709, `hlg.mov` BT.2020 HLG. `(c)`
marks a CONTROL, which passes on the base too; every other row is red on the base app, and
`--expect-red` exits 0 only when that holds.

- F1 (c): each fixture is Main 10 `hvc1`, after each keyframe but the first at least two packets
  in decode order present before it, the keyframe presents inside the frame after the time that
  shows its last leading picture, and ffmpeg's own decode of those frames has the bar.
- L1: SDR project, `bt709.mov`, `render_frame` at every leading picture: right.
- L2: SDR project, `hlg.mov`, the same.
- L3 (c): SDR project, `bt709.mov`, each keyframe and the frame before its first leading picture.
- T1: SDR project, `bt709.mov`, the clip's head trimmed to source frame 10 (`trim_start`), so the
  first keyframe's leading pictures have no earlier sync inside the clip: every leading picture
  right.
- T2: the same in an HLG project with `hlg.mov`, each call answered in 60 s.
- G1: a `gif` export of `bt709.mov` across one keyframe (12.5 fps over frame times 93 to 105,
  which the export starts at 1,872,000 ticks, showing source frames 93, 95, 98, 100 and 103):
  every frame right, and at least one of them a leading picture.
- H1: HLG project, `hlg.mov`, every leading picture right, each call answered in 60 s.
- H2: then a NEW client's `tools/list` answers in 10 s.
- B1: an instance with `-RCDevFrameReadFault 5`, HLG project, the first GOP's last leading
  picture (the read that never returns): `isError` with the sentence in 60 s, no file written.
- B2: then a new client's `tools/list` in 10 s and a keyframe's `render_frame` right on the same
  instance.
- Z1 (c): `grep "Frame Job: "` on each launch's log prints nothing.

A call that outlives its bound fails its row, and the proof stops and relaunches its own instance
(it stops only the pids it launched).

Unscored, printed: I1, a clip trimmed to start on a leading picture: `render_frame` at its first
frame, and the first frame of an `h264` export of it (phase 1 does not reach it, spec §11 #685).
P1, `play_preview {digests: true}` played through a leading picture in order, against `seek_to`
that picture (the preview is phase 2).

`--fore` adds S1, outside the default rows: Save Frame at a leading picture through the demo
driver (`-RCDevDemoDriver YES`, a save answered ahead, `demo_idle.gate`'s idle wait first, as
`demo_targets_proof.py`'s TF11): the bar right in the file written. An idle-wait refusal is
printed, not scored. Run it under `tools/demo-video/screen_lock.py` on an idle, unlocked Mac.

`--mutant NAME`: the named decision broken in a `tree_copy.py` copy, whose app is built and driven
for the named rows and Z1. CAUGHT exits 1 when every named row failed, SURVIVED exits 0, and a
control that could not be performed (the copy did not build, an anchor not found once) exits 2.
An instrument that cannot run is a scored failure, never an exit.
"""

import argparse
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import demo_idle  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/leading-frames"
HOME = WORK / "home"
FILES = WORK / "files"
LOGS = WORK / "logs"
SEC = 600_000
FPS = 30
FRAME = SEC // FPS
W, H = 640, 360
SECONDS = 4
KEYINT = 32
OFFSET = SEC // 600       # every picture presents 1/600 s after its frame time
TRIM = 10                 # T1/T2's head trim, in source frames
CALL_BOUND = 120          # an ordinary call
READ_BOUND = 60           # a render_frame the rows bound (T2, H1, B1)
LIST_BOUND = 10           # a new client's tools/list (H2, B2)
JOB_BOUND = 300
I1_BOUND = 60             # I1's export, which a leading picture at a clip's head can stall
BUILD_BOUND = 1500
FILE_BOUND = 30
FAULT = 5
GIF_RANGE = (93, 105)     # frame times; the export starts on its 12.5 fps grid, at 1,872,000

GIF_STEP = SEC * 2 // 25  # 0.08 s
X265 = (f"log-level=error:keyint={KEYINT}:min-keyint={KEYINT}:scenecut=0:open-gop=1:bframes=3:"
        "b-adapt=0")
TAGS = {"bt709": ("bt709", "bt709", "bt709"), "hlg": ("bt2020", "arib-std-b67", "bt2020nc")}
SWITCH = ["-RCDevDemoDriver", "YES"]
IEND = b"IEND\xaeB`\x82"

ROWS = ["F1", "L1", "L2", "L3", "T1", "T2", "G1", "H1", "H2", "B1", "B2", "Z1"]
FORE_ROWS = ["S1"]
CONTROLS = {"F1", "L3", "Z1"}

SEEK = "app/Sources/FrameSeek.swift"
DEEP = "app/Sources/DeepStillFrame.swift"
FRAME_SWIFT = "app/Sources/Exporter+Frame.swift"
COMPOSITOR = "app/Sources/Compositor.swift"
# name: (the rows it must turn red, the edits).
MUTANTS = {
    "no-preroll": (["L1", "L2", "T1", "T2", "G1", "H1"], [(
        SEEK, "        guard devFaultSeconds == nil else { return nil }\n",
        "        return nil\n")]),
    "generator-kept": (["L1", "L2", "T1", "G1"], [(
        FRAME_SWIFT, "        if reads || lead != nil {\n", "        if reads {\n")]),
    "first-sample": (["L1", "H1"], [(
        DEEP, "                if presented >= wanted {\n",
        "                if presented >= wanted || true {\n")]),
    "skips-asked-frame": (["L1", "H1"], [(
        COMPOSITOR, "        if let from = RecipeSource.shared.drawsFrom(key), ticks < from {\n",
        "        if let from = RecipeSource.shared.drawsFrom(key), ticks <= from {\n")]),
    "window-one": (["L1"], [(
        SEEK, "    static let reorderWindow = 128\n", "    static let reorderWindow = 1\n")]),
    "no-bound": (["B1", "B2"], [(
        DEEP, "        var deadline = Date(timeIntervalSinceNow: limit)\n",
        "        var deadline = Date.distantFuture\n")]),
}

results = {}
selected = set(ROWS)
logs = []
facts = {}          # fixture name → {"keys": [...], "leading": {key: [frames]}}


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'PASS' if ok else 'FAIL'} {name}: {detail}", flush=True)


def note(name, detail):
    print(f"  NOTE {name} (unscored): {detail}", flush=True)


def attempt(names, body):
    """`body` when any of `names` is selected; an instrument that raises fails them, never exits."""
    if not selected & set(names):
        return
    try:
        body()
    except Exception as error:  # noqa: BLE001
        for name in names:
            check(name, False, f"the row could not run: {error!r}")


# ---- the fixtures -----------------------------------------------------------------------

def ffmpeg(*arguments):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *arguments], check=True, timeout=300)


def fixtures():
    for name, (primaries, transfer, matrix) in TAGS.items():
        source = (f"nullsrc=s={W}x{H}:r={FPS}:d={SECONDS},format=yuv444p10le,"
                  "geq=lum='if(between(X,5*N,5*N+4),940,64)':cb=512:cr=512,format=yuv420p10le,"
                  f"setparams=color_primaries={primaries}:color_trc={transfer}:"
                  f"colorspace={matrix}")
        ffmpeg("-f", "lavfi", "-i", source, "-c:v", "libx265", "-tag:v", "hvc1", "-profile:v",
               "main10", "-x265-params", X265, "-color_primaries", primaries, "-color_trc",
               transfer, "-colorspace", matrix, "-video_track_timescale", "600",
               "-output_ts_offset", f"{OFFSET / SEC:.7f}", str(FILES / f"{name}.mov"))
        facts[name] = gop(FILES / f"{name}.mov")


def gop(path):
    """Each source frame's presentation time (ticks, presentation order), the keyframes (source
    frames) and, for each, the frames after it in decode order that present before it."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "packet=pts_time,flags", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True, timeout=60).stdout
    packets = []
    for line in out.splitlines():
        parts = line.strip().split(",")
        if len(parts) < 2 or parts[0] in ("", "N/A"):
            continue
        packets.append((round(float(parts[0]) * SEC), "K" in parts[1]))
    pts = sorted(tick for tick, _ in packets)
    index = {tick: n for n, tick in enumerate(pts)}
    keys, leading, key = [], {}, None
    for tick, keyframe in packets:
        frame = index[tick]
        if keyframe:
            key = frame
            keys.append(frame)
            leading[frame] = []
        elif key is not None and frame < key:
            leading[key].append(frame)
        else:
            key = None
    return {"pts": pts, "keys": keys, "leading": {k: sorted(v) for k, v in leading.items()}}


def leading_frames(name):
    return sorted(f for frames in facts[name]["leading"].values() for f in frames)


def time_of(n, name="bt709"):
    """The first frame time (ticks) that shows source frame n: the clip sits at 0."""
    return -(-facts[name]["pts"][n] // FRAME) * FRAME


def shown_at(t, name="bt709"):
    """The source frame shown at timeline tick t: the last presenting at or before it."""
    return max((n for n, tick in enumerate(facts[name]["pts"]) if tick <= t), default=None)


def stream(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=profile,codec_tag_string,color_transfer", "-of",
                          "default=nw=1", str(path)], capture_output=True, text=True,
                         check=True, timeout=60).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


# ---- the bar ----------------------------------------------------------------------------

def rows_of(path):
    """Each picture's middle row as 8-bit grey, scaled to 640 wide."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-fps_mode", "passthrough",
                          "-vf", f"scale={W}:{H}:flags=neighbor,crop={W}:1:0:{H // 2},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True,
                         timeout=120).stdout
    return [raw[i:i + W] for i in range(0, len(raw) - W + 1, W)]


def bar(row):
    """(left edge, width) of the bright run in `row`, or None when it holds no bar."""
    low, high = min(row), max(row)
    if high - low < 48:
        return None
    lit = [x for x, value in enumerate(row) if value > (low + high) / 2]
    return lit[0], lit[-1] - lit[0] + 1


def right(found, n):
    return found is not None and abs(found[0] - 5 * n) <= 1 and 3 <= found[1] <= 7


def shown(found):
    return "no bar" if found is None else f"bar at x {found[0]} (frame {found[0] / 5:g}), " \
                                          f"{found[1]} px"


# ---- instances --------------------------------------------------------------------------

class Instance:
    """One launch of the app; `relaunch` stops this pid alone and starts another like it."""

    def __init__(self, binary, label, arguments=()):
        self.binary, self.label, self.arguments, self.count = binary, label, list(arguments), 0
        self.launched = None
        self.start()

    def start(self):
        self.count += 1
        log = LOGS / f"{self.label}-{self.count}.log"
        logs.append(log)
        env = bounded.child_env({"CFFIXED_USER_HOME": str(HOME)})
        self.launched = mcp.launch(str(self.binary), self.arguments, env=env, log_path=str(log),
                                   timeout=CALL_BOUND)
        print(f"  {self.label}: instance PID {self.launched.child.pid}", flush=True)
        if self.launched.client is None:
            raise RuntimeError(f"{self.label}: the app did not listen")

    @property
    def client(self):
        return self.launched.client

    def bounded(self, seconds):
        """A new client on this instance whose every request is held to `seconds`."""
        return mcp.MCP(self.launched.socket_path, timeout=seconds)

    def relaunch(self):
        print(f"  {self.label}: stopping PID {self.launched.child.pid} and relaunching",
              flush=True)
        self.stop()
        self.start()

    def stop(self):
        if self.launched is not None:
            self.launched.stop()


def parity():
    lines = []
    for log in logs:
        try:
            lines += [line.strip() for line in open(log, errors="replace") if "Frame Job: " in line]
        except OSError:
            lines.append(f"{log} could not be read")
    check("Z1", bool(logs) and not lines,
          f"grep 'Frame Job: ' over {len(logs)} logs printed {lines[:3] or 'nothing'}")


class Project:
    """One new project in an instance; every call names it."""

    def __init__(self, client, name, media, hlg=False, trim=None):
        self.client = client
        self.name = name
        self.folder = WORK / f"out-{name}"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = str(WORK / f"{name}.framejob")
        client.call_with("new_project", {"path": self.path})
        canvas = {"width": W, "height": H, "fps": [FPS, 1]}
        if hlg:
            canvas["output"] = "hlg"
        self.op("set_canvas", **canvas)
        media_id = self.op("import_media", path=str(media))["media"]
        track = self.op("get_project")["project"]["tracks"][0]["id"]
        self.clip = self.op("add_clip", track=track, media=media_id, at=0)["new_clips"][0]
        if trim is not None:
            self.op("trim_start", clip=self.clip, to=trim * FRAME)

    def op(self, tool, **arguments):
        return self.client.call_with(tool, dict(arguments, project=self.path))

    def close(self):
        try:
            self.op("close_project", discard=True)
        except (mcp.ToolError, OSError, RuntimeError):
            pass


def render(client, project, n, tag=""):
    """The bar of `render_frame` at the first frame time showing source frame n, and the seconds
    it took."""
    out = project.folder / f"frame{n:03d}{tag}.png"
    began = time.monotonic()
    client.call_with("render_frame", {"project": project.path, "t": time_of(n),
                                      "path": str(out)})
    spent = time.monotonic() - began
    return bar(rows_of(out)[0]), spent


def frames_right(row, client, project, frames, bound=None):
    """`render_frame` at each of `frames`, each right (and answered in `bound` s when given).
    Answers False when a call outlived its socket bound: the instance is then stuck."""
    for n in frames:
        try:
            found, spent = render(client, project, n)
        except (socket.timeout, TimeoutError) as error:
            check(row, False, f"{project.name} frame {n}: no answer within the bound ({error!r})")
            return False
        timely = bound is None or spent <= bound
        check(row, right(found, n) and timely,
              f"{project.name} frame {n} at {time_of(n)} ticks: {shown(found)}, {spent:.2f} s"
              + (f" (bound {bound} s)" if bound else ""))
    return True


def tools_list(instance):
    """(ok, detail): a NEW client's initialize and tools/list within LIST_BOUND."""
    began = time.monotonic()
    try:
        names = instance.bounded(LIST_BOUND).tools()
    except Exception as error:  # noqa: BLE001
        return False, f"a new client: {error!r} after {time.monotonic() - began:.2f} s"
    spent = time.monotonic() - began
    return spent <= LIST_BOUND and "render_frame" in names, \
        f"a new client's tools/list: {len(names)} tools in {spent:.2f} s"


# ---- F1 ---------------------------------------------------------------------------------

def f1():
    for name in TAGS:
        path = FILES / f"{name}.mov"
        info = stream(path)
        keys, leading = facts[name]["keys"], facts[name]["leading"]
        later = keys[1:]
        enough = bool(later) and all(len(leading[k]) >= 2 for k in later)
        pts = facts[name]["pts"]
        inside = bool(later) and all(
            time_of(max(leading[k]), name) <= pts[k] < time_of(max(leading[k]), name) + FRAME
            for k in later)
        check("F1", info.get("profile") == "Main 10" and info.get("codec_tag_string") == "hvc1"
              and enough and inside,
              f"{name}: {info.get('profile')} {info.get('codec_tag_string')} "
              f"{info.get('color_transfer')}; keyframes {keys}, leading {leading}; each "
              f"keyframe inside the frame after its last leading picture's time {inside}")
        decoded = rows_of(path)
        for n in leading_frames(name):
            found = bar(decoded[n]) if n < len(decoded) else None
            check("F1", right(found, n), f"{name}: ffmpeg's frame {n}: {shown(found)}")


# ---- the main instance ------------------------------------------------------------------

def sdr_rows(instance):
    client = instance.client

    def l1():
        project = Project(client, "l1", FILES / "bt709.mov")
        frames_right("L1", client, project, leading_frames("bt709"))
        project.close()

    attempt(["L1"], l1)

    def l2():
        project = Project(client, "l2", FILES / "hlg.mov")
        frames_right("L2", client, project, leading_frames("hlg"))
        project.close()

    attempt(["L2"], l2)

    def l3():
        project = Project(client, "l3", FILES / "bt709.mov")
        leading = facts["bt709"]["leading"]
        frames = sorted(set(facts["bt709"]["keys"]
                            + [min(v) - 1 for v in leading.values() if v]))
        frames_right("L3", client, project, frames)
        project.close()

    attempt(["L3"], l3)

    def t1():
        project = Project(client, "t1", FILES / "bt709.mov", trim=TRIM)
        frames_right("T1", client, project, [n for n in leading_frames("bt709") if n >= TRIM])
        project.close()

    attempt(["T1"], t1)

    def g1():
        project = Project(client, "g1", FILES / "bt709.mov")
        start, end = GIF_RANGE
        project.op("set_range", start=start * FRAME, end=end * FRAME)
        out = project.folder / "across.gif"
        answer = project.op("export", preset="gif", path=str(out), range="in_out", size=[W, H])
        status = client.wait_export(answer["export_id"], seconds=JOB_BOUND)
        # The export puts its range on its own 12.5 fps grid (`start` in its answer), and each
        # frame shows what the timeline shows at its time.
        begin, count = status["start"], max(1, status["duration"] // GIF_STEP)
        want = [shown_at(begin + k * GIF_STEP) for k in range(count)]
        found = [bar(row) for row in rows_of(status["path"])]
        check("G1", len(found) == len(want) and all(right(f, n) for f, n in zip(found, want))
              and any(n in leading_frames("bt709") for n in want),
              f"from {begin} ticks, {len(found)} frames for {want}: "
              + "; ".join(f"{n}: {shown(f)}" for f, n in zip(found, want)))
        project.close()

    attempt(["G1"], g1)


def unscored(instance):
    """I1 and P1, printed for FV3g."""
    client = instance.client
    key = facts["bt709"]["keys"][1]
    first = facts["bt709"]["leading"][key]
    at = first[1] if len(first) > 1 else first[0]
    try:
        project = Project(client, "i1", FILES / "bt709.mov", trim=time_of(at) // FRAME)
        found, spent = render(client, project, at)
        note("I1", f"clip trimmed to start on leading picture {at}: render_frame there "
                   f"{shown(found)} ({'right' if right(found, at) else 'NOT right'}, "
                   f"{spent:.2f} s)")
        project.op("set_range", start=time_of(at), end=time_of(at) + 6 * FRAME)
        out = project.folder / "head.mp4"
        answer = project.op("export", preset="h264", path=str(out), range="in_out")
        try:
            status = client.wait_export(answer["export_id"], seconds=I1_BOUND)
        except mcp.ToolError as error:
            note("I1", f"the h264 export: {error} (cancelled)")
            project.close()
            raise RuntimeError("the export did not finish") from None
        rows = rows_of(status["path"])
        head = bar(rows[0]) if rows else None
        note("I1", f"the h264 export's first frame: {shown(head)} "
                   f"({'right' if right(head, at) else 'NOT right'})")
        project.close()
    except Exception as error:  # noqa: BLE001
        note("I1", f"could not run: {error!r}")
    try:
        project = Project(client, "p1", FILES / "bt709.mov")
        lead = first[0]
        tick = str(time_of(lead))
        project.op("set_playhead", t=time_of(lead) - 12 * FRAME)
        time.sleep(0.6)
        played = project.op("play_preview", seconds=1.5, digests=True)
        project.op("set_playhead", t=0)
        time.sleep(0.6)
        sought = project.op("play_preview", seconds=2, digests=True, seek_to=time_of(lead))
        a, b = played.get("digests", {}).get(tick), sought.get("digests", {}).get(tick)
        render_ok = None
        try:
            found, _ = render(client, project, lead, "-p1")
            render_ok = right(found, lead)
        except Exception:  # noqa: BLE001
            pass
        note("P1", f"leading picture {lead}: played through in order {str(a)[:16]}, seek_to it "
                   f"{str(b)[:16]}: {'the same' if a and a == b else 'DIFFERENT or missing'}; "
                   f"render_frame there right {render_ok}")
        project.close()
    except Exception as error:  # noqa: BLE001
        note("P1", f"could not run: {error!r}")


def hlg_rows(instance):
    def t2():
        project = Project(instance.client, "t2", FILES / "hlg.mov", hlg=True, trim=TRIM)
        bounded_client = instance.bounded(READ_BOUND)
        if not frames_right("T2", bounded_client, project,
                            [n for n in leading_frames("hlg") if n >= TRIM], READ_BOUND):
            instance.relaunch()
            return
        project.close()

    attempt(["T2"], t2)

    stuck = [False]

    def h1():
        project = Project(instance.client, "h1", FILES / "hlg.mov", hlg=True)
        bounded_client = instance.bounded(READ_BOUND)
        if not frames_right("H1", bounded_client, project, leading_frames("hlg"), READ_BOUND):
            stuck[0] = True
            return
        project.close()

    attempt(["H1"], h1)

    def h2():
        ok, detail = tools_list(instance)
        check("H2", ok, detail)

    attempt(["H2"], h2)
    if stuck[0]:
        print(f"  {instance.label}: PID {instance.launched.child.pid} is stuck; it is stopped",
              flush=True)


def fault_rows(binary):
    instance = None
    try:
        instance = Instance(binary, "fault", ["-RCDevFrameReadFault", str(FAULT)])
        project = Project(instance.client, "b1", FILES / "hlg.mov", hlg=True)
        n = max(facts["hlg"]["leading"][facts["hlg"]["keys"][1]])
        out = project.folder / f"timed-out{n:03d}.png"
        sentence = (f"The frame at {time_of(n, 'hlg')} ticks was not read: no picture arrived in "
                    f"{FAULT} seconds, so the read was stopped. Nothing was written.")

        def b1():
            began = time.monotonic()
            try:
                instance.bounded(READ_BOUND).call_with(
                    "render_frame", {"project": project.path, "t": time_of(n, "hlg"),
                                     "path": str(out)})
                said, error = "answered without an error", False
            except mcp.ToolError as refused:
                said, error = str(refused), True
            except (socket.timeout, TimeoutError) as late:
                said, error = f"no answer within {READ_BOUND} s ({late!r})", False
            spent = time.monotonic() - began
            check("B1", error and sentence in said and spent <= READ_BOUND and not out.exists(),
                  f"frame {n}: {said[:200]!r} in {spent:.2f} s; a file written {out.exists()}")

        attempt(["B1"], b1)

        def b2():
            ok, detail = tools_list(instance)
            check("B2", ok, detail)
            key = facts["hlg"]["keys"][1]
            try:
                found, spent = render(instance.bounded(READ_BOUND), project, key)
                check("B2", right(found, key), f"keyframe {key}: {shown(found)}, {spent:.2f} s")
            except (socket.timeout, TimeoutError) as late:
                check("B2", False, f"keyframe {key}: no answer within {READ_BOUND} s ({late!r})")

        attempt(["B2"], b2)
    except Exception as error:  # noqa: BLE001
        for row in ("B1", "B2"):
            check(row, False, f"the row could not run: {error!r}")
    finally:
        if instance is not None:
            instance.stop()


# ---- S1 ---------------------------------------------------------------------------------

def demo_run(client, project, steps, bound=30):
    started = client.call_with("demo_run", {"project": project.path, "steps": steps})
    deadline = time.monotonic() + bound
    while True:
        status = client.call_with("demo_status", {"run": started["run"]})
        if status["state"] != "running":
            return status
        if time.monotonic() > deadline:
            raise TimeoutError(f"run {started['run']} still running after {bound} s")
        time.sleep(0.1)


def fore_row(binary):
    refusal = demo_idle.wait_for_idle()
    if refusal is not None:
        print(f"  S1 not scored: {refusal}", flush=True)
        return
    instance = Instance(binary, "save-frame", SWITCH)
    try:
        client = instance.client
        project = Project(client, "s1", FILES / "bt709.mov")
        n = leading_frames("bt709")[0]
        project.op("set_playhead", t=time_of(n))
        project.op("demo_prepare")
        out = project.folder / f"saved{n:03d}.png"
        status = demo_run(client, project, [
            {"action": "panel", "answer": "save", "file": str(out), "ahead": True},
            {"action": "menu", "path": ["File", "Save Frame…"], "settle": 1.0},
            {"action": "wait", "until": "no-sheet", "timeout": 3},
        ])
        sent = time.monotonic()
        while time.monotonic() - sent < FILE_BOUND:
            if out.exists() and out.read_bytes().endswith(IEND):
                break
            time.sleep(0.2)
        found = bar(rows_of(out)[0]) if out.exists() else None
        check("S1", status["state"] == "done" and right(found, n),
              f"run {status['state']} {status.get('failure', '')}; Save Frame at frame {n}: "
              f"{shown(found)}")
        project.close()
    finally:
        instance.stop()


# ---- the run ----------------------------------------------------------------------------

def run(binary, fore, extras):
    attempt(["F1"], f1)
    main_rows = {"L1", "L2", "L3", "T1", "T2", "G1", "H1", "H2"}
    if selected & main_rows:
        instance = None
        try:
            instance = Instance(binary, "main")
            sdr_rows(instance)
            if extras:
                unscored(instance)
            hlg_rows(instance)
        except Exception as error:  # noqa: BLE001
            for row in sorted(selected & main_rows):
                if row not in results:
                    check(row, False, f"the row could not run: {error!r}")
        finally:
            if instance is not None:
                instance.stop()
    if selected & {"B1", "B2"}:
        fault_rows(binary)
    if fore and "S1" in selected:
        try:
            fore_row(binary)
        except Exception as error:  # noqa: BLE001
            check("S1", False, f"the row could not run: {error!r}")


def mutate(name):
    """(the copy, None) or (None, why): the tree copy with the mutant's edits."""
    made_copy, reason = tree_copy.make_copy(str(WORK.parent / "leading-frames-mutant"))
    if made_copy is None:
        return None, reason
    for path, anchor, replacement in MUTANTS[name][1]:
        target = Path(made_copy) / path
        text = target.read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}: {anchor[:60]!r}"
        target.write_text(text.replace(anchor, replacement))
    return Path(made_copy), None


def main():
    global selected
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--app")
    parser.add_argument("--expect-red", action="store_true")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--fore", action="store_true")
    args = parser.parse_args()
    known = ROWS + (FORE_ROWS if args.fore else [])
    if args.fore:
        selected = set(known)
    if args.mutant:
        selected = set(MUTANTS[args.mutant][0]) | {"Z1"}
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        unknown = selected - set(known)
        if unknown:
            print(f"unknown rows: {sorted(unknown)}" + (" (S1 needs --fore)" if "S1" in unknown
                                                        else ""))
            return 2
        selected.add("Z1")
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    for folder in (FILES, HOME, LOGS):
        folder.mkdir(parents=True)

    binary = Path(args.app) if args.app else None
    if args.mutant:
        named = " ".join(MUTANTS[args.mutant][0])
        print(f"leading frames — the {args.mutant} MUTANT ({named} must FAIL)", flush=True)
        copy, why = mutate(args.mutant)
        if why is None:
            app, why = tree_copy.build_app(copy, BUILD_BOUND)
            binary = proof_app.executable(app) if app else None
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    if binary is None:
        binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    print(f"leading frames — a one-frame render at an open-GOP file's leading pictures "
          f"({binary.name})", flush=True)

    try:
        fixtures()
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        for row in sorted(selected):
            check(row, False, f"the fixtures were not made: {error!r}")
    else:
        print("  fixtures: " + "; ".join(f"{name} keyframes {facts[name]['keys']}, leading "
                                         f"{leading_frames(name)}" for name in facts), flush=True)
        run(binary, args.fore, extras=not args.mutant and not args.only)
        parity()

    order = known
    failed = [name for name in order if name in results and not all(ok for ok, _ in results[name])]
    passed = [name for name in order if name in results and name not in failed]
    print(f"\n{len(passed)}/{len(passed) + len(failed)} rows passed"
          + (f"; failed {failed}" if failed else ""), flush=True)
    if args.mutant:
        rows = MUTANTS[args.mutant][0]
        missing = [row for row in rows if row not in results]
        if missing:
            print(f"mutant {args.mutant}: the control could not be performed — {missing} never "
                  f"scored")
            return 2
        caught = all(row in failed for row in rows)
        print(f"MUTANT {args.mutant} {'CAUGHT' if caught else 'SURVIVED'}: "
              + ", ".join(f"{row} {'failed' if row in failed else 'passed'}" for row in rows),
              flush=True)
        return 1 if caught else 0
    if args.expect_red:
        wrong = [r for r in failed if r in CONTROLS] + [r for r in passed if r not in CONTROLS]
        print("expected red, every row not marked (c) failing and every (c) passing: "
              + ("held" if not wrong else f"NOT held for {wrong}"), flush=True)
        return 1 if wrong else 0
    return 0 if not failed and results else 1


if __name__ == "__main__":
    sys.exit(main())
