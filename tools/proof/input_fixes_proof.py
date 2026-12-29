#!/usr/bin/env python3
"""What a person types, drags and presses is what happens (spec §11 #756, #748, #786, #749, #722).

    python3 tools/proof/input_fixes_proof.py [--sources DIR] [--only P1,C1,…] [--mutant NAME]

`input_fixes_probe.swift` is built over `--sources` (this tree's `app/Sources`) with
`swift_build.py` and run in four parts at the same time, each under a scratch home. It drives the
real sheets, inspector and timeline. Prints `<ID> pass|fail — <detail>` per row, then
`scores: N/M`. No app, no network; needs `ffmpeg` for a 10 s sound (a tone, silent from 3 to 5 s).

P, `ExportPresets.json` with the comma between its two presets dropped (#756):
  P1  Save… keeps the damaged text byte for byte as ExportPresets.damaged.json and starts a new
      file; the question said so; damaged again, the next goes to damaged-2 and the first stays.
  P2  in a folder that takes no new name nothing is written and Save… answers no.
  P3  Delete from a sheet open since before: no, the file as it was, the popup's list too.
  P5  a list whose second preset lost its name: the first is listed, and the text is kept too.
  P4  CONTROL: a file in order: two saved, one deleted, no note, no other file.
C, an edit under an open sheet (#748). Remove Silences finds 3–5 s:
  C1  the first second cut by another edit: count and wash at 2–4 s, and Remove takes the same
      silence; no wash after it, nor after a later edit.
  C2  that edit undone under the sheet: 3–5 s again. The clip nested: no cuts, Remove off. The nest
      opened: 3–5 s, and Remove cuts inside the nest.
  C3  Cancel, a number field still with the focus: nothing cut, the wash gone, and a later edit
      brings none back.
  C5  Remove Filler Words opened over the selected one of two clips, which an edit then takes: no
      cuts, not the other clip's; opened over both, it stays over both when one is selected. A paid
      run for a file no clip plays any more keeps its row and its Stop.
  C6  both sheets off screen and back, as a hide does, with an edit between: measured again, no
      wash meanwhile, a paid run going on until Cancel; Remove Silences keeps the clip it was opened
      over. Words a run wrote into a folder the project has left are found.
  C4  Remove Filler Words, an "um" at 6–6.5 s: 2 s before it cut: 4–4.5 s, and Remove takes it.
T, a caption's time (#786):
  T1  thirteen times read: an 18-digit number in any place is no time and does not stop the app,
      1,000,000 s is the last that is; a file with such an entry gives its other one.
E, Esc in the inspector (#749): typed, Esc, a click elsewhere: the old value, no undo step, the
keys with the editor; typed again and left, it applies.
  E1 In · E2 a marker's name · E3 the clip's name · E5 the Text sub-tab's Content
  E4 the marker's name and E6 Content, visited while another edit changes them: theirs stays.
L, a drag back to its start (#722):
  L1  Position X through the canvas's gesture: 120, then 0: the very project it began with, no
      step. CONTROL: on to −40: one step, whose undo gives 0. A move of nothing sends 333.33333 as
      it is stored, and a turn back sends −180, 270 and 12.3456 so.
  L2  a clip dragged 3 s along the timeline and back: the same; and on to 2 s: one step.
  L3  a rate stretch out and back to the clip's own end: the rate bit for bit, no step; one past
      the slowest rate holds the last that fitted.
  L5  a point added to a straight Hue vs Sat curve, dragged off the line, along it and off again:
      still in hand all the way, and stored. One that Esc drops while held stays dropped,
      and one deleted while held is not stored.
  L6  a cut a tick off the frame grid at 7 fps: both its edges trimmed and brought back, the cut
      rolled and brought back, the clip stretched out and back: as it was, no step.
  L4  Fade in's slider dragged up from 0 and back past its left end: 0, no step.

Exit: a plain run 0 iff every row passed. A `--mutant` run exits 1 when every row it names failed
(caught), 0 when one passed (survived), 2 when the control could not be performed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import proof_defaults
import swift_build

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tools/proof/work/input-fixes"
PROBE = "input-fixes-probe"
ROWS = "P1 P2 P3 P4 P5 C1 C2 C3 C4 C5 C6 T1 E1 E2 E3 E4 E5 E6 L1 L2 L3 L4 L5 L6".split()
SEC = 600_000
BUILD_WALL = 500
RUN_WALL = 150

# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "damaged-file-written-over": (["P1", "P5"], [
        ("ExportPresetsStore.swift", "        guard Self.isDamaged else { return (try?",
         "        guard false else { return (try?")]),
    "nameless-record-dropped": (["P5"], [
        ("ExportPresetsStore.swift", "return decoded().map { !$0.allSatisfy(isNamed) } ?? true",
         "return decoded() == nil")]),
    "written-though-not-moved": (["P2"], [
        ("ExportPresetsStore.swift",
         "            (try? FileManager.default.moveItem(at: url, to: aside)) != nil\n"
         "        else { return false }\n",
         "            (try? FileManager.default.moveItem(at: url, to: aside)) != nil\n"
         "        else { return (try? data.write(to: url)) != nil }\n")]),
    "damaged-copy-written-over": (["P1"], [
        ("ExportPresetsStore.swift",
         "        while FileManager.default.fileExists(atPath: candidate.path) {",
         "        try? FileManager.default.removeItem(at: candidate)\n"
         "        while FileManager.default.fileExists(atPath: candidate.path) {")]),
    "delete-writes-a-damaged-file": (["P3"], [
        ("ExportSheetPresets.swift",
         "        guard !ExportPresetsStore.isDamaged else { return false }\n", "")]),
    "silences-read-once": (["C1", "C2"], [
        ("SilenceSheetController.swift",
         "    @objc private func projectChanged(_ note: Notification) {\n        reread()\n",
         "    @objc private func projectChanged(_ note: Notification) {\n")]),
    "silences-wash-comes-back": (["C3"], [
        ("SilenceSheetController.swift", "        guard !finished else { return }\n", "")]),
    "fillers-read-once": (["C4"], [
        ("FillerSheetController.swift",
         "    @objc private func projectChanged(_ note: Notification) {\n        guard !tornDown else { return }\n        reread()\n", "    @objc private func projectChanged(_ note: Notification) {\n        guard !tornDown else { return }\n")]),
    "fillers-widen-to-everything": (["C5"], [
        ("FillerSheetController.swift", "clips: chosen, everything: chosen == nil)", "clips: nil)")]),
    "running-row-dropped": (["C5"], [
        ("FillerSheetController+Transcribe.swift", ".union(runningMedia.map { [$0] } ?? [])", "")]),
    "hours-unbounded": (["T1"], [
        ("CaptionImporter.swift",
         "guard let value = wholeNumber(part), value <= longestTime else { return nil }",
         "guard let value = wholeNumber(part) else { return nil }"),
        ("CaptionImporter.swift",
         "            seconds = seconds * 60 + value\n            guard seconds <= longestTime else { return nil }\n",
         "            seconds = seconds * 60 + value\n")]),
    "limit-is-short": (["T1"], [
        ("CaptionImporter.swift", "guard whole <= longestTime else", "guard whole < longestTime else")]),
    "timecode-keeps-typing": (["E1"], [
        ("InspectorLabels.swift",
         "        stringValue = formatted\n        window?.makeFirstResponder(window?.contentView)\n",
         "        window?.makeFirstResponder(window?.contentView)\n")]),
    "name-keeps-typing": (["E2", "E3"], [
        ("InspectorNameField.swift",
         "        stringValue = read()\n        window?.makeFirstResponder(window?.contentView)\n",
         "        window?.makeFirstResponder(window?.contentView)\n")]),
    "name-written-back": (["E4"], [
        ("InspectorNameField.swift", "if restates || (value != read() && !untouched) {",
         "if value != read() {")]),
    "content-keeps-typing": (["E5"], [
        ("InspectorLabels.swift", "        case .escape: onEscape?()\n",
         "        case .escape: super.keyDown(with: event)\n")]),
    "content-written-back": (["E6"], [
        ("InspectorLabels.swift", "        let untouched = value == focusText\n",
         "        let untouched = false\n")]),
    "identity-swallowed": (["L1", "L2", "L4"], [
        ("ProjectDocument.swift", "        case .identity where project !== base &&",
         "        case .identity where false && project !== base &&")]),
    "stretch-lets-go-at-the-limit": (["L3"], [
        ("ReelOps.swift", "        guard name == \"rate_stretch\", let id =",
         "        guard false, let id =")]),
    "curve-point-let-go": (["L5"], [
        ("CurveEditorView.swift", "        if let dragged, state.selected != nil { return dragged.list }\n", ""),
        ("CurveEditorView.swift", "        guard dragged == nil else { return needsDisplay = true }\n", "")]),
    "edge-put-on-the-grid": (["L6"], [
        ("TimelineSessions.swift", "            ? (own, resolved.guide) : resolved\n",
         "            ? resolved : resolved\n")]),
    "hidden-sheet-stays-dead": (["C6"], [
        ("SilenceSheetController.swift", "        finished = false\n        reread()\n", "")]),
    "hide-stops-a-paid-run": (["C6"], [
        ("FillerSheetController.swift",
         "            if !open || self.view.window?.sheetParent == nil { token.cancel() }\n",
         "            _ = open\n            token.cancel()\n")]),
    "dropped-point-comes-back": (["L5"], [
        ("CurveEditorView.swift", "        if state.selected != nil, domain.isIdentity(gesture.list)",
         "        if domain.isIdentity(gesture.list)")]),
    "stretch-holds-at-its-start": (["L3"], [
        ("ReelOps.swift", "        return end != clip.end\n            && ",
         "        return end != clip.end - 1\n            || ")]),
}


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/input_fixes_probe.swift", entry)
    swift = sorted(str(p) for p in sources.glob("*.swift") if p.name != "main.swift")
    if len(swift) < 100:
        return None, "app source set incomplete"
    try:
        swift_build.build(sources=swift + [entry], output=here / PROBE,
                          defines=["FRAMEJOB_DEV_TOOLS"], timeout=BUILD_WALL)
    except swift_build.SwiftBuildFailed as error:
        return None, str(error)[:600]
    # `SileroVAD` finds its model beside a binary that is in no app bundle.
    shutil.copytree(ROOT / "app/Resources/Models", here / "Models", dirs_exist_ok=True)
    return here / PROBE, None


def mutate(sources, name, dest):
    """A copy of `sources` with the mutant's edits; the reason when a `before` is not there once."""
    shutil.copytree(sources, dest)
    for file, before, after in MUTANTS[name][1]:
        path = dest / file
        text = path.read_text() if path.exists() else ""
        if text.count(before) != 1:
            return f"{file}: `{before}` found {text.count(before)} times"
        path.write_text(text.replace(before, after))
    return None


def sound():
    """10 s: a tone, silence from 3 to 5 s, the tone again."""
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / "tone.wav"
    if not path.exists():
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
             "sine=frequency=440:duration=10:sample_rate=48000",
             "-af", "volume=0:enable='between(t,3,5)'", str(path)], check=True)
    return path


def run(binary, here, rows):
    """({row: what the probe printed}, why not or None), the rows run in up to four processes."""
    tone = sound()

    def part(given):
        folder = here / f"run-{given[0]}"
        home = folder / "home"
        home.mkdir(parents=True, exist_ok=True)
        try:
            done = subprocess.run([str(binary), str(folder), str(tone), ",".join(given)],
                                  env={**os.environ, "CFFIXED_USER_HOME": str(home)},
                                  capture_output=True, text=True, timeout=RUN_WALL)
        except subprocess.TimeoutExpired:
            return [], f"no answer within {RUN_WALL} s"
        why = None if done.returncode == 0 else f"exit {done.returncode}: {done.stderr[-300:]}"
        return [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")], why

    parts = [p for p in ([r for r in rows if r[0] == "P"],
                         [r for r in rows if r[0] == "C"][0::2],
                         [r for r in rows if r[0] == "C"][1::2],
                         [r for r in rows if r[0] in "TEL"]) if p]
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(part, parts))
    left = proof_defaults.remove_domain(PROBE)
    if left:
        print(f"  the probe's defaults domain: {left}")
    found = {line["row"]: line for lines, _ in answers for line in lines}
    return found, "; ".join(why for _, why in answers if why) or None


def near(got, want):
    """Lists of [seconds, …], each within 0.2 s: the sheet keeps 0.1 s at a cut's ends, on frames."""
    return len(got) == len(want) and all(
        len(a) == len(b) and all(abs(x - y) <= 0.2 for x, y in zip(a, b))
        for a, b in zip(got, want))


def escaped(before, then, step):
    return lambda x: (x["before"] == before[0] and x["away"] and x["shown"] == before[0]
                      and x["kept"] == before[1] and x["undo"] == "" and x["then"] == then
                      and x["then_undo"] == step)


def theirs(x):
    return x["held"] and x["value"] == x["shown"] == "Theirs" and x["undo"] == "Other"


BIG = "999999999999999999"
TIMES = {
    "00:00:01,000": SEC, "277:46:40,000": 1_000_000 * SEC, "277:46:41,000": "none",
    "1000000": 1_000_000 * SEC, "1000001": "none", "9999999:00:00,000": "none",
    f"{BIG}:00:00,000": "none", f"00:{BIG}:00,000": "none", f"00:00:{BIG},000": "none",
    f"{BIG}:{BIG}:{BIG}": "none", f"{BIG}:00": "none", "00:1000001:00": "none",
    "1:2:3.5": int(3723.5 * SEC),
}
JUDGES = {
    "P1": lambda x: x["before"] == [] and "ExportPresets.damaged.json" in x["note"] and x["saved"]
    and x["kept"] and x["now"] == ["New"] and x["again"] and x["first_still"]
    and x["files"] == ["ExportPresets.damaged-2.json", "ExportPresets.damaged.json",
                       "ExportPresets.json"] and x["after"] == ["Third"],
    "P2": lambda x: not x["saved"] and x["kept"] and x["files"] == ["ExportPresets.json"],
    "P3": lambda x: not x["deleted"] and x["kept"] and x["files"] == ["ExportPresets.json"]
    and x["popup"] == ["Web"],
    "P4": lambda x: x["saved"] == [True, True] and x["note"] == "" and x["deleted"]
    and x["after"] == ["Master"] and x["files"] == ["ExportPresets.json"],
    "C1": lambda x: near(x["opened"], [[3, 5]]) and near(x["moved"], [[2, 4]])
    and x["opened_cuts"].startswith("1 cut") and x["moved_cuts"].startswith("1 cut")
    and x["pressed"] and near(x["left"], [[0, 1, 3], [2, 5, 10]]) and x["undo"] == "Remove Silences"
    and x["wash_after"] == [],
    "C2": lambda x: near(x["opened"], [[2, 4]]) and near(x["undone"], [[3, 5]])
    and x["nested"] == [] and x["nested_cuts"] == "No cuts" and x["off"]
    and near(x["inside"], [[3, 5]]) and x["pressed"] and near(x["left"], [[0, 0, 3], [3, 5, 10]])
    and x["top"] == 1,
    "C3": lambda x: near(x["opened"], [[3, 5]]) and x["pressed"] and x["cleared"] and x["wash_after"] == []
    and x["clips"] == 1,
    "C4": lambda x: near(x["opened"], [[6, 6.5]]) and near(x["moved"], [[4, 4.5]]) and x["pressed"]
    and near(x["left"], [[0, 0, 2], [2, 4, 6], [4, 6.5, 10]]) and x["undo"] == "Remove Filler Words"
    and x["wash_after"] == [],
    "P5": lambda x: x["before"] == ["Web"] and x["noted"] and x["saved"] and x["kept"]
    and x["after"] == ["Web", "New"],
    "C5": lambda x: near(x["opened"], [[26, 26.5]]) and x["gone"] == [] and x["gone_cuts"] == "No cuts"
    and not x["pressed"] and near(x["both"], [[6, 6.5], [26, 26.5]]) and x["still"] == x["both"]
    and x["rows"] == ["Stop"] and x["rows_after"] == 0,
    "L5": lambda x: [270, 1] in x["added"] and [270, 1.5] in x["bent"] and len(x["on"]) == 3
    and x["on_straight"] and x["again"] == x["bent"] and x["stored"] and x["undo"] == "Curves"
    and [x["held"], x["dropped"], x["after"]] == [3, 2, 2]
    and x["deleted"] == [2, 0],
    "C6": lambda x: x["hidden"] == [] and x["meanwhile"] == [] and near(x["back"], [[4, 6]])
    and x["going"] and near(x["fillers"], [[6, 6.5]]) and x["carried"] and x["stopped"],
    "L6": lambda x: x["off"] and x["trimmed"] == x["started"] == x["rolled"] == x["undo"] == ""
    and x["step"] == "Roll" and x["stays"] and x["same"],
    "T1": lambda x: x["read"] == TIMES and x["cues"] == ["World"] and len(x["problems"]) == 1
    and x["problems"][0].endswith("is not a HH:MM:SS,mmm time"),
    "E1": escaped(("00:00:02:00", str(2 * SEC)), str(3 * SEC), "Trim Start"),
    "E2": escaped(("Mark", "Mark"), "Zed", "Rename Marker"),
    "E3": lambda x: x["away"] and x["shown"] == x["before"] and x["kept"] == "" and x["undo"] == ""
    and x["then"] == "Zed" and x["then_undo"] == "Rename Clip",
    "E4": theirs,
    "E5": lambda x: escaped(("Title", "Title"), "Zed", x["then_undo"])(x) and x["then_undo"],
    "E6": theirs,
    "L1": lambda x: x["away"] == 120 and x["back"] == 0 and x["same"] and x["undo"] == ""
    and x["on"] == -40 and x["step"] == "Move" and x["undone"] == 0 and not x["dirty"]
    and x["still"] == 333.33333 and x["moved"] == 334.333
    and x["turns"] == [-180, 270, 12.3456],
    "L2": lambda x: x["seen"] == [[5 * SEC, 15 * SEC], [2 * SEC, 12 * SEC]] and x["undo"] == ""
    and x["step"] == "Move Clips" and x["start"] == 4 * SEC,
    "L3": lambda x: x["seen"][0][1] == x["end"] + 3 * SEC and x["seen"][1][1] == x["end"]
    and x["same"] and x["undo"] == "" and x["held"][1][1] == x["held"][0][1] == x["now"]
    == x["end"] + 4 * SEC and x["step"] == "Rate Stretch",
    "L4": lambda x: x["away"] > SEC and x["back"] == 0 and x["undo"] == "",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, default=ROOT / "app/Sources")
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    rows = [r for r in ROWS if not args.only or r in args.only.split(",")]
    here = WORK / (args.mutant or "plain")
    shutil.rmtree(here, ignore_errors=True)
    here.mkdir(parents=True)
    sources, why = args.sources, None
    if args.mutant:
        rows = MUTANTS[args.mutant][0]
        why = mutate(args.sources, args.mutant, here / "Sources")
        sources = here / "Sources"
    binary, built = (None, why) if why else build(sources, here)
    if binary is None:
        print(f"the probe was not built: {built}")
        return 2 if args.mutant else 1
    found, stopped = run(binary, here, rows)
    if stopped:
        print(f"  the probe stopped: {stopped}")
    passed = []
    for name in rows:
        x = found.get(name)
        ok = bool(x and "failed" not in x and JUDGES[name](x))
        passed += [name] if ok else []
        detail = {k: v for k, v in (x or {"failed": "no such row"}).items() if k != "row"}
        print(f"{name} {'pass' if ok else 'fail'} — {json.dumps(detail, ensure_ascii=False)}")
    print(f"scores: {len(passed)}/{len(rows)}")
    if args.mutant:
        # The caption mutant's row ends with the process: an overflow stops it, as it stopped the app.
        crashed = args.mutant == "hours-unbounded" and stopped and "T1" not in found
        if not crashed and any(name not in found or "failed" in found[name] for name in rows):
            print(f"mutant {args.mutant}: the control could not be performed")
            return 2
        print(f"MUTANT {args.mutant} {'SURVIVED: ' + ', '.join(passed) if passed else 'CAUGHT'}")
        return 0 if passed else 1
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
