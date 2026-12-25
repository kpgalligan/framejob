#!/usr/bin/env python3
"""Sound and times that go wrong without a word (spec §11 #721, #733, #736, #737, #738, #739).

    python3 tools/proof/sound_timing_proof.py [--only K1,T1,…] [--mutant NAME] [--app PATH]

K, C and P are `sound_timing_probe.swift` built over `app/Sources` (no app); F, T, U, Y and N drive
the app over MCP on instances of its own. Prints `<ID> pass|fail — <detail>` per row, then
`scores: N/M`. Needs `ffmpeg`, `say` and, for T, the on-device speech model.

K, a detached pair under Synchronize Audio (#737, #738): the plan is made from synthetic features
over a real project and its ops applied to it. "In step" is start − in point, equal on both halves.
  K1  the partner a move carries: the other half, its span and its track's other clips; none on a
      locked track, none for a clip that is not linked.
  K2  a picture at 3 s, its sound trimmed to start at 5 s, the move 3.97 s back: the sound starts at
      1.03 s whole, the picture at 0 less 0.97 s of its head, still in step, and the row says so.
  K3  the picture would land over a clip on its own track: refused by name, nothing moved, no cross
      dissolve. Touching it is not over it: moved.
  K4  both halves given: refused when they would move; already in place, no edit.
  K5  two moves landing on each other on the picture's track, clear of where each stood: refused.
  K6  1000 ppm of drift on a linked sound: left, with the sentence, at ×1, placed by the overlap's
      middle, `move_clip` alone, and the menu's notice by name. CONTROL: not linked, corrected.
  K7  the picture would end at 0: refused by name; one frame past it, moved.
  K8  the picture's track locked: the sound alone moves, and nothing of the picture is said.
  K9  a pair that starts together: both lose the same head and start at 0, linked and in step.
  K10 the Weak match question names both trims.
  K11 the picture and its sound on one track, one behind the other: moved 0.4 s either way, though
      each lands where the other was.
  K12 a half that has to lose its head and dissolves into the next clip on its track for more than
      half of what would be left: refused by name, for the picture and for the sound, nothing moved.
      A dissolve that fits: moved.
  K13 the picture would land where another clip of the command stands: refused, saying so.
  K14 a correction that would leave a clip too short for the transition out of the clip before it:
      refused; with a shorter transition, corrected.
C, a file whose reader ends early (#736):
  C1  2.4386 s of AAC from ffmpeg: its reader completes more than a packet and less than two short.
      Whole with the packet known, not without it, not when the range that ends there is not the
      last, nor two packets short, nor when the reader failed.
  C2  a packet: 1,024 frames of AAC, one of PCM, none of Opus.
  C3  that file gets its waveform and its loudness through the app's own door.
  C4  a file with a hole zeroed in its middle: "still being analyzed" while it is retried, then every
      reader says its sound could not be read (Duck by Speech, Hide while silent and Speed Up Typing
      too), an export's wait for a gate's level ends at once, the caches are posted once more, and
      asking again for them takes that back.
  C5  a healthy file in a project whose cache folder cannot be written is not such a file. CONTROL:
      the same file with the folder open has its caches.
  C6  a file given up on, its project then renamed: tried again there and given up on again; another
      project's pass over the same file changes nothing here.
  C7  an untitled project saved for the first time while its passes run has its caches at its new home.
  C8  `speed_up_typing`'s door asked every 2 s from the start is told within 50 s all the same.
  C9  a project moved with a pass half done: its caches at the new home, nothing made at the old.
P1  what a stale transcription says of the money: nothing when nothing was sent; the bill and that
    the transcript is kept; not that when it was not, or when the project has nowhere to keep it; a
    project saved elsewhere during the run is given the transcript; a transcript AssemblyAI may
    still hold is named, with nothing billed too. A relink during the run: not that it is free. The
    transcript is not carried over one that is newer or owes a deletion, and is over an older one.

F1  (#721) a 440 Hz tone exported with a fade out of 2 s set by an action from 1 to 2 s, and one with
    a fade in of 3 s set by an action from 0 to 1 s: each within 1% of the same fade on the clip.
T, `transcribe` while the window edits (#733; the demo driver, 0.6 s into the call; a row whose edit
was not made during the call is not performed):
  T1  a clip that is being read is split: an error that says so, no track or clip added by the call.
  T2  CONTROL: nothing touched: captions placed.
  T3  a nest opened: the same error, nothing placed in the nest or on the timeline.
  T4  a clip split under `place: false`: it answers its cues.
U1  (#736) the file with a hole: `detect_silence` names it under `unreadable_media` and nowhere
    else, `normalize_clip`, `match_audio` and `sync_audio` say its sound could not be read, and the
    Volume section reads "can't be read". The short file beside it is normalized. With a gate on the
    bad clip, an export fails within a minute, naming the clip.
Y, `sync_audio` on a detached pair, with real sound:
  Y1  the J-cut of K2: the answer's `start` and `linked` are where the clips are, in step with the
      anchor; a second call moves nothing.
  Y2  K3 through the tool: refused by name, unchanged.
  Y3  a sound 200 ppm fast: `drift_corrected` false, `speed` 1 and `drift_note` naming Attach Audio,
      the clip at ×1; a second call the same, moving nothing. The menu item says it at the
      inspector's foot, after its move and, its line cleared by an undo and a redo, when nothing is
      left to move. CONTROL: attached, corrected.
N, `scope` without `at` (#739), a nest clip at 6 s and the playhead at 8 s:
  N1  `split`, `freeze_frame` and `paste` with the nest's id: errors that name `at`, nothing changed.
  N2  with `at`, each edits there in the nest; with the nest open, `at` left out is its playhead;
      without `scope`, the timeline's.
Z1  no `Frame Job: ` line in any instance's log.

`--mutant NAME` breaks the named decision, in a copy of `app/Sources` for a mutant of the probe's rows
and in a copy of the tree, whose app is built, for the others: CAUGHT (exit 0) when each named row
fails, SURVIVED (exit 1) otherwise, 2 when it could not be performed.
"""
import argparse
import array
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import audio_sync_proof as sync  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402
import proof_defaults  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

BASE = ROOT / "tools/proof/work/sound-timing"
FIXTURES = BASE / "fixtures"
PROBE = "sound-timing-probe"
SEC = 600_000
FRAME = SEC // 30
BUILD_WALL = 500
RUN_WALL = 200
APP_WALL = 1500
PROBE_ROWS = "K1 K2 K3 K4 K5 K6 K7 K8 K9 K10 K11 K12 K13 K14 C1 C2 C3 C4 C5 C6 C7 C8 C9 P1".split()
APP_ROWS = "F1 T1 T2 T3 T4 U1 Y1 Y2 Y3 N1 N2 Z1".split()
ROWS = PROBE_ROWS + APP_ROWS
UNREAD = "has sound Frame Job couldn't read all of"
STALE = "the project changed while transcribe was listening, so no captions were placed"

LINKED = "app/Sources/AudioSync+Linked.swift"
SYNC = "app/Sources/AudioSync.swift"
LEDGER = "app/Sources/MediaCacheLedger.swift"
BUCKETS = "app/Sources/MediaPeakBuckets.swift"
CAPTIONS = "app/Sources/AgentServer+Captions.swift"
CLIPS = "app/Sources/AgentServer+Clips.swift"

# name: (the rows it must fail, [(file, before, after), ...])
MUTANTS = {
    "locked-partner-carried": (["K1", "K8"], [
        (LINKED, "              !snapshot.tracks[index].locked\n", "              true\n")]),
    "partner-not-trimmed": (["K2"], [
        (LINKED, "        let excess = max(0, -(partner.start + delta))\n",
         "        let excess: Ticks = 0\n")]),
    "halves-trimmed-together": (["K2"], [
        ("app/Sources/AudioSync+Correction.swift",
         "partner.map { ReelOp.trimStart(clip: $0.clip, to: $0.trimTo, alone: true) },",
         "partner.flatMap { _ in nil as ReelOp? },")]),
    "partner-neighbour-unread": (["K3"], [
        (LINKED, "$0.clip != mover.clip && landing.start < $0.end", "false && landing.start < $0.end")]),
    "own-half-in-the-way": (["K11"], [
        (LINKED, "$0.clip != mover.clip && landing.start", "landing.start")]),
    "own-picture-in-the-way": (["K11"], [
        (SYNC, "$0.clip != mover.partner?.clip && (start", "(start")]),
    "transition-not-asked": (["K12"], [
        (LINKED, "        guard excess > 0, let next =", "        guard excess < 0, let next =")]),
    "both-halves-moved": (["K4"], [
        (LINKED, "        if readings.contains(where: { $0.clip == partner.clip }) {",
         "        if false {")]),
    "landings-not-compared": (["K5"], [
        (SYNC, "        if problems.isEmpty { problems = collisions(moves) }\n", "")]),
    "shrink-not-asked": (["K14"], [
        (LINKED, "        guard shorter < duration, let before =", "        guard shorter < 0, let before =")]),
    "linked-drift-corrected": (["K6"], [
        (LINKED, "        guard case .apply = correction, let linked else { return correction }",
         "        guard false, let linked else { return correction }")]),
    "vanished-partner-allowed": (["K7"], [
        (LINKED, "        guard landing.end - landing.start >= fps.frameDuration else {",
         "        guard true else {")]),
    "packet-ignored": (["C1", "C3"], [
        (BUCKETS, "index == expectedRanges.count - 1 ? 2 * packet : 0", "0.0")]),
    "one-packet-only": (["C1", "C3"], [
        (BUCKETS, "index == expectedRanges.count - 1 ? 2 * packet : 0",
         "index == expectedRanges.count - 1 ? packet : 0")]),
    "any-end-may-fall-short": (["C1"], [
        (BUCKETS, "index == expectedRanges.count - 1 ? 2 * packet : 0",
         "index >= 0 ? 2 * packet : 0")]),
    "never-gives-up": (["C4"], [(LEDGER, "            unread[pass.key] = path\n", "            _ = path\n")]),
    "gives-up-for-good": (["C4"], [(LEDGER, "            unread[key] = nil\n", "")]),
    "gives-up-on-a-full-disk": (["C5"], [
        (LEDGER, "            guard misread.contains(pass.ticket), currentLocked(pass),",
         "            guard currentLocked(pass),")]),
    "forgotten-by-a-rename": (["C6"], [
        ("app/Sources/ProjectDocument+OwnMedia.swift",
         "            guard let self, self.graphicStore != nil else { return }\n            self.generateCaches()\n",
         "            _ = self\n")]),
    "first-save-forgotten": (["C7"], [
        ("app/Sources/ProjectDocument+OwnMedia.swift", "graphicStore != nil, let home = fileURL,",
         "graphicStore != nil, old != nil, let home = fileURL,")]),
    "old-pass-goes-on": (["C9"], [
        ("app/Sources/ProjectDocument+OwnMedia.swift",
         "            MediaImporter.CacheLedger.shared.abandon(cacheDir: folder)\n", "            _ = folder\n")]),
    "asked-over-itself": (["C8"], [
        ("app/Sources/UnreadSound.swift",
         "                !MediaImporter.CacheLedger.shared.passRunning(for: media.id, cacheDir: cache)\n",
         "                cache.isFileURL\n")]),
    "newer-transcript-lost": (["P1"], [
        ("app/Sources/MediaTranscript.swift", "            there.transcriptID != file.header.transcriptID,\n",
         "            there.transcriptID == \"\",\n")]),
    "relinked-called-free": (["P1"], [
        ("app/Sources/AgentServer+CloudCaptions.swift",
         "            report.uploaded.allSatisfy({ sent in\n", "            report.uploaded.isEmpty || report.uploaded.allSatisfy({ sent in\n                sent.media == 3 ||\n")]),
    "export-waits-for-good": (["C4"], [
        ("app/Sources/AudioDynamicsLevels.swift",
         "pending.sorted().first(where: { Self.unread($0, project, cache) })",
         "pending.sorted().first(where: { _ in false })")]),
    "transcript-left-behind": (["P1"], [
        ("app/Sources/MediaTranscript.swift",
         "        return write(file, for: media, in: now) && writeStamp(stamp, for: media, in: now)\n",
         "        return true\n")]),
    "bill-not-said": (["P1"], [
        ("app/Sources/AgentServer+CloudCaptions.swift", "        var bill = billed(report)\n",
         "        var bill = \"\"\n")]),
    "fades-from-the-clip-alone": (["F1"], [
        ("core/src/audio.rs", "            if !out.iter().any(|p| fades(p) == fades(&props)) {",
         "            if false && !out.iter().any(|p| fades(p) == fades(&props)) {")]),
    "stale-project-placed": (["T1"], [
        (CAPTIONS, "guard document.project === project, document.scope == nest else {",
         "guard project === project, document.scope == nest else {")]),
    "stale-nest-placed": (["T3"], [
        (CAPTIONS, "guard document.project === project, document.scope == nest else {",
         "guard document.project === project, nest == nest else {")]),
    "playhead-in-any-nest": (["N1"], [
        (CLIPS, "guard let nest = callScope, nest != document.scope else {",
         "guard let nest = callScope, false, nest != document.scope else {")]),
    "at-asked-of-the-open-nest": (["N2"], [
        (CLIPS, "guard let nest = callScope, nest != document.scope else {",
         "guard let nest = callScope else {")]),
    "in-place-says-nothing": (["Y3"], [
        ("app/Sources/EditorViewController+Audio.swift",
         "                NSSound.beep()\n                noteHeldDrift(synced, in: document)\n",
         "                NSSound.beep()\n")]),
    "menu-says-nothing": (["Y3"], [
        ("app/Sources/EditorViewController+Audio.swift",
         "        if document.project !== before { noteHeldDrift(synced, in: document) }\n",
         "        _ = before\n")]),
}

results = {}


def score(row, ok, detail):
    """A row scored twice passes only when it passed both times."""
    earlier = results.get(row)
    if earlier:
        ok, detail = ok and earlier[0], f"{earlier[1]} · {detail}"
    results[row] = (bool(ok), detail)


# ---- fixtures ------------------------------------------------------------------


def ffmpeg(*arguments):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *map(str, arguments)],
                   check=True)


def made(path, write):
    """`path`, written by `write(a name beside it)` and renamed, so a run beside this one, or after
    one that was stopped, never reads half a file."""
    if not path.exists():
        partial = path.with_name(f"{path.stem}.{os.getpid()}.partial{path.suffix}")
        write(partial)
        os.replace(partial, path)
    return path


def corrupt(tone, path):
    ffmpeg("-i", tone, "-c:a", "aac", "-b:a", "128k", path)
    content = bytearray(path.read_bytes())
    for index in range(int(len(content) * .45), int(len(content) * .70)):
        content[index] = 0
    path.write_bytes(content)


def spoken(path):
    """Four minutes, so that the call is still listening when the edit lands."""
    voice = path.with_suffix(".aiff")
    subprocess.run(["say", "-o", str(voice), "The quick brown fox jumps over the lazy dog. "
                    "We shipped the new build on Monday, and nobody noticed the change. "
                    "Then the phone rang twice before anyone answered it."], check=True)
    ffmpeg("-stream_loop", "-1", "-i", voice, "-t", "240", "-ar", "48000", path)
    voice.unlink()


def fixtures():
    FIXTURES.mkdir(parents=True, exist_ok=True)
    tone = made(FIXTURES / "tone.wav", lambda p: ffmpeg(
        "-f", "lavfi", "-i", "sine=frequency=440:duration=10:sample_rate=48000", p))
    return {
        "tone": tone,
        "short": made(FIXTURES / "short.m4a", lambda p: ffmpeg(
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100:duration=2.4386",
            "-c:a", "aac", p)),
        "corrupt": made(FIXTURES / "corrupt.m4a", lambda p: corrupt(tone, p)),
        "film": made(FIXTURES / "film.mov", lambda p: sync.mux(tone, p, 10)),
        "speech": made(FIXTURES / "speech.wav", spoken),
    }


def sync_fixtures():
    """`audio_sync_proof`'s, made in a folder of this run's and renamed into place."""
    final = BASE / "sync-fixtures"
    if not final.exists():
        sync.FIXTURES = BASE / f"sync-fixtures.{os.getpid()}.partial"
        sync.FIXTURES.mkdir(parents=True)
        files = sync.fixtures()
        sync.mux(files["drift"], sync.FIXTURES / "drift-film.mov", 150)
        # The camera from 1 s in: against it, its own sound has to start a second early.
        ffmpeg("-ss", "1", "-i", files["camera"], "-vn", sync.FIXTURES / "late.wav")
        try:
            os.replace(sync.FIXTURES, final)
        except OSError:  # another run was first
            shutil.rmtree(sync.FIXTURES)
    sync.FIXTURES = final
    return {**sync.fixtures(), "drift film": final / "drift-film.mov", "late": final / "late.wav"}


# ---- the probe -----------------------------------------------------------------


def build(sources, here):
    """(binary, None) or (None, why)."""
    entry = here / "main.swift"
    shutil.copyfile(HERE / "sound_timing_probe.swift", entry)
    swift = sorted(str(p) for p in sources.glob("*.swift") if p.name != "main.swift")
    if len(swift) < 100:
        return None, "app source set incomplete"
    try:
        swift_build.build(sources=swift + [entry], output=here / PROBE,
                          defines=["FRAMEJOB_DEV_TOOLS"], timeout=BUILD_WALL)
    except swift_build.SwiftBuildFailed as error:
        return None, str(error)[:600]
    shutil.copytree(ROOT / "app/Resources/Models", here / "Models", dirs_exist_ok=True)
    return here / PROBE, None


def ask(binary, here, rows):
    """{row: what the probe printed}, and why it stopped or None. C4 waits out the retries, so the
    K rows run beside it."""
    files = fixtures()

    def part(given):
        folder = here / f"run-{given[0]}"
        (folder / "home").mkdir(parents=True, exist_ok=True)
        try:
            done = subprocess.run(
                [str(binary), str(folder), str(files["short"]), str(files["corrupt"]),
                 str(files["tone"]), ",".join(given)],
                env={**os.environ, "CFFIXED_USER_HOME": str(folder / "home")},
                capture_output=True, text=True, timeout=RUN_WALL)
        except subprocess.TimeoutExpired:
            return [], f"no answer within {RUN_WALL} s"
        why = None if done.returncode == 0 else f"exit {done.returncode}: {done.stderr[-300:]}"
        return [json.loads(x) for x in done.stdout.splitlines() if x.startswith("{")], why

    # The rows that wait out the retries, each in a process of its own.
    slow = [[r] for r in rows if r in ("C5", "C6", "C8")]
    parts = [p for p in ([r for r in rows if r[0] == "K"],
                         [r for r in rows if r[0] != "K" and [r] not in slow]) if p] + slow
    with ThreadPoolExecutor(5) as pool:
        answers = list(pool.map(part, parts))
    proof_defaults.remove_domain(PROBE)
    return ({line["row"]: line for lines, _ in answers for line in lines},
            "; ".join(why for _, why in answers if why) or None)


def in_step(clips):
    (a, b) = clips["picture"], clips["sound"]
    return a[0] - a[1] == b[0] - b[1]


def judge_k2(x):
    (row,), clips = x["rows"], x["clips"]
    moved = 119 * FRAME                       # 3.96 s back, on the frame grid
    return (x["ops"] == ["trim_start", "move_clip"] and in_step(clips)
            and clips["sound"][:3] == [5 * SEC - moved, 2 * SEC, 8 * SEC]
            and clips["picture"][:3] == [0, moved - 3 * SEC, 13 * SEC - moved]
            and clips["sound"][3] and clips["picture"][3]
            and row["start"] == clips["sound"][0] and row["trimmed"] == 0
            and row["follow"]["start"] == 0 and row["follow"]["trimmed"] == moved - 3 * SEC)


def judge_k3(x):
    over, on = x["over"], x["touching"]
    sound, picture, other = over["names"]
    return (over.get("refused") == [f"clip {sound}: is linked to clip {picture}, which moves with it "
                                    f"and would overlap clip {other} on its track."]
            and over["clips"]["picture"][0] == 14 * SEC and not over["transition"]
            and on["applied"] and on["clips"]["picture"][0] == 29 * FRAME and in_step(on["clips"])
            and not on["transition"])


def judge_k4(x):
    moving, still = x["moving"], x["still"]
    sound, picture = moving["names"]
    want = [f"clip {a}: is linked to clip {b}, which is being synchronized too, and the two move as "
            "one. Leave one of them out." for a, b in ((sound, picture), (picture, sound))]
    return (sorted(moving.get("refused", [])) == sorted(want)
            and moving["clips"]["picture"][0] == 3 * SEC
            and still.get("ops") == [] and not still["applied"])


def judge_k5(x):
    first, second = x["names"]
    return (x.get("refused") in ([f"clip {first}: would overlap clip {second} on its track."],
                                 [f"clip {second}: would overlap clip {first} on its track."])
            and x["clips"]["picture"][0] == 20 * SEC and x["clips"]["other"][0] == 40 * SEC)


def judge_k6(x):
    held, free, (sound, picture) = x["linked"], x["free"], x["names"]
    return (not held["applied"] and held["speed"] == 1 and held["ops"] == ["move_clip"]
            and held["held"] == picture and held["duration"] == 144 * SEC and abs(held["drift"]) > 50
            and held["note"].endswith(f"is left: clip {sound} is linked to clip {picture}, so its "
                                      "speed can't change. Attach Audio, then synchronize again, to "
                                      "correct it.")
            and "“V.mov” (0:03) still drifts by" in held["notice"]
            and "it's linked to its picture, so its speed can't change. Attach Audio" in held["notice"]
            and free["applied"] and "set_speed" in free["ops"] and free["held"] == 0
            and free["speed"] != 1 and free["notice"] == "" and free["delta"] != held["delta"])


def judge_k7(x):
    gone, one = x["gone"], x["one"]
    sound, picture = gone["names"]
    return (gone.get("refused") == [f"clip {sound}: is linked to clip {picture}, which moves with it "
                                    "and would have to lose 0.97 s of its head to start at 0, leaving "
                                    "under a frame of it."]
            and gone["clips"]["sound"][0] == 5 * SEC
            and one["applied"] and one["clips"]["picture"][2] == FRAME and in_step(one["clips"]))


def judge_k9(x):
    clips, (row,) = x["clips"], x["rows"]
    lost = 119 * FRAME - 3 * SEC
    return (clips["sound"][:3] == clips["picture"][:3] == [0, lost, 10 * SEC - lost]
            and clips["sound"][3] and clips["picture"][3]
            and row["trimmed"] == row["follow"]["trimmed"] == lost)


def judge_k11(x):
    return all(way["track"] and way["applied"] and in_step(way["clips"])
               and way["clips"]["picture"][:3] == [3 * SEC + by, 0, 2 * SEC]
               and way["clips"]["sound"][:3] == [5 * SEC + by, 2 * SEC, 8 * SEC]
               for way, by in ((x["later"], 12 * FRAME), (x["earlier"], -12 * FRAME)))


def judge_k12(x):
    def refused(way, lead):
        sound, picture, after = way["names"]
        return way.get("refused") == [
            f"clip {sound}: " + (f"is linked to clip {picture}, which moves with it and " if lead else "")
            + "would have to lose 0.97 s of its head to start at 0, leaving it too short for its "
            f"transition with clip {after}."]
    short = x["short"]
    return (refused(x["picture"], True) and x["picture"]["clips"]["picture"][:2] == [3 * SEC, 0]
            and refused(x["sound"], False) and x["sound"]["clips"]["sound"][:2] == [3 * SEC, 0]
            and short["applied"] and short["clips"]["picture"][0] == 0 and in_step(short["clips"])
            and short["clips"]["sound"][0] == 5 * SEC - 119 * FRAME)


def judge_k13(x):
    sound, picture, other = x["names"]
    return (x["refused"][0] == f"clip {sound}: is linked to clip {picture}, which moves with it and "
            f"would land where clip {other} is now. Put one of them on another track first."
            and x["clips"]["picture"][0] == 14 * SEC and x["clips"]["other"][0] == 0)


def judge_k14(x):
    limit, less = x["limit"], x["less"]
    return (limit.get("refused") == ["clip 2: would be too short for its transition with clip 3 once "
                                     "its drift is corrected. Shorten that transition first."]
            and less.get("ops") == ["set_speed", "move_clip"] and less["duration"] < 144 * SEC)


def judge_c4(x):
    during, after, corrupt = x["during"], x["after"], x["corrupt"]
    said = ("loudness", "peak", "enhance", "sync")
    waits = ("duck", "hide", "typing")
    return (not during["unread"] and during["silence"] == [] and corrupt in during["pending"]
            and all("still being analyzed" in during[k][0] for k in said) and x["gave"]
            and after["unread"] and after["silence"] == [corrupt]
            and all(after[k][0].startswith(UNREAD) for k in said)
            and not any(UNREAD in during[k][0] for k in waits)
            and all(UNREAD in after[k][0].replace("\\'", "'") for k in waits)
            and during["export"].startswith("timedOut") and after["export"].startswith("unreadable")
            and {"peaks", "loudness", "speech"} <= set(x["posts"]) and not x["again"])


JUDGES = {
    "K1": lambda x: (x["partner"] == x["want"] and x["neighbours"] == [x["other"]] and x["locked"]
                     and x["unlinked"]),
    "K2": judge_k2, "K3": judge_k3, "K4": judge_k4, "K5": judge_k5, "K6": judge_k6, "K7": judge_k7,
    "K8": lambda x: (x["ops"] == ["move_clip"] and x["rows"][0]["follow"] is None
                     and x["clips"]["picture"][:2] == [3 * SEC, 0]
                     and x["clips"]["sound"][:2] == [5 * SEC - 119 * FRAME, 2 * SEC]),
    "K9": judge_k9,
    "K10": lambda x: "(trimming 1.00 s off its head and 2.00 s off linked clip 8's head)" in x["question"],
    "K11": judge_k11, "K12": judge_k12, "K13": judge_k13, "K14": judge_k14,
    "C1": lambda x: (x["completed"] and x["packetFrames"] == 1024
                     and 1024 < x["shortFrames"] < 2048 and not x["without"] and x["with"]
                     and x["lastEnd"] and not x["earlierEnd"] and not x["twoPackets"]
                     and not x["failedReader"] and x["publishes"]),
    "C2": lambda x: (round(x["aac"]), round(x["pcm"], 6), x["opus"]) == (1024, 1, 0),
    "C3": lambda x: x["landed"] and not x["unread"],
    "C4": judge_c4,
    "C5": lambda x: x["shut"] == {"ended": True, "landed": False, "unread": False} and x["open"] == {
        "ended": True, "landed": True, "unread": False},
    "C6": lambda x: (x["gave"] and not x["moved"] and x["again"] and x["still"]
                     and not x["theirs"]),
    "C7": lambda x: x["moved"] and x["landed"],
    "C8": lambda x: x["asked"] > 5 and x["unread"],
    "C9": lambda x: x["begun"] and x["during"] and x["ended"] and not x["remade"],
    "P1": lambda x: (x["cached"] == "" and "billed for 1 media file (112 audio seconds)" in x["kept"]
                     and all("the same call without refresh is not billed" in x[k]
                             for k in ("kept", "owed", "moved"))
                     and "billed for 1 media file" in x["lost"] and x["carried"]
                     and "without refresh" not in x["lost"] + x["nowhere"] + x["relinked"]
                     and "billed for 1 media file" in x["relinked"]
                     and (x["newer"], x["owing"], x["older"]) == (
                         "other false", "other false", "t true")
                     and "could not be kept" in x["lost"] and "billed" not in x["refused"]
                     and all("has not confirmed deleting" in x[k] for k in ("owed", "refused"))),
}


def probe_rows(rows, sources, here):
    """Scores `rows`; why not when the probe was not built or did not answer them."""
    binary, why = build(sources, here)
    if binary is None:
        for row in rows:
            score(row, False, f"the probe was not built: {why}")
        return why
    found, stopped = ask(binary, here, rows)
    for row in rows:
        x = found.get(row)
        detail = {k: v for k, v in (x or {"failed": stopped or "no such row"}).items() if k != "row"}
        try:
            ok = bool(x and JUDGES[row](x))
        except (KeyError, IndexError, TypeError, ValueError) as error:
            ok, detail = False, {"judge": repr(error), **detail}
        score(row, ok, json.dumps(detail, ensure_ascii=False))
    missing = [row for row in rows if row not in found]
    return f"{', '.join(missing)} not answered: {stopped}" if missing else None


# ---- the app -------------------------------------------------------------------


class Doc(sync.Session):
    """A project in the work folder; `audio_sync_proof`'s session over other files."""

    def fails(self, tool, **arguments):
        """The call's error, or the start of what it answered."""
        try:
            return "ANSWERED " + json.dumps(self.op(tool, **arguments))[:200]
        except mcp.ToolError as error:
            return " ".join(str(error).split())

    def nest(self, clip):
        """The clip nested: the nest clip that shows it."""
        return self.mcp.call_with("nest", {"project": self.path, "clips": [clip],
                                           "name": "Inside"})["new_clips"][0]

    def on(self, clip, key, at):
        """The file on the clip's own track, wherever Detach Audio has moved it."""
        return self.op("add_clip", track=self.clip(clip)["track"], media=self.media(key),
                       at=at)["new_clips"][0]


def launch(binary, logs, arguments=()):
    run = mcp.launch(str(binary), list(arguments))
    logs.append(run.log_path)
    if run.client is None:
        run.stop()
        raise RuntimeError("no instance came up")
    return run


def levels(path, at):
    """The peak in 50 ms from each moment of `at`, in s, of the file's first channel at 48 kHz."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path), "-ac", "1",
                          "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    samples = array.array("f")
    samples.frombytes(raw)
    return [max(map(abs, samples[int(t * 48_000):int(t * 48_000) + 2_400])) for t in at]


def fades(binary, wanted, files, logs):
    run = launch(binary, logs)
    try:
        out = {}
        for name, action, end, moments in (
                ("out", (1, 1), {"fade_out": 2 * SEC}, [3, 4, 6, 7.9, 9, 9.5]),
                ("in", (0, 1), {"fade_in": 3 * SEC}, [1.5, 2.5, 3.5, 5, 9])):
            for how in ("action", "clip"):
                doc = Doc(run.client, f"fade-{name}-{how}", files)
                clip = doc.place("tone", 0, 0)
                if how == "clip":
                    doc.op("set_audio", clips=[clip], patch=end)
                else:
                    doc.op("add_action", clip=clip, at=action[0] * SEC, duration=action[1] * SEC)
                    made = doc.clip(clip)["actions"][0]["id"]
                    doc.op("set_action_end", clip=clip, action=made, patch={"audio": end})
                path = sync.WORK / f"fade-{name}-{how}.wav"
                doc.op("export", path=str(path), preset="audio_wav")
                out[f"{name} by {how}"] = [round(x, 4) for x in levels(path, moments)]
                doc.close()
        pairs = [(out[f"{n} by action"], out[f"{n} by clip"]) for n in ("out", "in")]
        full = max(max(b) for _, b in pairs)
        score("F1", full > 0.05 and min(min(b) for _, b in pairs) < 0.6 * full
              and all(abs(p - q) <= 0.01 * full for a, b in pairs for p, q in zip(a, b)),
              json.dumps(out))
    finally:
        run.stop()


def transcribing(binary, wanted, files, logs):
    run = launch(binary, logs, ["-RCDevDemoDriver", "YES"])
    try:
        for row in wanted:
            doc = Doc(run.client, f"listen-{row}", files)
            try:
                clip = doc.place("speech", 0, 1)
                extra = doc.place("tone", 0, 0)
                nested = doc.nest(extra)
                doc.op("set_playhead", t=5 * SEC)
                doc.op("set_selection", clips=[nested] if row == "T3" else [clip])
                doc.op("demo_prepare", width=1280, height=800)
                before = doc.project()
                menu = ["Clip", "Open Nest"] if row == "T3" else ["Clip", "Split"]
                hands = None if row == "T2" else run.client.call(
                    "demo_run", project=doc.path, steps=[
                        {"action": "wait", "seconds": 0.6}, {"action": "menu", "path": menu}])["run"]
                began = time.monotonic()
                answer = doc.fails("transcribe", clips=[clip], engine="apple",
                                   **({"place": False} if row == "T4" else {}))
                took = time.monotonic() - began
                status = {"state": "running"} if hands else {"state": "done"}
                while status["state"] == "running" and time.monotonic() - began < 30:
                    status = run.client.call("demo_status", run=hands)
                    time.sleep(0.1)
                # The driver's log is on this clock, the host's.
                done = next((e["t"] for e in reversed(status.get("log", []))), 0)
                if status["state"] != "done" or done > began + took:
                    raise RuntimeError(f"the edit was not made during the {took:.1f} s call: "
                                       f"{status['state']} {status.get('failure')}, "
                                       f"{done - began:.1f} s after it began")
                report = doc.op("get_project")
                if report.get("scope"):
                    doc.op("set_scope")
                after = doc.project()
                split = len(after["clips"]) - len(before["clips"])
                detail = (f"{took:.1f} s, {split:+d} clips, {len(after['tracks'])} tracks, scope "
                          f"{report.get('scope')}: {answer[:230]}")
                tracks = len(after["tracks"]) == len(before["tracks"])
                if row == "T1":
                    score(row, STALE in answer and "Call transcribe again." in answer and split == 1
                          and tracks, detail)
                elif row == "T3":
                    score(row, STALE in answer and split == 0 and tracks and report.get("scope")
                          and len(after["nests"][0]["clips"]) == 1, detail)
                elif row == "T4":
                    score(row, answer.startswith("ANSWERED") and split == 1 and tracks, detail)
                else:
                    score(row, answer.startswith("ANSWERED") and split > 5 and not tracks, detail)
            finally:
                doc.close()
    finally:
        run.stop()


def unread(binary, wanted, files, logs):
    run = launch(binary, logs)
    doc = Doc(run.client, "unread", files)
    try:
        bad = doc.op("import_media", path=str(files["corrupt"]))["media"]
        good = doc.op("import_media", path=str(files["short"]))["media"]
        clips = [doc.op("add_clip", track=doc.track(i), media=m, at=0)["new_clips"][0]
                 for i, m in enumerate((bad, good))]
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            silence = doc.op("detect_silence", mode="level")
            if silence.get("unreadable_media"):
                break
            time.sleep(0.5)
        said = {tool: doc.fails(tool, **a) for tool, a in (
            ("normalize_clip", {"clips": [clips[0]]}),
            ("match_audio", {"reference": clips[1], "clips": [clips[0]]}),
            ("sync_audio", {"clips": clips}))}
        doc.op("set_selection", clips=[clips[0]])
        doc.op("select_inspector_tab", tab="clip", sub_tab="sound")
        texts = sync.editor_texts(doc)
        normalized = doc.op("normalize_clip", clips=[clips[1]])["normalized"]
        doc.op("set_audio", clips=[clips[0]], patch={"gate": {}})
        began = time.monotonic()
        export = doc.fails("export", path=str(sync.WORK / "gated.wav"), preset="audio_wav")
        waited = time.monotonic() - began
        score("U1", silence.get("unreadable_media") == [bad] and "pending_peaks" not in silence
              and all(UNREAD in x for x in said.values()) and "can't be read" in texts
              and len(normalized) == 1 and waited < 60
              and f"Clip {clips[0]} has sound Frame Job couldn't read all of, so its gate" in export,
              json.dumps({"silence": {k: silence.get(k) for k in
                                      ("unreadable_media", "pending_peaks", "note")},
                          "said": {k: v[:150] for k, v in said.items()},
                          "readout": [t for t in texts if "read" in t or "measuring" in t],
                          "normalized": [r["measured_lufs"] for r in normalized],
                          "export": [round(waited, 1), export[:200]]}))
    finally:
        doc.close()
        run.stop()


def lead(doc, clip):
    """Where the clip's file starts on the timeline."""
    c = doc.clip(clip)
    return c["start"] - c["source"]["in"]


def foot(doc):
    """The sentence at the inspector's foot about a drift that is held."""
    return next((t for t in sync.editor_texts(doc) if "still drifts by" in t), "")


def syncing(binary, wanted, files, logs):
    run = launch(binary, logs)
    try:
        # The anchor is the recorder: its sound of the camera's moment t is at t + 3.1333 s.
        if "Y1" in wanted:
            doc = Doc(run.client, "pair-lead", files)
            cam = doc.place("camera", 3 * SEC, 0)
            sound = doc.op("detach_audio", clip=cam)["new_clips"][0]
            anchor = doc.place("late", 0, 2)
            doc.op("trim_start", clip=sound, to=6 * SEC, alone=True)
            answer = doc.sync(clips=[anchor, sound], anchor=anchor, accept_weak=True)
            row = answer["synced"][0]
            a, b = doc.clip(sound), doc.clip(cam)
            again = doc.sync(clips=[anchor, sound], anchor=anchor, accept_weak=True)
            linked = row.get("linked") or {}
            score("Y1", answer["moved"] and row["start"] == a["start"] > 0 and b["start"] == 0
                  and linked.get("clip") == cam and linked.get("start") == 0
                  and linked.get("trimmed") == b["source"]["in"] > 0
                  and lead(doc, sound) == lead(doc, cam) and abs(lead(doc, sound) + SEC) <= FRAME
                  and not again["moved"],
                  f"sound at {a['start']} (said {row['start']}), picture at {b['start']} less "
                  f"{b['source']['in']}, linked {linked}, their files from {lead(doc, sound)} and "
                  f"{lead(doc, cam)}; again: moved {again['moved']}")
            doc.close()
        if "Y2" in wanted:
            doc = Doc(run.client, "pair-over", files)
            cam = doc.place("camera", 170 * SEC, 0)
            sound = doc.op("detach_audio", clip=cam)["new_clips"][0]
            anchor = doc.place("recorder", 0, 2)
            other = doc.on(cam, "tone", 0)
            before = doc.text()
            said = doc.fails("sync_audio", clips=[anchor, sound], anchor=anchor, accept_weak=True)
            score("Y2", f"clip {sound}: is linked to clip {cam}, which moves with it and would "
                  f"overlap clip {other} on its track." in said and doc.text() == before, said[:300])
            doc.close()
        if "Y3" in wanted:
            doc = Doc(run.client, "pair-drift", files)
            film = doc.place("drift film", 0, 0)
            anchor = doc.place("camera", 10 * SEC, 1)
            sound = doc.op("detach_audio", clip=film)["new_clips"][0]
            start = doc.text()
            first = doc.sync(clips=[anchor, sound])
            one = first["synced"][0]
            speed = doc.clip(sound).get("speed", 1)
            second = doc.sync(clips=[anchor, sound])
            doc.op("undo")
            clean = doc.text() == start
            feet, cleared = [], None
            for turn in range(2):
                if turn:  # the clips stay in place, and the strip goes with the project it was about
                    doc.op("undo")
                    doc.op("redo")
                    cleared = foot(doc)
                doc.op("set_selection", clips=[anchor, sound])
                doc.op("perform_menu_item", path=["Clip", "Synchronize Audio"])
                sync.wait_no_sheet(doc)
                time.sleep(0.5)
                feet.append(foot(doc))
            doc.op("attach_audio", clip=film)
            joined = doc.sync(clips=[anchor, film], anchor=anchor)["synced"][0]
            score("Y3", first["moved"] and one["drift_corrected"] is False and one["speed"] == 1
                  and speed == 1 and "Attach Audio" in one.get("drift_note", "")
                  and one["residual_ms"] == one["drift_ms"] and not second["moved"]
                  and "Attach Audio" in second["synced"][0].get("drift_note", "") and clean
                  and all("Attach Audio" in f for f in feet) and cleared == "" and joined["drift_corrected"]
                  and doc.clip(film).get("speed", 1) != 1,
                  f"{one.get('drift_note')} speed {one['speed']}, the clip's {speed}; again moved "
                  f"{second['moved']}; at the foot {feet}; attached: ×{joined['speed']}")
            doc.close()
    finally:
        run.stop()


def scoped(binary, wanted, files, logs):
    run = launch(binary, logs)
    doc = Doc(run.client, "scoped", files)
    try:
        inner = doc.place("film", 0, 0)
        nested = doc.nest(inner)
        nest = doc.clip(nested)["source"]["project"]
        doc.op("move_clip", clips=[nested], delta=6 * SEC)
        doc.op("set_playhead", t=8 * SEC)
        media = doc.project()["media"][0]
        payload = {"clips": [{"track": 0, "start": 0, "duration": SEC, "id": 1,
                              "source": {"kind": "media", "media": media["id"], "in": 0}}],
                   "media": [media]}
        calls = {"split": {}, "freeze_frame": {"clip": inner}, "paste": {"payload": payload}}

        def inside():
            """The starts in the nest, read from the timeline."""
            clips = next(n for n in doc.project()["nests"] if n["id"] == nest)["clips"]
            return sorted(c["start"] / SEC for c in clips)

        if "N1" in wanted:
            before = doc.text()
            said = {tool: doc.fails(tool, scope=nest, **a) for tool, a in calls.items()}
            want = (f"at is required here: scope names nest {nest}, which isn't open, and the "
                    "playhead is counted from the timeline's zero")
            score("N1", all(want in x for x in said.values()) and doc.text() == before,
                  json.dumps({k: v[:170] for k, v in said.items()}))
        if "N2" in wanted:
            out = {}
            for tool, a in calls.items():
                doc.op(tool, scope=nest, at=2 * SEC, **a)
                given = inside()
                doc.op("undo")
                doc.op("set_scope", clip=nested)
                said = doc.fails(tool, scope=nest, **a)
                doc.op("set_scope")
                opened = inside() if said.startswith("ANSWERED") else said
                if opened != said:
                    doc.op("undo")
                out[tool] = (given, opened)
            doc.op("split", clips=[nested])
            timeline = sorted(c["start"] / SEC for c in doc.project()["clips"])
            want = {"split": [0, 2], "freeze_frame": [0, 2, 4], "paste": [0, 2]}
            score("N2", all(out[t] == (w, w) for t, w in want.items()) and timeline == [6, 8],
                  json.dumps({**out, "the timeline": timeline}))
    finally:
        doc.close()
        run.stop()


def app_rows(binary, rows, out):
    sync.WORK = out
    out.mkdir(parents=True, exist_ok=True)
    files = fixtures()
    if set(rows) & {"Y1", "Y2", "Y3"}:
        files.update(sync_fixtures())
    logs = []
    groups = [(fades, ["F1"]), (transcribing, ["T1", "T2", "T3", "T4"]), (unread, ["U1"]),
              (syncing, ["Y1", "Y2", "Y3"]), (scoped, ["N1", "N2"])]
    wanted = [(body, [r for r in own if r in rows]) for body, own in groups]

    def one(group):
        body, own = group
        try:
            body(binary, own, files, logs)
        except Exception as error:  # an instrument failure is a scored failure of the rest
            for row in own:
                if row not in results:
                    score(row, False, f"not run: {type(error).__name__}: {error}")

    # The transcriptions share the screen's front window with nothing else.
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, [g for g in wanted if g[1] and g[0] is not transcribing]))
    for group in wanted:
        if group[1] and group[0] is transcribing:
            one(group)
    if "Z1" in rows:
        lines = [line for path in logs for line in Path(path).read_text(errors="replace").splitlines()
                 if "Frame Job: " in line]
        score("Z1", bool(logs) and not lines, f"{len(logs)} logs; {lines[:3]}")


def own_core(tree):
    """The copy's `core`, a link to the tree's, made a folder of its own with its artifacts."""
    (tree / "core").unlink()
    shutil.copytree(ROOT / "core", tree / "core", ignore=shutil.ignore_patterns("target"))
    (tree / "core/target").mkdir()
    subprocess.run(["cp", "-cRp", str(ROOT / "core/target/release"),
                    str(tree / "core/target/release")], check=True)


def mutant(name, here):
    """Scores the mutant's rows; why not when it could not be performed."""
    rows, edits = MUTANTS[name]
    on_probe = all(row in PROBE_ROWS for row in rows)
    if on_probe:
        tree = here / "tree"
        shutil.copytree(ROOT / "app/Sources", tree / "app/Sources")
    else:
        made, why = tree_copy.make_copy(str(here / "tree"))
        if made is None:
            return why
        tree = Path(made)
        if any(file.startswith("core/") for file, _, _ in edits):
            own_core(tree)
    for file, before, after in edits:
        path = tree / file
        if not path.resolve().is_relative_to(tree.resolve()):
            return f"{file} is the tree's own file, linked into the copy"
        text = path.read_text()
        if text.count(before) != 1:
            return f"{file}: `{before}` found {text.count(before)} times"
        path.write_text(text.replace(before, after))
    if on_probe:
        return probe_rows(rows, tree / "app/Sources", here)
    app, why = tree_copy.build_app(tree, APP_WALL)
    if app is None:
        return why
    app_rows(proof_app.executable(app), rows, here / "app")
    return next((detail for _, detail in results.values() if detail.startswith("not run")), None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--app")
    args = parser.parse_args()
    rows = [r for r in ROWS if not args.only or r in args.only.split(",")]
    here = BASE / (args.mutant or ("only-" + "-".join(rows) if args.only else "plain"))
    if here.exists():
        tree_copy.remove_tree(str(here))
    here.mkdir(parents=True)
    why = None
    if args.mutant:
        rows = MUTANTS[args.mutant][0]
        why = mutant(args.mutant, here)
    else:
        on_probe = [r for r in rows if r in PROBE_ROWS]
        if on_probe:
            probe_rows(on_probe, ROOT / "app/Sources", here)
        if [r for r in rows if r in APP_ROWS]:
            binary = Path(args.app) if args.app else proof_app.binary()
            if binary.suffix == ".app":
                binary = proof_app.executable(binary)
            app_rows(binary, [r for r in rows if r in APP_ROWS], here / "app")
    for row in rows:
        ok, detail = results.get(row, (False, "never scored"))
        print(f"{row} {'pass' if ok else 'fail'} — {detail}")
    passed = [row for row in rows if results.get(row, (False,))[0]]
    print(f"scores: {len(passed)}/{len(rows)}")
    if args.mutant:
        if (here / "tree").exists():
            tree_copy.remove_tree(str(here / "tree"))
        if why:
            print(f"mutant {args.mutant}: the control could not be performed — {why}")
            return 2
        print(f"MUTANT {args.mutant} {'SURVIVED: ' + ', '.join(passed) if passed else 'CAUGHT'}")
        return 1 if passed else 0
    return 0 if len(passed) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
