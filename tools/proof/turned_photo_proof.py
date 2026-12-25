#!/usr/bin/env python3
"""A photo's size is the one it is shown at (spec §11 #741).

    python3 tools/proof/turned_photo_proof.py [--only E1,C1] [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home. The photo is a 400 × 300 JPEG in four quarters, as its
pixels lie: red and green over blue and white. Its EXIF orientation is written here, byte by byte,
so nothing under test makes it. Turned a quarter (6, a phone held upright) it is shown 300 × 400:
blue and red over white and green.

- E1 `import_media` of the photo at each orientation 1 to 8, and with none: 300 × 400 at 5 to 8,
  400 × 300 at the rest. E2 the same of a HEIC, a PNG and a TIFF `sips` made of the turned photo:
  whatever size the file's own upright decode has (`sips -s format png` of it), so a format whose
  conversion bakes the turn in is held to that.
- E3 `open_project` on the photo at 6: a 300 × 400 canvas, and a frame with the four colours in the
  corners. E4 the photo added to a 320 × 180 canvas: scale 0.45, its top and bottom on the canvas.
- C1 a package saved with the photo measured on its side (400 × 300, as an older build wrote it),
  the clip at the scale that build's Fit gave, cropped: opened, the media reads 300 × 400, the rest
  of the project is as the same project made from scratch, there is nothing to undo and it closes
  with no unsaved change.
- C2 saved again, `project.json` holds 300 × 400.
- C4 the picture. The same package opened while the photo's file was away, so its record keeps
  400 × 300, and the file then put back: that is the frame an older build drew. At rest it is
  byte-identical to the corrected one's. With In = Slide Left the frame partway in is not, since
  the slide's travel is worked out from the size, and the corrected one is byte-identical to that
  of the same project made from scratch.
- C3 (CONTROL) left alone: a size that is not the file's (401 × 300), a photo upside down (3), one
  already right, and one whose file is gone.
- Z1 no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs
the mutant's rows: CAUGHT (exit 0) when each fails, SURVIVED (exit 1) otherwise. Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg.
"""

import argparse
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import png_read  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

BASE = ROOT / "tools/proof/work/turned-photo"
WORK = BASE / "run"
CALL_BOUND = 60
BUILD_BOUND = 1500
ROWS = ["E1", "E2", "E3", "E4", "C1", "C2", "C3", "C4", "Z1"]
PROBE = "app/Sources/MediaImporter+Probe.swift"
REPAIR = "app/Sources/ProjectDocument+MissingCopies.swift"
# name: (the rows it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "orientation-ignored": (["E1", "E3", "E4", "C1"], [(
        PROBE, "(5...8).contains(", "(9...9).contains(")]),
    "every-orientation-turns": (["E1", "C3"], [(
        PROBE, "(5...8).contains(", "(2...8).contains(")]),
    "saved-photo-left": (["C1", "C2", "C4"], [(
        REPAIR, "return correctingTurnedStills(recopyingMissingCopies(cursors))",
        "return recopyingMissingCopies(cursors)")]),
    "any-size-corrected": (["C3"], [(
        REPAIR, "                size.width == media.height, size.height == media.width\n",
        "                size.width > 0\n")]),
}
RED, GREEN, BLUE, WHITE, BLACK = "red", "green", "blue", "white", "black"

results = {}
selected = set(ROWS)


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


# ---- photos -----------------------------------------------------------------------

def exif(orientation):
    """An APP1 segment holding one little-endian IFD with one entry, Orientation."""
    tiff = (b"II*\0" + struct.pack("<IH", 8, 1)
            + struct.pack("<HHIHH", 0x0112, 3, 1, orientation, 0) + struct.pack("<I", 0))
    body = b"Exif\0\0" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body


def make_photos(folder):
    """{orientation or None: the JPEG}; the pixels are one encode for all of them."""
    folder.mkdir(parents=True)
    plain = folder / "plain.jpg"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "color=black:s=400x300,format=rgb24,geq="
         "r='if(lt(Y,150),if(lt(X,200),255,0),if(lt(X,200),0,255))'"
         ":g='if(lt(X,200),0,255)':b='if(lt(Y,150),0,255)'",
         "-frames:v", "1", "-q:v", "2", "-update", "1", str(plain)], check=True)
    raw = plain.read_bytes()
    assert raw[:2] == b"\xff\xd8" and b"Exif" not in raw
    photos = {None: plain}
    for orientation in range(1, 9):
        photos[orientation] = folder / f"turned{orientation}.jpg"
        photos[orientation].write_bytes(raw[:2] + exif(orientation) + raw[2:])
    return photos


def sips(source, kind, out):
    subprocess.run(["sips", "-s", "format", kind, str(source), "--out", str(out)],
                   check=True, capture_output=True)
    return out


class Frame:
    def __init__(self, path):
        self.bytes = Path(path).read_bytes()
        self.width, self.height, self.data = png_read.rgba8(str(path))

    def colour(self, fx, fy):
        """The named colour nearest the pixel at that fraction of the frame."""
        at = (int(fy * (self.height - 1)) * self.width + int(fx * (self.width - 1))) * 4
        bits = tuple(int(v > 128) for v in self.data[at:at + 3])
        return {(1, 0, 0): RED, (0, 1, 0): GREEN, (0, 0, 1): BLUE, (1, 1, 1): WHITE,
                (0, 0, 0): BLACK}.get(bits, str(bits))

    def corners(self, x0=0.03, x1=0.97, y0=0.03, y1=0.97):
        return [self.colour(x, y) for y in (y0, y1) for x in (x0, x1)]


TURNED = [BLUE, RED, WHITE, GREEN]


# ---- the rows ---------------------------------------------------------------------

class Doc:
    def __init__(self, client, path, tool="new_project"):
        self.client, self.path = client, path
        client.call(tool, path=str(path))

    def call(self, tool, **arguments):
        return self.client.call_with(tool, {"project": str(self.path), **arguments})

    def project(self):
        return self.call("get_project")["project"]

    def add(self, path):
        return self.call("import_media", path=str(path))["media"]

    def size(self, media):
        found = next(m for m in self.project()["media"] if m["id"] == media)
        return [found["width"], found["height"]]

    def frame(self, name, t=0):
        out = WORK / f"{name}.png"
        self.call("render_frame", t=t, path=str(out))
        return Frame(out)


def imports(client, photos):
    doc = Doc(client, WORK / "imports.framejob")
    sizes = {o: doc.size(doc.add(path)) for o, path in photos.items()}
    want = {o: [300, 400] if o in (5, 6, 7, 8) else [400, 300] for o in photos}
    check("E1", sizes == want, f"{sizes}")
    if "E2" in selected:
        for kind, suffix in (("heic", "heic"), ("png", "png"), ("tiff", "tiff")):
            made = sips(photos[6], kind, WORK / f"made.{suffix}")
            upright = png_read.rgba8(str(Doc.upright(doc, made)))[:2]
            size = doc.size(doc.add(made))
            check("E2", size == list(upright), f"{kind}: {size}, drawn at {list(upright)}")
    doc.call("close_project", discard=True)


def upright(doc, path):
    """`path` drawn alone at scale 1 on a canvas larger than it, cropped to what is not black."""
    made = Doc(doc.client, WORK / f"upright-{path.suffix[1:]}.framejob")
    made.call("set_canvas", width=800, height=800, fit_new_clips=False)
    track = made.project()["tracks"][0]["id"]
    made.call("add_clip", track=track, media=made.add(path), at=0)
    frame = made.frame(f"upright-{path.suffix[1:]}")
    made.call("close_project", discard=True)
    middle_row = range(400 * 800, 401 * 800)
    column = range(400, 800 * 800, 800)
    lit = lambda i: any(v > 60 for v in frame.data[i * 4:i * 4 + 3])  # noqa: E731
    width, height = sum(map(lit, middle_row)), sum(map(lit, column))
    out = WORK / f"size-{path.suffix[1:]}.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"color=black:s={width}x{height}", "-frames:v", "1", "-update", "1", str(out)],
                   check=True)
    return out


Doc.upright = staticmethod(upright)


def placed(client, photos):
    if "E3" in selected:
        # Opening a picture makes an untitled project, which goes by being in front.
        client.call("open_project", path=str(photos[6]))
        canvas = client.call("get_project")["project"]["canvas"]
        out = WORK / "opened.png"
        client.call("render_frame", t=0, path=str(out))
        frame = Frame(out)
        client.call("close_project", discard=True)
        check("E3", [canvas["width"], canvas["height"]] == [300, 400]
              and frame.corners() == TURNED,
              f"canvas {canvas['width']} × {canvas['height']}, corners {frame.corners()}")
    if "E4" in selected:
        doc, clip = small(client, photos[6], "fitted")
        scale = next(c for c in doc.project()["clips"] if c["id"] == clip)["video"]["scale"]
        frame = doc.frame("fitted")
        # 300 × 400 at 0.45 is 135 × 180: x from 92.5 to 227.5 of 320.
        corners = frame.corners(100 / 320, 220 / 320)
        sides = [frame.colour(0.2, 0.5), frame.colour(0.8, 0.5)]
        check("E4", abs(scale - 0.45) < 1e-9 and corners == TURNED and sides == [BLACK, BLACK],
              f"scale {scale}, corners {corners}, beside it {sides}")
        doc.call("close_project", discard=True)


def small(client, photo, name):
    """A 320 × 180 project with `photo` as its one clip, and the clip."""
    doc = Doc(client, WORK / f"{name}.framejob")
    doc.call("set_canvas", width=320, height=180, fit_new_clips=True)
    track = doc.project()["tracks"][0]["id"]
    clip = doc.call("add_clip", track=track, media=doc.add(photo), at=0)["new_clips"][0]
    return doc, clip


def refusal(doc, tool):
    """What `tool` answers when it refuses; None when it does not."""
    try:
        doc.call(tool)
    except mcp.ToolError as error:
        return str(error)
    return None


def resized(path, size):
    """`project.json` of the closed package at `path`, its one media given `size`."""
    file = path / "project.json"
    project = json.loads(file.read_text())
    media = project["media"][0]
    media["width"], media["height"] = size
    file.write_text(json.dumps(project))


def still(client, photos):
    """C4: the frames of one project at rest and partway into a slide, made from scratch, with the
    older build's record, and corrected."""
    photo = WORK / "slide.jpg"
    shutil.copyfile(photos[6], photo)
    doc, clip = small(client, photo, "slide")
    doc.call("set_video", clips=[clip],
             patch={"scale": 0.6, "crop": {"l": 30, "t": 0, "r": 0, "b": 50},
                    "motion": {"in": {"kind": "slide_left", "duration": 300_000}}})
    media = doc.project()["media"][0]["id"]

    def read(tag):
        return (doc.size(media), doc.frame(f"{tag}-slide", 100_000).bytes,
                doc.frame(f"{tag}-rest", 600_000).bytes)

    made = read("made")
    doc.call("save_project")
    doc.call("close_project")
    resized(doc.path, [400, 300])
    photo.unlink()  # not renamed: the record's bookmark would find it
    doc = Doc(client, doc.path, "open_project")
    shutil.copyfile(photos[6], photo)
    doc.call("cancel_sheet")  # the missing-media sheet
    old = read("old")
    doc.call("close_project", discard=True)
    doc = Doc(client, doc.path, "open_project")
    now = read("now")
    doc.call("close_project", discard=True)
    lit = len(set(Frame(WORK / "old-rest.png").data)) > 2
    check("C4", old[0] == [400, 300] and now[0] == made[0] == [300, 400] and lit
          and old[2] == now[2] and old[1] != now[1] and now[1:] == made[1:],
          f"record {old[0]} then {now[0]}; at rest the same {old[2] == now[2]}; partway into the "
          f"slide the same {old[1] == now[1]}, and as made from scratch {now[1:] == made[1:]}")


def saved(client, photos):
    if selected & {"C1", "C2"}:
        doc, clip = small(client, photos[6], "saved")
        # What the older build's Fit gave: 180 ÷ 300.
        doc.call("set_video", clips=[clip],
                 patch={"scale": 0.6, "x": 12, "crop": {"l": 30, "t": 0, "r": 0, "b": 50}})
        before = doc.project()
        doc.call("save_project")
        doc.call("close_project")
        resized(doc.path, [400, 300])
        doc = Doc(client, doc.path, "open_project")
        after = doc.project()
        size = doc.size(after["media"][0]["id"])
        undone = refusal(doc, "undo") or "an undo step"
        nothing = "nothing to undo" in undone
        refused = refusal(doc, "close_project")
        check("C1", size == [300, 400] and after == before and nothing and refused is None,
              f"{size}, project as it was {after == before}, undo: {undone[:40]}, "
              f"closed without asking {refused is None}")
        if refused:
            doc.call("close_project", discard=True)
        doc = Doc(client, doc.path, "open_project")
        doc.call("add_marker", at=0)
        doc.call("save_project")
        doc.call("close_project")
        kept = json.loads((doc.path / "project.json").read_text())["media"][0]
        check("C2", [kept["width"], kept["height"]] == [300, 400],
              f"on disk {kept['width']} × {kept['height']}")
    if "C4" in selected:
        still(client, photos)
    if "C3" in selected:
        gone = WORK / "gone.jpg"
        for name, photo, size in (("other-size", photos[6], [401, 300]),
                                  ("upside-down", photos[3], [400, 300]),
                                  ("right", photos[6], [300, 400]), ("gone", gone, [400, 300])):
            if photo is gone:
                shutil.copyfile(photos[6], gone)
            doc, _ = small(client, photo, name)
            doc.call("save_project")
            doc.call("close_project")
            resized(doc.path, size)
            if photo is gone:
                gone.unlink()
            doc = Doc(client, doc.path, "open_project")
            now = doc.size(doc.project()["media"][0]["id"])
            check("C3", now == size, f"{name}: {size} → {now}")
            doc.call("close_project", discard=True)


def app_rows(binary):
    photos = make_photos(WORK / "photos")
    log = WORK / "instance.log"
    launched = mcp.launch(str(binary), [], log_path=str(log), timeout=CALL_BOUND,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(WORK / "home")}))
    try:
        if launched.client is None:
            print("the app did not listen")
            return
        for names, rows in ((("E1", "E2"), imports), (("E3", "E4"), placed),
                            (("C1", "C2", "C3", "C4"), saved)):
            if not selected & set(names):
                continue
            try:
                rows(launched.client, photos)
            except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
                for name in names:
                    if name not in results:
                        check(name, False, f"{type(error).__name__}: {error}")
    finally:
        launched.stop()
        lines = [x.strip() for x in open(log, errors="replace") if "Frame Job: " in x]
        check("Z1", not lines, f"grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def mutant_app(name):
    made, reason = tree_copy.make_copy(str(WORK / "tree"))
    if made is None:
        return None, reason
    for path, anchor, replacement in MUTANTS[name][1]:
        target = Path(made) / path
        if not target.resolve().is_relative_to(Path(made).resolve()):
            return None, f"{path} is the tree's own file, linked into the copy"
        text = target.read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}"
        target.write_text(text.replace(anchor, replacement))
    app, reason = tree_copy.build_app(Path(made), BUILD_BOUND)
    return (proof_app.executable(app), None) if app else (None, reason)


def main():
    global selected, WORK
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    if args.mutant:
        selected = set(MUTANTS[args.mutant][0])
        WORK = BASE / args.mutant
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    (WORK / "home").mkdir(parents=True)
    binary = Path(args.app) if args.app else None
    if args.mutant:
        binary, why = mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    elif binary is None:
        binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    app_rows(binary)
    failed = sorted(n for n, runs in results.items() if not all(ok for ok, _ in runs))
    lost = sorted(selected - set(results))
    print(f"\n{len(results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        missed = [n for n in MUTANTS[args.mutant][0] if n not in failed]
        print(f"MUTANT {args.mutant} {'SURVIVED ' + ', '.join(missed) if missed else 'CAUGHT'}")
        tree_copy.remove_tree(str(WORK / "tree"))
        return 1 if missed else 0
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
