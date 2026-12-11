#!/usr/bin/env python3
"""Builds one Frame Job feature video from a storyboard (road map "feature-videos" FV0, spec §11
FV-22…FV-34; how to write one: tools/demo-video/STYLE.md).

    python3 tools/demo-video/build.py prototype            # record a take, assemble, export
    python3 tools/demo-video/build.py prototype --reuse    # assemble the last take again
    python3 tools/demo-video/build.py prototype --plan     # voice the lines and time them
    python3 tools/demo-video/build.py prototype --check    # resolve the story's targets

A storyboard (tools/demo-video/stories/<name>.py, `STORY`) is a title, an explainer drawn as
motion graphics (a "short" video may have none), the app beats (narration plus demo-driver steps)
and an outro. The build:

1. speaks every line first (`voice.py`: macOS `say`, or ElevenLabs' house voice), so each beat's
   length is known before recording;
2. records ONE take (`record.py`): a renamed copy of the tree's Release app (`make app` first)
   comes to the front with the story's project, and a second renamed copy records its display
   with the system audio while each app beat runs as one `demo_run`, held until its narration
   has room. It waits for --idle seconds without input first (at most --idle-limit), and input
   during an attempt spoils it: it is taken again, up to --attempts times;
3. assembles the cut in the second copy (`assemble.py`): the title, the explainer, the recording
   cropped to the window's content with the pointer drawn from the run's log, chips, zooms, the
   listen beats' own sound, the narration over a music bed, captions and the outro; exports it
   (HEVC 10-bit at −14 LUFS) and measures each listen beat's tone in the export;
4. writes report.json (the take, the spend, the export, every finding) and the sidecars.

A take prints `worst case N s` before it takes the screen lock (FV-25). Stop a build only with
SIGTERM (or SIGHUP) to its pid: its clean-up then runs; SIGKILL leaves instances, lent keys and
copies' domains behind.

Footage and output live outside the repository, in $FJ_DEMO_VIDEOS (default
~/devel/framejob-videos): footage/ in, out/<slug>/ out.
"""

import argparse
import datetime
import importlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import assemble  # noqa: E402
import cues  # noqa: E402
import record  # noqa: E402
import spend  # noqa: E402
import take  # noqa: E402
import voice  # noqa: E402

VIDEOS = take.VIDEOS
# The house narrator: ElevenLabs' premade "Matilda", chosen by ear for Doctored's videos
# (2026-12-05). `--voice say` is the free fallback.
HOUSE_VOICE = "elevenlabs:XrExE9yKIg1WjnnlVkGX"
LOUDNESS = -14.0
LOGS = (("subject.log", "take"), ("recorder.log", "take"), ("assembler.log", "assembly"))


def log(*parts):
    take.log(*parts)


def load_story(name):
    """The story module's `STORY`, with its defaults and its beats resolved."""
    sys.path.insert(0, str(HERE / "stories"))
    story = importlib.import_module(name).STORY
    story.setdefault("format", "long")
    story.setdefault("explain", [])
    story.setdefault("media", [])
    beats = story["beats"]() if callable(story.get("beats")) else story.get("beats", [])
    return story, beats


def plan(story, beats, spec):
    """Speaks every line in the voice `spec` names (cached in $FJ_DEMO_VIDEOS/voices) and fixes
    the explainer's beats and each app beat's least length. A listen beat speaks nothing."""
    voices = str(VIDEOS / "voices")
    story["_intro_wav"], spoken = voice.speak(story["intro"], voices, spec)
    floor = cues.INTRO_FLOOR.get(story["format"], cues.INTRO_FLOOR["long"])
    story["_intro_len"] = max(floor, spoken + cues.VOICE_LEAD + 0.9)
    at = 0.0
    for beat in story["explain"]:
        beat["_wav"], beat["_vo"] = voice.speak(beat["say"], voices, spec)
        beat["_start"] = at
        beat["_len"] = max(cues.VOICE_LEAD + beat["_vo"] + beat.get("tail", 0.8),
                           beat.get("min", 0))
        at += beat["_len"]
    story["_explain_len"] = at
    for beat in beats:
        if beat.get("listen"):
            beat["_wav"], beat["_vo"] = None, 0.0
            beat["_floor"] = max(beat["min"], beat.get("tail", 0.7))
        else:
            beat["_wav"], beat["_vo"] = voice.speak(beat["say"], voices, spec)
            beat["_floor"] = max(cues.VOICE_LEAD + beat["_vo"] + beat.get("tail", 0.7),
                                 beat.get("min", 0))
        beat["_estimate"] = max(beat["_floor"], cues.beat_seconds(beat))
        beat["_cut_estimate"] = max(beat["_floor"], cues.beat_seconds(beat, cut=True))
    story["_outro_wav"], spoken = voice.speak(story["outro"]["say"], voices, spec)
    story["_outro_len"] = max(4.0, spoken + cues.VOICE_LEAD + 1.4)


def findings(report, saved, work):
    """Every problem the build saw, for the batch's filer (FV-32)."""
    out = []

    def add(kind, where, what):
        out.append({"kind": kind, "where": where, "what": what})

    for row in report.get("dialog_overflows", []):
        default = ("" if row.get("too_tall") or not row.get("taller_than_default") else
                   f", taller than the default {cues.DEFAULT_CONTENT[1]} pt content")
        add("dialog-too-tall", "take",
            f"{row['title']!r} ({row['controller']}) is {row['width']} x {row['height']} pt in "
            f"{row['content'][0]} x {row['content'][1]} pt of content{default}, past "
            f"{row['past']}")
    if saved.get("cursor_problem"):
        add("cursor-problem", "take", saved["cursor_problem"])
    for kind, what in report.get("warnings", []):
        add(kind, "assembly", what)
    loudness = ((report.get("export") or {}).get("loudness") or {}).get("integrated_lufs")
    if not isinstance(loudness, (int, float)) or abs(loudness - LOUDNESS) > 0.5:
        add("loudness", "assembly", f"the export's integrated loudness is {loudness} LUFS, not "
                                    f"{LOUDNESS:g} within 0.5")
    if saved.get("owner_prefs_changed"):
        add("owner-prefs-changed", "take",
            f"keys of {take.OWNER_DOMAIN} moved: {saved['owner_prefs_changed']}")
    for name, where in LOGS:
        path = work / name
        lines = [line.strip() for line in path.read_text(errors="replace").splitlines()
                 if "Frame Job: " in line] if path.exists() else []
        if lines:
            add("parity-log", where, f"{name}: {lines[:3]}")
    if record.flat(saved.get("picture")):
        add("flat-picture", "take", f"the recorded content reads {saved.get('picture')}: a black "
                                    "or blank capture")
    if saved.get("audio_tracks") == 0:
        add("take-audio-missing", "take", "record_screen answered audio_tracks 0: the recording "
                                          "holds no system audio")
    for listen in report.get("listens", []):
        tone = listen.get("tone")
        if tone is None:
            continue
        inside, outside = tone.get("inside_db"), tone.get("outside_db")
        if inside is None or outside is None or inside - outside < assemble.TONE_MARGIN_DB:
            add("listen-not-heard", "assembly",
                f"beat {listen['beat']!r}: {tone['hz']} Hz reads {inside} dB inside its span "
                f"and {outside} dB outside, under {assemble.TONE_MARGIN_DB:g} dB apart")
    for row in report.get("caption_covers", []):
        left, top, right, bottom = row["box"]
        x, y = row["point"]
        add("caption-covers-press", "assembly",
            f"beat {row['beat']!r}: the caption bar (about x {left}–{right}, y {top}–{bottom}) is "
            f"over the press at ({x}, {y}), {row['at']} s into the cut: move the beat's caption")
    return out


def print_shows(beats):
    """One line per beat's show (FV-38): what it holds and for how long."""
    for beat in beats:
        if beat.get("show"):
            print(f"show: beat {beat['name']!r} holds {cues.show_name(beat['show'])} for "
                  f"{beat['show'].get('seconds', cues.SHOW_SECONDS):g} s", flush=True)


def main():
    take.on_signals()
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("story", help="a module in tools/demo-video/stories, e.g. prototype")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true",
                      help="voice the lines and print the timing; no take, no assembly")
    mode.add_argument("--reuse", action="store_true",
                      help="assemble the last take again instead of recording")
    mode.add_argument("--check", action="store_true",
                      help="resolve the story's targets on a background copy; voices nothing")
    parser.add_argument("--voice", default=os.environ.get("FJ_DEMO_VOICE"),
                        help="say[:<voice>] or elevenlabs:<voice id> (default $FJ_DEMO_VOICE, "
                             "else the story's voice, else the house voice, Matilda)")
    parser.add_argument("--idle", type=float, default=60.0,
                        help="seconds without keyboard or mouse input before a take (60)")
    parser.add_argument("--idle-limit", type=float, default=300.0,
                        help="the longest the idle wait may last before the build ends (300)")
    parser.add_argument("--attempts", type=int, default=3,
                        help="takes to try when input spoils one (3)")
    options = parser.parse_args()

    story, beats = load_story(options.story)
    cues.validate(story, beats)
    for where, line in cues.slash_lines(story, beats):
        print(f"warning: {where}: the voice reads \"/\" aloud: {line}", flush=True)
    out = VIDEOS / "out" / story["slug"]
    work = out / "work"
    (work / "takes").mkdir(parents=True, exist_ok=True)

    if options.check:  # before `plan`: voices nothing, reads no voice key, needs no timing
        print_shows(beats)
        with take.take_lock():
            return record.check(story, beats, work)

    taking = not options.plan and not options.reuse
    seconds = 0.0
    if taking:
        if any(b.get("listen") for b in beats) and take.output_muted():
            raise SystemExit("the Mac's sound output is muted, so the recording's system audio "
                             "would be silence and the story's listen beat could not be heard; "
                             "unmute the output and run it again. Nothing was voiced or recorded")
        if not take.screen_recording_granted():
            raise SystemExit("this process has no Screen Recording grant, which the recorder "
                             "copy records under; nothing was voiced or recorded")
        paths = record.make_media(story)
        seconds = (record.media_seconds(paths) if "assemblyai" in story.get("cloud", [])
                   and "cloud_seconds" not in story else 0.0)
        spend.require_room(spend.reserve(story, options.attempts, seconds))
    spec = options.voice or story.get("voice") or HOUSE_VOICE
    plan(story, beats, spec)
    if taking:
        print(f"worst case {record.worst_case(beats, options.idle_limit, options.attempts)} s",
              flush=True)
    recorded = sum(b["_estimate"] for b in beats)
    after_cuts = sum(b["_cut_estimate"] for b in beats)
    log(f"voice {spec}; planned: intro {story['_intro_len']:.1f} s, explainer "
        f"{story['_explain_len']:.1f} s, {len(beats)} app beats of at least "
        f"{sum(b['_floor'] for b in beats):.1f} s (about {after_cuts:.1f} s"
        + (f" cut, {recorded:.1f} s recorded" if recorded - after_cuts > 0.05 else "")
        + f"), outro {story['_outro_len']:.1f} s")
    estimate = (story["_intro_len"] + story["_explain_len"] + after_cuts
                + story["_outro_len"] - cues.CARD_OVERLAP)
    low, high = cues.FORMAT_SECONDS[story["format"]]
    log(f"format {story['format']}: about {estimate:.0f} s"
        + ("" if low <= estimate <= high else f", outside its {low}-{high} s"))
    if options.plan:
        for beat in beats:
            cut = beat["_estimate"] - beat["_cut_estimate"]
            print(f"  {beat['name']}: voice {beat['_vo']:.1f} s, at least {beat['_floor']:.1f} s, "
                  f"about {beat['_cut_estimate']:.1f} s"
                  + (f" ({cut:.1f} s of waits cut)" if cut > 0.05 else "")
                  + (" (listen)" if beat.get("listen") else "")
                  + (f" (shows {cues.show_name(beat['show'])} "
                     f"{beat['show'].get('seconds', cues.SHOW_SECONDS):g} s)"
                     if beat.get("show") else ""))
        print_shows(beats)
        return 0
    if options.reuse:
        with open(work / "take.json") as f:
            saved = json.load(f)
        short = [b["name"] for b, m in zip(beats, saved["marks"])
                 if m["end"] - m["start"] < b["_floor"] - 0.05]
        if short:
            raise SystemExit(f"the narration now outruns the take's beats {short}: record a "
                             "new take (no --reuse)")
    else:
        with take.take_lock():
            saved = record.record(story, beats, work, options.idle, options.idle_limit,
                                  options.attempts, seconds)
        log(f"take {saved['attempt']}: history {saved['history']}; owner prefs changed: "
            f"{saved['owner_prefs_changed'] or 'none'}")
    if any(b.get("listen") for b in beats) and saved.get("audio_tracks") == 0:
        raise SystemExit("the recording holds no sound (record_screen answered audio_tracks 0), "
                         "and the story has a listen beat; nothing was assembled")
    with open(work / "run-log.json") as f:  # a --reuse take's too (spec §11 FV-59)
        panels = cues.system_panels(json.load(f))
    if panels:
        raise SystemExit(record.system_panel_refusal(panels))
    began = time.monotonic()
    with take.take_lock():
        assembled = assemble.assemble(story, beats, saved, work, out)
    log(f"assembled and exported in {time.monotonic() - began:.0f} s (the export "
        f"{assembled['export_seconds']:.0f} s)")
    taken = {k: saved.get(k) for k in ("movie", "attempt", "recorded_seconds", "audio_tracks",
                                       "history", "project", "exports", "owner_prefs_changed",
                                       "launch", "content", "picture", "input_resets")}
    spent = saved.get("spend") or {}
    report = {"slug": story["slug"],
              "built": datetime.datetime.now().isoformat(timespec="seconds"),
              "format": story["format"], "pages": story.get("pages", []),
              "media": story.get("media", []), "take": taken,
              "spend": {"assemblyai": spent.get("assemblyai"),
                        "anthropic": spent.get("anthropic"), "dollars": spent.get("dollars"),
                        "ledger_total": spend.total()},
              "assembly_seconds": round(time.monotonic() - began, 1)}
    report.update(assembled)
    with open(work / "run-log.json") as f:
        report["dialogs"], report["dialog_overflows"] = cues.dialog_report(json.load(f))
    report["findings"] = findings(report, saved, work)
    for row in report["findings"]:
        log(f"finding {row['kind']} ({row['where']}): {row['what']}")
    with open(out / "report.json", "w") as f:
        json.dump(report, f, indent=1, default=str)
    print(json.dumps(report, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
