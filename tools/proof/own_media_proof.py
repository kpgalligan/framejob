#!/usr/bin/env python3
"""A package's own footage is its own (spec §11 #743, #742).

    python3 tools/proof/own_media_proof.py [--only D1,S1] [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home. One project A is made once: `AV.mov` (picture and
sound) and `A.mov` with a cursor file beside it (`cu5_proof.write_cursor`), one clip of each,
consolidated and saved; every row starts from a copy of that package made while it is closed.
The document commands AppKit adds to the File menu run through the dev tool `package_command`.
"Own" below means `get_project`'s movie and cursor paths all name existing files under one
`<package>/media/`. "Same picture" is `render_frame` at 1 s and at 11 s (both clips),
byte-equal to A's.

- K1 (CONTROL) A saved in place keeps each footage file's inode; `project.json` names each own
  file `media/<name>` with no bookmark, and `get_project` names it absolutely.
- D1 File ▸ Duplicate: the unsaved copy's files are its own, in its autosaved package, sharing
  A's blocks on disk (`F_LOG2PHYS`: a clone) with A's dates; A's paths and files are untouched.
- D2 the copy's first save, as B: B's files are its own and clones, its dates kept; with A's
  package then moved aside B still shows the same picture with nothing missing, and again
  after it is closed and reopened.
- D3 the unsaved copy duplicated again: the second copy's files are its own, not the first's.
- D4 the unsaved copy edited and autosaved while still unsaved: its autosaved package keeps the
  footage, named relative to it on disk, and shows the same picture.
- S1 Save As from A to C: C's files are its own and clones; with A moved aside, the same
  picture, nothing missing.
- R1 A moved by File ▸ Move To… while open: own at the new path, nothing missing, the same
  picture, not marked edited, the preview rebuilt, and `audio_wav` exported with sound in it.
- R2 A moved by another process, by `NSFileCoordinator` and then by a plain rename: as R1.
- R3 a project with a reversed clip and nothing consolidated, moved while open: the same
  picture (the reversed render is read from the moved `cache/`).
- U1 two edits, then a move, then undo twice and redo twice: own at the new path with nothing
  missing at every step; the undo and redo steps counted as before the move.
- U2 A saved as C, then a DIFFERENT `take.mov` consolidated in each, and A's clip of it pasted
  into C: after an edit, undo, redo and a move of C the pasted media still names A's file.
- U4 an own `take.mov` deleted from the package, the package moved, then a different `take.mov`
  consolidated: after an edit and undo the lost one is still missing, never the new file.
- E1 an own `AV.mov` and an offline external file also named `AV.mov`: a move and an undo leave
  the offline one's path alone.
- F1 a closed A copied in the Finder's way beside it: the copy opens on its own files.
- F2 (CONTROL) a package an older build saved (absolute paths, moved while closed) opens on its
  own files.
- P1 clips copied from the unsaved duplicate: `paste` into another project and
  `new_project_from_range` are refused naming it; the same payload pasted after its first save
  as B names the file in B; pasted into the duplicate itself it applies.
- P2 clips copied from A, A saved as C, then pasted into C: no new media row, every file C's own.
- P3 (`paste_attributes`) the look of a clip of the unsaved duplicate pasted onto a clip of
  another project applies: it takes no footage.
- S2 Save As from A onto A's own package, spelled as it is and through a link, once where AppKit
  writes a new package aside first (under the tree) and once where it writes straight to the
  path (under `/private/tmp`, as measured): the save succeeds and A keeps its footage each time.
- S3 a project that uses footage inside A, saved over A: refused naming A, whose files stay.
- U3 A moved to B, then ANOTHER project saved and consolidated at A's old path with a different
  `AV.mov`: its clip pasted into B, an undo and a redo still name that project's file.
- L1 a Save As whose footage cannot be read, one file and then the whole folder, fails, leaves no package behind, and leaves A open
  at its own path. Under `/private/tmp`, where nothing but the app clears the failed write.
- Z1 no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs
the mutant's rows against it: CAUGHT (exit 0) when one fails, SURVIVED (exit 1) otherwise.
Debug by default (`RC_PROOF_APP=release` for the record). R3 renders a reverse, so it needs a
window and takes the longest.
"""

import argparse
import array
import fcntl
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import wave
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

BASE = ROOT / "tools/proof/work/own-media"
WORK = BASE / "run"
MEDIA = ROOT / "tools/proof/media"
SEC = 600_000
CALL_BOUND = 120
BUILD_BOUND = 1500
F_LOG2PHYS = 49
UNSAVED = "holds its own footage and has never been saved"
ROWS = ["K1", "D1", "D2", "D3", "D4", "S1", "S2", "S3", "R1", "R2", "R3", "U1", "U2", "U3", "U4", "E1", "F1",
        "F2", "P1", "P2", "P3", "L1", "Z1"]

OWN = "app/Sources/ProjectDocument+OwnMedia.swift"
SHARED = "app/Sources/ProjectDocument+SharedMedia.swift"
DOCUMENT = "app/Sources/ProjectDocument.swift"
# name: (the rows it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "home-is-file-url": (["D2", "D3"], [(
        OWN, "var packageHome: URL? { fileURL ?? autosavedContentsFileURL }",
        "var packageHome: URL? { fileURL }")]),
    "absolute-on-disk": (["F1"], [(
        DOCUMENT, "packagedProject().json.data(using: .utf8)",
        "project.json.data(using: .utf8)")]),
    "copied-not-cloned": (["D2", "S1"], [(
        OWN, "operation != .saveOperation && operation != .autosaveInPlaceOperation",
        "false")]),
    "save-onto-itself": (["S2"], [(
        OWN, "return ids.count == 2 && ids[0].isEqual(ids[1])", "return false")]),
    "cloned-every-save": (["K1"], [(
        OWN, "operation != .saveOperation && operation != .autosaveInPlaceOperation",
        "true")]),
    "paths-stay-behind": (["R1", "R2", "S1"], [(
        OWN, "        replaceHandles(rehomed)\n", "")]),
    "preview-not-told": (["R1"], [(
        OWN, "        NotificationCenter.default.post(name: .reversedMediaDidChange, object: self)\n",
        "")]),
    "undo-as-stored": (["U1"], [(
        DOCUMENT, "project = rehomed(restored)", "project = restored")]),
    "unsaved-shared": (["P1"], [
        (SHARED, "        for document in open {\n            guard let home = document.packageHome,",
         "        for document in open where document.fileURL != nil {\n"
         "            guard let home = document.packageHome,")]),
    "any-name-mapped": (["U4"], [(
        OWN, "guard let name = Self.ownName(path, in: [folder]), names.contains(name),",
        "guard let name = Self.ownName(path, in: [folder]), !names.isEmpty,")]),
    "path-reused": (["U3"], [(
        OWN, "!Self.isSameFootage(old, present) { continue }", "old.size < 0 { continue }")]),
    "saved-over": (["S3"], [(
        "app/Sources/ProjectDocument+CacheSaves.swift",
        "do { try requireFootageKept(savingTo: url) } catch { return completionHandler(error) }",
        "_ = 0")]),
    "by-name-live": (["E1"], [(
        OWN, "        return Self.mapping(handle, carriedPath)\n",
        "        guard let home = packageHome else { return handle }\n"
        "        return Self.reanchoringConsolidatedMedia(\n"
        "            Self.mapping(handle, carriedPath), package: home)\n")]),
    "copied-path-kept": (["P2"], [(
        SHARED, "        if let file = carriedPath(path) { return file }\n", "")]),
    "attributes-refused": (["P3"], [(
        SHARED, "let taken = attributes\n", "let taken = attributes && payload.isEmpty\n")]),
    "folder-unlisted": (["L1"], [(
        OWN, "            _ = try FileManager.default.subpathsOfDirectory(atPath: directory.path)\n",
        "")]),
    "half-package-kept": (["L1"], [(
        OWN, "            try? FileManager.default.removeItem(at: url)\n", "")]),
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


# ---- the app ----------------------------------------------------------------------

class Doc:
    """One open project: `path` addresses it, or None for the front untitled one."""

    def __init__(self, client, path):
        self.client, self.path = client, path and Path(path)

    def call(self, tool, **arguments):
        named = {"project": str(self.path)} if self.path else {}
        return self.client.call_with(tool, {**named, **arguments})

    def files(self):
        """Every movie and cursor path of the project."""
        paths = []
        for media in self.call("get_project")["project"]["media"]:
            paths.append(media["path"])
            if media.get("cursor"):
                paths.append(media["cursor"]["path"])
        return paths

    def missing(self):
        return self.call("get_project").get("missing_media", [])

    def frames(self, tag, times=(SEC, 11 * SEC)):
        shown = []
        for t in times:
            out = WORK / "frames" / f"{tag}-{t}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            self.call("render_frame", t=t, path=str(out))
            shown.append(out.read_bytes())
        return shown

    def command(self, command, **arguments):
        return self.call("package_command", command=command, **arguments)

    def close(self):
        try:
            self.call("close_project", discard=True)
        except mcp.ToolError:
            pass


def plain(path):
    text = str(path)
    return text[len("/private"):] if text.startswith("/private/") else text


def own(doc, package, name, what):
    """Whether every file of `doc` exists under `package`'s media/, scored on `name`."""
    paths, missing = doc.files(), doc.missing()
    inside = plain(Path(package) / "media") + "/"
    ok = (bool(paths) and not missing
          and all(plain(p).startswith(inside) and os.path.isfile(p) for p in paths))
    check(name, ok, f"{what}: " + (f"{len(paths)} files own" if ok else
                                   f"NOT own: {[short(p) for p in paths]}, missing {missing}"))
    return ok


def blocks(path):
    """The device offset of the file's first byte: two files answer one only when cloned."""
    with open(path, "rb") as handle:
        packed = fcntl.fcntl(handle.fileno(), F_LOG2PHYS, struct.pack("=Iqq", 0, 0, 0))
    return struct.unpack("=Iqq", packed)[2]


def cloned(source, package, name, what):
    pairs = [(p, Path(package) / "media" / p.name)
             for p in sorted((Path(source) / "media").iterdir()) if p.stat().st_size > 4096]
    rows = [(a.name, b.exists() and blocks(a) == blocks(b),
             b.exists() and a.stat().st_mtime_ns == b.stat().st_mtime_ns) for a, b in pairs]
    check(name, rows and all(c and d for _, c, d in rows),
          f"{what}: (file, blocks shared, date kept) {rows}")


def error_of(body):
    try:
        body()
    except mcp.ToolError as error:
        return str(error)
    return None


def package(name, folder=None):
    """A fresh copy of the closed A, opened nowhere yet. `cp -Rp`: dates kept."""
    path = (folder or WORK) / name / "A.framejob"
    path.parent.mkdir(parents=True)
    subprocess.run(["cp", "-Rp", str(state["A"]), str(path)], check=True)
    return path


def opened(client, path):
    client.call("open_project", path=str(path))
    return Doc(client, path)


def make(client):
    path = WORK / "A.framejob"
    movie = cu5_proof.recording("own-media")
    av = WORK / "src" / "AV.mov"
    av.parent.mkdir(parents=True)
    shutil.copyfile(MEDIA / "AV.mov", av)
    client.call("new_project", path=str(path))
    doc = Doc(client, path)
    doc.call("set_canvas", width=640, height=360, fps=[30, 1])
    track = doc.call("get_project")["project"]["tracks"][0]["id"]
    clips = [doc.call("add_clip", track=track, media=doc.call(
        "import_media", path=str(p))["media"], at=at)["new_clips"][0]
        for p, at in ((av, 0), (movie, 10 * SEC))]
    doc.call("trim_end", clip=clips[0], to=3 * SEC)
    doc.call("set_video", clips=[clips[1]], patch={"cursor": {"scale": 3}})
    doc.call("consolidate_media")
    doc.call("save_project")
    state["frames"] = doc.frames("A")
    doc.close()
    shutil.rmtree(av.parent)
    shutil.rmtree(movie.parent)
    state["A"] = path


# ---- the rows ---------------------------------------------------------------------

def k1(client):
    path = package("k1")
    doc = opened(client, path)
    files = sorted((path / "media").iterdir())
    before = [f.stat().st_ino for f in files]
    doc.call("add_marker", at=SEC)
    doc.call("save_project")
    check("K1", [f.stat().st_ino for f in files] == before, f"{len(files)} inodes kept")
    stored = json.loads((path / "project.json").read_text())["media"]
    paths = [m["path"] for m in stored] + [m["cursor"]["path"] for m in stored if m.get("cursor")]
    check("K1", len(paths) == 3 and all(
        p.startswith("media/") for p in paths) and not any(m.get("bookmark") for m in stored),
        f"on disk {paths}")
    own(doc, path, "K1", "in memory")
    doc.close()


def d1_d2(client):
    path = package("d1")
    doc = opened(client, path)
    was = doc.files()
    copy = doc.command("duplicate")
    twin = Doc(client, None)
    held = copy["autosaved"]
    check("D1", copy["path"] is None and held, f"“{copy['name']}”, unsaved, held in "
          f"{held and Path(held).name}")
    own(twin, held, "D1", "the unsaved copy")
    cloned(path, held, "D1", "the unsaved copy")
    check("D1", doc.files() == was and all(os.path.isfile(p) for p in was), "A's own untouched")
    saved = path.parent / "B.framejob"
    twin.call("save_project", path=str(saved))
    twin = Doc(client, saved)
    own(twin, saved, "D2", "saved as B")
    cloned(path, saved, "D2", "saved as B")
    doc.close()
    os.rename(path, path.with_name("aside.framejob"))
    own(twin, saved, "D2", "A moved aside")
    check("D2", twin.frames("d2") == state["frames"], "the same picture")
    twin.close()
    twin = opened(client, saved)
    own(twin, saved, "D2", "reopened")
    check("D2", twin.frames("d2-again") == state["frames"], "the same picture, reopened")
    twin.close()


def d3(client):
    doc = opened(client, package("d3"))
    first = doc.command("duplicate")["autosaved"]
    doc.close()
    second = Doc(client, None).command("duplicate")["autosaved"]
    check("D3", first != second, f"{Path(first).name} and {Path(second).name}")
    own(Doc(client, None), second, "D3", "the copy of the copy")
    Doc(client, None).close()
    Doc(client, None).close()


def d4(client):
    doc = opened(client, package("d4"))
    doc.command("duplicate")
    doc.close()
    twin = Doc(client, None)
    twin.call("add_marker", at=SEC)
    held = Path(twin.command("autosave")["autosaved"])
    stored = json.loads((held / "project.json").read_text())
    check("D4", len(stored["markers"]) == 1
          and all(m["path"].startswith("media/") for m in stored["media"]),
          f"autosaved again: {[m['path'] for m in stored['media']]}")
    own(twin, held, "D4", "autosaved")
    check("D4", twin.frames("d4") == state["frames"], "the same picture")
    twin.close()


def s3(client):
    path = package("s3")
    doc = opened(client, path)
    made = path.with_name("N.framejob")
    doc.call("new_project_from_range", **{"from": 0, "to": SEC, "path": str(made)})
    doc.close()
    doc = Doc(client, made)
    said = error_of(lambda: doc.command("save_as", to=str(path)))
    check("S3", said and "“A.framejob”" in said and "would delete that footage" in said, said)
    kept = sorted(p.name for p in (path / "media").glob("*"))
    check("S3", len(kept) == 3 and not doc.missing(), f"A's media/ holds {kept}")
    doc.close()


def u3(client):
    path = package("u3")
    doc = opened(client, path)
    to = path.with_name("B.framejob")
    doc.command("move", to=str(to))
    doc = Doc(client, to)
    client.call("new_project", path=str(path))
    other = Doc(client, path)
    movie = WORK / "u3" / "card" / "AV.mov"
    movie.parent.mkdir()
    shutil.copyfile(MEDIA / "B.mov", movie)
    track = other.call("get_project")["project"]["tracks"][0]["id"]
    clip = other.call("add_clip", track=track, media=other.call(
        "import_media", path=str(movie))["media"], at=0)["new_clips"][0]
    other.call("consolidate_media")
    want = plain(path / "media/AV.mov")
    doc.call("paste", at=60 * SEC, payload=copied(other, clip))
    for what in ("pasted", "undo", "redo"):
        if what != "pasted":
            if what == "undo":
                doc.call("add_marker", at=SEC)
            doc.call(what)
        paths = [plain(p) for p in doc.files()]
        check("U3", paths.count(want) == 1 and plain(to / "media/AV.mov") in paths,
              f"{what}: {[short(p) for p in paths if p.endswith('AV.mov')]}")
    doc.close()
    other.close()


def u4(client):
    path = package("u4")
    doc = opened(client, path)
    different(client, doc, "u4-lost", MEDIA / "B.mov", 40 * SEC)
    (path / "media/take.mov").unlink()
    to = path.with_name("Moved.framejob")
    doc.command("move", to=str(to))
    doc = Doc(client, to)
    different(client, doc, "u4-new", MEDIA / "C.mov", 60 * SEC)
    doc.call("add_marker", at=SEC)
    doc.call("undo")
    takes = [plain(p) for p in doc.files() if p.endswith("take.mov")]
    check("U4", sorted(takes) == sorted([plain(path / "media/take.mov"),
                                         plain(to / "media/take.mov")])
          and len(doc.missing()) == 1,
          f"take.mov is {[short(p) for p in takes]}, missing {doc.missing()}")
    doc.close()


def s1(client):
    path = package("s1")
    doc = opened(client, path)
    saved = path.parent / "C.framejob"
    doc.call("save_project", path=str(saved))
    doc = Doc(client, saved)
    own(doc, saved, "S1", "saved as C")
    cloned(path, saved, "S1", "saved as C")
    os.rename(path, path.with_name("aside.framejob"))
    own(doc, saved, "S1", "A moved aside")
    check("S1", doc.frames("s1") == state["frames"], "the same picture")
    doc.close()


def sound(doc, tag):
    out = WORK / f"{tag}.wav"
    doc.client.export_with({"project": str(doc.path), "preset": "audio_wav",
                            "path": str(out)}, seconds=CALL_BOUND)
    with wave.open(str(out)) as handle:
        width = handle.getsampwidth()
        data = handle.readframes(handle.getframerate())
    top = array.array("b", data[width - 1::width])
    return max(abs(v) for v in top)


def after_move(doc, name, what):
    own(doc, doc.path, name, what)
    check(name, doc.frames(f"{name}-{what.split()[0]}") == state["frames"], "the same picture")
    check(name, doc.call("get_project")["unsaved_changes"] is False, "not marked edited")


def r1(client):
    path = package("r1")
    doc = opened(client, path)
    doc.frames("r1-before")
    time.sleep(1)
    doc.call("playback_rebuilds", reset=True)
    to = path.parent / "elsewhere" / "Moved.framejob"
    to.parent.mkdir()
    answer = doc.command("move", to=str(to))
    check("R1", plain(answer["path"]) == plain(to) and not path.exists(), "the package moved")
    doc = Doc(client, to)
    time.sleep(1)
    rebuilt = doc.call("playback_rebuilds")["count"]
    check("R1", rebuilt >= 1, f"{rebuilt} preview rebuilds")
    after_move(doc, "R1", "moved")
    peak = sound(doc, "r1")
    check("R1", peak > 2, f"the exported sound's peak is {peak}/127")
    doc.close()


COORDINATE = """
import Foundation
let a = URL(fileURLWithPath: CommandLine.arguments[1])
let b = URL(fileURLWithPath: CommandLine.arguments[2])
let coordinator = NSFileCoordinator()
var failed: NSError?
coordinator.coordinate(
    writingItemAt: a, options: .forMoving, writingItemAt: b, options: .forReplacing,
    error: &failed
) { from, to in
    do {
        try FileManager.default.moveItem(at: from, to: to)
        coordinator.item(at: from, didMoveTo: to)
    } catch { print(error); exit(1) }
}
exit(failed == nil ? 0 : 1)
"""


def r2(client):
    path = package("r2")
    doc = opened(client, path)
    script = WORK / "coordinate.swift"
    script.write_text(COORDINATE)

    def follow(to):
        until = time.monotonic() + 10
        while time.monotonic() < until:
            now = client.call("get_project")["path"]
            if now and plain(now) == plain(to):
                return True
            time.sleep(0.1)
        return False
    to = path.with_name("E.framejob")
    subprocess.run(["swift", str(script), str(path), str(to)], check=True, timeout=60)
    check("R2", follow(to), "the document followed a coordinated move")
    after_move(Doc(client, to), "R2", "coordinated")
    again = path.with_name("F.framejob")
    os.rename(to, again)
    check("R2", follow(again), "the document followed a plain rename")
    doc = Doc(client, again)
    after_move(doc, "R2", "renamed")
    doc.close()


def r3(client):
    path = WORK / "r3" / "M.framejob"
    path.parent.mkdir()
    source = path.parent / "AV.mov"
    shutil.copyfile(MEDIA / "AV.mov", source)
    client.call("new_project", path=str(path))
    doc = Doc(client, path)
    doc.call("set_canvas", width=640, height=360, fps=[30, 1])
    track = doc.call("get_project")["project"]["tracks"][0]["id"]
    clip = doc.call("add_clip", track=track, media=doc.call(
        "import_media", path=str(source))["media"], at=0)["new_clips"][0]
    slate = None
    doc.call("set_reversed", clip=clip, reversed=True)
    until = time.monotonic() + 60
    while time.monotonic() < until and not list((path / "cache/reversed").glob("*.mov")):
        slate = slate or doc.frames("r3-slate", (SEC,))
        time.sleep(0.2)
    time.sleep(0.5)
    before = doc.frames("r3-before", (SEC,))
    doc.call("save_project")
    to = path.with_name("N.framejob")
    doc.command("move", to=str(to))
    doc = Doc(client, to)
    check("R3", before != slate and doc.frames("r3-after", (SEC,)) == before,
          "the reversed picture, the same after the move"
          + ("" if before != slate else " (the CONTROL: never unlike the slate)"))
    doc.close()


def u1(client):
    path = package("u1")
    doc = opened(client, path)
    doc.call("add_marker", at=SEC)
    doc.call("add_marker", at=2 * SEC)
    to = path.with_name("Moved.framejob")
    doc.command("move", to=str(to))
    doc = Doc(client, to)
    count = lambda: len(doc.call("get_project")["project"]["markers"])  # noqa: E731
    seen = [count()]
    for tool in ("undo", "undo", "redo", "redo"):
        doc.call(tool)
        seen.append(count())
        own(doc, to, "U1", f"after {tool}")
    check("U1", seen == [2, 1, 0, 1, 2], f"markers {seen}")
    doc.close()


def different(client, doc, name, source, at):
    """`source` copied as `<name>/take.mov`, imported, placed at `at` and consolidated."""
    movie = WORK / "u2" / name / "take.mov"
    movie.parent.mkdir(parents=True)
    shutil.copyfile(source, movie)
    track = doc.call("get_project")["project"]["tracks"][0]["id"]
    media = doc.call("import_media", path=str(movie))["media"]
    clip = doc.call("add_clip", track=track, media=media, at=at)["new_clips"][0]
    doc.call("consolidate_media")
    shutil.rmtree(movie.parent)
    return clip


def copied(doc, clip_id):
    """Copy's payload for one clip of `doc`, as `clipboardPayload` builds it."""
    project = doc.call("get_project")["project"]
    clip = next(c for c in project["clips"] if c["id"] == clip_id)
    return {"clips": [{**clip, "track": 0}],
            "media": [m for m in project["media"] if m["id"] == clip["source"]["media"]]}


def u2(client):
    path = package("u2-a")
    doc = opened(client, path)
    saved = path.with_name("C.framejob")
    doc.call("save_project", path=str(saved))
    doc = Doc(client, saved)
    different(client, doc, "c", MEDIA / "B.mov", 40 * SEC)
    first = opened(client, path)
    clip = different(client, first, "a", MEDIA / "C.mov", 40 * SEC)
    want = plain(path / "media/take.mov")
    doc.call("paste", at=60 * SEC, payload=copied(first, clip))

    def held(what):
        paths = [plain(p) for p in doc.files()]
        check("U2", paths.count(want) == 1 and plain(doc.path / "media/take.mov") in paths,
              f"{what}: take.mov is {[short(p) for p in paths if p.endswith('take.mov')]}")
    held("pasted")
    doc.call("add_marker", at=SEC)
    for tool in ("undo", "redo"):
        doc.call(tool)
        held(f"after {tool}")
    to = saved.with_name("D.framejob")
    doc.command("move", to=str(to))
    doc = Doc(client, to)
    held("after a move")
    doc.close()
    first.close()


def e1(client):
    path = package("e1")
    doc = opened(client, path)
    card = WORK / "e1" / "card" / "AV.mov"
    card.parent.mkdir()
    shutil.copyfile(MEDIA / "B.mov", card)
    doc.call("import_media", path=str(card))
    doc.call("add_marker", at=SEC)
    shutil.rmtree(card.parent)
    check("E1", len(doc.missing()) == 1, "the card's file is offline")
    to = path.with_name("Moved.framejob")
    doc.command("move", to=str(to))
    doc = Doc(client, to)
    for what in ("after a move", "after undo"):
        paths = [plain(p) for p in doc.files()]
        check("E1", paths.count(plain(card)) == 1 and len(doc.missing()) == 1,
              f"{what}: {[short(p) for p in paths if p.endswith('AV.mov')]}")
        doc.call("undo")
    doc.close()


def p2(client):
    path = package("p2")
    doc = opened(client, path)
    project = doc.call("get_project")["project"]
    payload = copied(doc, project["clips"][0]["id"])
    saved = path.with_name("C.framejob")
    doc.call("save_project", path=str(saved))
    doc = Doc(client, saved)
    doc.call("paste", at=30 * SEC, payload=payload)
    now = doc.call("get_project")["project"]
    check("P2", len(now["media"]) == len(project["media"])
          and len(now["clips"]) == len(project["clips"]) + 1,
          f"{len(now['media'])} media rows, {len(now['clips'])} clips")
    own(doc, saved, "P2", "pasted into C")
    doc.close()


def p3(client):
    other = WORK / "p3-other.framejob"
    client.call("new_project", path=str(other))
    into = Doc(client, other)
    track = into.call("get_project")["project"]["tracks"][0]["id"]
    clip = into.call("add_clip", track=track, media=into.call(
        "import_media", path=str(MEDIA / "B.mov"))["media"], at=0)["new_clips"][0]
    doc = opened(client, package("p3"))
    first = doc.call("get_project")["project"]["clips"][0]["id"]
    doc.call("set_video", clips=[first], patch={"opacity": 0.5})
    doc.command("duplicate")
    twin = Doc(client, None)
    doc.close()
    payload = copied(twin, first)
    said = error_of(lambda: into.call("paste_attributes", clips=[clip], payload=payload))
    now = into.call("get_project")["project"]
    check("P3", said is None and now["clips"][0]["video"]["opacity"] == 0.5
          and len(now["media"]) == 1, said or "the opacity landed, no media row")
    twin.close()
    into.close()


def f1(client):
    path = package("f1")
    copy = path.with_name("A copy.framejob")
    subprocess.run(["cp", "-Rp", str(path), str(copy)], check=True)
    doc = opened(client, copy)
    own(doc, copy, "F1", "the Finder's copy, the first still there")
    doc.close()


def f2(client):
    path = package("f2")
    gone = WORK / "nowhere" / "A.framejob"
    stored = json.loads((path / "project.json").read_text())
    for media in stored["media"]:
        media["path"] = str(gone / "media" / Path(media["path"]).name)
        if media.get("cursor"):
            media["cursor"]["path"] = str(gone / "media" / Path(media["cursor"]["path"]).name)
    (path / "project.json").write_text(json.dumps(stored))
    doc = opened(client, path)
    own(doc, path, "F2", "absolute paths from an older build")
    doc.close()


def p1(client):
    other = WORK / "p1-other.framejob"
    client.call("new_project", path=str(other))
    path = package("p1")
    doc = opened(client, path)
    copy = doc.command("duplicate")
    twin = Doc(client, None)
    doc.close()
    project = twin.call("get_project")["project"]
    clip = {**project["clips"][0], "track": 0}
    payload = {"clips": [clip],
               "media": [m for m in project["media"] if m["id"] == clip["source"]["media"]]}
    paste = lambda into: into.call("paste", at=30 * SEC, payload=payload)  # noqa: E731
    said = error_of(lambda: paste(Doc(client, other)))
    check("P1", said and UNSAVED in said and copy["name"] in said, f"paste elsewhere: {said}")
    said = error_of(lambda: twin.call("new_project_from_range", **{"from": 0, "to": SEC}))
    check("P1", said and UNSAVED in said, f"new_project_from_range: {said}")
    check("P1", error_of(lambda: paste(twin)) is None, "pasted into the copy itself")
    saved = path.with_name("B.framejob")
    twin.call("save_project", path=str(saved))
    paste(Doc(client, other))
    landed = Doc(client, other).files()
    check("P1", len(landed) == 1 and plain(landed[0]).startswith(plain(saved / "media"))
          and os.path.isfile(landed[0]), f"pasted once B is saved: {[short(p) for p in landed]}")
    Doc(client, saved).close()
    Doc(client, other).close()


def s2(client):
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="fj-own-media-") as direct:
        for where, folder in (("aside", WORK), ("direct", Path(direct))):
            for spelling in ("itself", "linked"):
                path = package(f"s2-{spelling}", folder)
                link = path.parent / "link"
                link.symlink_to(path.parent)
                doc = opened(client, path)
                to = path if spelling == "itself" else link / path.name
                said = error_of(lambda: doc.command("save_as", to=str(to)))
                now = Doc(client, client.call("get_project")["path"])
                kept = sorted(p.name for p in (path / "media").glob("*"))
                check("S2", said is None and len(kept) == 3, f"{where}, {spelling}: media/ holds {kept}"
                      + (f"; {short(said)}" if said else ""))
                check("S2", not now.missing() and now.frames("s2") == state["frames"],
                      f"{where}, {spelling}: the same picture, nothing missing")
                now.close()


def l1(client):
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="fj-own-media-") as direct:
        l1_in(client, Path(direct))


def l1_in(client, folder):
    path = package("l1", folder)
    doc = opened(client, path)
    to = path.with_name("N.framejob")
    for locked, mode in ((sorted((path / "media").iterdir())[-1], 0o644),
                         (path / "media", 0o755)):
        os.chmod(locked, 0)
        try:
            said = error_of(lambda: doc.call("save_project", path=str(to)))
        finally:
            os.chmod(locked, mode)
        check("L1", said is not None, f"{locked.name} unreadable: {short(said)}")
        check("L1", not to.exists(), "no package left behind")
    own(doc, path, "L1", "A")
    doc.close()


BODIES = [(("K1",), k1), (("D1", "D2"), d1_d2), (("D3",), d3), (("D4",), d4), (("S1",), s1), (("S2",), s2),
          (("S3",), s3), (("R1",), r1),
          (("R2",), r2), (("R3",), r3), (("U1",), u1), (("U2",), u2), (("U3",), u3), (("U4",), u4), (("E1",), e1),
          (("F1",), f1), (("F2",), f2),
          (("P1",), p1), (("P2",), p2), (("P3",), p3),
          (("L1",), l1)]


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
        make(launched.client)
        for names, body in BODIES:
            if not selected & set(names):
                continue
            try:
                body(launched.client)
            except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
                for name in names:
                    check(name, False, f"{type(error).__name__}: {short(error)}")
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
