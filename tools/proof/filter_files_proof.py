#!/usr/bin/env python3
"""FE3b part 1, phase 1b (#903; `designs/filters-engine.md` §10.4; spec §11 WF-21…WF-24) — a project's
`filters/` folder, carried by every save and copy, and Frame Job's own filters copied into it.

    python3 tools/proof/filter_files_proof.py [--only ROWS]
    python3 tools/proof/filter_files_proof.py --mutant NAME

Drives its own instance on a scratch home, launched with `-RCDevWrittenFilters YES`, over packages it
writes: one rectangle with an action on a 640 × 360 canvas, and for most rows a `filters/` of two
files, one of them a person's. "Kept" below means the folder's names and SHA-256s.

R1  the built app's `Contents/Resources/Filters/` is the tree's three files;
A1  `set_video` naming `posterize` with `steps` 8, in a saved project with no folder: the file lands
    byte for byte and the entry is `amount` 0.5, `steps` 8; a caller's own `filters` is refused by name;
A2  the same through `set_action_end`, with `solarize`;
A3  a second call leaves the file's inode and date;
A6  then `save_project` succeeds, the package holds both files, and `project.json` has the entries'
    settings in the files' order, as floats;
A4  another text under the name `threshold`: the core's sentence, the file as it was, no `threshold-2`;
A5  an entry stored with a setting its file does not have: sent back beside a Sepia change it is kept
    whole; with another setting changed it is an unknown key;
N1  a project given only a Sepia has no `filters/` after two saves;
S1  an open touches nothing in the folder; a save and an autosave keep it;
S2  after a save macOS kept a version of, each file is the package's own (one link), writable and
    without macOS's lock;
S3  Save As: kept in the new package and in the old;
S4  Duplicate: kept in the unsaved copy's autosaved package, and so is a filter added to the copy;
U1  an unsaved project's autosave keeps its filter;
S5  so does its first save, and a filter added after that lands in the package;
S6  a move: kept, and a filter added afterwards lands at the new path;
S7  New Project from Range, saved and unsaved: kept, the source's too;
S8  Make Vertical's copy, saved and unsaved: the same;
S9  Consolidate Media and the save after it: kept;
S10 a `filters/` that cannot be read fails the save, and the folder is as it was;
S11 an unsaved copy whose autosaved package's `filters/` cannot be read: with its own folder, filled when
    its window opened, its first save keeps them all; with that folder gone, its autosave and its first save
    fail, that package is as it was, and no new package or half-filled folder stands; readable again,
    the next autosave keeps them all. macOS refuses that autosave by itself; the first save is the
    app's to refuse;
S12 New Project from Range and Make Vertical, saved and unsaved, of a project whose `filters/` cannot be
    read: each says so, and leaves no package and no project open;
S13 an unsaved New Project from Range that fails after the filters are carried, at a cached file and at a
    graphic's picture: it says so, and leaves no folder of filters and no project open;
C1  an unsaved project's own folder is gone once the project is closed;
G1  a second instance with no switch: the gate's sentence, and no folder;
P1  the probe's checks (`filter_files_probe.swift`);
L1  neither log has a `Frame Job: ` line.

No row covers File ▸ Revert To, which no tool drives (§10.4 says what it does), or a relaunch in which
macOS restores an unsaved project: that one's folder is filled by the code S4 runs.

`--mutant NAME` makes the edit in a copy of the tree, builds that copy's app and the probe from it and
passes when exactly the mutant's rows fail. Debug unless `RC_PROOF_APP` says otherwise. Needs
`tools/proof/media/A.mov`. Exit 0 when every row passes (or a mutant failed exactly its rows), 1
otherwise, 2 when a mutant could not be run.
"""

import argparse
import contextlib
import glob
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/proof"))
sys.path.insert(0, str(ROOT / "tools/proof/graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402
from e1_proof import format_version  # noqa: E402
from filter_saving_proof import SENTENCE  # noqa: E402
from saved_files_proof import LOCK, LOCK_WAIT, wait, writable, xattrs  # noqa: E402

BASE = ROOT / "tools/proof/work/filter-files"
BUNDLED = ROOT / "app/Resources/Filters"
STEMS = ("posterize", "solarize", "threshold")
ROWS = ("R1", "A1", "A2", "A3", "A6", "A4", "A5", "N1", "S1", "S2", "S3", "S4", "U1", "S5", "S6", "S7",
        "S8", "S9", "S10", "S11", "S12", "S13", "C1", "G1", "P1", "L1")
SEC = 600_000
SWITCH = ["-RCDevWrittenFilters", "YES"]
CALL_BOUND = 60
BUILD_BOUND = 1500
PROBE_CHECKS = 21

DOCUMENT = "app/Sources/ProjectDocument.swift"
FILTERS = "app/Sources/ProjectDocument+Filters.swift"
SEED = "            try seedUntitledFilters(into: root)\n"
# name: (the rows that fail, and no other; the edits)
MUTANTS = {
    "whitelist-off": (["A6", "S1", "S2", "S3", "S4", "U1", "S5", "S7", "S8", "S9", "S10", "S11"], [(
        DOCUMENT,
        "        if let filters = try filtersWrapper() { children[Self.filtersDirectoryName] = filters }\n",
        "")]),
    "seed-off": (["S4", "S11"], [(FILTERS, SEED, "")]),
    "seed-quiet": (["S11"], [(FILTERS, SEED, SEED.replace("try ", "try? "))]),
    "unshare-off": (["S2"], [(
        "app/Sources/ProjectDocument+CacheSaves.swift", "        SavedFileLock.unshare(filters)\n",
        "        _ = filters\n")]),
    "carry-off": (["S7", "S8", "S12"], [(
        "app/Sources/ProjectDocument+Derived.swift",
        "            try DerivedCarry.carryFilters(from: try source.filtersFolder, into: document)\n", "")]),
    "carry-quiet": (["S12"], [(
        "app/Sources/DerivedCarry.swift", "for name in try FilterFiles.names(in: folder) where",
        "for name in (try? FilterFiles.names(in: folder)) ?? [] where")]),
    "declare-any": (["A4", "P1"], [(
        "app/Sources/BundledFilters.swift",
        "guard names(in: directory).contains(where: { text(named: $0, in: directory) == bytes }),",
        "guard")]),
    "adopt-overwrites": (["P1"], [(
        "app/Sources/FilterFiles.swift", "        while holds(name, in: folder) {\n",
        "        while name.isEmpty {\n")]),
    "date-off": (["A6", "S8"], [(
        FILTERS, "            if let before, before == fileModificationDate { packageContentsDidChangeOnDisk() }\n",
        "            _ = before\n")]),
    "close-keeps": (["S13", "C1"], [(
        "app/Sources/ProjectDocument+Graphics.swift", "        removeUntitledFilters()\n", "")]),
    "wrapper-quiet": (["S10"], [(
        FILTERS, "        let wrapper = try FileWrapper(url: folder, options: [])\n",
        "        guard let wrapper = try? FileWrapper(url: folder, options: []) else { return nil }\n")]),
}

results, selected = {}, set(ROWS)
work = BASE / "app"


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append(bool(ok))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


# ---- files --------------------------------------------------------------------------

def own(stem):
    return (BUNDLED / f"{stem}.fjfilter").read_bytes()


def persons(stem):
    """A person's filter that the check accepts: Frame Job's own text with one line more."""
    return own(stem) + b"// changed by hand\n"


def listing(package):
    """What `package`'s `filters/` holds, {name: SHA-256}; None with no folder."""
    folder = Path(package) / "filters"
    if not folder.is_dir():
        return None
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def shas(**files):
    return {f"{name}.fjfilter": hashlib.sha256(text).hexdigest() for name, text in files.items()}


def own_shas(*stems):
    return shas(**{stem: own(stem) for stem in stems})


FIXTURE = {"mine": persons("solarize"), "posterize": own("posterize")}
KEPT = shas(**FIXTURE)


def custom(name, **settings):
    return {"kind": "custom", "filter": name, "settings": settings}


def package(name, filters=FIXTURE, entries=()):
    path = work / name / "P.framejob"
    path.mkdir(parents=True)
    clip = {"id": 2, "track": 1, "start": 0, "duration": 4 * SEC, "source": {"kind": "shape"},
            "video": {"filters": list(entries)},
            "shape": {"kind": "rectangle", "width": 640.0, "height": 360.0, "stroke": None,
                      "fill": [0.1, 0.4, 0.9, 1.0]},
            "actions": [{"id": 3, "start": 0, "duration": 2 * SEC, "curve": "linear", "end": {}}]}
    (path / "project.json").write_text(json.dumps({
        "version": format_version(),
        "canvas": {"width": 640, "height": 360, "fps": [30, 1], "background": [0.0, 0.0, 0.0, 1.0]},
        "media": [], "tracks": [{"id": 1, "name": "Track 1"}], "clips": [clip],
        "markers": [], "nests": [], "next_id": 10}, indent=1))
    if filters:
        (path / "filters").mkdir()
        for stem, text in filters.items():
            (path / "filters" / f"{stem}.fjfilter").write_bytes(text)
    return path


def temp_roots():
    """The unsaved projects' own folders, one being filled too, under the folder `TMPDIR` does not move."""
    base = bounded.run(["getconf", "DARWIN_USER_TEMP_DIR"], 30)["stdout"].strip()
    return set(glob.glob(os.path.join(base, "FrameJob", "*-filters*")))


# ---- the app ------------------------------------------------------------------------

class Doc:
    """One open project: `path` names it, or None for the front, unsaved one."""

    def __init__(self, client, path=None):
        self.client, self.path = client, path

    def call(self, tool, **arguments):
        named = {"project": str(self.path)} if self.path else {}
        return self.client.call_with(tool, {**named, **arguments})

    def said(self, tool, **arguments):
        """None when the call went through, else what it answered."""
        try:
            self.call(tool, **arguments)
        except mcp.ToolError as error:
            return str(error)
        return None

    def clip(self):
        return self.call("get_project")["project"]["clips"][0]

    def put(self, *entries):
        return self.call("set_video", clips=[self.clip()["id"]], patch={"filters": list(entries)})

    def edit(self, n):
        self.call("add_marker", at=n * SEC)

    def autosaved(self):
        """What the unsaved project's package holds after an autosave."""
        held = self.call("package_command", command="autosave")["autosaved"]
        return listing(held) if held else f"no autosaved package: {held}"

    def close(self):
        self.call("close_project", discard=True)


def opened(client, path):
    client.call("open_project", path=str(path))
    return Doc(client, path)


def unsaved(client):
    """A new, unsaved project with one text clip."""
    client.call("new_project")
    doc = Doc(client)
    track = doc.call("get_project")["project"]["tracks"][0]["id"]
    doc.call("add_text_clip", track=track, at=0, duration=2 * SEC)
    return doc


# ---- the rows -----------------------------------------------------------------------

def a_rows(client):
    path = package("a", filters=None)
    doc = opened(client, path)
    doc.put(custom("posterize", steps=8))
    entry = doc.clip()["video"]["filters"][0]
    stranger = doc.said("set_video", clips=[2], patch={"filters": []}, filters={"posterize": []})
    check("A1", listing(path) == own_shas("posterize")
          and entry == custom("posterize", amount=0.5, steps=8.0)
          and stranger and "filters" in stranger,
          f"{listing(path) and list(listing(path))}; stored {entry}; a caller's own: {stranger!r}")
    doc.call("set_action_end", clip=2, action=3,
             patch={"video": {"filters": [custom("solarize", level=1)]}})
    end = doc.clip()["actions"][0]["end"]["video"]["filters"][0]
    check("A2", listing(path) == own_shas("posterize", "solarize")
          and end == custom("solarize", amount=0.5, level=1.0), f"stored {end}")
    file = path / "filters/posterize.fjfilter"
    was = file.stat()
    doc.put(custom("posterize", steps=9))
    now = file.stat()
    check("A3", (was.st_ino, was.st_mtime_ns) == (now.st_ino, now.st_mtime_ns)
          and doc.clip()["video"]["filters"][0]["settings"]["steps"] == 9, "the file was not touched")
    error = doc.said("save_project")
    clip = json.loads((path / "project.json").read_text())["clips"][0]
    written = json.dumps([clip["video"]["filters"],
                          clip["actions"][0]["end"].get("video", {}).get("filters")])
    want = json.dumps([[custom("posterize", amount=0.5, steps=9.0)],
                       [custom("solarize", amount=0.5, level=1.0)]])
    check("A6", error is None and listing(path) == own_shas("posterize", "solarize") and written == want,
          f"save_project: {error or 'saved'}; on disk {written}")
    doc.close()


def a4(client):
    path = package("a4", filters={"threshold": persons("threshold")})
    was = listing(path)
    doc = opened(client, path)
    said = doc.said("set_video", clips=[2], patch={"filters": [custom("threshold")]})
    want = 'video.filters[0] names the filter "threshold", whose settings did not come with the op'
    check("A4", said and want in said and listing(path) == was, f"{said!r}; {list(listing(path))}")
    doc.close()


def a5(client):
    stored = custom("posterize", amount=0.25, steps=4.0, old=7.0)
    path = package("a5", filters={"posterize": own("posterize")}, entries=[stored])
    doc = opened(client, path)
    sepia = {"kind": "sepia", "amount": 0.5}
    doc.put(stored, sepia)
    got = doc.clip()["video"]["filters"]
    said = doc.said("set_video", clips=[2], patch={"filters": [
        custom("posterize", amount=0.25, steps=6.0, old=7.0), sepia]})
    want = 'unknown key "filters[0].settings.old" in a video patch'
    check("A5", got == [stored, sepia] and said and want in said, f"kept {got}; changed: {said!r}")
    doc.close()


def n1(client):
    path = package("n1", filters=None)
    doc = opened(client, path)
    for amount in (0.5, 0.75):
        doc.put({"kind": "sepia", "amount": amount})
        doc.call("save_project")
    check("N1", listing(path) is None, f"filters/: {listing(path)}")
    doc.close()


def s1(client):
    path = package("s1")
    stats = [(p.stat().st_ino, p.stat().st_mtime_ns) for p in sorted((path / "filters").iterdir())]
    doc = opened(client, path)
    after = [(p.stat().st_ino, p.stat().st_mtime_ns) for p in sorted((path / "filters").iterdir())]
    check("S1", after == stats, "the open touched nothing")
    for n, save in enumerate((lambda: doc.call("save_project"),
                              lambda: doc.call("package_command", command="autosave"))):
        doc.edit(n)
        save()
        on_disk = len(json.loads((path / "project.json").read_text())["markers"])
        check("S1", listing(path) == KEPT and on_disk == n + 1,
              f"{('saved', 'autosaved')[n]}: {listing(path) == KEPT}, {on_disk} markers on disk")
    doc.close()


def s2(client):
    """macOS locks the version it keeps in the background, and now and then stops before it has reached
    any file; then another project is saved (`saved_files_proof.py`'s rule)."""
    for n in range(4):
        path = package(f"s2-{n}")
        doc = opened(client, path)
        witnesses = path / "cache/witness"
        witnesses.mkdir(parents=True)
        for k in range(12):
            (witnesses / f"{k}.bin").write_text(str(k))
        doc.edit(0)
        doc.call("save_project")
        landed = wait(lambda: any(LOCK in xattrs(p) and not writable(p) for p in witnesses.iterdir()),
                      LOCK_WAIT)
        if landed or n == 3:
            break
        doc.close()
    files = sorted((path / "filters").glob("*.fjfilter"))
    wrong = [p.name for p in files
             if os.lstat(p).st_nlink != 1 or not writable(p) or LOCK in xattrs(p)]
    check("S2", landed and not wrong and listing(path) == KEPT,
          f"a version kept: {landed}, project {n + 1}; {len(files)} files, locked or linked {wrong}")
    doc.close()


def s3(client):
    path = package("s3")
    doc = opened(client, path)
    new = path.parent / "As.framejob"
    doc.edit(0)
    doc.call("package_command", command="save_as", to=str(new))
    check("S3", listing(new) == KEPT and listing(path) == KEPT,
          f"the new package {listing(new) == KEPT}, the old {listing(path) == KEPT}")
    Doc(client, new).close()


def s4(client):
    path = package("s4")
    doc = opened(client, path)
    held = doc.call("package_command", command="duplicate")["autosaved"]
    copy = Doc(client)
    first = held and listing(held) == KEPT
    copy.put(custom("threshold"))
    both = copy.autosaved()
    check("S4", first and both == {**KEPT, **own_shas("threshold")} and listing(path) == KEPT,
          f"the copy's package {first}; with one more {both if isinstance(both, str) else list(both or [])}"
          f"; the source {listing(path) == KEPT}")
    copy.close()
    doc.close()


def unsaved_rows(client):
    doc = unsaved(client)
    doc.put(custom("posterize"))
    kept = doc.autosaved()
    check("U1", kept == own_shas("posterize"), f"{kept}")
    path = work / "s5/First.framejob"
    path.parent.mkdir(parents=True)
    doc.call("save_project", path=str(path))
    doc = Doc(client, path)
    saved = listing(path)
    doc.put(custom("solarize"))
    check("S5", saved == own_shas("posterize") and listing(path) == own_shas("posterize", "solarize"),
          f"saved {saved and list(saved)}; then {list(listing(path) or [])}")
    doc.close()


def s6(client):
    path = package("s6")
    doc = opened(client, path)
    new = work / "s6/moved/Q.framejob"
    new.parent.mkdir()
    doc.call("package_command", command="move", to=str(new))
    doc = Doc(client, new)
    kept = listing(new) == KEPT
    doc.put(custom("threshold"))
    check("S6", kept and listing(new) == {**KEPT, **own_shas("threshold")} and not path.exists(),
          f"kept {kept}; then {list(listing(new) or [])}; the old path gone {not path.exists()}")
    doc.close()


def derived(name, client, tool, **arguments):
    """`tool`'s copy of a project, at a path and unsaved, and the project itself."""
    path = package(name.lower())
    doc = opened(client, path)
    new = path.parent / "Copy.framejob"
    doc.call(tool, path=str(new), **arguments)
    at_path = listing(new)
    Doc(client, new).close()
    doc.call(tool, **arguments)
    copy = Doc(client)
    held = copy.autosaved()
    copy.close()
    check(name, at_path == KEPT and held == KEPT and listing(path) == KEPT,
          f"{tool}: at a path {at_path == KEPT}, unsaved {held == KEPT}, the source "
          f"{listing(path) == KEPT}")
    doc.close()


def s7(client):
    derived("S7", client, "new_project_from_range", **{"from": 0, "to": SEC})


def s8(client):
    derived("S8", client, "make_vertical_version", shape="9:16", follow="center")


def s9(client):
    path = package("s9")
    doc = opened(client, path)
    doc.call("import_media", path=str(ROOT / "tools/proof/media/A.mov"))
    doc.call("consolidate_media")
    consolidated = listing(path) == KEPT
    doc.call("save_project")
    footage = [p.name for p in (path / "media").glob("*")]
    check("S9", consolidated and listing(path) == KEPT and footage,
          f"consolidated {consolidated}, saved {listing(path) == KEPT}, media/ {footage}")
    doc.close()


@contextlib.contextmanager
def unreadable(package):
    """`package`'s `filters/` at mode 000 while it lasts."""
    folder = Path(package) / "filters"
    folder.chmod(0)
    try:
        yield
    finally:
        if folder.exists():
            folder.chmod(0o755)


def s10(client):
    path = package("s10")
    doc = opened(client, path)
    doc.edit(0)
    with unreadable(path):
        said = doc.said("save_project")
    check("S10", said and listing(path) == KEPT, f"save_project: {said!r}; kept {listing(path) == KEPT}")
    doc.close()


def s11(client):
    path = package("s11")
    doc = opened(client, path)
    held = Path(doc.call("package_command", command="duplicate")["autosaved"])
    copy, kept = Doc(client), path.parent / "Filled.framejob"
    with unreadable(held):
        copy.edit(0)
        said = copy.said("save_project", path=str(kept))
    check("S11", said is None and listing(kept) == KEPT,
          f"its folder filled: the first save {said or 'went through'}, kept {listing(kept) == KEPT}")
    (Doc(client, kept) if said is None else copy).close()
    roots = temp_roots()
    held = Path(doc.call("package_command", command="duplicate")["autosaved"])
    copy = Doc(client)
    # Its window filled its own folder already (spec §11 WF-29 (a)), so a save no longer needs the
    # package: without that folder, as when macOS has emptied its temporary one, it does.
    filled = temp_roots() - roots
    check("S11", len(filled) == 1, f"its window filled {len(filled)} folder")
    for folder in filled:
        tree_copy.remove_tree(folder)
    was = (held / "project.json").read_bytes()
    new = path.parent / "First.framejob"
    with unreadable(held):
        copy.edit(0)
        said = copy.said("package_command", command="autosave")
        first = copy.said("save_project", path=str(new))
        made = temp_roots() - roots
    if first is None:
        check("S11", False, f"the first save went through, with {listing(new)}")
        Doc(client, new).close()
        doc.close()
        return
    same = listing(held) == KEPT and (held / "project.json").read_bytes() == was
    then = copy.autosaved()
    check("S11", said and same and not new.exists() and not made and then == KEPT,
          f"autosave: {said!r}; first save: {first!r}; its package as it was {same}; folders made {made}; then {then == KEPT}")
    copy.close()
    doc.close()


def s12(client):
    """Before every row but S13, which answers for its own, so a project open at its end is one it left."""
    path = package("s12")
    doc = opened(client, path)
    new = path.parent / "Copy.framejob"
    silent, left = [], []
    with unreadable(path):
        for tool, arguments in (("new_project_from_range", {"from": 0, "to": SEC}),
                                ("make_vertical_version", {"shape": "9:16", "follow": "center"})):
            for where in ({"path": str(new)}, {}):
                said = doc.said(tool, **where, **arguments)
                if not said or "filters" not in said:
                    silent.append(f"{tool} {list(where)}: {said!r}")
                if new.exists():
                    left.append(tool)
                    tree_copy.remove_tree(str(new))
    doc.close()
    open_still = Doc(client).said("get_project")
    check("S12", not silent and not left and "No project is open" in (open_still or "")
          and listing(path) == KEPT,
          f"said nothing of it {silent}; a package left by {left}; then get_project: {open_still!r}; the "
          f"source {listing(path) == KEPT}; the last said {said!r}")


def s13(client):
    """An unsaved copy whose filters are in, then a cached file that cannot be read, before its window, and a
    picture of a graphic, after it."""
    path = package("s13")
    (path / "graphics/assets").mkdir(parents=True)
    picture = path / "graphics/assets/red.png"
    shutil.copyfile(ROOT / "app/Assets.xcassets/AppIcon.appiconset/icon_16x16.png", picture)
    doc = opened(client, path)
    media = doc.call("import_media", path=str(ROOT / "tools/proof/media/A.mov"))["media"]
    doc.call("add_track")
    track = doc.call("get_project")["project"]["tracks"][-1]["id"]
    doc.call("add_clip", track=track, media=media, at=0)
    doc.call("save_project")
    # A kind no pass on the import clears.
    cached = path / f"cache/device-transcripts/{media}-0.json"
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(b"{}")
    for what, file in (("a cached file", cached), ("a graphic's picture", picture)):
        roots = temp_roots()
        file.chmod(0)
        said = doc.said("new_project_from_range", **{"from": 0, "to": SEC})
        file.chmod(0o644)
        left = temp_roots() - roots
        check("S13", said and file.name in said and not left, f"{what}: {said!r}; folders left {left}")
    doc.close()
    open_still = Doc(client).said("get_project")
    check("S13", "No project is open" in (open_still or ""), f"then get_project: {open_still!r}")


def c1(client):
    before = temp_roots()
    doc = unsaved(client)
    doc.put(custom("posterize"))
    made = temp_roots() - before
    held = [sorted(os.listdir(p)) for p in made]
    doc.close()
    left = [p for p in made if os.path.exists(p)]
    check("C1", held == [["posterize.fjfilter"]] and not left, f"held {held}; left {left}")


def g1(client):
    path = package("g1", filters=None)
    doc = opened(client, path)
    said = doc.said("set_video", clips=[2], patch={"filters": [custom("posterize")]})
    check("G1", said and SENTENCE in said and listing(path) is None, f"{said!r}; {listing(path)}")
    doc.close()


def instance(binary, arguments, groups):
    groups = [(names, rows) for names, rows in groups if selected & set(names)]
    if not groups:
        return
    log = work / f"instance-{len(arguments)}.log"
    launched = mcp.launch(str(binary), arguments, log_path=str(log), timeout=CALL_BOUND,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(work / "home")}))
    try:
        for names, rows in groups:
            if launched.client is None:
                scored(names, no_client)
            else:
                scored(names, rows, launched.client)
    finally:
        launched.stop()
        lines = [x.strip() for x in open(log, errors="replace") if "Frame Job: " in x]
        check("L1", not lines, f"grep 'Frame Job: ' printed {lines[:3] or 'nothing'}")


def no_client():
    raise RuntimeError("the app did not listen")


def r1(binary):
    folder = Path(binary).resolve().parents[1] / "Resources/Filters"
    got = {p.name: p.read_bytes() for p in folder.iterdir()} if folder.is_dir() else {}
    check("R1", got == {f"{stem}.fjfilter": own(stem) for stem in STEMS}, f"{sorted(got)}")


def p1(tree):
    entry_point, binary = work / "main.swift", work / "filter-files-probe"
    shutil.copyfile(ROOT / "tools/proof/filter_files_probe.swift", entry_point)
    library = tree / "core/target/release/libframejob_core.a"
    swift_build.build(sources=[*swift_build.app_sources(tree / "app/Sources"), entry_point],
                      output=binary, library=None if tree == ROOT else library)
    scratch = work / "probe"
    scratch.mkdir()
    ran = bounded.run([str(binary), str(scratch), str(tree / "app/Resources/Filters")], 60)
    if ran["rc"] != 0:
        raise RuntimeError(f"the probe ended {ran['rc']}: {(ran['stderr'] or ran['stdout'])[-300:]}")
    checks = json.loads(ran["stdout"])["checks"]
    bad = [f"{one['name']} {one['detail']}"[:200] for one in checks if not one["ok"]]
    check("P1", not bad and len(checks) == PROBE_CHECKS,
          f"{len(checks) - len(bad)} of {len(checks)} checks; {bad}")


def scored(names, rows, *arguments):
    """`rows`, its failure scored on each of `names` that has no score yet."""
    if not selected & set(names):
        return
    try:
        rows(*arguments)
    except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
        for name in names:
            if name not in results:
                check(name, False, f"{type(error).__name__}: {error}"[:600])


def run(tree, binary):
    scored(("R1",), r1, binary)
    scored(("P1",), p1, tree)
    instance(binary, SWITCH, [
        (("S13",), s13), (("S12",), s12), (("A1", "A2", "A3", "A6"), a_rows), (("A4",), a4), (("A5",), a5), (("N1",), n1),
        (("S1",), s1), (("S2",), s2), (("S3",), s3), (("S4",), s4), (("U1", "S5"), unsaved_rows), (("S6",), s6),
        (("S7",), s7), (("S8",), s8), (("S9",), s9), (("S10",), s10), (("S11",), s11),
        (("C1",), c1)])
    instance(binary, [], [(("G1",), g1)])


def mutant_tree(name):
    """A copy of the tree with the mutant's edits and its own built app, or (None, why)."""
    made, reason = tree_copy.make_copy(str(work / "tree"))
    if made is None:
        return None, reason
    tree = Path(made)
    for path, anchor, replacement in MUTANTS[name][1]:
        text = (tree / path).read_text()
        if text.count(anchor) != 1:
            return None, f"the anchor occurs {text.count(anchor)} times in {path}"
        (tree / path).write_text(text.replace(anchor, replacement))
    app, reason = tree_copy.build_app(tree, BUILD_BOUND)
    return (tree, proof_app.executable(app)) if app else (None, reason)


def main():
    global selected, work
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    if args.only:
        selected = {one.strip() for one in args.only.split(",") if one.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    work = BASE / (args.mutant or "app")
    if work.exists():
        tree_copy.remove_tree(str(work))
    (work / "home").mkdir(parents=True)
    if args.mutant:
        tree, binary = mutant_tree(args.mutant)
        if tree is None:
            print(f"mutant {args.mutant}: it could not be run — {binary}")
            return 2
    else:
        tree, binary = ROOT, proof_app.binary()
    run(tree, binary)
    failed = sorted(name for name, runs in results.items() if not all(runs))
    lost = sorted(selected - set(results))
    print(f"\n{len(results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        tree_copy.remove_tree(str(work / "tree"))
        wanted = sorted(set(MUTANTS[args.mutant][0]) & selected)
        exact = not lost and failed == wanted
        print(f"MUTANT {'PASS' if exact else 'FAILURE'}: {args.mutant} — failed {failed}, its rows "
              f"{wanted}")
        return 0 if exact else 1
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
