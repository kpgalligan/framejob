#!/usr/bin/env python3
"""A pause after a slowed clip (#835, spec §11 AU-171).

macOS can go on after a pause with a live slowed clip's sound seconds from its
place, beside another audio track. `Playback+SlowResume.swift` notes when a
play has come near such a clip, and the stop that follows makes the player drop
the sound it holds. A probe (`slow_resume_probe.swift`) compiled as `main.swift`
against every other file in `app/Sources` drives the real `Playback`:

  D1  the spans kept: slowed below ×0.98, none at or above it, none with one track
  D2  a build's own: ×0.25 beside ×1 its span, ×0.25 alone and ×2 beside ×1 none
  D3  within 2 s of the span times the rate, both ways, counts as reached
  R1  ×0.25 beside ×1, eight pauses of 0 to 0.9 s: each clears once, winds both
      streams of the live meter back to the playhead and leaves the item its own
      pitch algorithm; the meter never resets, which it would at the slowed track's
      first block had the player gone on from the sound it held (about 1.4 s past);
      no track delivers 3.5 s past the playhead
  R2  a pause while paused and two frame steps clear nothing
  R3  a play that stops 5 s short of the clip clears nothing, and the next one
      is moving within 0.3 s
  R4  a play that starts outside the clip's reach and runs into it, then is
      sought away while playing: the stop clears
  R5  a rebuild's new item is not noted
  R6  a play to the end of the timeline forgets the note and clears nothing
  M1  the meter wound back: no reset, and the loudness and true peak as they were
      (a chunk summed twice is 6 dB up) at ×0.5, ×0.25 and ×0.1, the ×1 clip going
      on or over
  M2  not told, the same restart is a reset; told, a seek made while paused still
      is one, into what the slow track had delivered included, and a seek into
      another track's gap loses none of its next clip
  M3  after a stop at ×2, or one just after a seek, the next play is a jump; two stops with no sound between them resume, and a seek back while
      playing still resets; a late block of the old stream does not; a slowed clip
      at the playhead or after it keeps its first block when nothing of it had come
      since a seek, and is no reset when the sum had run on into it; and with
      nothing measured before the stop both tracks are heard at once

    python3 tools/proof/slow_resume_proof.py
    python3 tools/proof/slow_resume_proof.py --mutants [NAME …]

It plays sound at −60 dBFS and times a play, so run it with nothing heavy beside
it. `--mutants` builds each over its own copy of `app/Sources`, three at a time, and
runs the ones whose row plays nothing as they build; the rest follow one after
another. Each must fail the row it names. Exit 0 when
every row passes, or every mutant is killed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import sys

import playback_audio_proof as base

HERE = os.path.dirname(os.path.abspath(__file__))
base.WORK = os.path.join(HERE, "work", "slow_resume")
base.PROBE_DIR = os.path.join(base.WORK, "probe")
base.PROBE_SWIFT = os.path.join(HERE, "slow_resume_probe.swift")
base.ROWS = ["D1", "D2", "D3", "R1", "R2", "R3", "R4", "R5", "R6", "M1", "M2", "M3"]

# name: (file in app/Sources, before — exactly once, after, the rows it must fail)
MUTANTS = {
    "every-speed": (
        "Playback+SlowResume.swift", "$0.stretch * slowedBelow > 1", "true", ["D1"]),
    "one-track": (
        "Playback+SlowResume.swift", "guard audioTracks > 1 else { return [] }", "", ["D1"]),
    "reach-ignores-rate": (
        "Playback+SlowResume.swift", "Double(max(1, abs(rate)))", "1", ["D3"]),
    "nothing-dropped": (
        "Playback+SlowResume.swift",
        "        item.audioTimePitchAlgorithm = own == .timeDomain ? .spectral : .timeDomain\n",
        "", ["R1"]),
    "algorithm-left": (
        "Playback+SlowResume.swift", "        item.audioTimePitchAlgorithm = own\n", "", ["R1"]),
    "never-cleared": (
        "Playback.swift", "                    self.clearSlowedSound()\n", "", ["R1"]),
    "stop-notes": (
        "Playback+SlowResume.swift", "        guard reachedSlowed, rate == 0,",
        "        noteSlowedSound(at: currentTime, rate: 1)\n        guard reachedSlowed, rate == 0,",
        ["R2"]),
    "observer-does-not-note": (
        "Playback.swift",
        "        if player.rate != 0 { noteSlowedSound(at: currentTime, rate: player.rate) }\n", "", ["R4"]),
    "always-clears": (
        "Playback+SlowResume.swift", "$0.lowerBound <= t + reach && t - reach < $0.upperBound",
        "_ in true", ["R3"]),
    "rebuild-keeps-note": (
        "Playback.swift", "            reachedSlowed = false\n", "", ["R5"]),
    "meter-not-told": (
        "Playback+SlowResume.swift", "        if !isSeeking { loudness.restarts(at: currentTime) }\n", "", ["R1"]),
    "streams-not-wound-back": (
        "LiveLoudness+Sum.swift", "lane.stream = min(stream, owed)", "_ = min(stream, owed)",
        ["R1", "M1"]),
    "wound-to-the-playhead": (
        "LiveLoudness+Sum.swift", "lane.stream = min(stream, owed)",
        "_ = owed; lane.stream = min(stream, from)", ["M3"]),
    "still-waiting": (
        "LiveLoudness+Sum.swift", "            lane.awaiting = nil\n            if let stream",
        "            if let stream", ["M3"]),
    "unmeasured-streams-kept": (
        "LiveLoudness+Sum.swift", "            for lane in allLanes { lane.stream = nil }\n", "",
        ["M3"]),
    "wound-after-a-seek-back": (
        "LiveLoudness+Sum.swift",
        "guard from >= reached - Self.frames(Self.stallLag, rate) - lead - lump else { return }",
        "_ = reached", ["M3"]),
    "wound-without-the-lead": (
        "LiveLoudness+Sum.swift", "- Self.frames(Self.stallLag, rate) - lead - lump else",
        "- Self.frames(Self.stallLag, rate) else", ["M1"]),
    "late-block-kept": (
        "LiveLoudness+Sum.swift",
        "            _ = lane.track.sink.ring.drain()\n", "", ["M3"]),
    "cleared-at-the-end": (
        "Playback+SlowResume.swift",
        "guard let built, currentTime < CompositionBuilder.ticks(built.composition.duration) "
        "else { return }", "", ["R6"]),
}


def build_probe(sources=None, probe_dir=None):
    """`playback_audio_proof.py`'s build with a `default.metallib` beside it: with
    no compositor to draw a frame the player stalls at every play after a seek."""
    folder = probe_dir or base.PROBE_DIR
    os.makedirs(folder, exist_ok=True)
    air, library = os.path.join(folder, "Compositor.air"), os.path.join(folder, "default.metallib")
    shader = os.path.join(base.ROOT, "app", "Resources", "Shaders", "Compositor.metal")
    for command in (["metal", "-c", shader, "-o", air], ["metallib", air, "-o", library]):
        step = base.bounded.run(["xcrun", "-sdk", "macosx", *command], 300)
        if step["rc"] != 0:
            return None, f"xcrun {command[0]} failed: " + step["stderr"].strip()[:300]
    return base.build_probe(sources, probe_dir)


def killed(name, binary, still):
    runs = os.path.join(base.WORK, "mutants", name, "runs")
    os.makedirs(runs, exist_ok=True)
    ran = base.bounded.run([binary, runs] + (["still"] if still else []), base.WALL_RUN,
                           cwd=os.path.dirname(binary))
    line = next((l for l in ran["stdout"].splitlines() if l.startswith("ANSWER ")), None)
    got = {r["id"]: r for r in json.loads(line[len("ANSWER "):])["rows"]} if line else {}
    failing = [r for r in got if not got[r]["ok"]]
    wanted = MUTANTS[name][3]
    dead = bool(got) and set(wanted) <= set(failing)
    detail = "; ".join(f"{r}: {got[r]['detail'][:240]}" for r in wanted if r in got) \
        or f"no answer (exit {ran['rc']})"
    print(f"  {'ok  ' if dead else 'FAIL'} mutant {name} killed by {', '.join(wanted)}; "
          f"failing {failing}: {detail}", flush=True)
    return dead


def run_mutants(names):
    base.MUTANTS = MUTANTS

    def first(name):
        """The build, and the run when the row it must fail plays nothing."""
        sources, why = base.mutant_sources(name)
        binary = None
        if sources:
            binary, why = build_probe(sources, os.path.join(base.WORK, "mutants", name, "probe"))
        if binary is None:
            print(f"  FAIL mutant {name}: did not build: {why}", flush=True)
            return False
        if any(r.startswith("R") for r in MUTANTS[name][3]):
            return binary
        return killed(name, binary, True)

    with ThreadPoolExecutor(3) as pool:
        results = list(zip(names, pool.map(first, names)))
    dead = sum(killed(n, r, False) if isinstance(r, str) else r for n, r in results)
    print(f"\n{dead}/{len(names)} mutants killed")
    return 0 if names and dead == len(names) else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mutants", nargs="*", metavar="NAME", choices=sorted(MUTANTS))
    args = parser.parse_args()
    if args.mutants is not None:
        sys.exit(run_mutants(args.mutants or list(MUTANTS)))
    binary, why = build_probe()
    got = None
    if binary is None:
        why = f"the probe did not build: {why}"
    else:
        got, why = base.run_probe(binary, os.path.join(base.WORK, "runs"))
    sys.exit(0 if not base.score_rows(got, why) else 1)


if __name__ == "__main__":
    main()
