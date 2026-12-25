#!/usr/bin/env python3
"""A save leaves a project's graphics writable (spec §11 #831).

    python3 tools/proof/saved_files_proof.py [--only G1,W1] [--mutant NAME] [--app PATH]

Drives its own instance on a scratch home. A save in place hard-links what did not change, and
macOS locks the files of the package it keeps as a version, so a linked file is locked in the new
package too. One small project, with modules `a` and `b`, a picture, a symbolic link and a hidden
file in `graphics/`, is saved and the lock waited for. Where a row needs one file locked, `lock`
asks macOS for it through `NSFileVersion`.

- G1 every file in `graphics/`, its history too, is writable, its own (one link) and without
  macOS's attribute, and has the bytes and the date it had; the link is still a link.
  G2 (CONTROL) some of twelve files in the cache ARE locked, so macOS did lock this save.
- G3 a file a person made read-only (`chmod 444`) is still read-only after the save.
- G4 `write_graphic` over `a`, `restore_graphic` of its first text and `import_graphic_asset` over
  the picture succeed; so does `write_graphic` over the read-only `b`.
- G5 `a` written in place by another program right after a save: `get_graphic`, which reads no
  file, answers the new text within 3 s, after each of three saves.
- G6 that write did not reach the version macOS keeps: of the kept versions of `a`, each text
  written by hand is in at most the one of the save that saved it, and the last in none.
- G7 the project duplicated: each file of the copy's `graphics/` is its own and writable. Saved elsewhere then, `write_graphic` changes the copy's
  `a` both times, and not the project's.
- G8 (its own instance, each save held 2 s before the swap) `a` written in place during a save is
  still the new text after it, on disk and in `get_graphic`.
- G10 `a` written in place after a first save macOS kept a version of, with no other call since:
  `get_graphic` answers the new text within 3 s.
- G9 a picture imported from the project's own locked `media/` lands writable.
- O1 a package an older build left locked: opened, `a` is writable and a file of its own, no longer
  the kept version's, and `b`, read-only already when macOS locked it, is still read-only.
- W1 a 4 s film's first second has masks, locked: the second's are made, and kept beside them.
- Z1 no `Frame Job: ` line in the instance's log.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs
the mutant's rows: CAUGHT (exit 0) when each fails, SURVIVED (exit 1) otherwise. Debug by default
(`RC_PROOF_APP=release` for the record). Needs ffmpeg and `swift`.
"""

import argparse
import os
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

BASE = ROOT / "tools/proof/work/saved-files"
WORK = BASE / "run"
CALL_BOUND = 60
BUILD_BOUND = 1500
SECOND = 600_000
LOCK = "com.apple.genstore.orig_perms_v1"
LOCK_WAIT = 4
ROWS = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "O1", "W1", "Z1"]
SAVES = "app/Sources/ProjectDocument+CacheSaves.swift"
LOCKS = "app/Sources/SavedFileLock.swift"
STORE = "app/Sources/GraphicStore.swift"
FILES = "app/Sources/GraphicStore+Files.swift"
# name: (the rows it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "graphics-left-linked": (["G1", "G5"], [(
        SAVES, "        SavedFileLock.unshare(\n", "        _ = (\n")]),
    "unshared-before-the-swap": (["G8"], [(
        SAVES, "        #if FRAMEJOB_DEV_TOOLS\n        let seconds",
        "        SavedFileLock.unshare(url.appendingPathComponent(\"graphics\"))\n"
        "        #if FRAMEJOB_DEV_TOOLS\n        let seconds")]),
    "old-package-left-locked": (["O1"], [(
        STORE, "        SavedFileLock.unshare(folderURL)", "        ")]),
    "old-package-only-unlocked": (["O1"], [(
        LOCKS, "            for _ in 0..<3 where !unshare(file: file) {}\n", "")]),
    "a-persons-lock-taken-off": (["O1"], [(
        LOCKS, "        if size < 0, errno == ERANGE { taken = 4 }\n", "        if size >= 0 { taken = 4 }\n")]),
    "import-keeps-the-lock": (["G9"], [(
        "app/Sources/GraphicStore+Import.swift", "            SavedFileLock.makeWritable($0)", "            ")]),
    "replace-asks-the-old-file": (["G4"], [(
        FILES, "            guard rename(partial.path, target.path) == 0 else {\n",
        "            guard access(target.path, F_OK) != 0 || access(target.path, W_OK) == 0,\n"
        "                rename(partial.path, target.path) == 0\n            else {\n")]),
    "masks-copy-stays-locked": (["W1"], [(
        "app/Sources/MaskPack.swift", "            SavedFileLock.makeWritable(partial)", "            ")]),
}

results = {}
selected = set(ROWS)


def check(name, ok, detail=""):
    if name not in selected:
        return
    results.setdefault(name, []).append((bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


# ---- files ------------------------------------------------------------------------

def xattrs(path):
    return subprocess.run(["xattr", "-s", str(path)], capture_output=True, text=True).stdout.split()


def writable(path):
    return bool(os.lstat(path).st_mode & stat.S_IWUSR)


def files(folder):
    """Every regular file under `folder`, by relative path."""
    return {str(p.relative_to(folder)): p for p in sorted(Path(folder).rglob("*"))
            if p.is_file() and not p.is_symlink()}


def wait(condition, seconds):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        time.sleep(0.05)
    return condition()


def text(tag):
    return f"export function render(f, p, ctx) {{ return svg(ctx, '<!-- {tag} -->') }}\n"


VERSIONS = """import AppKit
let url = URL(fileURLWithPath: CommandLine.arguments[1])
for version in NSFileVersion.otherVersionsOfItem(at: url) ?? [] {
    let file = version.url.appendingPathComponent("graphics/a.js")
    let text = try? String(contentsOf: file, encoding: .utf8)
    print(text?.trimmingCharacters(in: .whitespacesAndNewlines) ?? "none")
}
"""


class Doc:
    def __init__(self, client, path, tool="new_project"):
        self.client, self.path = client, Path(path)
        client.call(tool, path=str(path))

    def call(self, tool, **arguments):
        return self.client.call_with(tool, {"project": str(self.path), **arguments})

    def said(self, tool, **arguments):
        """None when the call went through, else what it answered."""
        try:
            self.call(tool, **arguments)
        except mcp.ToolError as error:
            return str(error)
        return None

    def source(self, name):
        return self.call("get_graphic", name=name)["source"]

    def save(self):
        self.call("save_project")


# ---- the rows ---------------------------------------------------------------------

def fixtures():
    """(a 4 s film, a picture), made once."""
    film, picture = WORK / "film.mov", WORK / "dot.png"
    for source, out in (("testsrc=s=320x240:d=4", film), ("color=red:s=8x8:d=1", picture)):
        if not out.exists():
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", source,
                            *(["-frames:v", "1"] if out is picture else []), str(out)], check=True)
    return film, picture


def make(client, name):
    """The small project the docstring describes, saved once."""
    _, picture = fixtures()
    doc = Doc(client, WORK / f"{name}.framejob")
    doc.call("write_graphic", name="a", source=text("first"))
    doc.call("write_graphic", name="a", source=text("second"))
    doc.call("write_graphic", name="b", source=text("b"))
    doc.call("import_graphic_asset", path=str(picture))
    graphics = doc.path / "graphics"
    os.chmod(graphics / "b.js", 0o444)
    (graphics / ".note").write_text("hidden")
    os.symlink("a.js", graphics / "alias.js")
    # Files the save links and nobody writes: the lock's witnesses.
    (doc.path / "cache/witness").mkdir(parents=True, exist_ok=True)
    for n in range(12):
        (doc.path / f"cache/witness/{n}.bin").write_text(str(n))
    doc.before = {n: (p.read_bytes(), os.stat(p).st_mtime_ns) for n, p in files(graphics).items()}
    doc.save()
    return doc


LOCKER = """import Foundation
let package = URL(fileURLWithPath: CommandLine.arguments[1])
let old = URL(fileURLWithPath: CommandLine.arguments[2])
_ = try NSFileVersion.addOfItem(at: package, withContentsOf: old, options: .byMoving)
"""


def lock(package):
    """macOS's own lock on every file of `package`: a version kept of a second package whose files
    are links to them, which is what a save leaves. A save does it in the background, and in a
    large project now and then stops part of the way, so a row that needs one file asks for it."""
    script = WORK / "lock.swift"
    script.write_text(LOCKER)
    for attempt in range(3):        # on a busy machine macOS has refused the first
        old = WORK / f"{package.stem}-old{attempt}.framejob"
        for found in sorted(Path(package).rglob("*")):
            made = old / found.relative_to(package)
            if found.is_file() and not found.is_symlink():
                made.parent.mkdir(parents=True, exist_ok=True)
                os.link(found, made)
        done = subprocess.run(["swift", str(script), str(package), str(old)], timeout=CALL_BOUND,
                              capture_output=True, text=True)
        if done.returncode == 0:
            return
        why = done.stderr.splitlines()[:1]
        time.sleep(1)
    raise RuntimeError(f"macOS kept no version of {package.name}: {why}")


def make_locked(client, name):
    """`make`, macOS's lock landed: (the project, whether it did, how many it took). The background
    lock may stop before it has reached any file; then another project is saved."""
    for n in range(4):
        doc = make(client, f"{name}{n}")
        witnesses = list(files(doc.path / "cache/witness").values())
        landed = wait(lambda: any(LOCK in xattrs(p) and not writable(p) for p in witnesses), LOCK_WAIT)
        if landed or n == 3:
            return doc, landed, n
        doc.call("close_project", discard=True)


def watched(client):
    doc, landed, _ = make_locked(client, "watched")
    with open(doc.path / "graphics/a.js", "r+") as handle:
        handle.write(text("at once"))
        handle.truncate()
    seen = wait(lambda: doc.source("a") == text("at once"), 3)
    check("G10", landed and seen, f"a version kept {landed}, seen {seen}")
    doc.call("close_project", discard=True)


def saved(client):
    doc, landed, n = make_locked(client, "saved")
    graphics = doc.path / "graphics"
    check("G2", landed, f"a witness is locked: {landed}, project {n + 1}")
    now = files(graphics)
    wrong = [n for n, p in now.items() if os.lstat(p).st_nlink != 1 or LOCK in xattrs(p)
             or (n != "b.js" and not writable(p))]
    changed = [n for n in doc.before
               if n not in now or (now[n].read_bytes(), os.stat(now[n]).st_mtime_ns) != doc.before[n]]
    history = [n for n in now if n.startswith("history/")]
    check("G1", not wrong and not changed and history and ".note" in now
          and (graphics / "alias.js").is_symlink() and set(now) == set(doc.before),
          f"{len(now)} files, {len(history)} of history; locked or linked {wrong}; changed {changed}")
    check("G3", not writable(graphics / "b.js"), f"b.js {oct(os.stat(graphics / 'b.js').st_mode)}")
    if "G4" in selected:
        kept = doc.call("get_graphic", name="a")["kept"]
        answers = [doc.said("write_graphic", name="a", source=text("third")),
                   doc.said("restore_graphic", name="a", revision=kept[-1]),
                   doc.said("import_graphic_asset", path=str(WORK / "dot.png")),
                   doc.said("write_graphic", name="b", source=text("b again"))]
        check("G4", answers == [None] * 4 and doc.source("a") == text("first")
              and doc.source("b") == text("b again"), f"{answers}")
    if selected & {"G5", "G6"}:
        texts, seen = [], []
        for n in range(3):
            doc.call("add_marker", at=n * SECOND)
            doc.save()
            texts.append(text(f"by hand {n}"))
            try:
                with open(graphics / "a.js", "r+") as handle:   # through the file's own inode
                    handle.write(texts[-1])
                    handle.truncate()
                seen.append(wait(lambda: doc.source("a") == texts[-1], 3))
            except OSError as error:
                seen.append(str(error))
        check("G5", seen == [True] * 3, f"seen {seen}")
        script = WORK / "versions.swift"
        script.write_text(VERSIONS)
        listed = subprocess.run(["swift", str(script), str(doc.path)], capture_output=True,
                                text=True, timeout=CALL_BOUND).stdout.splitlines()
        # Each text written by hand was saved by one later save, the last by none.
        written = [listed.count(t.strip()) for t in texts]
        check("G6", len(listed) >= 3 and "none" not in listed and written[2] == 0
              and max(written) == 1,
              f"{len(listed)} versions, {written} of them by hand: {[v[-22:-6] for v in listed]}")
    if "G7" in selected:
        # The unsaved copy is the front project; a call that names none is to it. Then a Save As of it.
        doc.save()
        doc.call("package_command", command="duplicate")
        path = WORK / "copy.framejob"
        answers = []
        # Before any tool writes: files of the copy no tool here touches.
        held = Path(client.call_with("get_graphic", {})["folder"])
        mine = [(n, os.lstat(p).st_nlink, writable(p), LOCK in xattrs(p))
                for n, p in files(held).items()]
        own = [m for m in mine if m[1] != 1 or m[3] or (m[0] != "b.js" and not m[2])]
        for target in ({}, {"project": str(path)}):
            if target:
                client.call_with("package_command", {"command": "save_as", "to": str(path)})
            source = text(f"the copy's {len(answers)}")
            try:
                client.call_with("write_graphic", {**target, "name": "a", "source": source})
                got = client.call_with("get_graphic", {**target, "name": "a"})["source"]
                answers.append(got == source and doc.source("a") != source)
            except mcp.ToolError as error:
                answers.append(str(error))
        client.call_with("close_project", {"project": str(path), "discard": True})
        check("G7", answers == [True, True] and len(mine) >= 5 and not own, f"{answers}, {len(mine)} files, {own}")
    doc.call("close_project", discard=True)


def locked_files(client):
    """W1 and G9: a film with a second of masks and a picture, both in `media/`, all locked."""
    film, picture = fixtures()
    own = WORK / "own.png"
    own.write_bytes(picture.read_bytes())
    doc = Doc(client, WORK / "locked.framejob")
    doc.call("import_media", path=str(own))
    doc.media = doc.call("import_media", path=str(film))["media"]
    doc.call("consolidate_media")
    doc.call("get_media_analysis", media=doc.media, kind="masks", **{"from": 0, "to": SECOND})
    doc.save()
    lock(doc.path)
    graphics = doc.path / "graphics"
    if "W1" in selected:
        pack = next(p for n, p in files(doc.path / "cache").items() if n.endswith("masks.pack"))
        was = not writable(pack)
        said = doc.said("get_media_analysis", media=doc.media, kind="masks",
                        **{"from": SECOND, "to": 2 * SECOND})
        both = None if said else doc.call("get_media_analysis", media=doc.media, kind="masks",
                                          **{"from": 0, "to": 2 * SECOND})
        check("W1", was and said is None and both["cached"] and both["frames"] >= 48,
              said or f"locked {was}, cached {both['cached']}, {both['frames']} frames")
    if "G9" in selected:
        inside = doc.path / "media/own.png"
        was = LOCK in xattrs(inside) and not writable(inside)
        doc.call("import_graphic_asset", path=str(inside))
        now = graphics / "assets/own.png"
        check("G9", was and writable(now) and LOCK not in xattrs(now), f"locked {was}, {xattrs(now)}")
    doc.call("close_project", discard=True)


def old(client):
    """A package as an older build left it: `a.js` carrying the lock, `b.js` a person's own."""
    doc = make(client, "old")
    doc.call("close_project", discard=True)
    graphics = doc.path / "graphics"
    lock(doc.path)
    # What a kept version shares with the package: opened, the package's own file is another.
    os.link(graphics / "a.js", WORK / "kept.js")
    was = [LOCK in xattrs(graphics / n) and not writable(graphics / n) for n in ("a.js", "b.js")]
    doc = Doc(client, doc.path, "open_project")
    now = doc.path / "graphics"
    check("O1", was == [True, True] and writable(now / "a.js") and LOCK not in xattrs(now / "a.js")
          and (now / "a.js").read_text() == text("second")
          and not os.path.samefile(now / "a.js", WORK / "kept.js") and not writable(now / "b.js"),
          f"locked before {was}; a.js {oct(os.stat(now / 'a.js').st_mode)}, "
          f"b.js {oct(os.stat(now / 'b.js').st_mode)}")
    doc.call("close_project", discard=True)


def held(client):
    doc = Doc(client, WORK / "held.framejob")
    doc.call("write_graphic", name="a", source=text("first"))
    doc.save()
    doc.call("add_marker", at=0)
    saving = threading.Thread(target=doc.save)
    saving.start()
    time.sleep(1)          # the new package is written, and not swapped in for another second
    during = saving.is_alive()
    with open(doc.path / "graphics/a.js", "r+") as handle:
        handle.write(text("during the save"))
        handle.truncate()
    saving.join()
    on_disk = (doc.path / "graphics/a.js").read_text() == text("during the save")
    seen = wait(lambda: doc.source("a") == text("during the save"), 3)
    check("G8", during and on_disk and seen, f"during {during}, on disk {on_disk}, seen {seen}")
    doc.call("close_project", discard=True)


def app_rows(binary):
    groups = [([], (("G1", "G2", "G3", "G4", "G5", "G6", "G7"), saved),
               (("G9", "W1"), locked_files), (("O1",), old), (("G10",), watched)),
              (["-RCDevSaveHold", "2"], (("G8",), held))]
    for arguments, *rows in groups:
        if any(selected & set(names) for names, _ in rows):
            instance(binary, arguments, rows)


def instance(binary, arguments, groups):
    log = WORK / f"instance-{len(arguments)}.log"
    launched = mcp.launch(str(binary), arguments, log_path=str(log), timeout=CALL_BOUND,
                          env=bounded.child_env({"CFFIXED_USER_HOME": str(WORK / "home")}))
    try:
        if launched.client is None:
            print("the app did not listen")
            return
        for names, rows in groups:
            if not selected & set(names):
                continue
            try:
                rows(launched.client)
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
