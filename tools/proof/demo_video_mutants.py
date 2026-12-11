#!/usr/bin/env python3
"""The feature-video pipeline's mutants (road map "feature-videos" FV3a, FV3b, FV3i and FV3j, spec
§11 FV-37, FV-38, FV-42, FV-52…FV-57, FV-59, FV-61, FV-64): each breaks one decision of FV3a, FV3b,
FV3i or FV3j in a mirror of the tree, and `tools/demo-video/selftest.py` run there must fail exactly
that mutant's rows. FV3i's nine: a bare key's keycap, a crowded automatic keycap chip kept,
`"chip": False` taken off a key step, "Rec. 709" split, a show's clip trimmed at its end, a movie
given no slack, a caption checked in a zoomed beat, and at any time, and a scope plot's gutter
forgotten. FV3j's seven: an open panel's `$MEDIA` name taken unlisted, a `cancel` taken in a story,
the system panels never read, a root under the home taken, a nested media path not checked, the
lent keys taken inside the shown folder, and a `scroll` step's target checked.

    python3 tools/proof/demo_video_mutants.py --mutant NAME   # one mutant
    python3 tools/proof/demo_video_mutants.py --all           # all twenty-eight

A mirror is `tools/proof/work/demo-video-mutants/<name>/`, made fresh for each mutant: a copy of
`tools/demo-video` (no `__pycache__`) at `tools/demo-video`, and `tools/proof`, `app` and
`designs` linked to the tree's (the selftest reads `CloudEstimate.swift`, the wordmark JSON and
imports `tools/proof`'s modules). The anchor must occur exactly once in the mirror's file. The
failed rows are read from the selftest's last line (`FAILED [...]`). No app, no ffmpeg, no
network; the tree is never edited. Exit 0 only when every mutant run fails exactly its rows.
"""

import argparse
import ast
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "tools" / "proof" / "work" / "demo-video-mutants"
LINKED = ("tools/proof", "app", "designs")

# name: (file, anchor, replacement, [the selftest rows it must fail]); files repo-relative.
MUTANTS = {
    # FV-38 (a): a step's chip searched past its own step's window.
    "chip-next-press": (
        "tools/demo-video/cues.py",
        'inside = [e for e in run_log if entry["t"] <= e["t"] < end]',
        'inside = [e for e in run_log if entry["t"] <= e["t"]]',
        ["S14", "S14 beat-end"]),
    # FV-42 (a): a beat's last step's chip searched on to the next beat's first step.
    "chip-past-beat": (
        "tools/demo-video/cues.py",
        "end = min(min(later), beat_end) if later else beat_end",
        "end = min(later) if later else beat_end",
        ["S14 beat-end"]),
    # FV-42 (c): the older Exports copy removed before the new one is whole.
    "keep-exports-in-place": (
        "tools/demo-video/record.py",
        "    shutil.rmtree(fresh, ignore_errors=True)\n    try:\n",
        "    shutil.rmtree(kept, ignore_errors=True)\n    try:\n",
        ["S16 keep-failed"]),
    # FV-42 (b): ffmpeg over a GIF with no timeout.
    "playable-unbounded": (
        "tools/demo-video/assemble.py",
        "timeout=bound)",
        "timeout=None)",
        ["S20 bound"]),
    # FV-37: a show's stray key taken.
    "show-outside": (
        "tools/demo-video/cues.py",
        "stray = sorted(set(show) - SHOW_KEYS)",
        "stray = []",
        ["S15 keys"]),
    # FV-37: a show of a file no panel saved by then taken.
    "show-unsaved": (
        "tools/demo-video/cues.py",
        "    if file not in saved:\n",
        "    if False:\n",
        ["S15 unsaved"]),
    # FV-37: a listed file the kept folder lacks answered anyway.
    "show-missing": (
        "tools/demo-video/cues.py",
        "    if not path.is_file():\n",
        "    if False:\n",
        ["S16 absent"]),
    # FV-37: a show over a beat's last step answered anyway.
    "show-no-room": (
        "tools/demo-video/cues.py",
        "    if steps and steps[-1] > start:\n",
        "    if False:\n",
        ["S16 no-room"]),
    # FV-37: `--plan` and the recorded length without the show's hold.
    "show-untimed": (
        "tools/demo-video/cues.py",
        "    return now + show_hold(beat)\n",
        "    return now\n",
        ["S17 seconds"]),
    # FV-37: the take not holding a beat for its show.
    "show-unheld": (
        "tools/demo-video/cues.py",
        "return max(start + floor, done + show_hold(beat))",
        "return max(start + floor, done)",
        ["S17 end"]),
    # FV-38 (c): an app beat's line never warned of.
    "slash-unwarned": (
        "tools/demo-video/cues.py",
        """lines += [(f"beat {b.get('name')!r}", b.get("say")) for b in beats]""",
        "lines += []",
        ["S18"]),
    # FV-38 (b): the card's detail column back at a fixed 300.
    "card-column-fixed": (
        "tools/demo-video/graphics/fj-card.js",
        "x: x0 + pad + column,",
        "x: x0 + pad + 300 * u,",
        ["S19"]),
    # FV-52: a bare key (and opt with a letter) given a keycap.
    "keycap-bare-keys": (
        "tools/demo-video/cues.py",
        "    if not fjcursor.is_shortcut(keys.lower()):\n        return None\n",
        "",
        ["S21 keycap"]),
    # FV-52: an automatic keycap chip kept however close the next chip or show is.
    "auto-chip-crowded": (
        "tools/demo-video/cues.py",
        "if following and min(following) - at < CHIP_FLOOR + CHIP_GAP - 1e-6:",
        "if False:",
        ["S21 crowded"]),
    # FV-52: `"chip": False` taken on a step that is no key step.
    "chip-false-anywhere": (
        "tools/demo-video/cues.py",
        """if step.get("chip") is False and step.get("action") != "key":""",
        "if False:",
        ["S21 refused"]),
    # FV-53: "Rec." before a number ends a sentence again.
    "rec-ends-sentence": (
        "tools/demo-video/voice.py",
        " + _KEEP_NUMBERED + ",
        " + ",
        ["S22"]),
    # FV-54: a clip ending at its show's end trimmed (the "made no change" stop).
    "show-trim-always": (
        "tools/demo-video/cues.py",
        "    if clip_end > show_end + 1e-6:\n",
        "    if clip_end >= show_end - 1e-6:\n",
        ["S23 exact"]),
    # FV-54: a movie a little short of its show refused.
    "show-no-slack": (
        "tools/demo-video/cues.py",
        "clip_end >= show_end - SHOW_SLACK - 1e-6",
        "clip_end >= show_end - 1e-6",
        ["S23 slack"]),
    # FV-55: a press checked in a zoomed beat.
    "cover-zoomed-beat": (
        "tools/demo-video/cues.py",
        """if beat.get("zoom", True) or index in focused:""",
        "if index in focused:",
        ["S24 zoomed"]),
    # FV-55: a press checked against a caption not on screen then.
    "cover-any-time": (
        "tools/demo-video/cues.py",
        "if n in found or not start <= at < end:",
        "if n in found:",
        ["S24 time"]),
    # FV-56: a waveform's plot fractions taken across the gutter.
    "plot-no-gutter": (
        "tools/demo-video/cues.py",
        "return [(SCOPE_GUTTER + x * plot) / body, y]",
        "return [x, y]",
        ["S25"]),
    # FV-59 (c): an open panel's `$MEDIA/<name>` taken whatever the name.
    "media-any-name": (
        "tools/demo-video/cues.py",
        ' or base not in footage:',
        ":",
        ["S26 media"]),
    # FV-59 (c): a `cancel` answer taken in a story.
    "cancel-in-story": (
        "tools/demo-video/cues.py",
        'if step.get("action") == "panel" and step.get("answer") == "cancel":',
        "if False:",
        ["S26 media"]),
    # FV-59 (d): the run log's system file panels never read.
    "system-panels-unread": (
        "tools/demo-video/cues.py",
        'and e.get("file_panel") is True]',
        "and False]",
        ["S27 panels"]),
    # FV-59 (a): a root under the home folder taken.
    "root-under-home": (
        "tools/demo-video/take.py",
        "    if _under(path, home):\n",
        "    if False:\n",
        ["S28 root"]),
    # FV-59 (c): an original's or a cursor file's path not checked.
    "media-outside-nested": (
        "tools/demo-video/record.py",
        "                    walk(nested)\n",
        "                    pass\n",
        ["S29 shown"]),
    # FV-59 (b): the lent keys taken inside the shown folder.
    "keys-under-shown": (
        "tools/demo-video/record.py",
        "    if keys == root or root in keys.parents:\n",
        "    if False:\n",
        ["S29 layout"]),
    # FV-61: a `scroll` step's target resolved by `--check`, which an off-screen one fails.
    "scroll-target-checked": (
        "tools/demo-video/cues.py",
        'if key == "target" and step.get("action") == "scroll":',
        "if False:",
        ["S30 targets"]),
}


def mirror(name):
    """A fresh mirror for `name`: tools/demo-video copied, the rest linked."""
    folder = WORK / name
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "tools").mkdir(parents=True)
    shutil.copytree(ROOT / "tools" / "demo-video", folder / "tools" / "demo-video",
                    ignore=shutil.ignore_patterns("__pycache__"))
    for linked in LINKED:
        (folder / linked).symlink_to(ROOT / linked)
    return folder


def run(name):
    """One mutant: answers (exactly its rows, what to print)."""
    path, anchor, replacement, rows = MUTANTS[name]
    folder = mirror(name)
    target = folder / path
    text = target.read_text()
    count = text.count(anchor)
    if count != 1:
        return False, f"{name}: the anchor occurs {count} times in {path}"
    target.write_text(text.replace(anchor, replacement))
    done = subprocess.run([sys.executable, str(folder / "tools" / "demo-video" / "selftest.py")],
                          capture_output=True, text=True, timeout=300)
    lines = done.stdout.strip().splitlines()
    last = lines[-1] if lines else ""
    found = re.search(r"FAILED (\[.*\])\s*$", last)
    failed = sorted(ast.literal_eval(found.group(1))) if found else []
    if failed == sorted(rows) and done.returncode == 1:
        return True, f"{name}: CAUGHT at {failed}"
    if not failed:
        return False, f"{name}: SURVIVED (exit {done.returncode}: {last or done.stderr[-300:]})"
    return False, f"{name}: failed {failed}, not exactly {sorted(rows)}"


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--mutant", choices=sorted(MUTANTS))
    which.add_argument("--all", action="store_true")
    options = parser.parse_args()
    names = sorted(MUTANTS) if options.all else [options.mutant]
    results = []
    for name in names:
        ok, line = run(name)
        results.append(ok)
        print(f"  {'ok  ' if ok else 'FAIL'} {line}", flush=True)
    print(f"{sum(results)}/{len(results)} mutants caught at exactly their rows")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
