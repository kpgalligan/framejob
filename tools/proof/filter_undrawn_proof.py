#!/usr/bin/env python3
"""A written filter that cannot be drawn: what each door says, and where an export stops (FE3b part 2,
phase 2c; spec §11 WF-30, #903).

    python3 tools/proof/filter_undrawn_proof.py [--only ROWS] [--mutant NAME] [--app PATH]

Drives its own instances on a scratch home with `-RCDevWrittenFilters YES`, in `filter_doors_proof.py`'s
shape. One saved project: noise A at 0–1 s under Posterize (`amount` 1, `steps` 2), noise B at 1–2 s with no
filter, a tone on a track of its own. `plain` is A's `render_frame` bytes and the preview's digest before the
filter goes on. The row's text is read from `snapshot_ui`'s layout dump of Clip ▸ Picture ▸ Filters.
"Refused" is an export `failed` with exactly the sentence, no file at its path, and no new entry in its
folder, hidden ones included.

- C1 (CONTROL) drawn: the frame and the preview differ from `plain`, no sentence, the export is 60 frames.
- No file (`filters/posterize.fjfilter` removed): N1 the preview is `plain`'s and the row says it; N2
  `render_frame` is `plain`'s bytes and says it; N3 a `prores_4444` export is refused; N4 a `gif` is; N5
  `range: "in_out"` over B alone is 30 frames; N6 `audio_wav` is done; N7 the file put back and the clip
  selected again: no sentence at the row or the frame, C1's bytes, the export done; N8 then `filters/` at mode
  000: an export is refused.
- Not Frame Job's own (a byte added to the file): O1 the row, O2 the frame, O3 the export; O4 the filter taken
  off: no sentence, the export done.
- No folder (a second project; `filters/` removed, then an edit): D1 `render_frame` says no file, D2 an export
  is refused.
- A nest, the filter only at an action's end: E1 the export is 60 frames; with the file removed it is refused
  in a sentence naming the clip inside the nest.
- A failed compile (`-RCDevFilterCompileFault 3`): F1 the row says it; F2 the first `render_frame` does; F3
  the export is refused; F4 the second `render_frame` says nothing, and the row's sentence goes within 5 s
  with no edit and no new selection.
- The wait ran out (`-RCDevFilterCompileHold 13`, from the edit): T1 the row says nothing, and `render_frame`
  answers after 9 s or more with `plain`'s bytes and the sentence; T2 the export queued before it is refused,
  and told to export again;
  T3 within 10 s more `render_frame` says nothing and an export is done.
- L1 no `Frame Job: ` line in any log.

`--mutant NAME` breaks the named decision in a copy of the tree, builds that copy's app and runs the
mutant's rows: CAUGHT (exit 0) when each of them fails by what it measured, and not by an error on the way,
else SURVIVED (exit 1). Debug by default (`RC_PROOF_APP=release` for the record). Needs ffmpeg.
"""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import filter_doors_proof as doors  # noqa: E402
import hide_first_proof as hide  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402
from filter_doors_proof import FULL, POSTERIZE, SEC, Doc, Shot, scoring  # noqa: E402
from hide_first_proof import check, ffmpeg, media, need, write_png  # noqa: E402

BASE = ROOT / "tools/proof/work/filter-undrawn"
NO_FILE = ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8"]
NOT_OWN = ["O1", "O2", "O3", "O4"]
ROWS = ["C1", *NO_FILE, *NOT_OWN, "D1", "D2", "E1", "F1", "F2", "F3", "F4", "T1", "T2", "T3", "L1"]
# The inspector and its Filters section open, as arguments, which persist nothing.
SHOWN = [*FULL, "-FrameJobInspectorCollapsed", "NO", "-FrameJobInspectorSection.video.filters", "<false/>"]
TEXT = ROOT / "app/Resources/Filters/posterize.fjfilter"
ABSENT = 'this project has no filter named "posterize"'
ABSENT_ROW = 'This project has no filter named "posterize".'
FOREIGN = "this version of Frame Job draws only its own filters"
FAULT = "a compile failed as a proof asked"
LATE = "it was still being compiled after 10 seconds"
FIX = "Fix it, or take it off the clip."
AGAIN = "Export again in a moment."
SOURCES = "app/Sources/"
WAITS = SOURCES + "Exporter+Filters.swift"
# name: (the rows each of which it must fail, [(file, anchor, replacement), ...])
MUTANTS = {
    "refuse-off": (["N3", "N4", "N8", "O3", "D2", "E1", "F3", "T2"], [(
        WAITS, "        if !refused.isEmpty { throw ExportError.filtersUndrawn(refused) }\n",
        "        _ = refused\n")]),
    "frame-silent": (["N2", "O2", "D1", "F2", "T1"], [(
        SOURCES + "AgentServer+Render.swift",
        "in WrittenFilterTrouble.frameSentences(rendered.undrawnFilters) {", "in [String]() {")]),
    "row-silent": (["N1", "O1", "F1"], [(
        SOURCES + "VideoPane+Filters.swift", "guard let name = at(index)?.filter, let document",
        "guard let name = at(index)?.filter, name.isEmpty, let document")]),
    "no-folder-silent": (["D1", "D2"], [
        (WAITS, "guard folder != nil || !filterUses(in: project.snapshot, range: nil).isEmpty else",
         "guard folder != nil else"),
        (WAITS, "undrawn = uses.keys.sorted().map { UndrawnFilter(name: $0, state: nil) }", "undrawn = []")]),
    "list-silent": (["N8"], [(
        WAITS, '                NSLog("[framejob] filter: the folder cannot be read: %@", '
        "error.localizedDescription)\n", "                return []\n")]),
    "row-stale": (["F4"], [(
        SOURCES + "EditorViewController+Filters.swift", "        inspector?.refresh(isLive: false)\n", "")]),
}


# ---- the doors --------------------------------------------------------------------

def project(client, name, sound=True):
    """A, B and the tone, saved, with no filter yet."""
    doc = Doc.pair(client, name, ["noise-a.png", "noise-b.png"])
    if sound:
        tone = doc.call("import_media", path=str(media("tone.wav")))["media"]
        doc.call("add_clip", track=doc.track(), media=tone, at=0)
    doc.call("save_project")
    return doc


def put_on(doc):
    doc.call("set_video", clips=doc.clips[:1], patch={"filters": POSTERIZE})


def framed(doc):
    """A's frame, and what `render_frame` says beside it."""
    Doc.made += 1
    out = hide.WORK / "frames" / f"{Doc.made}.png"
    said = doc.call("render_frame", t=SEC // 2, path=str(out))
    return Shot(out).hash, said


def previewed(doc):
    """The pictures the preview shows over A."""
    return set(doc.played(0).values())


def select(doc):
    doc.call("set_selection", clips=[])
    doc.call("set_selection", clips=doc.clips[:1])
    doc.call("select_inspector_tab", tab="clip", sub_tab="picture", section="video.filters")


def row_says(doc):
    """The sentence under the filter's row, "" for none; None when the row itself is not shown."""
    Doc.made += 1
    # Without the preview filled in: that composes a frame, which waits for the compile (WF-29 (c)).
    got = doc.call("snapshot_ui", window="editor", path=str(hide.WORK / "frames" / f"{Doc.made}-ui.png"),
                   fill_preview=False)
    shown = [v.get("text") or "" for v in json.loads(Path(got["layout_path"]).read_text())["views"]
             if not v.get("hidden")]
    if "posterize" not in shown:
        return None
    said = [text for text in shown if text.startswith(("This project has", "This version of", "This filter does"))]
    return " ".join(dict.fromkeys(said))


def row_within(doc, want, seconds=5):
    """`row_says` once it is `want`, or what it says after `seconds`."""
    end = time.monotonic() + seconds
    while (said := row_says(doc)) != want and time.monotonic() < end:
        time.sleep(0.1)
    return said


def frame_row(name, doc, plain, clause):
    picture, said = framed(doc)
    want = f"Clip {doc.clips[0]}'s filter \"posterize\" is not drawn: {clause}."
    check(name, picture == plain and want in said,
          f"the unfiltered bytes: {picture == plain}; it says the sentence: {want in said}")


def ask(doc, preset="prores_4444", suffix="mov", **extra):
    """An export asked for now: (its id, its path, its folder's entries before)."""
    Doc.made += 1
    folder = hide.WORK / "exports" / str(Doc.made)
    folder.mkdir()
    before = set(os.listdir(folder))
    asked = doc.call("export", preset=preset, path=str(folder / f"out.{suffix}"), **extra)
    return asked["export_id"], Path(asked["path"]), before


def refused(name, doc, clause, asked, clip=None, what="the export", ending=FIX):
    """The export `asked` failed with exactly the sentence and left nothing behind."""
    export_id, path, before = asked
    want = f"Clip {clip or doc.clips[0]}'s filter \"posterize\" cannot be drawn: {clause}. {ending}"
    end = time.monotonic() + 120
    while (got := doc.client.call("export_status", export_id=export_id))["status"] in ("queued", "running"):
        if time.monotonic() > end:
            raise RuntimeError(f"{what} did not end")
        time.sleep(0.1)
    left = sorted(set(os.listdir(path.parent)) - before)
    check(name, got["status"] == "failed" and got.get("reason") == want and not left,
          f"{what}: {got['status']}, {got.get('reason')!r}, left behind {left}")


def frames_of(doc, **extra):
    """How many pictures a finished export holds; its sound is not counted."""
    export_id, path, _ = ask(doc, **extra)
    doc.client.wait_export(export_id, seconds=240)
    said = bounded.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", str(path)], 120)["stdout"]
    path.unlink()
    return int(said.strip().rstrip(",") or 0)


# ---- the rows ---------------------------------------------------------------------

def file_rows(client):
    """C1, no file, and not Frame Job's own: one project."""
    doc = project(client, "main")
    (plain, _), still = framed(doc), previewed(doc)
    put_on(doc)
    (drawn, said), shown = framed(doc), previewed(doc)
    select(doc)
    row = row_within(doc, "")
    count = frames_of(doc) if need("C1") else 60
    check("C1", drawn != plain and len(shown) == len(still) == 1 and shown != still
          and "is not drawn" not in said and row == "" and count == 60,
          f"CONTROL the frame moved {drawn != plain}, the preview {shown != still}; the row says {row!r}; "
          f"{count} frames")
    file = doc.path / "filters/posterize.fjfilter"

    if need(*NO_FILE):
        file.unlink()
        with scoring("N1"):
            now = previewed(doc)
            select(doc)
            row = row_within(doc, ABSENT_ROW)
            check("N1", now == still and row == ABSENT_ROW, f"the preview is plain {now == still}; the row: {row!r}")
        with scoring("N2"):
            frame_row("N2", doc, plain, ABSENT)
        for name, preset, suffix in (("N3", "prores_4444", "mov"), ("N4", "gif", "gif")):
            if need(name):
                with scoring(name):
                    refused(name, doc, ABSENT, ask(doc, preset, suffix), what=preset)
        if need("N5"):
            with scoring("N5"):
                doc.call("set_range", start=SEC, end=2 * SEC)
                count = frames_of(doc, range="in_out")
                check("N5", count == 30, f"the range that shows B alone: {count} frames")
        if need("N6"):
            with scoring("N6"):
                export_id, path, _ = ask(doc, "audio_wav", "wav")
                done = client.wait_export(export_id, seconds=60)["status"]
                check("N6", done == "done" and path.stat().st_size > 1000, f"the sound alone: {done}")
        shutil.copyfile(TEXT, file)
        if need("N7"):
            with scoring("N7"):
                select(doc)
                row = row_within(doc, "")
                (again, said), now = framed(doc), previewed(doc)
                count = frames_of(doc)
                check("N7", row == "" and "is not drawn" not in said and again == drawn and now == shown
                      and count == 60, f"the file put back: the row {row!r}, C1's frame {again == drawn} and "
                      f"preview {now == shown}, {count} frames")
        if need("N8"):
            with scoring("N8"):
                try:
                    file.parent.chmod(0)
                    refused("N8", doc, ABSENT, ask(doc), what="with filters/ unreadable, the export")
                finally:
                    file.parent.chmod(0o755)

    if need(*NOT_OWN):
        with file.open("ab") as handle:
            handle.write(b"\n")
        with scoring("O1"):
            select(doc)
            want = FOREIGN[0].upper() + FOREIGN[1:] + "."
            row = row_within(doc, want)
            check("O1", row == want, f"the row: {row!r}")
        with scoring("O2"):
            frame_row("O2", doc, plain, FOREIGN)
        if need("O3"):
            with scoring("O3"):
                refused("O3", doc, FOREIGN, ask(doc))
        if need("O4"):
            with scoring("O4"):
                doc.call("set_video", clips=doc.clips[:1], patch={"filters": []})
                picture, said = framed(doc)
                count = frames_of(doc)
                check("O4", picture == plain and "is not drawn" not in said and count == 60,
                      f"the filter taken off: plain {picture == plain}, {count} frames")
    doc.close()


def folder_rows(client):
    doc = project(client, "no-folder")
    plain, _ = framed(doc)
    put_on(doc)
    shutil.rmtree(doc.path / "filters")
    doc.call("set_video", clips=doc.clips[1:], patch={"opacity": 0.9})
    with scoring("D1"):
        frame_row("D1", doc, plain, ABSENT)
    if need("D2"):
        with scoring("D2"):
            refused("D2", doc, ABSENT, ask(doc))
    doc.close()


def nest_row(client):
    doc = Doc.pair(client, "nest", ["noise-a.png", "noise-b.png"])
    doc.call("nest", clips=doc.clips)
    nest = doc.project()["nests"][-1]
    inner = next(c["id"] for c in nest["clips"] if c["start"] == 0)
    scope = {"scope": nest["id"]}
    doc.call("add_action", clip=inner, at=0, duration=SEC // 2, **scope)
    action = next(c for c in doc.project()["nests"][-1]["clips"] if c["id"] == inner)["actions"][-1]["id"]
    doc.call("set_action_end", clip=inner, action=action, patch={"video": {"filters": POSTERIZE}}, **scope)
    doc.call("save_project")
    held = doc.project()
    lists = [c for c in held["clips"] + held["nests"][-1]["clips"] if c.get("video", {}).get("filters")]
    count = frames_of(doc)
    check("E1", count == 60 and not lists, f"{count} frames; {len(lists)} clips name a filter themselves")
    (doc.path / "filters/posterize.fjfilter").unlink()
    refused("E1", doc, ABSENT, ask(doc), clip=inner, what=f"the file gone, clip {inner} inside the nest")
    doc.close()


def fault_rows(client):
    # No tone: a sound's loudness, once measured, refreshes the inspector too, which would hide F4's.
    doc = project(client, "fault", sound=False)
    plain, _ = framed(doc)
    put_on(doc)
    select(doc)
    want = f"This filter does not draw: {FAULT}."
    with scoring("F1"):
        row = row_within(doc, want)
        check("F1", row == want, f"the row: {row!r}")
    with scoring("F2"):
        frame_row("F2", doc, plain, FAULT)
    with scoring("F3"):
        refused("F3", doc, FAULT, ask(doc))
    if need("F4"):
        with scoring("F4"):
            before = row_within(doc, want)
            picture, said = framed(doc)
            row = row_within(doc, "")
            check("F4", before == want and picture != plain and "is not drawn" not in said and row == "",
                  f"the second render_frame is drawn {picture != plain}; the row before {before!r}, after {row!r}")
    doc.close()


def late_rows(client):
    doc = project(client, "late")
    plain, _ = framed(doc)
    doc.call("set_selection", clips=doc.clips[:1])
    put_on(doc)
    edited = time.monotonic()
    doc.call("select_inspector_tab", tab="clip", sub_tab="picture", section="video.filters")
    row = row_says(doc)
    asked = ask(doc)
    start = time.monotonic()
    picture, said = framed(doc)
    took = time.monotonic() - start
    want = f"Clip {doc.clips[0]}'s filter \"posterize\" is not drawn: {LATE}."
    check("T1", row == "" and took >= 9 and picture == plain and want in said,
          f"the row {row!r}; render_frame, {start - edited:.1f} s after the edit, took {took:.1f} s: plain "
          f"{picture == plain}, it says the sentence {want in said}")
    with scoring("T2"):
        refused("T2", doc, LATE, asked, ending=AGAIN)
    if need("T3"):
        with scoring("T3"):
            end, said = time.monotonic() + 10, "is not drawn"
            while "is not drawn" in said and time.monotonic() < end:
                picture, said = framed(doc)
            count = frames_of(doc)
            check("T3", "is not drawn" not in said and picture != plain and count == 60,
                  f"{time.monotonic() - edited:.1f} s after the edit: drawn {picture != plain}, {count} frames")
    doc.close()


# ---- running ----------------------------------------------------------------------

def app_rows(binary):
    def first(client, _):
        for names, rows in ((["C1", *NO_FILE, *NOT_OWN], file_rows), (["D1", "D2"], folder_rows),
                            (["E1"], nest_row)):
            if need(*names):
                with scoring(*names):
                    rows(client)

    for names, tag, body, arguments in (
            (["C1", *NO_FILE, *NOT_OWN, "D1", "D2", "E1"], "app", first, SHOWN),
            (["F1", "F2", "F3", "F4"], "fault", lambda c, _: fault_rows(c),
             [*SHOWN, "-RCDevFilterCompileFault", "3"]),
            (["T1", "T2", "T3"], "late", lambda c, _: late_rows(c), [*SHOWN, "-RCDevFilterCompileHold", "13"])):
        if need(*names):
            with scoring(*names):
                hide.instance(binary, tag, body, arguments)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    selected, folder = set(ROWS), "run"
    if args.mutant:
        selected, folder = set(MUTANTS[args.mutant][0]), args.mutant
    elif args.only:
        selected = {r.strip() for r in args.only.split(",") if r.strip()}
        if selected - set(ROWS):
            print(f"unknown rows: {sorted(selected - set(ROWS))}")
            return 2
    # The helpers taken from the two scripts read those modules' own globals.
    hide.BASE, hide.WORK, hide.selected = BASE, BASE / folder, selected
    doors.MUTANTS = MUTANTS
    if hide.WORK.exists():
        tree_copy.remove_tree(str(hide.WORK))
    (hide.WORK / "home").mkdir(parents=True)
    for name in ("media", "frames", "exports"):
        (hide.WORK / name).mkdir()
    binary = Path(args.app) if args.app else None
    if args.mutant:
        binary, why = doors.mutant_app(args.mutant)
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
    elif binary is None:
        binary = proof_app.binary()
    if binary.suffix == ".app":
        binary = proof_app.executable(binary)
    noise = doors.pixels(3, 903)
    for side, tones in zip("ab", doors.table((8, 107), (140, 239))):
        write_png(media(f"noise-{side}.png"), doors.W, doors.H, noise.translate(tones))
    ffmpeg("-f", "lavfi", "-i", "sine=f=440:d=2", media("tone.wav"))
    app_rows(binary)
    failed = sorted(n for n, runs in hide.results.items() if not all(ok for ok, _ in runs))
    lost = sorted(selected - set(hide.results))
    print(f"\n{len(hide.results) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {failed}" if failed else "") + (f"; never scored {lost}" if lost else ""))
    if args.mutant:
        kept = [n for n in MUTANTS[args.mutant][0] if n not in failed or n in doors.broken]
        print(f"MUTANT {args.mutant} " + (f"SURVIVED {', '.join(kept)}" if kept else
                                          f"CAUGHT by {', '.join(failed)}"))
        tree_copy.remove_tree(str(hide.WORK / "tree"))
        return 1 if kept else 0
    return 1 if failed or lost else 0


if __name__ == "__main__":
    sys.exit(main())
