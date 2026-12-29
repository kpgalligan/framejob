#!/usr/bin/env python3
"""A number field writes only what was typed in it (spec §11 #746, #728, #729).

    python3 tools/proof/number_fields_proof.py [--sources DIR] [--only R1,S1,…] [--mutant NAME]

`number_fields_probe.swift` is built over `--sources` (this tree's `app/Sources`) with
`swift_build.py` and run in four parts at the same time. It drives the real inspector and the
real sheets, typing through the window's field editor a character at a time. The clip is a 10 s
film at 2 s in a 30 fps project. Prints `<ID> pass|fail — <detail>` per row, then `scores: N/M`.
No app, no media file, no network; the probe's defaults domain is removed after it.

The inspector. R1–R5 on a clip fitted to 30 s, ×0.3333…, whose Rate reads 0.33×:
  R1  Rate clicked and left: speed and length bit for bit as before, no undo step.
  R2  the same with Return.
  R3  CONTROL: 0.5 typed: ×0.5, 20 s, "Set Speed".
  R4  CONTROL: 0.33 typed, then 0.3 before leaving: ×0.3.
  R5  CONTROL: three visits — nothing typed, 0.25, 0.33: ×0.33, so an old visit's text counts for
      nothing.
  R6  Position X clicked, the clip moved to 240 by another edit, the field left: x is still 240.
  R7  In clicked, the clip (trimmed to 3 s) moved to 4 s, the field left: it still starts at 4 s
      and is as long, and In reads 4 s.
  R8  CONTROL: 3 typed in In: trimmed to 3 s, and the field reads the timecode.
The Speed sheet on a clip fitted to 7 s, ×1.428571…, which it shows as 1.429:
  S1  Apply at once: no undo step, the rate and length bit for bit.
  S2  the field left first: the same.
  S3  Preserve pitch unticked: pitch off, the rate and length bit for bit.
  S4  CONTROL: 1.25 typed: ×1.25, 8 s.
  S5  2000 typed and the field left: it reads 1,000. Emptied, or holding abc, it cannot be left,
      and Apply with abc in it does nothing.
  S6  2000 typed and Apply pressed: the sheet asks about the sound and stays, its field reading
      1,000, nothing applied yet.
  S7  0.5x typed: ×0.5. S8 1.23456 typed: ×1.235, as the field shows it.
Retime Range and Speed Ramp, each character read back:
  T1  CONTROL: 0.5 typed in Retime Range: the pieces play at ×0.5.
  L1  the same in a process whose language writes 0,5 (`-AppleLocale de_DE`): the same.
  U1  0.5 in Speed Ramp: the text is 0, 0., 0.5, and Apply makes a dip to ×0.5.
  U2  .25: ., .2, .25, a dip to ×0.25.
  U3  1.5 in a burst: 1, 1., 1.5, a burst to ×1.5.
What a field reads, each text typed and the field left, "refused" when it cannot be (`READ`):
  N1  the Speed sheet's Rate; L2 the same where the language writes 0,5, and
      L3 where it writes thousands with a space (`fr_FR`), so 1.500 is refused and 1.5 is not. A point or a comma is the
      decimal mark; "1,500", which could be either, is refused, and "1,000" is ×1000 where the
      field writes it so. Its own unit may be typed (2x), another may not (50%, 2s).
  N2  Switch by Speaker's Cut, in seconds; N3 Follow Subject's Zoom, in whole percent; N4 Remove
      Silences' first field, which holds a number out of range too.
A number past the top of the range, another control changed twice, the field left, the control
changed twice again: the field keeps the typed text while it is typed in, then reads the TOP:
  P1 Switch by Speaker 45 → 30 · P2 Follow Subject 900 → 400 · P3 Make Vertical Version 900 → 400
  P4 Auto Zoom 9 → 4 · P5 Speed Up Typing 50 → 8 (their popups are none, so nothing is changed).
  P6  Follow Subject, Center, 900 typed, a popup changed twice, Follow pressed: scale 4.
The sheets that hold it:
  H1  Remove Silences 45: the field will not be left, still reads 45 after a popup was changed
      twice, and will not be left again; 1.25 is taken.
  H2  Export's Custom width 90000: the same, resolved at 8192 meanwhile; 1,920 cannot be left
      and resolves at the width before; 1000 resolves; emptied,
      nothing resolves and the readout says to type a size.
  H3  Export's Custom loudness −99: the same, −70 meanwhile; −17.5 is taken, and still
      stands while abc is typed over it.

Exit: a plain run 0 iff every row passed. A `--mutant` run exits 1 when every row it names failed
(caught), 0 when one passed (survived), 2 when the control could not be performed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys

import proof_defaults
import swift_build

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tools/proof/work/number-fields"
PROBE = "number-fields-probe"
ROWS = ("R1 R2 R3 R4 R5 R6 R7 R8 S1 S2 S3 S4 S5 S6 S7 S8 T1 L1 N1 L2 L3 N2 N3 N4 U1 U2 U3 P1 P2 P3 P4 P5 P6 H1 H2 H3").split()
SEC = 600_000
BUILD_WALL = 500
RUN_WALL = 150

# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "inspector-text-written-back": (["R1", "R2", "R6"], [
        ("OptionFieldControl.swift",
         "guard !untouched || restates, let value = parsedValue(field.stringValue) else { return }",
         "guard let value = parsedValue(field.stringValue) else { return }")]),
    "timecode-text-written-back": (["R7"], [
        ("InspectorLabels.swift",
         "let untouched = stringValue == focusText",
         "let untouched = stringValue == focusText && false")]),
    "sheet-reads-its-rounded-text": (["S1", "S2", "S3"], [
        ("SheetNumberField.swift",
         "let number = text == shown ? exact : typed(text) ?? exact",
         "let number = typed(text) ?? exact")]),
    "unreadable-text-let-go": (["S5"], [
        ("SheetNumberField.swift", "            taken = false\n", "            taken = true\n")]),
    "unit-refused": (["S7", "N1"], [
        ("SheetNumberField.swift", "for unit in units {", "for unit in units.prefix(0) {")]),
    "any-percent": (["N1", "N3"], [
        ("SheetNumberField.swift", "for unit in units {", "for unit in units + [\"%\", \"x\"] {")]),
    "other-mark-refused": (["L1", "N1", "L2"], [
        ("SheetNumberField.swift",
         "return Double(text.replacingOccurrences(of: \",\", with: \".\"))", "return nil")]),
    "ambiguous-read-as-decimal": (["L3"], [
        ("SheetNumberField.swift", "fraction.count != 3 || ", "true || ")]),
    "thousands-past-the-range": (["N1", "L2"], [
        ("SheetNumberField.swift", "return range.contains(native) ? native : nil",
         "return native")]),
    "fraction-dropped": (["N3"], [
        ("SheetNumberField.swift", "return number.rounded() == number ? number : nil",
         "return number.rounded()")]),
    "every-decimal-kept": (["S8"], [
        ("SheetNumberField.swift",
         "return numbers.string(from: NSNumber(value: number))",
         "return Optional(\"\\(number)\")")]),
    "export-never-settles": (["H3"], [
        ("ExportSheetController.swift",
         "        (obj.object as? SheetNumberField)?.settle()\n", "")]),
    "sheet-number-unbounded": (["S5", "P1", "P2", "P3", "P4", "P5", "P6"], [
        ("SheetNumberField.swift",
         "return min(max(number, range.lowerBound), range.upperBound)",
         "return number")]),
    "held-number-let-go": (["H1", "H2", "H3"], [
        ("SheetNumberField.swift", "taken = !holds || range", "taken = true || range")]),
    "apply-leaves-the-text": (["S6"], [
        ("SpeedSheetController.swift",
         "        guard endSheetFieldEditing() else { return }\n", "")]),
    "the-old-field": (["U1", "U2", "U3", "P1", "P2", "P3", "H1", "H2", "H3"], [
        ("SheetNumberField.swift", "        self.delegate = delegate\n",
         "        self.delegate = delegate\n        let old = NumberFormatter()\n"
         "        old.numberStyle = .decimal\n        old.maximumFractionDigits = decimals\n"
         "        old.minimum = NSNumber(value: range.lowerBound)\n"
         "        old.maximum = NSNumber(value: range.upperBound)\n        formatter = old\n"),
        ("SheetNumberField.swift",
         "private var text: String { currentEditor()?.string ?? stringValue }",
         "private var text: String { \"\\(doubleValue)\" }")]),
}


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(ROOT / "tools/proof/number_fields_probe.swift", entry)
    swift = sorted(str(p) for p in sources.glob("*.swift") if p.name != "main.swift")
    if len(swift) < 100:
        return None, "app source set incomplete"
    try:
        swift_build.build(sources=swift + [entry], output=here / PROBE,
                          defines=["FRAMEJOB_DEV_TOOLS"], timeout=BUILD_WALL)
    except swift_build.SwiftBuildFailed as error:
        return None, str(error)[:600]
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


def run(binary, here, rows):
    """({row: what the probe printed}, why not or None), the rows run in up to four processes."""
    def half(given):
        folder = here / f"run-{given[0]}"
        folder.mkdir(parents=True, exist_ok=True)
        try:
            done = subprocess.run([str(binary), str(folder), ",".join(given),
                                   *(["-AppleLocale", LANGUAGES[given[0]]]
                                     if given[0] in LANGUAGES else [])],
                                  capture_output=True, text=True, timeout=RUN_WALL)
        except subprocess.TimeoutExpired:
            return [], f"no answer within {RUN_WALL} s"
        why = None if done.returncode == 0 else f"exit {done.returncode}: {done.stderr[-300:]}"
        return [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")], why

    here_rows = [r for r in rows if r[0] != "L"]
    halves = [h for h in (here_rows[0::2], here_rows[1::2], [r for r in rows if r in ("L1", "L2")],
                          [r for r in rows if r == "L3"]) if h]
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(half, halves))
    left = proof_defaults.remove_domain(PROBE)
    if left:
        print(f"  the probe's defaults domain: {left}")
    found = {line["row"]: line for lines, _ in answers for line in lines}
    return found, "; ".join(why for _, why in answers if why) or None


def exact(x):
    return x["speed"] == x["before_speed"] and x["duration"] == x["before_duration"]


def pulled(typed, top):
    return lambda x: (x["flipped"] and x["left"] and x["kept"] == typed
                      and x["after"] == top and x["again"] == top)


NO = "refused"
LANGUAGES = {"L1": "de_DE", "L2": "de_DE", "L3": "fr_FR"}
NEITHER = {t: NO for t in ("1,234", "1.500", "1,500", "50%", "2s", "0x10", "1.2.3", "2-3", "+", "")}
READ = {
    "N1": {**NEITHER, "0.5": "0.5", "0,5": "0.5", "0.333": "0.333", "0,333": "0.333", ".5": "0.5",
           "1.234": "1.234", "1.500": "1.5", "1,000": "1,000", "1.000": "1", "2x": "2", "×2": "2",
           "3 X": "3", " 4 ": "4"},
    "L2": {**NEITHER, "0.5": "0,5", "0,5": "0,5", "0.333": "0,333", "0,333": "0,333", ".5": "0,5",
           "1.234": NO, "1,234": "1,234", "1,500": "1,5", "1,000": "1", "1.000": "1.000",
           "2x": "2", "×2": "2", "3 X": "3", " 4 ": "4"},
    "L3": {**NEITHER, "0.5": "0,5", "0,5": "0,5", "0.333": "0,333", "0,333": "0,333", ".5": "0,5",
           "1.234": NO, "1,234": "1,234", "1,500": "1,5", "1,000": "1", "1.000": NO,
           "2x": "2", "×2": "2", "3 X": "3", " 4 ": "4"},
    "N2": {"0.3 s": "0.3", "300ms": NO, "1min": NO},
    "N3": {"150%": "150", "150.5": NO, "2x": NO, "200 %": "200"},
    "N4": {"0.7 s": "0.7", "0,8": "0.8", "45": NO, "0.01": NO, "1,500": NO, "0.9 seconds": "0.9"},
}
JUDGES = {
    "R1": lambda x: x["focused"] == "0.33" and exact(x) and x["undo"] == "",
    "R2": lambda x: x["focused"] == "0.33" and exact(x) and x["undo"] == "",
    "R3": lambda x: x["speed"] == 0.5 and x["duration"] == 20 * SEC and x["undo"] == "Set Speed",
    "R4": lambda x: x["speed"] == 0.3 and x["undo"] == "Set Speed",
    "R5": lambda x: x["speed"] == 0.33 and x["undo"] == "Set Speed",
    "R6": lambda x: x["held"] and x["x"] == 240 and x["undo"] == "Drag" and x["after"] == "240 px",
    "R7": lambda x: x["start"] == 4 * SEC and x["duration"] == 9 * SEC and x["undo"] == "Drag"
    and x["after"] == "00:00:04:00",
    "R8": lambda x: x["start"] == 3 * SEC and x["duration"] == 9 * SEC
    and x["undo"] == "Trim Start" and x["after"] == "00:00:03:00",
    "S1": lambda x: x["shown"] == "1.429" and x["pressed"] and exact(x) and x["undo"] == "",
    "S2": lambda x: x["left"] and x["pressed"] and exact(x) and x["undo"] == "",
    "S3": lambda x: x["ticked"] and x["pressed"] and exact(x) and not x["keep_pitch"]
    and x["undo"] == "Set Speed",
    "S4": lambda x: x["typed"] == ["1", "1.", "1.2", "1.25"] and x["speed"] == 1.25
    and x["duration"] == 8 * SEC,
    "S5": lambda x: x["left"] and x["text"] == "1,000" and not x["left_blank"]
    and not x["left_words"] and x["text_after"] == "abc" and exact(x) and x["undo"] == "",
    "S6": lambda x: x["pressed"] and x["text_after"] == "1,000" and exact(x) and x["undo"] == "",
    "S7": lambda x: x["speed"] == 0.5 and x["undo"] == "Set Speed",
    "S8": lambda x: x["speed"] == 1.235 and x["undo"] == "Set Speed",
    "L1": lambda x: x["decimal"] == "," and x["typed"] == ["0", "0.", "0.5"] and x["speeds"]
    and all(s == 0.5 for s in x["speeds"]) and x["undo"] == "Retime Range",
    **{name: (lambda want: lambda x: x["read"] == want)(want) for name, want in READ.items()},
    "T1": lambda x: x["typed"] == ["0", "0.", "0.5"] and x["speeds"]
    and all(s == 0.5 for s in x["speeds"]) and x["undo"] == "Retime Range",
    "U1": lambda x: x["typed"] == ["0", "0.", "0.5"] and x["end"] == 0.5
    and x["undo"] == "Speed Dip",
    "U2": lambda x: x["typed"] == [".", ".2", ".25"] and x["end"] == 0.25
    and x["undo"] == "Speed Dip",
    "U3": lambda x: x["typed"] == ["1", "1.", "1.5"] and x["end"] == 1.5
    and x["undo"] == "Speed Burst",
    "P1": pulled("45", "30"), "P2": pulled("900", "400"), "P3": pulled("900", "400"),
    "P4": pulled("9", "4"), "P5": pulled("50", "8"),
    "P6": lambda x: x["pressed"] and x["scale"] == 4 and x["undo"] == "Follow Subject",
    "H1": lambda x: x["flipped"] and not x["left"] and not x["left_again"] and x["kept"] == "45"
    and x["left_good"] and x["after"] == "1.25",
    "H2": lambda x: not x["left"] and not x["left_again"] and x["kept"] == "90000"
    and x["held"] == [8192, 1080] and x["unread"] == [1920, 1080]
    and not x["left_unread"] and x["left_good"] and x["typed"] == [1000, 1080]
    and x["blank"] == [] and x["said"].startswith("Type a width and a height"),
    "H3": lambda x: not x["left"] and x["kept"] == "-99" and x["held"] == -70 and x["left_good"]
    and x["typed"] == -17.5 and x["words"] == -17.5 and not x["left_words"],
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
        ok = False
        if x and "failed" not in x:
            ok = bool(JUDGES[name](x))
        passed += [name] if ok else []
        detail = {k: v for k, v in (x or {"failed": "no such row"}).items() if k not in ("row", "readout")}
        print(f"{name} {'pass' if ok else 'fail'} — {json.dumps(detail, ensure_ascii=False)}")
    print(f"scores: {len(passed)}/{len(rows)}")
    if args.mutant:
        if any(name not in found or "failed" in found[name] for name in rows):
            print(f"mutant {args.mutant}: the control could not be performed")
            return 2
        print(f"MUTANT {args.mutant} {'SURVIVED: ' + ', '.join(passed) if passed else 'CAUGHT'}")
        return 0 if passed else 1
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
