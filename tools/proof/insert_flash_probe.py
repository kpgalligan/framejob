#!/usr/bin/env python3
"""The insert flash (#654): a structural edit made while paused keeps the old picture on the
canvas until the new item's first frame is displayed, instead of two black frames.

What happened. Every Insert ▸ Graphic… turned the preview's canvas black for about two frames
before the graphic was drawn. An inserted clip adds instruction boundaries to the plan, so
`Playback.update` takes the structural arm and `finishRebuild` swaps the player's item
(`replaceCurrentItem(with:)`); the `AVPlayerLayer` holds no frame from the swap until the new
item's first composed one, and the canvas background — black by default — shows through. The
gap is long because AVFoundation makes a new `Compositor` per item, so the renderer's caches
start empty. A property edit takes the refresh arm and never swaps, which is why typing never
flashed. The fix (`PreviewHold.swift`) puts the outgoing compositor's last frame
(`Compositor.lastComposedFrame`) on a plain `CALayer` beside each player layer at the swap and
takes it down at the first displayed frame after the first completed seek on the new item.

Why a probe and not an MCP script. `render_frame` composes offline and no tool reads the
editor's own layer across a swap. This is `media_less_playback_probe.py`'s instrument:
`insert_flash_probe.swift` compiled as `main.swift` against the whole of `app/Sources` with
`swift_build.py`'s line, the app's `Compositor.metal`, `Fonts` and `Blank.mp4` beside it,
`--sources PATH` to build the same probe over another tree. It names NO symbol the fix adds:
the hold is found as the sublayer named "FrameJobPreviewHold" beside the player layer, so the
probe builds over the unfixed tree too. Held rebuilds use `scope_playhead_probe.swift`'s
`arm` / `waitHeld` / `release` over `Playback.rebuildHop`. Every subprocess runs under
`graphics_spike/bounded.py`.

Fixtures, rewritten every run under `work/insert-flash/`: `sdr.framejob` (432 × 280 black
canvas, one 3 s white-PNG image clip), `hlg.framejob` (the same with `"output": "hlg"`) and
`card.js` outside both, a module drawing a full-canvas #808080 rect for 30 frames.

The sampler: from 50 ms before an edit for 1.5 s, in 1 ms run-loop slices, each sample the
current item, `Playback.isSeeking` (read at the top of the slice), the displayed buffer (its
40 × 40 mean and IOSurface id) and the hold layer's state. The swap is the first sample with
another item; the new item's first displayed buffer the first sample after it with that item
and a displayed buffer that is none the old item displayed. "Up" is C's test: the hold
found, not hidden, opacity 1, IOSurface contents, the player layer's frame, `zPosition` > 0.
"Shows a hold" is found and not hidden.

Rows, on `sdr` in one editor: T0 Insert ▸ Graphic's body at 0 s, T1 the same at 1.5 s, S
Insert ▸ Shape, U undo, N a property-only edit (opacity 0.5); then Q1's takes, O2, W1, E1;
H1 on `hlg`.
  G1 [pic] CONTROL  N's longest run with no displayed buffer is under half of T0's.
  G2 [pic] CONTROL  T0, T1, S and U each swap the item and have a sample with the new item
                    and no displayed buffer.
  C·X [pic]         X in T0, T1, S, U: the hold is up at every sample from the swap to the
                    new item's first displayed buffer; the uncovered ms printed.
  O1 [pic]          T0's held surface is the one displayed before the edit (same IOSurface
                    id, else same format, colour attachments and mean within 1).
  A1                each of T0's, T1's, S's and U's holds has no animation keys at its
                    first sample (T0's alone cannot see an animation: its layer is added in
                    the same transaction).
  R·X [pic]         from 100 ms after the new item's first displayed buffer no sample shows
                    the hold or its contents, and the last sample is a new frame of the new
                    item (the card's grey, 128 ± 3, for T0, T1 and U).
  N1                N never shows a hold.
  H1 [pic]          on `hlg`, T0 swaps and never shows a hold.
  E1                the rebuild held: after the swap the hold is up, and deleting every clip
                    in the same run-loop turn hides it at once, with no contents. Its
                    detail also prints `wellMean`, the well's centre (21 × 21 px) in a
                    `cacheDisplay` of the editor's view at the held moment, unscored: a
                    `cacheDisplay` paints a hold (146.4 with the hold up, 0 unfixed).
  W1 [pic]          View ▸ Preview Window open: S's swap is covered on the panel's player
                    layer by its own hold (C's test there).
  Q1 [pic]          a scrub across the swap: paused at 0.5 s, S held, then from before the
                    release until 1 s after the swap `Playback.seek(to:)` twice per slice (0.5 s,
                    1 s); no sample from 100 ms after the new item's first displayed buffer
                    shows a hold. A take counts only if `isSeeking` was true at the top of
                    every slice from the swap to 300 ms after that buffer; a take that
                    rested is retaken (at most 5), and Q1 fails "scrub rested" with none.
  O2 [pic]          the playhead at the timeline's end, settled (its displayed mean printed),
                    then S: the item swaps and no sample shows a hold.

[pic] rows read the displayed buffer and are skipped BY NAME on a locked console.

Exit (`cache_pass_probe.py`'s rule): a plain run exits 0 iff every row passed (a skipped row
did not), 1 otherwise. A `--mutant` run exits 1 when every row the mutant names failed
(caught), 0 when one passed (survived), and 2 when a `before` is not found exactly once, the
copy does not build, or a named row was not scored.

    python3 tools/proof/insert_flash_probe.py [--sources PATH] [--mutant NAME]
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "graphics_spike"))
import bounded  # noqa: E402
import swift_build  # noqa: E402

WORK = os.path.join(HERE, "work", "insert-flash")
SOURCES = os.path.join(ROOT, "app", "Sources")
PROBE_SWIFT = os.path.join(HERE, "insert_flash_probe.swift")
SHADER = os.path.join(ROOT, "app", "Resources", "Shaders", "Compositor.metal")
FONTS = os.path.join(ROOT, "app", "Resources", "Fonts")
PLACEHOLDER = os.path.join(ROOT, "app", "Resources", "Blank.mp4")
HEADER = os.path.join(ROOT, "core", "include", "framejob_core.h")

TICKS = 600_000
WIDTH, HEIGHT = 432, 280
GREY = 128
EDITS = ["T0", "T1", "S", "U"]

CARD = """export const meta = { name: "Card", width: %d, height: %d, durationInFrames: 30 };
export function render(frame, props, ctx) {
  return svg(ctx, `<rect x="0" y="0" width="${ctx.width}" height="${ctx.height}" fill="#808080"/>`);
}
""" % (WIDTH, HEIGHT)

# name: (the rows it must fail, [(file, before, after), ...]) — applied to a copy of
# app/Sources under work/insert-flash/, each `before` found exactly once.
MUTANTS = {
    "no-hold": (["C·T0", "C·T1", "C·S", "C·U", "O1", "E1", "W1"], [
        ("Playback.swift", "            holding = false\n            beginHolds()\n",
         "            holding = false\n")]),
    "release-at-landing": (["C·T0"], [
        ("PreviewHold.swift", "        if playing {\n            end()\n            return\n        }\n",
         "        if playing || !playing {\n            end()\n            return\n        }\n")]),
    "no-release": (["R·T0", "R·T1", "R·S", "R·U"], [
        ("PreviewHold.swift", "        else { return }\n        end()\n", "        else { return }\n")]),
    "hold-hlg": (["H1"], [
        ("PreviewHold.swift", "        if built?.output == .hlg { return }\n", "")]),
    "hold-at-end": (["O2"], [
        ("PreviewHold.swift", "        if rate == 0, currentTime >= end { return }\n", "")]),
    "landed-at-rest": (["Q1"], [
        ("Playback+Scope.swift", "        isSeeking = false\n        holdsLanded()\n",
         "        isSeeking = false\n"),
        ("Playback+Scope.swift", "        rebuildLog.landed()\n        #endif\n",
         "        rebuildLog.landed()\n        #endif\n        holdsLanded()\n")]),
    "animated": (["A1"], [
        ("PreviewHold.swift",
         "        CATransaction.setDisableActions(true)\n        if hold.superlayer !== superlayer {",
         "        if hold.superlayer !== superlayer {")]),
    "drop-keeps-hold": (["E1"], [
        ("Playback.swift", "            endHolds()\n            if held { endHoldWithoutItem() }\n",
         "            if held { endHoldWithoutItem() }\n")]),
}

results = {}


def format_version():
    """`RC_FORMAT_VERSION` off the tree's own header (`scope_playhead_probe.py`'s)."""
    with open(HEADER) as f:
        match = re.search(r"#define RC_FORMAT_VERSION (\d+)", f.read())
    if match is None:
        raise RuntimeError(f"{HEADER} has no `#define RC_FORMAT_VERSION <n>` line")
    return int(match.group(1))


# ---------------------------------------------------------------------------
# The fixtures.


def white_png(path):
    """A WIDTH × HEIGHT opaque white RGBA PNG, with no dependency."""
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    rows = b"".join(b"\x00" + b"\xff" * (WIDTH * 4) for _ in range(HEIGHT))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(rows)))
        f.write(chunk(b"IEND", b""))


def write_package(name, version, png, extra_canvas):
    package = os.path.join(WORK, f"{name}.framejob")
    shutil.rmtree(package, ignore_errors=True)
    os.makedirs(package)
    canvas = {"width": WIDTH, "height": HEIGHT, "fps": [30, 1], "background": [0, 0, 0, 1],
              "fit_new_clips": True}
    canvas.update(extra_canvas)
    project = {
        "version": version,
        "canvas": canvas,
        "media": [{"id": 5, "kind": "image", "path": png, "width": WIDTH, "height": HEIGHT,
                   "has_video": True}],
        "tracks": [{"id": 1, "name": "Track 1"}],
        "clips": [{"id": 2, "track": 1, "start": 0, "duration": 3 * TICKS,
                   "source": {"kind": "image", "media": 5}, "video": {}}],
        "markers": [], "next_id": 6, "nests": [],
    }
    with open(os.path.join(package, "project.json"), "w") as f:
        json.dump(project, f, indent=1)
    return package


def make_fixtures():
    """([sdr, hlg, card], None) or (None, reason)."""
    os.makedirs(WORK, exist_ok=True)
    try:
        version = format_version()
    except (OSError, RuntimeError) as error:
        return None, f"no format version: {error}"
    png = os.path.join(WORK, "white.png")
    white_png(png)
    card = os.path.join(WORK, "card.js")
    with open(card, "w") as f:
        f.write(CARD)
    return [write_package("sdr", version, png, {}),
            write_package("hlg", version, png, {"output": "hlg"}), card], None


# ---------------------------------------------------------------------------
# The probe — `media_less_playback_probe.py`'s build.


def build_shader(probe):
    lib = os.path.join(probe, "default.metallib")
    air = os.path.join(probe, "Compositor.air")
    if os.path.exists(lib) and os.path.getmtime(SHADER) < os.path.getmtime(lib):
        return lib, None
    step = bounded.run(["xcrun", "-sdk", "macosx", "metal", "-c", SHADER, "-o", air], 300)
    if step["rc"] != 0:
        return None, "xcrun metal failed: " + step["stderr"].strip()[:300]
    step = bounded.run(["xcrun", "-sdk", "macosx", "metallib", air, "-o", lib], 300)
    if step["rc"] != 0 or not os.path.exists(lib):
        return None, "xcrun metallib failed: " + step["stderr"].strip()[:300]
    return lib, None


def build_probe(sources):
    """The probe over `sources`, in a directory of its own per source tree.
    (binary, None) or (None, reason)."""
    if not os.path.isdir(sources):
        return None, f"--sources {sources} is not a directory"
    tag = "probe" if os.path.samefile(sources, SOURCES) else (
        "probe-" + hashlib.sha256(os.path.abspath(sources).encode()).hexdigest()[:10])
    probe = os.path.join(WORK, tag)
    os.makedirs(probe, exist_ok=True)
    binary = os.path.join(probe, "insert_flash_probe")
    entry = os.path.join(probe, "main.swift")
    source = open(PROBE_SWIFT).read()
    if not os.path.exists(entry) or open(entry).read() != source:
        with open(entry, "w") as f:
            f.write(source)
    fonts = os.path.join(probe, "Fonts")
    if not os.path.isdir(fonts) or os.path.getmtime(FONTS) > os.path.getmtime(fonts):
        shutil.rmtree(fonts, ignore_errors=True)
        shutil.copytree(FONTS, fonts)
    placeholder = os.path.join(probe, "Blank.mp4")
    if not os.path.exists(placeholder):
        shutil.copy2(PLACEHOLDER, placeholder)
    shader, why = build_shader(probe)
    if shader is None:
        return None, why
    swift = sorted(os.path.join(sources, name) for name in os.listdir(sources)
                   if name.endswith(".swift") and name != "main.swift")
    lib = os.path.join(ROOT, "core", "target", "release", "libframejob_core.a")
    if not os.path.exists(lib):
        return None, f"{lib} is missing — run `make rust` first"
    try:
        built = swift_build.build(sources=swift + [entry], output=binary, timeout=900)
    except swift_build.SwiftBuildFailed as error:
        return None, (f"swiftc exited {error.rc if error.rc is not None else 'before running'} "
                      f"(expired {error.expired}): "
                      + " | ".join(error.diagnostics[:6] or ["(no output)"]))
    print(f"probe: {binary} " + ("(up to date)" if built.reused
                                 else f"(built in {built.seconds:.1f} s)"))
    return binary, None


def run_probe(binary, fixtures):
    ran = bounded.run([binary] + fixtures, 300, cwd=os.path.dirname(binary))
    with open(os.path.join(os.path.dirname(binary), "stderr.txt"), "w") as f:
        f.write(ran["stderr"])
    if ran["expired"]:
        return None, "the probe ran past 300 s and was killed"
    for line in ran["stdout"].splitlines():
        if line.startswith("ANSWER "):
            answer = json.loads(line[len("ANSWER "):])
            with open(os.path.join(os.path.dirname(binary), "answer.json"), "w") as f:
                json.dump(answer, f)
            return answer, None
    return None, f"no answer (exit {ran['rc']}): {ran['stderr'].strip()[-300:]}"


def console_locked():
    """Host state is a proof input: a locked console displays nothing."""
    out = bounded.run(["ioreg", "-n", "Root", "-d1", "-a"], 60)["stdout"]
    marker = out.find("<key>IOConsoleLocked</key>")
    return marker >= 0 and out[marker:marker + 60].find("<true/>") >= 0


def mutate(sources, name, dest):
    """A copy of `sources` with the mutant's edits; the reason when a `before` is not found
    exactly once."""
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(sources, dest)
    for file, before, after in MUTANTS[name][1]:
        path = os.path.join(dest, file)
        text = open(path).read() if os.path.exists(path) else ""
        if text.count(before) != 1:
            return f"{file}: `{before.strip()}` found {text.count(before)} times"
        with open(path, "w") as f:
            f.write(text.replace(before, after))
    return None


# ---------------------------------------------------------------------------
# Reading the samples.


class Run:
    """One recorded edit on one layer: the rows after the edit, the swap, the new item's
    first displayed buffer."""

    def __init__(self, answer, run, layer=0):
        fields = answer["fields"]
        rows = [dict(zip(fields, r)) for r in run["layers"][layer]]
        before = [r for r in rows if r["t"] < 0]
        self.rows = [r for r in rows if r["t"] >= 0]
        self.run = run
        self.pre_item = before[-1]["item"] if before else (self.rows[0]["item"] if self.rows else 0)
        self.pre_surface = before[-1]["shownSurface"] if before else 0
        self.pre_mean = before[-1]["shownMean"] if before else -1
        self.swap = next((i for i, r in enumerate(self.rows) if r["item"] != self.pre_item), None)
        # Every surface the old item displayed, the swap's own sample included (the layer can
        # still answer the old frame for a sample after the swap): none is the new picture.
        self.old = {r["shownSurface"] for r in before + self.rows[:(self.swap or 0) + 1]
                    if r["shownSurface"]}
        self.first = None
        if self.swap is not None:
            new = self.rows[self.swap]["item"]
            self.first = next((i for i in range(self.swap, len(self.rows))
                               if self.rows[i]["item"] == new and self.rows[i]["shownMean"] >= 0
                               and self.rows[i]["shownSurface"] not in self.old), None)

    def t(self, i):
        return self.rows[i]["t"]

    def gap_ms(self):
        if self.swap is None or self.first is None:
            return None
        return round(self.t(self.first) - self.t(self.swap), 2)

    def window(self):
        return range(self.swap, self.first) if self.swap is not None and self.first is not None \
            else range(0)

    def uncovered_ms(self):
        total = 0.0
        for i in self.window():
            if not up(self.rows[i]):
                total += self.t(i + 1) - self.t(i)
        return round(total, 2)

    def covered(self):
        return self.swap is not None and self.first is not None and all(
            up(self.rows[i]) for i in self.window())

    def longest_empty(self, start=0):
        """The longest run of samples with no displayed buffer, in ms."""
        best, i = 0.0, start
        while i < len(self.rows):
            if self.rows[i]["shownMean"] < 0:
                j = i
                while j < len(self.rows) and self.rows[j]["shownMean"] < 0:
                    j += 1
                end = self.t(j) if j < len(self.rows) else self.t(j - 1)
                best = max(best, end - self.t(i))
                i = j
            else:
                i += 1
        return round(best, 2)

    def shows_hold(self, since=None):
        return [r["t"] for r in self.rows
                if (since is None or r["t"] >= since) and r["found"] and not r["hidden"]]

    def summary(self):
        return {"swap_ms": self.t(self.swap) if self.swap is not None else None,
                "first_ms": self.t(self.first) if self.first is not None else None,
                "gap_ms": self.gap_ms(), "uncovered_ms": self.uncovered_ms(),
                "samples": len(self.rows), "pre_mean": self.pre_mean}


def up(r):
    return (r["found"] and not r["hidden"] and r["opacity"] == 1 and r["holdSurface"] != 0
            and r["frame"] and r["z"] > 0)


# ---------------------------------------------------------------------------
# The rows: (id, needs the picture, predicate → (ok, detail)).


def g1(a):
    t0, n = Run(a, a["T0"]), Run(a, a["N"])
    t0_gap = t0.longest_empty(t0.swap or 0) if t0.swap is not None else 0
    n_gap = n.longest_empty()
    return t0_gap > 0 and n_gap < t0_gap / 2, {"N_ms": n_gap, "T0_ms": t0_gap}


def g2(a):
    out, ok = {}, True
    for e in EDITS:
        r = Run(a, a[e])
        empty = r.swap is not None and any(
            x["item"] == r.rows[r.swap]["item"] and x["shownMean"] < 0 for x in r.rows[r.swap:])
        ok = ok and empty
        out[e] = {"swapped": r.swap is not None,
                  "empty_ms": r.longest_empty(r.swap) if r.swap is not None else None}
    return ok, out


def c_row(e):
    def judge(a):
        r = Run(a, a[e])
        return r.covered(), r.summary()
    return judge


def o1(a):
    pre, held = a["T0"]["pre"], a["T0"]["held"]
    if not held:
        return False, {"pre": pre, "held": "no hold was up"}
    same = held.get("surface") == pre.get("surface") and pre.get("surface", 0) != 0
    alike = (held.get("format") == pre.get("format") and held.get("colour") == pre.get("colour")
             and abs(held.get("mean", -99) - pre.get("mean", 99)) <= 1)
    return same or alike, {"pre": pre, "held": {k: v for k, v in held.items() if k != "anims"},
                           "same_surface": same}


def a1(a):
    # Every edit's hold, not T0's alone: T0's is the editor's first, added to its superlayer
    # in the same transaction, which no implicit action animates whatever the transaction
    # says; T1's, S's and U's are on a layer already in the tree.
    held = {e: a[e]["held"] for e in EDITS}
    if not all(held.values()):
        return False, "no hold was up: " + ", ".join(e for e in EDITS if not held[e])
    return all(h.get("anims") == [] for h in held.values()), {
        e: {"anims": h.get("anims"), "t": h.get("t")} for e, h in held.items()}


def r_row(e):
    def judge(a):
        r = Run(a, a[e])
        if r.first is None:
            return False, r.summary()
        since = r.t(r.first) + 100
        late = [x["t"] for x in r.rows if x["t"] >= since and x["found"]
                and (not x["hidden"] or x["contents"])]
        last = r.rows[-1]
        new_item = r.rows[r.swap]["item"]
        fresh = (last["item"] == new_item and last["shownMean"] >= 0
                 and last["shownSurface"] not in r.old)
        grey = e == "S" or abs(last["shownMean"] - GREY) <= 3
        detail = dict(r.summary(), hold_after_ms=late[:3], last_mean=last["shownMean"])
        return not late and fresh and grey, detail
    return judge


def n1(a):
    r = Run(a, a["N"])
    shown = r.shows_hold()
    return not shown, {"hold_at_ms": shown[:3]}


def h1(a):
    r = Run(a, a["H1"])
    shown = r.shows_hold()
    return r.swap is not None and not shown, dict(r.summary(), hold_at_ms=shown[:3])


def e1(a):
    e = a["E1"]
    up_ = e["up"].get("up") is True
    after = e["after"]
    hidden = after.get("found") is True and after.get("hidden") is True \
        and after.get("contents") is False
    return e["held"] and e["swapped"] and up_ and hidden and e["clipsAfter"] == 0, e


def w1(a):
    w = a["W1"]
    if not w.get("panel"):
        return False, "no preview window layer"
    r = Run(a, w, layer=0)
    return r.covered(), r.summary()


def q1(a):
    takes = []
    for i, take in enumerate(a["Q1"]):
        r = Run(a, take)
        counted = False
        if r.swap is not None and r.first is not None:
            until = r.t(r.first) + 300
            counted = all(x["seeking"] for x in r.rows[r.swap:] if x["t"] <= until)
        takes.append((i, r, counted))
    chosen = next(((i, r) for i, r, counted in takes if counted), None)
    if chosen is None:
        return False, {"scrub rested": [dict(r.summary(), take=i) for i, r, _ in takes]}
    i, r = chosen
    shown = r.shows_hold(since=r.t(r.first) + 100)
    return not shown, dict(r.summary(), take=i, hold_after_ms=shown[:3],
                           last_hold_ms=(r.shows_hold() or [None])[-1])


def o2(a):
    r = Run(a, a["O2"])
    shown = r.shows_hold()
    return r.swap is not None and not shown, dict(
        r.summary(), at_end=a["O2"]["atEnd"], hold_at_ms=shown[:3],
        mean_before_edit=r.pre_mean)


ROWS = (
    [("G1", True, g1), ("G2", True, g2)]
    + [(f"C·{e}", True, c_row(e)) for e in EDITS]
    + [("O1", True, o1), ("A1", False, a1)]
    + [(f"R·{e}", True, r_row(e)) for e in EDITS]
    + [("N1", False, n1), ("H1", True, h1), ("E1", False, e1), ("W1", True, w1),
       ("Q1", True, q1), ("O2", True, o2)]
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", default=SOURCES,
                        help="an app/Sources tree to build the probe over (default: this tree's)")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    sources = os.path.abspath(args.sources)
    print("load average: %.2f %.2f %.2f" % os.getloadavg())
    if args.mutant:
        copy = os.path.join(WORK, f"mutant-{args.mutant}", "Sources")
        why = mutate(sources, args.mutant, copy)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
        sources = copy
    print(f"sources: {sources}")
    fixtures, why = make_fixtures()
    binary, answer = None, None
    if fixtures is not None:
        binary, why = build_probe(sources)
        if binary is None and args.mutant:
            print(f"B0 fail — {why}")
            print(f"mutant {args.mutant}: the control could not be performed — "
                  "the copy did not build")
            return 2
    if binary is not None:
        answer, why = run_probe(binary, fixtures)
    if answer is None and args.mutant:
        print(f"mutant {args.mutant}: the control could not be performed — no row scored: {why}")
        return 2
    locked = console_locked()
    print()
    for rid, picture, judge in ROWS:
        if answer is None:
            results[rid] = (False, why)
        elif picture and locked:
            results[rid] = (None, "skipped: the console is locked, and a locked console "
                                  "displays nothing in any layer")
        else:
            try:
                ok, detail = judge(answer)
            except (KeyError, TypeError, IndexError, ValueError) as error:
                ok, detail = False, f"{type(error).__name__}: {error}"
            results[rid] = (bool(ok), detail if isinstance(detail, str) else json.dumps(detail))
    for rid, _, _ in ROWS:
        ok, detail = results[rid]
        word = "skip" if ok is None else ("pass" if ok else "FAIL")
        print(f"{rid} {word} — {detail}")
    passed = sum(1 for ok, _ in results.values() if ok)
    skipped = sum(1 for ok, _ in results.values() if ok is None)
    print("load average: %.2f %.2f %.2f" % os.getloadavg())
    print(f"scores: {passed}/{len(ROWS)}" + (f", {skipped} skipped by name" if skipped else ""))
    if not args.mutant:
        return 0 if passed == len(ROWS) else 1
    named = MUTANTS[args.mutant][0]
    lost = [row for row in named if results.get(row, (None,))[0] is None]
    if lost:
        print(f"mutant {args.mutant}: the control could not be performed — "
              f"row(s) not scored: {', '.join(lost)}")
        return 2
    survived = [row for row in named if results[row][0]]
    if survived:
        print(f"mutant {args.mutant}: SURVIVED — {', '.join(survived)} passed")
        return 0
    print(f"mutant {args.mutant}: caught — {', '.join(named)} failed")
    return 1


if __name__ == "__main__":
    sys.exit(main())
