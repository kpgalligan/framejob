#!/usr/bin/env python3
"""A queued export keeps the files it was queued with (spec §11 #726), and an agent's `export`
takes no in/out range while a nest is open (#727).

    python3 tools/proof/queued_export_proof.py [--only U1,M1] [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home. A long export of another project holds the queue while
a row changes something under the jobs that wait behind it; then that export is cancelled and the
jobs run. "The same files" below is byte equality, picture (`apng`) and sound (`audio_wav`), with
the same exports of the same project made while nothing changed, `AV.mov` reversed unless said.

- C1 (CONTROL) two undisturbed exports are the same files, unlike the clip's forward ones.
- U1 a never-saved project closed while its exports wait: the same files. Its cache folder is
  there until they end, and gone after.
- U2 the same, saved before it is closed.
- U3 a waiting job of a closed never-saved project cancelled: the folder goes.
- R1 the clip's media relinked while they wait, and its new reversed copy made: the same files;
  the old copy is there until they end, and gone after.
- R2 relinked, then relinked back, while they wait: the same files, and the copy the project uses
  again is still there after.
- G1 a gated clip's media relinked to a much quieter file while its sound export waits: the same
  sound.
- G2 exported straight after that relink, before the quiet file is measured: the sound is the one
  exported once it is, not one gated by the loud file's level.
- D1 an unsaved duplicate of a package with its own footage, discarded while its exports wait:
  the same files. The jobs' own folder is gone after.
- D2 the same, saved instead, and that package then moved aside.
- M1 a project's package, its footage, cursor file and reversed copy in it, moved while its
  exports wait, then closed: the same files, and nothing made at the old path.
- M2 the package moved while an export that shows an own picture at its end is being written: the
  export starts again, and its last frame is the picture, not the slate.
- M3 a package moved while an export that plays only outside files is being written: it goes on,
  its progress never falling.
- M4 a Save As while they wait, the new package then deleted: the same files.
- M5 a package moved, after an edit, while stems of outside files are being written: each stem,
  a speed ramp's rendered sound in one, is the undisturbed one, and nothing is made at the old
  path.
- M6 the same of an H.264 export of a ramped outside movie, moved six times: it starts again, since the render
  queue would make its sound, and the old package's folder, again.
- M7 two exports wait, the second alone reading a reversed copy that a relink has made obsolete;
  the package moves: both are the undisturbed files.
- F1 a played movie deleted while the job waits: it fails naming it, and writes no file.
- F2 a reversed copy deleted from outside: the same. F3 a file played only outside the job's
  range deleted: the job is done.
  A file used only on a muted track is not missed either.
- F4 a picture deleted while the export that shows it at its end is being written: it fails.
- F5 a reversed clip's own movie deleted while the job waits, its reversed copy still there: the
  picture's export fails (the rotation is read off the movie), the sound's is the same file.
- F6 a movie deleted while an Animated PNG that plays it to the end is being written: it fails.
- F7 a movie deleted while stems are being written over the ones of an export before: it fails,
  and the mix and stems before it are as they were.
- N1 `export {range: "in_out"}` with a nest open is refused, with a range set there and without;
  back on the timeline with a range of its own it runs. With the nest open, `project` runs.
- Z1 no `Frame Job: ` line in the instance's log.

Not proved: a stem whose level was still pending when it was queued, under a move; an edit that lands between an agent's `export` reading the project and reaching the
queue ((e), read from the code), and a clip with Remove Background under a move (`Vision` need
not find a subject in made footage).

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs
the mutant's rows: CAUGHT (exit 0) when one fails, SURVIVED (exit 1) otherwise. Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import cu5_proof  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

BASE = ROOT / "tools/proof/work/queued-export"
WORK = BASE / "run"
MEDIA = ROOT / "tools/proof/media"
SEC = 600_000
CALL_BOUND = 120
BUILD_BOUND = 1500
ROWS = ["C1", "U1", "U2", "U3", "R1", "R2", "G1", "G2", "D1", "D2", "M1", "M2", "M3", "M4", "M5",
        "M6", "M7", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "N1", "Z1"]
GONE = "is no longer where it was when this export was asked for, so nothing was written."

FILES = "app/Sources/ExportQueueController+Files.swift"
QUEUE = "app/Sources/ExportQueueController.swift"
HELD = "app/Sources/ExportHeldFiles.swift"
SOURCES = "app/Sources/Exporter+Sources.swift"
OWN = "app/Sources/ProjectDocument+OwnMedia.swift"
# name: (the rows it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "nothing-held": (["U1", "R1"], [(
        HELD, "holds.values.joined().map(Self.key).contains { $0 == path || $0.hasPrefix(path + \"/\") }",
        "false")]),
    "never-let-go": (["U1", "U3", "R1"], [(
        FILES, "        ExportHeldFiles.shared.release(job.token)\n", "")]),
    "used-again-forgotten": (["R2"], [(
        "app/Sources/ReverseCache.swift", "        ExportHeldFiles.shared.keep(url)\n", "")]),
    "levels-read-late": (["G1"], [(
        FILES, "return measured.pendingLevels.isEmpty ? measured : nil", "return nil")]),
    "draft-not-cloned": (["D1", "D2"], [(
        OWN, "var unsavedPackage: URL? { fileURL == nil ? autosavedContentsFileURL : nil }",
        "var unsavedPackage: URL? { nil }")]),
    "left-behind": (["M1", "M2"], [(
        OWN, "        if titled { ExportQueueController.shared.follow(self, from: old, to: home) }\n",
        "")]),
    "not-started-again": (["M2"], [(
        QUEUE, "        restarting = job.id\n        exporter?.cancelForMove()\n", "")]),
    "renders-still-wanted": (["M6"], [(
        QUEUE, "exporter?.cancelForMove()", "exporter?.cancel()")]),
    "always-started-again": (["M3"], [(
        FILES, "startingAgain: moved || job.readsCacheWhileWriting)", "startingAgain: true)")]),
    "save-as-followed": (["M4"], [(
        FILES, "atPath: old.appendingPathComponent(ProjectDocument.projectFileName).path)",
        "atPath: \"/nothing here\")")]),
    "gap-written": (["F1", "F2"], [(
        SOURCES, "if let error = Self.gone(opened + drawn) { throw error }",
        "if let error = Self.gone([]) { throw error }")]),
    "range-ignored": (["F3"], [(
        SOURCES, "segment.duration > 0 && segment.start < range.upperBound\n"
        "            && range.lowerBound < segment.start + segment.duration",
        "segment.duration > 0")]),
    "slate-kept": (["F4", "F6"], [(
        SOURCES, "Self.gone((rebuilds ? opened : []) + drawn + [masks].compactMap { $0 })",
        "nil")]),
    "opened-once": (["F6"], [(
        SOURCES, "(rebuilds ? opened : []) + drawn", "drawn")]),
    "rotation-forgotten": (["F5"], [(
        SOURCES, "add(segment, alsoItsOwn: true)", "add(segment, alsoItsOwn: false)")]),
    "muted-asked": (["F3"], [(
        SOURCES, "guard let ramps = track.ramps, !ramps.isEmpty else { return true }",
        "guard let ramps = track.ramps, ramps.isEmpty else { return true }")]),
    "renders-forgotten": (["M6"], [(
        FILES, "if !settings.isImageSequence, sound.isolates || sound.voices",
        "if settings.isImageSequence, sound.isolates || sound.voices")]),
    "one-job-at-a-time": (["M7"], [(
        HELD, "        holds = holds.mapValues { $0.map { map($0) ?? $0 } }\n", "")]),
    "stems-replaced-first": (["F7"], [(
        "app/Sources/ExportStems.swift",
        "        do { try requireSources() } catch { return fail(error) }\n", "")]),
    "old-levels-kept": (["G2"], [(
        FILES, "at: MediaImporter.loudnessMarkerURL(for: id, in: cache))?.source == stamp",
        "at: MediaImporter.loudnessMarkerURL(for: id, in: cache)) != nil, stamp.size > 0")]),
    "nest-range-taken": (["N1"], [(
        "app/Sources/AgentServer+Export.swift",
        "            guard document.scope == nil else {\n", "            guard true else {\n")]),
}

results = {}
selected = set(ROWS)
state = {}


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def short(text):
    return str(text).replace(str(WORK), "WORK")


def until(what, body, seconds=60):
    end = time.monotonic() + seconds
    while True:
        got = body()
        if got:
            return got
        if time.monotonic() > end:
            raise RuntimeError(f"not within {seconds} s: {what}")
        time.sleep(0.05)


def error_of(body):
    try:
        body()
    except mcp.ToolError as error:
        return str(error)
    return None


# ---- the app ----------------------------------------------------------------------

class Doc:
    """One open project: `path` addresses it, or None for the front untitled one."""

    def __init__(self, client, path):
        self.client, self.path = client, path and Path(path)

    def call(self, tool, **arguments):
        named = {"project": str(self.path)} if self.path else {}
        return self.client.call_with(tool, {**named, **arguments})

    def project(self):
        return self.call("get_project")["project"]

    def cache(self):
        """The project's cache folder: in its package, or a scratch folder until it has one."""
        return Path(self.call("cache_ledger")["cache"])

    def add(self, source, at=0, duration=None):
        media = self.call("import_media", path=str(source))["media"]
        track = self.project()["tracks"][0]["id"]
        clip = self.call("add_clip", track=track, media=media, at=at)["new_clips"][0]
        if duration:
            self.call("trim_end", clip=clip, to=at + duration)
        return clip, media

    def queue(self, tag, presets=("apng", "audio_wav"), **more):
        """The project's exports under `out/<tag>`, asked for now: `(id, path)` each."""
        folder = WORK / "out"
        folder.mkdir(exist_ok=True)
        asked = [self.call("export", preset=p, path=str(folder / f"{tag}-{p}"), **more)
                 for p in presets]
        return [(a["export_id"], Path(a["path"])) for a in asked]

    def close(self):
        try:
            self.call("close_project", discard=True)
        except mcp.ToolError:
            pass


def new(client, folder, name=None):
    """A 320 × 180 project, saved as `<folder>/<name>.framejob` or never saved."""
    (WORK / folder).mkdir(exist_ok=True)
    path = WORK / folder / f"{name}.framejob" if name else None
    client.call("new_project", **({"path": str(path)} if path else {}))
    doc = Doc(client, path)
    doc.call("set_canvas", width=320, height=180, fps=[30, 1])
    return doc


def media(folder, name, source=None):
    path = WORK / folder / name
    path.parent.mkdir(exist_ok=True)
    shutil.copyfile(source or MEDIA / name, path)
    return path


def picture(folder, name="still.png"):
    path = WORK / folder / name
    path.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:d=1:r=1",
                    "-frames:v", "1", str(path)], check=True, timeout=60)
    return path


def job_folders():
    """The folders of clones the app's jobs have, any instance's: D1 is the one row that asks,
    so it and D2 go in one run."""
    scratch = Path(os.path.realpath(tempfile.gettempdir())) / "FrameJob"
    return set(scratch.glob("*-export"))


def copies(doc):
    """The reversed copies in the project's cache folder."""
    return {p for p in doc.cache().glob("reversed/*.mov") if "partial" not in p.name}


def rendered(doc, before=frozenset()):
    """The project's reversed copy that was not there `before`, once it is."""
    copy = until("the reversed copy", lambda: next(iter(copies(doc) - before), None))
    time.sleep(0.5)  # published on main after the file lands
    return copy


class Held:
    """The queue held by a long export of a project of its own, from `with` to `go`."""

    def __init__(self, client):
        self.client = client

    def __enter__(self):
        self.client.call("new_project")
        doc = Doc(self.client, None)
        track = doc.project()["tracks"][0]["id"]
        doc.call("add_text_clip", track=track, at=0, duration=3600 * SEC,
                 text={"content": "HOLD"})
        self.id = doc.queue("hold", ("h264",))[0][0]
        self.client.call("close_project", discard=True)
        word = self.client.call("export_status", export_id=self.id)["status"]
        if word != "running":
            raise RuntimeError(f"the holding export is {word}")
        self.open = True
        return self

    def go(self):
        if self.open:
            self.open = False
            self.client.call("cancel_export", export_id=self.id)

    def __exit__(self, *_):
        self.go()


def finish(client, asked):
    """Each job's bytes once it is done, or the error it ended with."""
    made = []
    for export_id, path in asked:
        try:
            client.wait_export(export_id, seconds=90)
            made.append(path.read_bytes())
        except mcp.ToolError as error:
            made.append(str(error))
    return made


def same(name, made, want, what):
    said = [m if isinstance(m, str) else m == w for m, w in zip(made, want)]
    check(name, said == [True] * len(want), f"{what}: the same picture and sound {said}")


# ---- the rows ---------------------------------------------------------------------

def reversed_project(client, folder, name=None):
    """AV.mov reversed at 0; its document, clip, media id and reversed copy."""
    doc = new(client, folder, name)
    clip, media_id = doc.add(media(folder, "AV.mov"))
    doc.call("set_reversed", clip=clip, reversed=True)
    copy = rendered(doc)
    if doc.path:
        doc.call("save_project")
    return doc, clip, media_id, copy


def c1(client):
    doc, clip, _, _ = reversed_project(client, "c1", "P")
    first, second = (finish(client, doc.queue(t)) for t in ("c1-a", "c1-b"))
    doc.call("set_reversed", clip=clip, reversed=False)
    forward = finish(client, doc.queue("c1-f"))
    state["reversed"] = first
    check("C1", first == second and all(isinstance(m, bytes) for m in first)
          and all(a != b for a, b in zip(first, forward)),
          f"{[len(m) for m in first]} bytes twice, forwards {[len(m) for m in forward]}")
    doc.close()


def unsaved(client, name, act):
    with Held(client) as held:
        doc, _, _, copy = reversed_project(client, name.lower())
        asked = doc.queue(name)
        act(doc)
        folder = copy.parent.parent
        check(name, copy.exists(), "closed: the reversed copy is still there while they wait")
        held.go()
        same(name, finish(client, asked), state["reversed"], "after the close")
    time.sleep(0.3)
    check(name, not folder.exists(), f"after them, {folder.name[:8]}… is gone")


def u1(client):
    unsaved(client, "U1", lambda doc: doc.call("close_project", discard=True))


def u2(client):
    def act(doc):
        path = WORK / "u2" / "Saved.framejob"
        doc.call("save_project", path=str(path))
        Doc(client, path).call("close_project")
    unsaved(client, "U2", act)


def u3(client):
    with Held(client):
        doc, _, _, copy = reversed_project(client, "u3")
        asked = doc.queue("U3")
        doc.close()
        there = copy.exists()
        for export_id, _ in asked:
            client.call("cancel_export", export_id=export_id)
        check("U3", there and not copy.parent.parent.exists(),
              f"there while they waited {there}, gone once cancelled")


def r1(client):
    with Held(client) as held:
        doc, _, media_id, copy = reversed_project(client, "r1", "P")
        asked = doc.queue("R1")
        doc.call("relink_media", media=media_id, path=str(media("r1", "B.mov")))
        fresh = rendered(doc, {copy})
        check("R1", copy.exists(), f"the new copy {fresh.name} made, the old one still there")
        held.go()
        same("R1", finish(client, asked), state["reversed"], "after the relink")
    time.sleep(0.3)
    check("R1", not copy.exists() and fresh.exists(), "after them the old copy is gone")
    doc.close()


def r2(client):
    with Held(client) as held:
        doc, _, media_id, copy = reversed_project(client, "r2", "P")
        asked = doc.queue("R2")
        doc.call("relink_media", media=media_id, path=str(media("r2", "B.mov")))
        rendered(doc, {copy})
        doc.call("relink_media", media=media_id, path=str(WORK / "r2/AV.mov"))
        held.go()
        same("R2", finish(client, asked), state["reversed"], "relinked and back")
    time.sleep(0.3)
    check("R2", copy.exists(), "the copy the project uses again is still there")
    doc.close()


def quietly(client, name, settle):
    """A gated clip of `speech.mov`, its media relinked to the same sound 30 dB down with its
    export waiting (`G1`) or asked for straight after (`G2`)."""
    folder = name.lower()
    doc = new(client, folder, "P")
    loud, quiet = media(folder, "speech.mov"), WORK / folder / "quiet.mov"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(loud), "-c:v", "copy", "-af",
                    "volume=-30dB", "-c:a", "pcm_s16le", str(quiet)], check=True, timeout=60)
    clip, media_id = doc.add(loud)
    marks = doc.path / "cache/loudness"

    def measured(before=None):
        def landed():
            now = sorted((p.name, p.stat().st_mtime_ns) for p in marks.glob("*"))
            return now if len(now) >= 2 and now != before else None
        found = until("the loudness cache", landed)
        time.sleep(1)
        return found
    doc.call("set_audio", clips=[clip], patch={
        "gate": {"threshold_db": -8, "ratio": 20, "range_db": 60}})
    first = measured()
    was = finish(client, doc.queue(f"{folder}-was", ("audio_wav",)))
    with Held(client) as held:
        asked = doc.queue(name, ("audio_wav",)) if settle else None
        doc.call("relink_media", media=media_id, path=str(quiet))
        asked = asked or doc.queue(name, ("audio_wav",))
        measured(first)
        held.go()
        made = finish(client, asked)
    after = finish(client, doc.queue(f"{folder}-after", ("audio_wav",)))
    want = was if settle else after
    check(name, made == want and isinstance(want[0], bytes) and was != after,
          f"{'the same sound' if made == want else [m if isinstance(m, str) else 'another' for m in made]}"
          f", {'as before' if settle else 'as once measured'}")
    doc.close()


def g1(client):
    quietly(client, "G1", True)


def g2(client):
    quietly(client, "G2", False)


def packaged(client, folder):
    """A saved project whose reversed movie, picture and recording with a cursor file are all in
    its own package, and its exports made with nothing disturbed."""
    doc, clip, _, _ = reversed_project(client, folder, "P")
    doc.add(picture(folder), at=5 * SEC, duration=SEC)
    movie = cu5_proof.recording(folder)
    shown, _ = doc.add(movie, at=6 * SEC)
    doc.call("trim_end", clip=shown, to=7 * SEC)
    doc.call("set_video", clips=[shown], patch={"cursor": {"scale": 3}})
    before = copies(doc)
    doc.call("consolidate_media")
    # The copy is named by its movie's path, so an own movie's is made again.
    rendered(doc, before)
    doc.call("save_project")
    shutil.rmtree(movie.parent)
    for name in ("AV.mov", "still.png"):
        (WORK / folder / name).unlink()
    want = finish(client, doc.queue(f"{folder}-want"))
    if any(isinstance(m, str) for m in want):
        raise RuntimeError(f"the undisturbed exports: {want}")
    return doc, want


def d1(client):
    doc, want = packaged(client, "d1")
    before = job_folders()
    with Held(client) as held:
        draft = Path(doc.call("package_command", command="duplicate")["autosaved"])
        twin = Doc(client, None)
        rendered(twin)
        asked = twin.queue("D1")
        made = job_folders() - before
        twin.call("close_project", discard=True)
        gone = not (draft / "media").exists()
        held.go()
        same("D1", finish(client, asked), want, f"discarded (its package gone: {gone})")
        check("D1", gone, "the autosaved package went at the discard")
    time.sleep(0.3)
    check("D1", made and not made & job_folders(), f"the jobs' {len(made)} folders are gone")
    doc.close()


def d2(client):
    doc, want = packaged(client, "d2")
    with Held(client) as held:
        doc.call("package_command", command="duplicate")
        twin = Doc(client, None)
        rendered(twin)
        asked = twin.queue("D2")
        saved = WORK / "d2" / "B.framejob"
        twin.call("save_project", path=str(saved))
        Doc(client, saved).close()
        os.rename(saved, saved.with_name("aside.framejob"))
        held.go()
        same("D2", finish(client, asked), want, "saved, closed and moved aside")
    doc.close()


def m1(client):
    doc, want = packaged(client, "m1")
    old, to = doc.path, WORK / "m1" / "Moved.framejob"
    with Held(client) as held:
        asked, before = doc.queue("M1"), copies(doc)
        doc.call("package_command", command="move", to=str(to))
        moved = Doc(client, to)
        rendered(moved, before)
        moved.close()
        held.go()
        same("M1", finish(client, asked), want, "moved and closed")
    check("M1", not old.exists(), "nothing made at the old path")


def writing(client, export_id, past=0.03):
    """Waits until the job writes; its progress."""
    def now():
        s = client.call("export_status", export_id=export_id)
        if s["status"] not in ("queued", "running"):
            raise RuntimeError(f"it ended before it was disturbed: {s}")
        return s.get("progress", 0) if "phase" not in s and s.get("progress", 0) > past else None
    return until("the export writing", now)


def followed(client, export_id):
    """Every progress the job answers until it ends."""
    seen = []
    while True:
        s = client.call("export_status", export_id=export_id)
        if s["status"] not in ("queued", "running"):
            return seen, s
        seen.append(s.get("progress", 0))
        time.sleep(0.02)


def last_frame(path):
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-sseof", "-0.2", "-i", str(path), "-frames:v", "1", "-f",
         "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True, timeout=60).stdout


def apart(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a)) if len(a) == len(b) else 255


def long_with_still(client, folder, own):
    """40 s of text, then a picture for 2 s: `own` consolidates it. The frame it should end on."""
    doc = new(client, folder, "P")
    doc.call("set_canvas", width=1280, height=720, fps=[30, 1])
    track = doc.project()["tracks"][0]["id"]
    doc.call("add_text_clip", track=track, at=0, duration=40 * SEC, text={"content": "LONG"})
    clip, media_id = doc.add(picture(folder), at=40 * SEC, duration=2 * SEC)
    if own:
        doc.call("consolidate_media")
        (WORK / folder / "still.png").unlink()
    doc.call("save_project")
    doc.call("set_range", start=40 * SEC, end=42 * SEC)
    (export_id, path), = doc.queue(f"{folder}-want", ("h264",), range="in_out")
    client.wait_export(export_id, seconds=60)
    doc.call("set_range")
    return doc, last_frame(path)


def m2(client):
    doc, want = long_with_still(client, "m2", True)
    (export_id, path), = doc.queue("M2", ("h264",))
    at = writing(client, export_id, past=0.5)
    to = WORK / "m2" / "Moved.framejob"
    doc.call("package_command", command="move", to=str(to))
    seen, end = followed(client, export_id)
    fell = any(b < a for a, b in zip([at] + seen, seen))
    check("M2", end["status"] == "done" and fell, f"moved at {at:.2f}: started again {fell}, "
          f"{end['status']} {end.get('reason', '')}")
    if end["status"] == "done":
        gap = apart(last_frame(path), want)
        check("M2", gap < 3, f"its last frame is the picture: {gap:.1f} levels from it")
    Doc(client, to).close()


def m3(client):
    doc = new(client, "m3", "P")
    doc.call("set_canvas", width=1280, height=720, fps=[30, 1])
    track = doc.project()["tracks"][0]["id"]
    doc.call("add_text_clip", track=track, at=0, duration=30 * SEC, text={"content": "LONG"})
    doc.add(media("m3", "AV.mov"), at=30 * SEC)
    doc.call("save_project")
    (export_id, _), = doc.queue("M3", ("h264",))
    at = writing(client, export_id)
    to = WORK / "m3" / "Moved.framejob"
    doc.call("package_command", command="move", to=str(to))
    seen, end = followed(client, export_id)
    check("M3", end["status"] == "done" and len(seen) > 2
          and all(b >= a for a, b in zip([at] + seen, seen)),
          f"moved at {at:.2f}, then {len(seen)} readings, none lower: {end['status']}")
    Doc(client, to).close()


def m4(client):
    doc, want = packaged(client, "m4")
    to = WORK / "m4" / "C.framejob"
    with Held(client) as held:
        asked = doc.queue("M4")
        doc.call("package_command", command="save_as", to=str(to))
        Doc(client, to).close()
        shutil.rmtree(to)
        held.go()
        same("M4", finish(client, asked), want, "saved as another, and that one deleted")


def m5(client):
    doc = new(client, "m5", "P")
    for at in range(0, 20):
        doc.add(media("m5", f"AV{at}.mov", MEDIA / "AV.mov"), at=at * 5 * SEC)
    # The ramp on the last track, so that its stem is the last one written.
    front = doc.call("add_track")["new_tracks"][0]
    voice = doc.call("import_media", path=str(media("m5", "speech.mov")))["media"]
    clip = doc.call("add_clip", track=front, media=voice, at=0)["new_clips"][0]
    doc.call("trim_end", clip=clip, to=2 * SEC)
    doc.call("add_speed_ramp", clip=clip, shape="ramp_up", rate=2, curve="linear")
    doc.call("save_project")

    def stems(tag):
        (export_id, path), = doc.queue(tag, ("audio_wav",), stems="tracks")
        return export_id, path

    def files(export_id):
        done = client.wait_export(export_id, seconds=90)
        return [Path(p).read_bytes() for p in [done["path"], *(x["path"] for x in done["stems"])]]
    want = files(stems("m5-want")[0])
    export_id, _ = stems("M5")
    doc.call("add_marker", at=SEC)
    at = writing(client, export_id, past=0.0)
    to = WORK / "m5" / "Moved.framejob"
    doc.call("package_command", command="move", to=str(to))
    still = client.call("export_status", export_id=export_id)["status"] == "running"
    made = files(export_id)
    check("M5", still and len(want) == 3 and made == want,
          f"moved at {at:.2f} (still running {still}): "
          f"the mix and stems the same {[a == b for a, b in zip(made, want)]}")
    check("M5", not doc.path.exists(), "nothing made at the old path")
    Doc(client, to).close()


def m6(client):
    doc = new(client, "m6", "P")
    doc.call("set_canvas", width=1280, height=720, fps=[30, 1])
    clip, _ = doc.add(media("m6", "speech.mov"))
    doc.call("trim_end", clip=clip, to=2 * SEC)
    doc.call("add_speed_ramp", clip=clip, shape="ramp_up", rate=2, curve="linear")
    track = doc.project()["tracks"][0]["id"]
    doc.call("add_text_clip", track=track, at=10 * SEC, duration=30 * SEC,
             text={"content": "LONG"})
    doc.call("save_project")
    want = finish(client, doc.queue("m6-want", ("audio_wav",)))
    (export_id, path), = doc.queue("M6", ("h264",))
    doc.call("add_marker", at=SEC)
    # Six moves: whether the render queue gets to the old place first is a race.
    places = [doc.path]
    for turn in range(6):
        at = writing(client, export_id, past=0.2)
        to = WORK / "m6" / f"Moved{turn}.framejob"
        Doc(client, places[-1]).call("package_command", command="move", to=str(to))
        places.append(to)
        until(f"a new start after move {turn + 1}", lambda: client.call(
            "export_status", export_id=export_id).get("progress", 1) < at, seconds=5)
    _, end = followed(client, export_id)
    time.sleep(1)
    left = [p.name for p in places[:-1] if p.exists()]
    check("M6", end["status"] == "done" and not left,
          f"moved and started again six times: {end['status']}, made at old paths {left}")
    after = finish(client, Doc(client, to).queue("m6-after", ("audio_wav",)))
    check("M6", after == want, "its project still sounds the same")
    Doc(client, to).close()


def m7(client):
    doc, clip, media_id, copy = reversed_project(client, "m7", "P")
    doc.call("set_reversed", clip=clip, reversed=False)
    plain_files = finish(client, doc.queue("m7-want"))
    with Held(client) as held:
        first = doc.queue("M7-1")
        doc.call("set_reversed", clip=clip, reversed=True)
        time.sleep(1)
        second = doc.queue("M7-2")
        doc.call("relink_media", media=media_id, path=str(media("m7", "B.mov")))
        rendered(doc, {copy})
        to = WORK / "m7" / "Moved.framejob"
        doc.call("package_command", command="move", to=str(to))
        moved = to / copy.relative_to(doc.path)
        check("M7", moved.exists(), "the obsolete copy moved along, still there")
        held.go()
        same("M7", finish(client, first), plain_files, "the first job, forwards")
        same("M7", finish(client, second), state["reversed"], "the second, reversed")
    time.sleep(0.3)
    check("M7", not moved.exists(), "after them it is gone")
    Doc(client, to).close()


def refused(client, name, asked, called):
    for (export_id, path), said in zip(asked, finish(client, asked)):
        check(name, isinstance(said, str) and called in said and GONE in said
              and not path.exists(), short(said if isinstance(said, str) else "it was written"))


def f1_f3(client):
    doc = new(client, "f1", "P")
    kept, lost = media("f1", "AV.mov"), media("f1", "A.mov")
    doc.add(kept)
    doc.add(lost, at=10 * SEC)
    muted = doc.call("add_track")["new_tracks"][0]
    quiet = media("f1", "toneA.m4a")
    doc.call("add_clip", track=muted, at=0,
             media=doc.call("import_media", path=str(quiet))["media"])
    doc.call("set_track", track=muted, muted=True)
    doc.call("set_range", start=0, end=2 * SEC)
    want = finish(client, doc.queue("f3-want", range="in_out"))
    with Held(client) as held:
        whole, part = doc.queue("F1", ("h264",)), doc.queue("F3", range="in_out")
        lost.unlink()
        quiet.unlink()
        held.go()
        refused(client, "F1", whole, "“A.mov”")
        same("F3", finish(client, part), want, "files outside the range and on a muted track deleted")
    doc.close()


def f2(client):
    with Held(client) as held:
        doc, _, _, copy = reversed_project(client, "f2", "P")
        asked = doc.queue("F2")
        copy.unlink()
        held.go()
        refused(client, "F2", asked, "The reversed copy of “AV.mov”")
    doc.close()


def f4(client):
    doc, _ = long_with_still(client, "f4", False)
    asked = doc.queue("F4", ("h264",))
    writing(client, asked[0][0])
    (WORK / "f4" / "still.png").unlink()
    refused(client, "F4", asked, "“still.png”")
    doc.close()


def f5(client):
    with Held(client) as held:
        doc, _, _, copy = reversed_project(client, "f5", "P")
        asked = doc.queue("F5")
        (WORK / "f5" / "AV.mov").unlink()
        held.go()
        refused(client, "F5", asked[:1], "“AV.mov”")
        check("F5", copy.exists() and finish(client, asked[1:]) == state["reversed"][1:],
              "the sound, all in the reversed copy, is the same")
    doc.close()


def f6(client):
    doc = new(client, "f6", "P")
    doc.call("set_canvas", width=640, height=360, fps=[30, 1])
    movie = media("f6", "B.mov")
    doc.add(movie)
    asked = doc.queue("F6", ("apng",))
    at = writing(client, asked[0][0])
    movie.unlink()
    print(f"       F6 deleted at {at:.2f}")
    refused(client, "F6", asked, "“B.mov”")
    doc.close()


def f7(client):
    doc = new(client, "f7", "P")
    movie = media("f7", "AV.mov")
    for at in range(0, 20):
        doc.add(movie, at=at * 5 * SEC) if at == 0 else doc.call(
            "add_clip", track=doc.project()["tracks"][0]["id"],
            media=doc.project()["media"][0]["id"], at=at * 5 * SEC)
    doc.call("add_track")
    front = doc.project()["tracks"][-1]["id"]
    doc.call("add_clip", track=front, media=doc.project()["media"][0]["id"], at=0)
    (export_id, path), = doc.queue("F7", ("audio_wav",), stems="tracks")
    done = client.wait_export(export_id, seconds=90)
    files = [path, *(Path(x["path"]) for x in done["stems"])]
    before = [(f.stat().st_ino, f.read_bytes()) for f in files]
    asked = doc.queue("F7", ("audio_wav",), stems="tracks")
    writing(client, asked[0][0], past=0.0)
    movie.unlink()
    said = finish(client, asked)[0]
    check("F7", isinstance(said, str) and GONE in said and "“AV.mov”" in said, short(said)
          if isinstance(said, str) else "it was written")
    after = [(f.stat().st_ino, f.read_bytes()) for f in files]
    check("F7", len(files) == 3 and after == before, f"the {len(files)} files before it are kept")
    doc.close()


def n1(client):
    doc = new(client, "n1", "P")
    doc.add(media("n1", "AV.mov"))
    inner, _ = doc.add(media("n1", "B.mov"), at=5 * SEC)
    nest = doc.call("nest", clips=[inner])["new_clips"][0]
    doc.call("set_scope", clip=nest)
    path = str(WORK / "n1" / "never")

    def asked():
        return error_of(lambda: doc.call("export", preset="h264", path=path, range="in_out"))
    bare = asked()
    doc.call("set_range", start=SEC, end=2 * SEC)
    ranged = asked()
    check("N1", bare == ranged and bare and "A nest is open" in bare and "set_scope" in bare
          and not Path(path + ".mp4").exists(), bare)
    (export_id, _), = doc.queue("n1-project", ("audio_wav",))
    check("N1", client.wait_export(export_id, seconds=60)["start"] == 0, "`project` runs")
    doc.call("set_scope")
    doc.call("set_range", start=SEC, end=2 * SEC)
    (export_id, _), = doc.queue("n1-range", ("audio_wav",), range="in_out")
    done = client.wait_export(export_id, seconds=60)
    check("N1", (done["start"], done["duration"]) == (SEC, SEC), "on the timeline it runs")
    doc.close()


BODIES = [
    (["C1"], c1), (["U1"], u1), (["U2"], u2), (["U3"], u3), (["R1"], r1), (["R2"], r2),
    (["G1"], g1), (["G2"], g2), (["D1"], d1), (["D2"], d2), (["M1"], m1), (["M2"], m2), (["M3"], m3),
    (["M4"], m4), (["M5"], m5),
    (["M6"], m6), (["M7"], m7), (["F1", "F3"], f1_f3), (["F2"], f2), (["F4"], f4),
    (["F5"], f5), (["F6"], f6), (["F7"], f7), (["N1"], n1),
]
NEED_C1 = {"U1", "U2", "R1", "R2", "F5", "M7"}


def app_rows(binary):
    log = WORK / "instance.log"
    launched = mcp.launch(
        str(binary), [], log_path=str(log), timeout=CALL_BOUND,
        env=bounded.child_env({"CFFIXED_USER_HOME": str(WORK / "home")}))
    try:
        if launched.client is None:
            for name in selected:
                check(name, False, "the app did not listen")
            return
        for names, body in BODIES:
            if not selected & set(names) and not (body is c1 and selected & NEED_C1):
                continue
            began = time.monotonic()
            try:
                body(launched.client)
            except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
                for name in names:
                    check(name, False, f"{type(error).__name__}: {short(error)}")
            print(f"       {'/'.join(names)} took {time.monotonic() - began:.1f} s", flush=True)
    finally:
        launched.stop()
    lines = [line.strip() for line in open(log, errors="replace") if "Frame Job: " in line]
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
        # Its own folder, so that runs of different rows can go side by side.
        WORK = BASE / "-".join(sorted(selected))
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    (WORK / "home").mkdir(parents=True)
    cu5_proof.WORK = WORK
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
        caught = [n for n in MUTANTS[args.mutant][0] if n in failed]
        print(f"MUTANT {args.mutant} {'CAUGHT by ' + ', '.join(caught) if caught else 'SURVIVED'}")
        tree_copy.remove_tree(str(WORK / "tree"))
        return 0 if caught else 1
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
