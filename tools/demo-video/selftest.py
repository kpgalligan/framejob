#!/usr/bin/env python3
"""The feature-video pipeline's pure rows (road map "feature-videos" FV0, spec §11 FV-34).

    python3 tools/demo-video/selftest.py

Runs in `make test`: no app, no ffmpeg, no network, nothing written outside a scratch folder.

- S1: `fjcursor.from_run` writes the run's moves, clicks and shortcuts over the recording's
  geometry, a bare key left out.
- S2: `cues.segments` splits a beat at its cues, drops the builder's keys and resolves a panel's
  `$EXPORTS/<name>`; `cues.step_seconds` counts a glide and a press, an `expect`, a cut wait's
  keep and a `type` step's text, and nothing for a cue.
- S3: `cues.wait_cuts` keeps a cut wait's two ends and starts after the narration;
  `cues.on_timeline` slides a later time left by the cut and lands a time inside on its cut point.
- S4: `cues.caption_cues` holds a cue to the next one's start with no gap and no overlap.
- S5: `cues.dialog_report` keeps one row per dialog and size and lists the too-tall one.
- S6: `cues.listen_spans`, and `cues.validate`'s listen refusals, one row each: `say`, no `min`,
  a `cut` wait, a `cue` step, `tone` off a listen beat, `tone` with `min` under 2.
- S7: `spend` on a scratch ledger: the cap refusal, the Anthropic sum with an unpriced line,
  `ASSEMBLYAI_PER_HOUR` equal to `AssemblyAIRates` read from app/Sources/CloudEstimate.swift, and
  a story naming AssemblyAI with no `cloud_seconds` priced from the media's seconds by both the
  reserve and the take's ledger line (`take_line`).
- S8: `take.clear_domain` refuses the owner's and any other domain and takes the two copies' and
  a tagged subject's (a stub runs `defaults`); `take`'s tag rule.
- S9: `cues.crop` for a 16:9 content and a taller one.
- S10: every `graphics/fj-*.js` has `meta`, `schema` and `render`, no `Doctored` and no `dr-`,
  and the title's and outro's wordmark paths equal the JSON's.
- S11: `take.lend_keys` and `withdraw_keys` over scratch folders (modes, a missing key's
  sentence), and `stories/prototype.py` passing `cues.validate` with `voice` "say".
- S12: `record.worst_case`'s arithmetic, `record.wait_for_idle`'s sentence at its limit (the idle
  clock and its log line stubbed), `record.display_index` (main, the other of two, three refused),
  `take.output_muted` over a stubbed `osascript` (true, false, `missing value`, a failure), and
  `take.on_signals` (a child that calls it and sleeps inside `try`/`finally`
  is sent SIGTERM: its `finally` wrote its file and it exited 143).
- S13: `cues.beat_seconds` over a beat with cues (spec §11 FV-36): a cue moves the clock on to
  its words' time on the narration, a passed cue leaves it, and with `cut` a cut wait counts its
  keep.
- S14: `cues.chip_time` (spec §11 FV-38): a move then a later click puts the move's chip at its
  rest and the click's at its own press; a move with no `move` rows at its begin. `S14
  beat-end` (FV-42): a beat's last step with a `down` logged after the beat's end and before
  the next beat's first step keeps its chip inside the beat.
- S15: `cues.validate`'s show refusals, one row each (a stray key, a file not
  `$EXPORTS/<name>`, a kind outside `SHOW_KINDS`, a file no panel saved in this beat or an
  earlier one, `seconds` under 2, `label` and `text` not strings), and one accepted (FV-37).
- S16: `cues.show_span` (the span; a beat whose last step began inside it refused),
  `cues.shown_file` (kept; not listed; listed and absent) and `record.keep_exports` replacing
  an older folder, on scratch. `S16 keep-failed` (FV-42): a copy that writes one file and
  raises leaves the older folder whole and no `exports.new`, and the call raises.
- S17: `cues.beat_seconds` and `cues.beat_end` with a show, and `cues.show_layout` for a
  1920 x 1080 file and a 480 x 270 one.
- S18: `cues.slash_lines`: one row per place (intro, explainer beat, beat, outro), none for a
  listen beat or a clean story.
- S19: `graphics/fj-card.js`'s text pins: the footer's `xml:space="preserve"`, no fixed
  `x0 + pad + 300 * u` column, `measureText(` on the label.
- S20: `assemble.playable` (spec §11 FV-42) over a stubbed `run`: `S20 bound` the ffmpeg call
  carries a timeout of at least 60 s, `S20 expired` a `TimeoutExpired` is refused in a sentence
  naming the file.
- S21 (spec §11 FV-52): `S21 keycap` `cues.keycap` and `cues.key_chip` (a shortcut's keycap, a
  bare key's and opt with a letter's none, a dict chip kept, `"chip": False` none); `S21 crowded`
  `cues.thin_chips` (an automatic keycap chip under 0.65 s before the next kept chip or a show
  dropped, at 0.65 s kept, an authored chip never dropped, 3-tuples answered); `S21 refused`
  `cues.validate` refusing `"chip": False` on a menu and a click step, and taking it on a key step.
- S22 (FV-53): `voice.sentences` keeps "Rec. 709" and "No. 2" whole and "U.S. Web", splits "No.
  It does.", by shares and over a scratch `.alignment.json`.
- S23 (FV-54): `cues.show_fit`: `S23 exact` a movie and a still ending at the show's end whole,
  `S23 slack` a movie 0.08 s short whole and 0.2 s short short, `S23 kinds` a longer movie and a
  shorter still trimmed.
- S24 (FV-55): `S24 box` `cues.caption_box` (the default bar, `y` 310, two lines) and
  `fj-caption.js`'s constants still there; `S24 point` `cues.canvas_point` puts a 16:9 content's
  corners on the canvas's; `cues.caption_covers`: `S24 covers` a covered press reported with its
  beat and an uncovered one not, `S24 zoomed` none in a zoomed beat or under a focus, `S24 time`
  none outside the caption's span.
- S25 (FV-56): `cues.plot_at` for a waveform and a parade's wells, and its four constants equal
  to `ScopesPanelView.width`, `ScopeSlotView.inset`, `WaveformTraceView.gutter` and
  `ParadeView.gap` read from app/Sources.
- S26 media (spec §11 FV-59): `cues.segments` resolves a panel's `$MEDIA/<name>` under the media
  folder; `cues.validate` refuses an open panel's file that is `$EXPORTS/<name>`, a `$MEDIA`
  name neither `media` nor `unimported` lists, an `unimported` name `media` lists too and a
  `cancel` answer, and takes an open of a `media` and of an `unimported` name with a save.
- S27 panels (FV-59): `cues.system_panels` answers only the `dialog` rows whose `file_panel` is
  true.
- S28 root (FV-59): `take.private_reason` with its defaults refuses a path under the real home,
  under the temporary folder and under `/private`, `/var` and `/tmp`, each in its own words, and
  takes `DEMO_ROOT`, writing nothing; then, with a scratch `home` and `temp` and no system
  prefixes, `take.demo_folder` empties a scratch root and makes it 0700, and refuses a root under
  the home (naming it) and a symlinked root.
- S29 shown (FV-59): `take.shown` refuses a `..` that leaves the folder and a sibling sharing its
  prefix and takes a path inside; `record.outside_media` finds a media's, an original's and a
  cursor file's path outside the folder and not one inside. `S29 layout`: `record.subject_paths`
  over the take's layout answers its six paths inside the shown folder, and refuses the attempt
  folder passed as the shown one (naming the bundle), a `launch` path outside and a `secrets`
  inside the shown folder.
- S30 targets (FV-61): `cues.targets` leaves a `scroll` step's target out and keeps a click's.

Exit 1 on any failed row. The last line names the failed rows (`FAILED [...]`), which
`tools/proof/demo_video_mutants.py` reads.
"""

import json
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "stories"))

import assemble  # noqa: E402
import cues  # noqa: E402
import fjcursor  # noqa: E402
import record  # noqa: E402
import spend  # noqa: E402
import take  # noqa: E402
import voice  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def row(name, body):
    try:
        body()
    except Exception as error:  # noqa: BLE001 - a row's failure, never the run's
        check(name, False, f"{type(error).__name__}: {error}")


def refused(body, words):
    """None when `body` raises SystemExit carrying `words`; else what happened."""
    try:
        body()
    except SystemExit as error:
        return None if words in str(error) else str(error)
    return "not refused"


SCRATCH = Path(tempfile.mkdtemp(prefix="fj-demo-selftest-"))


def s1():
    base = SCRATCH / "base.fjcursor"
    base.write_text(json.dumps({"version": 1, "anchor_host_us": 10_000_000, "source": "display",
                                "source_frame": [0, 0, 144000, 90000], "movie_size": [2880, 1800],
                                "moves": {"t": [], "x": [], "y": []}}))
    log = [{"kind": "move", "t": 9.5, "x": 100, "y": 100},
           {"kind": "move", "t": 10.5, "x": 200.5, "y": 150},
           {"kind": "down", "t": 11.0, "x": 200.5, "y": 150, "button": 0, "count": 1},
           {"kind": "up", "t": 11.1, "x": 200.5, "y": 150, "button": 0, "count": 1},
           {"kind": "key", "t": 12.0, "keys": "cmd+z", "code": 6},
           {"kind": "key", "t": 12.5, "keys": "b", "code": 11}]
    out = SCRATCH / "made.fjcursor"
    landed = fjcursor.from_run(str(base), log, str(out))
    made = json.loads(out.read_text())
    ok = (made["moves"]["t"] == [0, 500_000] and made["moves"]["x"] == [10000, 20050]
          and made["clicks"]["down"] == [1, 0] and made["clicks"]["t"] == [1_000_000, 1_100_000]
          and made["keys"]["shortcut"]["keys"] == ["cmd+z"] and landed["keys_left_out"] == ["b"]
          and made["in_picture"] is False and made["source_frame"] == [0, 0, 144000, 90000])
    check("S1", ok, f"{landed}")


def s2():
    beat = {"steps": [{"action": "wait", "seconds": 0.4},
                      {"cue": "Press E", "lead": 0.3},
                      {"action": "click", "target": {"ruler": 2}, "chip": {"text": "x"},
                       "late": True},
                      {"action": "panel", "answer": "save", "file": "$EXPORTS/a.mp4",
                       "ahead": True}]}
    parts = cues.segments(beat, "/tmp/take/Exports")
    cue_first = cues.segments({"steps": [{"cue": "Go"}, {"action": "key", "keys": "q"}]})
    ok = (len(parts) == 2 and parts[0][0] is None and parts[1][:2] == ("Press E", 0.3)
          and parts[1][2][0] == {"action": "click", "target": {"ruler": 2}}
          and parts[1][2][1]["file"] == "/tmp/take/Exports/a.mp4"
          and cue_first[0][2] == [{"action": "wait", "seconds": 0, "settle": 0}])
    wait = {"action": "wait", "until": "idle", "expect": 10, "cut": {"keep": 1.5}}
    seconds = (cues.step_seconds({"action": "click", "target": {}}),
               cues.step_seconds({"action": "key", "keys": "a", "settle": 0.2}),
               cues.step_seconds(wait), cues.step_seconds(wait, cut=True),
               cues.step_seconds({"action": "type", "text": "hello", "rate": 5}))
    want = (1.0, 0.26, 10.3, 1.8, 1.3)
    ok = (ok and all(abs(a - b) < 1e-9 for a, b in zip(seconds, want))
          and cues.step_seconds({"cue": "x"}) == 0.0)
    check("S2", ok, f"segments {[(p[0], len(p[2])) for p in parts]}, seconds {seconds}")


def s3():
    beat = {"_vo": 1.0, "steps": [{"action": "wait", "until": "idle", "cut": {"keep": 1.5}}]}
    marks = [{"start": 100.0, "end": 130.0}]
    log = [{"kind": "step", "action": "wait", "t": 125.0, "waited": 20.0}]
    cuts = cues.wait_cuts([beat], marks, log)
    a, b, waited, _ = cuts[0]
    ok = len(cuts) == 1 and abs(a - 106.0) < 1e-9 and abs(b - 124.5) < 1e-9 and waited == 20.0
    late = cues.on_timeline(128.0, cuts, 10.0, 100.0)
    inside = cues.on_timeline(110.0, cuts, 10.0, 100.0)
    ok = ok and abs(late - (10 + 28 - 18.5)) < 1e-9 and abs(inside - 16.0) < 1e-9
    # a cut never starts before the narration ends: a long line moves its start
    talky = dict(beat, _vo=10.0)
    later = cues.wait_cuts([talky], marks, log)[0]
    ok = ok and abs(later[0] - (100 + cues.VOICE_LEAD + 10 + 0.4)) < 1e-9
    check("S3", ok, f"cut {a:.2f}-{b:.2f}, after it {late:.2f}, inside it {inside:.2f}")


def s4():
    fake = str(SCRATCH / "none.m1.wav")  # no alignment beside it: shares of the line
    lines = [(0.0, "One two. Three four five six.", fake, 2.0),
             (2.5, "Seven.", fake, 0.5),
             (10.0, "Eight nine.", fake, 1.0)]
    made = cues.caption_cues(lines)
    gaps = [(made[i][1], made[i + 1][0]) for i in range(len(made) - 1)]
    touching = all(b == a or a - b > cues.HOLD - 1e-9 for b, a in gaps)
    no_overlap = all(b <= a + 1e-12 for b, a in gaps)
    ok = (len(made) == 4 and touching and no_overlap and made[0][1] == made[1][0]
          and made[1][1] == made[2][0] and abs(made[2][1] - (2.5 + cues.VOICE_LEAD + 0.5
                                                            + cues.HOLD)) < 1e-9)
    check("S4", ok, f"{[(round(a, 2), round(b, 2)) for a, b, _ in made]}")


def s5():
    def dialog(height, past_bottom):
        return {"kind": "dialog", "t": 1.0, "title": "Export", "controller": "ExportSheet",
                "modal": False, "panel": False, "frame": [0, 0, 500, height],
                "content": [0, 0, 1280, 720],
                "past": {"top": 0, "bottom": past_bottom, "left": 0, "right": 0}}

    log = [dialog(400, 0), dialog(400, 0.4), dialog(760, 40)]
    dialogs, overflows = cues.dialog_report(log)
    ok = (len(dialogs) == 2 and len(overflows) == 1 and overflows[0]["height"] == 760
          and overflows[0]["too_tall"])
    check("S5", ok, f"{len(dialogs)} dialogs, {len(overflows)} past the content")


def base_story(**beat):
    listen = dict({"name": "Hear", "listen": True, "min": 3, "steps": [
        {"action": "key", "keys": "space"}]}, **beat)
    return {"slug": "t", "title": {}, "intro": "x", "outro": {"say": "y"}, "about": {},
            "beats": [], "media": []}, [{"name": "Talk", "say": "Hi.", "steps": []}, listen]


def s6():
    story, beats = base_story(tone=1000)
    marks = [{"start": 0.0, "end": 2.0}, {"start": 2.0, "end": 6.0}]
    spans = cues.listen_spans(beats, marks, lambda host: host + 10)
    check("S6 spans", spans == [{"beat": "Hear", "from": 12.0, "to": 16.0, "hz": 1000}]
          and refused(lambda: cues.validate(story, beats), "") == "not refused", f"{spans}")
    cases = [
        ("S6 say", {"say": "No."}, "a listen beat has no say"),
        ("S6 min", {"min": None}, "a listen beat needs min"),
        ("S6 cut", {"steps": [{"action": "wait", "until": "idle", "cut": {}}]},
         "takes no cut wait"),
        ("S6 cue", {"steps": [{"cue": "now"}, {"action": "key", "keys": "space"}]},
         "takes no cue step"),
        ("S6 tone-off", None, "tone is only on a listen beat"),
        ("S6 tone-min", {"tone": 440, "min": 1.5}, "a tone beat needs min of at least 2 s"),
    ]
    for name, change, words in cases:
        if change is None:
            story, beats = base_story()
            beats[0]["tone"] = 500
        else:
            story, beats = base_story(**change)
            if beats[1].get("min") is None:
                del beats[1]["min"]
        why = refused(lambda: cues.validate(story, beats), words)
        check(name, why is None, why or words)


def s7():
    ledger = SCRATCH / "ledger.jsonl"
    spend.record(spend.line("a", 1, 3600, {"requests": 0, "dollars": 0.0, "unpriced": 0}), ledger)
    spend.record({"dollars": 19.5}, ledger)
    total = spend.total(ledger)
    capped = refused(lambda: spend.require_room(0.5, ledger), "of the $20.00 cap")
    room = refused(lambda: spend.require_room(0.27, ledger), "")
    usage = SCRATCH / "spend.jsonl"
    usage.write_text(json.dumps({"dollars": 0.25}) + "\n" + json.dumps({"dollars": None}) + "\n"
                     + json.dumps({"dollars": 0.5}) + "\n")
    summed = spend.anthropic(usage)
    swift = (REPO / "app" / "Sources" / "CloudEstimate.swift").read_text()
    rates = [float(re.search(rf"static let {name} = ([\d.]+)", swift).group(1))
             for name in ("perHour", "speakersPerHour")]
    reserve = spend.reserve({"cloud": ["assemblyai"], "cloud_seconds": 1800, "assistant": True},
                            2, 0)
    bare = {"slug": "b", "cloud": ["assemblyai"]}
    fallback = (spend.reserve(bare, 2, 1800),
                spend.take_line(bare, 2, 1800, summed)["assemblyai"]["dollars"],
                spend.take_line({"slug": "c"}, 2, 1800, summed)["assemblyai"]["dollars"])
    ok = (fallback == (0.23, 0.23, 0.0)
          and abs(total - 19.73) < 1e-9 and capped is None and room == "not refused"
          and summed == {"requests": 3, "dollars": 0.75, "unpriced": 1}
          and abs(spend.ASSEMBLYAI_PER_HOUR - sum(rates)) < 1e-9
          and abs(reserve - (2 * 0.115 + 2 * spend.ASSISTANT_RESERVE)) < 1e-9)
    check("S7", ok, f"total {total}, anthropic {summed}, rates {rates}, reserve {reserve}, "
                    f"no cloud_seconds {fallback}")


def s8():
    ran = []
    prefs = SCRATCH / "Preferences"
    prefs.mkdir()

    def stub(argv, **kwargs):
        ran.append(argv)
        return subprocess.CompletedProcess(argv, 0)

    refusals = []
    for name in ("com.kgalligan.FrameJob", "com.kgalligan.FrameJob.debug",
                 take.SUBJECT_ID + ".bad tag", take.SUBJECT_ID + ".", take.ASSEMBLY_ID + ".x",
                 "com.other.app", None):
        try:
            take.clear_domain(name, preferences=prefs, run=stub)
            refusals.append(f"{name}: not refused")
        except ValueError:
            pass
    tagged = take.SUBJECT_ID + ".check-123"
    (prefs / f"{tagged}.plist").write_text("x")
    for name in (take.SUBJECT_ID, take.ASSEMBLY_ID, tagged):
        take.clear_domain(name, preferences=prefs, run=stub)
    tags = []
    for kind, tag in (("subject", "bad tag"), ("subject", "x" * 41), ("assembly", "a"),
                      ("other", None)):
        try:
            take._identifier(kind, tag)
            tags.append(f"{kind} {tag!r}: not refused")
        except ValueError:
            pass
    ok = (not refusals and not tags and [argv[2] for argv in ran]
          == [take.SUBJECT_ID, take.ASSEMBLY_ID, tagged]
          and not (prefs / f"{tagged}.plist").exists()
          and take._identifier("subject", "check-1") == take.SUBJECT_ID + ".check-1")
    check("S8", ok, f"refusals left {refusals + tags}; deleted {[a[2] for a in ran]}")


def s9():
    geometry = {"source_frame": [0, 0, 172800, 111700], "movie_size": [3456, 2234]}
    wide = cues.crop(geometry, [224, 198, 1280, 720])
    tall = cues.crop(geometry, [224, 158, 1280, 800])
    ok = (abs(wide["scale"] - 0.75) < 1e-9 and wide["patch"]["crop"] == {
        "l": 448, "t": 396, "r": 448, "b": 398}
        and abs(wide["patch"]["y"] - 0.75) < 1e-9 and wide["patch"]["x"] == 0
        and abs(tall["scale"] - 0.675) < 1e-9 and tall["height"] == 1600)
    check("S9", ok, f"16:9 scale {wide['scale']:.3f} crop {wide['patch']['crop']}; taller scale "
                    f"{tall['scale']:.3f}")


def s10():
    wordmark = json.loads((REPO / "designs" / "design_handoff_app_brand"
                           / "frame-job-wordmark.json").read_text())
    names = sorted(p.name for p in (HERE / "graphics").glob("*.js"))
    wrong = []
    if not names or any(not name.startswith("fj-") for name in names):
        wrong.append(f"modules {names}")
    for name in names:
        text = (HERE / "graphics" / name).read_text()
        for needle in ("export const meta", "export const schema", "export function render"):
            if needle not in text:
                wrong.append(f"{name}: no {needle}")
        if not re.search(r'name: "Frame Job [A-Za-z0-9][A-Za-z0-9 ]*"', text):
            wrong.append(f"{name}: meta.name is not \"Frame Job …\"")
        if "doctored" in text.lower() or "dr-" in text or re.search(r"^\s*import\b", text, re.M):
            wrong.append(f"{name}: Doctored, dr- or an import")
    for name in ("fj-title.js", "fj-outro.js"):
        text = (HERE / "graphics" / name).read_text()
        letters = re.search(r'const LETTERS = "([^"]*)";', text)
        motif = re.search(r'const MOTIF = "([^"]*)";', text)
        if not letters or letters.group(1) != wordmark["letters"]:
            wrong.append(f"{name}: letters differ from the wordmark JSON's")
        if not motif or motif.group(1) != wordmark["motif"]["d"]:
            wrong.append(f"{name}: motif differs from the wordmark JSON's")
    check("S10", not wrong, f"{len(names)} modules" if not wrong else f"WRONG {wrong}")


def s11():
    owner, secrets = SCRATCH / "owner", SCRATCH / "secrets"
    owner.mkdir()
    (owner / "assemblyai-key").write_text("not-a-real-key-a")
    (owner / "anthropic-key").write_text("not-a-real-key-b")
    take.lend_keys(secrets, ["assemblyai", "anthropic"], owner=owner)
    modes = (stat.S_IMODE(secrets.stat().st_mode),
             stat.S_IMODE((secrets / "assemblyai-key").stat().st_mode),
             stat.S_IMODE((secrets / "anthropic-key").stat().st_mode))
    same = ((secrets / "assemblyai-key").read_bytes() == (owner / "assemblyai-key").read_bytes())
    take.withdraw_keys(secrets)
    gone = not list(secrets.iterdir())
    (owner / "anthropic-key").unlink()
    missing = refused(lambda: take.lend_keys(SCRATCH / "secrets2", ["anthropic"], owner=owner),
                      "the story needs anthropic")
    import prototype
    story = prototype.STORY
    beats = story["beats"]() if callable(story["beats"]) else story["beats"]
    valid = refused(lambda: cues.validate(story, beats), "")
    ok = (modes == (0o700, 0o600, 0o600) and same and gone and missing is None
          and valid == "not refused" and story.get("voice") == "say")
    check("S11", ok, f"modes {[oct(m) for m in modes]}, prototype {valid}, voice "
                     f"{story.get('voice')!r}")


def s12():
    beats = [{"_estimate": 10.0}, {"_estimate": 20.0}]
    recorded = record.recorded_seconds(beats)  # ceil(2 + 30 * 1.25 + 6) = 46
    worst = record.worst_case(beats, 300, 3)
    capped = record.recorded_seconds([{"_estimate": 1000.0}])
    clock = [0.0]

    def sleep(seconds):
        clock[0] += seconds

    logged = []
    why = refused(lambda: record.wait_for_idle(60, 300, clock=lambda: 0.0,
                                               now=lambda: clock[0], sleep=sleep,
                                               log=logged.append),
                  "no 60 s without keyboard or mouse input in 300 s; nothing was recorded. "
                  "Run it again when the Mac is free.")
    waited = clock[0]
    idle = refused(lambda: record.wait_for_idle(60, 300, clock=lambda: 61.0), "")
    indexes = [record.display_index(1, 1, [1, 2, 3]), record.display_index(2, 1, [1, 2])]
    try:
        record.display_index(3, 1, [1, 2, 3])
        indexes.append("three not refused")
    except RuntimeError as error:
        indexes.append("refused" if "not the main display" in str(error) else str(error))

    def osascript(code, out):
        return lambda argv, **kwargs: subprocess.CompletedProcess(argv, code, out, "")

    muted = [take.output_muted(run=osascript(code, out)) for code, out in
             ((0, "true\n"), (0, "false\n"), (0, "missing value\n"), (1, ""))]
    marker, ready = SCRATCH / "finally-ran", SCRATCH / "ready"
    child = subprocess.Popen([sys.executable, "-c", (
        "import sys, time\n"
        f"sys.path.insert(0, {str(HERE)!r})\n"
        "import take\n"
        "take.on_signals()\n"
        "try:\n"
        f"    open({str(ready)!r}, 'w').close()\n"
        "    time.sleep(60)\n"
        "finally:\n"
        f"    open({str(marker)!r}, 'w').write('done')\n")])
    deadline = time.monotonic() + 30
    while not ready.exists() and time.monotonic() < deadline and child.poll() is None:
        time.sleep(0.05)
    child.send_signal(signal.SIGTERM)
    code = child.wait(timeout=30)
    ok = (recorded == 46 and worst == 3 * (300 + 46 + record.ATTEMPT_OVERHEAD)
          + record.ASSEMBLY_ALLOWANCE and capped == 600 and why is None and 300 <= waited < 301
          and len(logged) == 1 and idle == "not refused" and indexes == [0, 1, "refused"]
          and muted == [True, False, False, False] and marker.exists() and code == 143)
    check("S12", ok, f"recorded {recorded}, worst {worst}, idle limit {why or 'refused'} after "
                     f"{waited:.2f} s, displays {indexes}, muted {muted}, child exited {code}, "
                     f"finally "
                     f"{'ran' if marker.exists() else 'did not run'}")


def s13():
    # No alignment file beside the line, so a word's time is its character share: 0.5 s each.
    beat = {"say": "0123456789abcdefghij", "_vo": 10.0, "_wav": "/nonexistent/line.m1.wav",
            "steps": [{"action": "wait", "seconds": 1, "settle": 0},
                      {"cue": "abc"},
                      {"action": "click", "target": {}},
                      {"cue": "f"},
                      {"action": "type", "text": "hello", "rate": 5},
                      {"action": "wait", "seconds": 3, "settle": 0},
                      {"cue": "j"},
                      {"action": "pick", "target": {}, "color": "#2a9d8f", "glide": 0.2},
                      {"action": "wait", "until": "idle", "expect": 10, "cut": {"keep": 1.5}}]}
    # The clock: 1.0, 5.2 at "abc", 6.2, 7.7 at "f", 9.0, 12.0, 12.0 at the passed "j", 12.85,
    # then the wait's 10.3 (1.8 cut).
    whole, cut = cues.beat_seconds(beat), cues.beat_seconds(beat, cut=True)
    ok = abs(whole - 23.15) < 1e-9 and abs(cut - 14.65) < 1e-9
    check("S13", ok, f"beat {whole:.4f} s, cut {cut:.4f} s")


def s14():
    log = [{"kind": "step", "action": "move", "t": 10.0},
           {"kind": "move", "t": 10.2, "x": 1, "y": 1},
           {"kind": "move", "t": 10.5, "x": 2, "y": 2},
           {"kind": "step", "action": "click", "t": 11.0},
           {"kind": "move", "t": 11.3, "x": 3, "y": 3},
           {"kind": "down", "t": 11.6, "x": 3, "y": 3},
           {"kind": "up", "t": 11.7, "x": 3, "y": 3},
           {"kind": "step", "action": "move", "t": 12.0}]
    times = [cues.chip_time(log, log[i], 13.0) for i in (0, 3, 7)]
    check("S14", times == [10.5, 11.6, 12.0], f"move {times[0]}, click {times[1]}, bare move "
                                              f"{times[2]}")
    # A beat's last step (20 s, the beat ending at 21 s), a press logged at 21.5 s, past the
    # beat's end and before the next beat's first step at 22 s: the chip stays at its rest.
    last = [{"kind": "step", "action": "move", "t": 20.0},
            {"kind": "move", "t": 20.4, "x": 1, "y": 1},
            {"kind": "down", "t": 21.5, "x": 1, "y": 1},
            {"kind": "up", "t": 21.6, "x": 1, "y": 1},
            {"kind": "step", "action": "click", "t": 22.0}]
    at = cues.chip_time(last, last[0], 21.0)
    check("S14 beat-end", at == 20.4, f"the beat's last step's chip at {at} (want 20.4)")


def show_story(show, first=None):
    """A story whose first beat saves a.png and whose second shows `show`; `first` replaces the
    first beat's show."""
    save = {"action": "panel", "answer": "save", "file": "$EXPORTS/a.png", "ahead": True}
    beats = [{"name": "Save", "say": "Saved.", "steps": [save, {"action": "click", "target": {}}]},
             {"name": "Show", "say": "There.", "steps": [{"action": "wait", "seconds": 1}],
              "show": show}]
    if first is not None:
        beats[0]["show"] = first
        del beats[1]["show"]
    return {"slug": "t", "title": {}, "intro": "x", "outro": {"say": "y"}, "about": {},
            "beats": [], "media": []}, beats


def s15():
    cases = [
        ("S15 keys", {"file": "$EXPORTS/a.png", "at": 1}, None, "takes no ['at']"),
        ("S15 file", {"file": "/tmp/a.png"}, None, 'is "$EXPORTS/<name>"'),
        ("S15 kind", {"file": "$EXPORTS/a.webm"}, None, "not one of"),
        ("S15 unsaved", None, {"file": "$EXPORTS/b.png"}, "no panel step"),
        ("S15 seconds", {"file": "$EXPORTS/a.png", "seconds": 1.5}, None,
         "seconds is a number of at least 2 s"),
        ("S15 label", {"file": "$EXPORTS/a.png", "label": 3}, None, "label is a string"),
        ("S15 text", {"file": "$EXPORTS/a.png", "text": None}, None, "text is a string"),
    ]
    for name, show, first, words in cases:
        story, beats = show_story(show, first)
        if first is not None:  # saved only by a LATER beat
            beats[1]["steps"].append({"action": "panel", "answer": "save",
                                      "file": "$EXPORTS/b.png", "ahead": True})
        why = refused(lambda: cues.validate(story, beats), words)
        check(name, why is None, why or words)
    story, beats = show_story({"file": "$EXPORTS/a.png", "seconds": 2.5, "label": "SAVED",
                               "text": "a.png"})
    why = refused(lambda: cues.validate(story, beats), "")
    check("S15 accepted", why == "not refused", why)


def s16():
    beat = {"name": "Show", "show": {"file": "$EXPORTS/a.png", "seconds": 2.0}}
    mark = {"start": 100.0, "end": 110.0}
    log = [{"kind": "step", "t": 101.0}, {"kind": "step", "t": 105.0},
           {"kind": "step", "t": 111.0}]
    span = cues.show_span(beat, mark, log)
    check("S16 span", abs(span[0] - 107.8) < 1e-9 and abs(span[1] - 109.8) < 1e-9, f"{span}")
    late = log + [{"kind": "step", "t": 108.5}]
    why = refused(lambda: cues.show_span(beat, mark, late), "no room for its 2 s show of a.png")
    check("S16 no-room", why is None, why or "refused")
    folder = SCRATCH / "kept-exports"
    folder.mkdir()
    (folder / "a.png").write_bytes(b"png")
    rows = [{"name": "a.png", "bytes": 3}]
    kept = cues.shown_file(beat, rows, folder)
    check("S16 kept", kept == folder / "a.png", f"{kept}")
    why = refused(lambda: cues.shown_file(beat, [{"name": "b.png", "bytes": 3}], folder),
                  "a.png is not among the take's exports ['b.png']")
    check("S16 unlisted", why is None, why or "refused")
    why = refused(lambda: cues.shown_file(beat, rows, SCRATCH / "no-exports"),
                  "does not hold it")
    check("S16 absent", why is None, why or "refused")
    work, exports = SCRATCH / "keep-work", SCRATCH / "keep-take" / "Exports"
    (work / "exports").mkdir(parents=True)
    (work / "exports" / "old.png").write_text("old")
    exports.mkdir(parents=True)
    (exports / "a.png").write_text("new")
    copy = record.keep_exports(exports, work)
    ok = (copy == work / "exports" and sorted(p.name for p in copy.iterdir()) == ["a.png"]
          and (copy / "a.png").read_text() == "new" and (exports / "a.png").exists())
    check("S16 keep_exports", ok, f"{sorted(p.name for p in copy.iterdir())}")
    failed = SCRATCH / "keep-failed"
    (failed / "exports").mkdir(parents=True)
    (failed / "exports" / "old.png").write_text("old")

    def broken(src, dst):
        Path(dst).mkdir(parents=True)
        (Path(dst) / "a.png").write_text("half")
        raise OSError("the disk filled")

    try:
        record.keep_exports(exports, failed, copy=broken)
        raised = False
    except OSError:
        raised = True
    older = failed / "exports"
    left = sorted(p.name for p in older.iterdir()) if older.is_dir() else None
    ok = (raised and left == ["old.png"] and (older / "old.png").read_text() == "old"
          and not (failed / "exports.new").exists())
    check("S16 keep-failed", ok, f"raised {raised}, exports {left}, exports.new "
                                 f"{'left' if (failed / 'exports.new').exists() else 'gone'}")


def s17():
    steps = [{"action": "wait", "seconds": 1, "settle": 0}]
    shown = {"steps": steps, "show": {"file": "$EXPORTS/a.png", "seconds": 2.5}}
    plain = {"steps": steps, "show": {"file": "$EXPORTS/a.png"}}
    seconds = (cues.beat_seconds(shown), cues.beat_seconds(plain), cues.beat_seconds({"steps": steps}))
    check("S17 seconds", all(abs(a - b) < 1e-9 for a, b in zip(seconds, (3.7, 4.2, 1.0))),
          f"{seconds}")
    ends = (cues.beat_end(10.0, 5.0, 13.0, shown), cues.beat_end(10.0, 5.0, 11.0, shown),
            cues.beat_end(10.0, 5.0, 13.0, {"steps": steps}))
    check("S17 end", all(abs(a - b) < 1e-9 for a, b in zip(ends, (15.7, 15.0, 15.0))), f"{ends}")
    full, small = cues.show_layout((1920, 1080)), cues.show_layout((480, 270))
    want = ((688 / 1080, [348.44, 172, 1223.11, 688]), (2.0, [480, 246, 960, 540]))
    ok = all(abs(got["scale"] - scale) < 1e-9 and got["x"] == 0 and abs(got["y"] + 24) < 1e-9
             and all(abs(a - b) < 0.01 for a, b in zip(got["window"], window))
             for got, (scale, window) in zip((full, small), want))
    check("S17 layout", ok, f"{[round(v, 2) for v in full['window']]}, "
                            f"{[round(v, 2) for v in small['window']]}")


def s18():
    story = {"intro": "Mark an In/out range.", "outro": {"say": "Cut and/or trim."},
             "explain": [{"name": "Why", "say": "A still / a loop."}]}
    beats = [{"name": "Range", "say": "Press I/O."}, {"name": "Hear", "listen": True, "min": 3}]
    lines = cues.slash_lines(story, beats)
    clean = cues.slash_lines({"intro": "Hi.", "outro": {"say": "Bye."},
                              "explain": [{"name": "Why", "say": "A still."}]},
                             [{"name": "Range", "say": "Press I."}])
    want = [("intro", "Mark an In/out range."), ("explainer beat 'Why'", "A still / a loop."),
            ("beat 'Range'", "Press I/O."), ("outro", "Cut and/or trim.")]
    check("S18", lines == want and clean == [], f"{[w for w, _ in lines]}, clean {clean}")


def s19():
    text = (HERE / "graphics" / "fj-card.js").read_text()
    footer = re.search(r'<text[^>]*xml:space="preserve"[^>]*>\$\{escapeXml\(props\.footer\)\}',
                       text)
    wrong = [w for w, bad in (("footer without xml:space", not footer),
                              ("x0 + pad + 300 * u", "x0 + pad + 300 * u" in text),
                              ("no measureText(label", "measureText(label, labelFont)" not in text))
             if bad]
    check("S19", not wrong, f"WRONG {wrong}" if wrong else "footer preserved, column measured")


def s20():
    seen = {}

    def ffmpeg(argv, **kwargs):
        seen.update(kwargs)
        return subprocess.CompletedProcess(argv, 0, "", "")

    folder = SCRATCH / "shown"
    movie = assemble.playable(SCRATCH / "a.gif", 3.0, folder, run=ffmpeg)
    timeout = seen.get("timeout")
    check("S20 bound", timeout is not None and timeout >= 60 and movie == folder / "a.mov",
          f"timeout {timeout}")

    def slow(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs.get("timeout"))

    try:
        assemble.playable(SCRATCH / "b.gif", 3.0, folder, run=slow)
        why = "not refused"
    except RuntimeError as error:
        why = str(error)
    words = "b.gif: ffmpeg did not make it playable within"
    check("S20 expired", why.startswith(words), why)


def s21_keycap():
    caps = [cues.keycap(keys) for keys in ("cmd+z", "ctrl+cmd+u", "cmd+shift+z", "cmd+up",
                                           "space", "opt+k")]
    chips = [cues.key_chip({"action": "key", "keys": "cmd+z"}),
             cues.key_chip({"action": "key", "keys": "space"}),
             cues.key_chip({"action": "key", "keys": "space",
                            "chip": {"text": "Space  ·  play"}}),
             cues.key_chip({"action": "key", "keys": "cmd+a", "chip": False})]
    ok = (caps == ["⌘Z", "⌃⌘U", "⇧⌘Z", "⌘Up", None, None]
          and chips == [{"label": "KEY", "text": "⌘Z"}, None,
                        {"label": "KEY", "text": "Space  ·  play"}, None])
    check("S21 keycap", ok, f"keycaps {caps}, chips {chips}")


def s21_crowded():
    a, b, c, d = ({"text": name} for name in "abcd")

    def thin(rows, shows=()):
        return cues.thin_chips(rows, shows)

    got = [thin([(0.0, 2.6, a, True), (0.56, 2.6, b, True)]),
           thin([(0.0, 2.6, a, True), (0.65, 2.6, b, True)]),
           thin([(0.0, 2.6, a, True), (0.56, 2.6, b, True), (1.12, 2.6, c, True)]),
           thin([(0.0, 2.6, a, True), (0.39, 2.6, b, False)]),
           thin([(0.0, 2.6, a, False), (0.39, 2.6, b, True)]),
           thin([(1.0, 2.6, d, True)], [0.5, 1.4])]
    want = [[(0.56, 2.6, b)],
            [(0.0, 2.6, a), (0.65, 2.6, b)],
            [(0.0, 2.6, a), (1.12, 2.6, c)],
            [(0.39, 2.6, b)],
            [(0.0, 2.6, a), (0.39, 2.6, b)],
            []]
    tuples = all(len(r) == 3 for rows in got for r in rows)
    check("S21 crowded", got == want and tuples,
          f"{[[r[2]['text'] for r in rows] for rows in got]}")


def chip_story(step):
    return {"slug": "t", "title": {}, "intro": "x", "outro": {"say": "y"}, "about": {},
            "beats": [], "media": []}, [{"name": "Go", "say": "Hi.", "steps": [step]}]


def s21_refused():
    words = 'beat \'Go\': "chip": False is a key step\'s alone (it drops the keycap chip)'
    whys = [refused(lambda: cues.validate(*chip_story(step)), words) for step in (
        {"action": "menu", "path": ["Edit", "Undo"], "chip": False},
        {"action": "click", "target": {"button": "OK"}, "chip": False})]
    taken = refused(lambda: cues.validate(*chip_story({"action": "key", "keys": "cmd+a",
                                                       "chip": False})), "")
    check("S21 refused", whys == [None, None] and taken == "not refused",
          f"menu {whys[0] or 'refused'}, click {whys[1] or 'refused'}, key {taken}")


def s22():
    text = ("Set Rec. 709 here. Pick No. 2 now. Simulate U.S. Web Coated. No. It does.")
    want = ["Set Rec. 709 here.", "Pick No. 2 now.", "Simulate U.S. Web Coated.", "No.",
            "It does."]
    shares = [part for _, _, part in voice.sentences(str(SCRATCH / "none.m1.wav"), text, 4.0)]
    (SCRATCH / "line.alignment.json").write_text(json.dumps({
        "characters": list(text),
        "character_start_times_seconds": [i * 0.01 for i in range(len(text))],
        "character_end_times_seconds": [(i + 1) * 0.01 for i in range(len(text))]}))
    aligned = voice.sentences(str(SCRATCH / "line.m1.wav"), text, 4.0)
    begins, at = [], 0
    for part in want:  # each part's first character, found in order
        begins.append(text.index(part, at))
        at = begins[-1] + len(part)
    timed = len(aligned) == len(want) and all(
        abs(a - begin * 0.01) < 1e-9 and abs(b - (begin + len(part)) * 0.01) < 1e-9
        for (a, b, part), begin in zip(aligned, begins))
    ok = shares == want and [part for _, _, part in aligned] == want and timed
    check("S22", ok, f"{shares}, aligned {'timed' if timed else 'NOT timed'}")


def s23_exact():
    got = (cues.show_fit(False, 10.0, 10.0), cues.show_fit(True, 10.0, 10.0))
    check("S23 exact", got == ("whole", "whole"), f"movie, still {got}")


def s23_slack():
    got = (cues.show_fit(False, 9.92, 10.0), cues.show_fit(False, 9.8, 10.0))
    check("S23 slack", got == ("whole", "short"), f"0.08 s short, 0.2 s short {got}")


def s23_kinds():
    got = (cues.show_fit(False, 12.0, 10.0), cues.show_fit(True, 5.0, 10.0),
           cues.show_fit(True, 12.0, 10.0))
    check("S23 kinds", got == ("trim", "trim", "trim"), f"longer movie, shorter and longer "
                                                        f"still {got}")


def s24_box():
    one = cues.caption_box("Hello there.")
    lifted = cues.caption_box("Hello there.", {"y": 310})
    two = cues.caption_box("x" * 80)
    js = (HERE / "graphics" / "fj-caption.js").read_text()
    missing = [n for n in ("default: 410", "default: 1536", "28 * u", "16 * u", "56 * u")
               if n not in js]
    ok = ((one[1], one[3]) == (906, 994) and (lifted[1], lifted[3]) == (806, 894)
          and two[3] - two[1] == 144 and abs((one[0] + one[2]) / 2 - 960) < 1e-9 and not missing)
    check("S24 box", ok, f"default {one}, y 310 {lifted}, two lines {two}, missing {missing}")


GEOMETRY = {"source_frame": [0, 0, 172800, 111700], "movie_size": [3456, 2234]}


def s24_point():
    shown = cues.crop(GEOMETRY, [224, 198, 1280, 720])
    corners = (cues.canvas_point(shown, 224, 198), cues.canvas_point(shown, 1504, 918))
    ok = all(abs(a - b) < 1e-9 for got, want in zip(corners, ((0, 0), (1920, 1080)))
             for a, b in zip(got, want))
    check("S24 point", ok, f"{corners}")


def covers(beats, marks, placed):
    """`cues.caption_covers` over the S9 geometry: a press at canvas (960, 949.5), inside the
    default bar, at host 103 s, after one at canvas (960, ~100), outside it, at 102 s."""
    shown = cues.crop(GEOMETRY, [224, 198, 1280, 720])
    log = [{"kind": "down", "t": 102.0, "x": 864, "y": 265},
           {"kind": "down", "t": 103.0, "x": 864, "y": 831, "drawn_only": True}]
    return cues.caption_covers(beats, marks, log, shown, lambda host: host - 80, placed)


def s24_covers():
    rows = covers([{"name": "Sheet", "zoom": False}], [{"start": 100.0, "end": 110.0}],
                  [(20.0, 30.0, {"text": "Hello there."})])
    want = [{"beat": "Sheet", "at": 23.0, "point": [960, 950], "box": [806, 906, 1114, 994],
             "text": "Hello there."}]
    check("S24 covers", rows == want, f"{rows}")


def s24_zoomed():
    placed = [(20.0, 30.0, {"text": "Hello there."})]
    zoomed = covers([{"name": "Sheet"}], [{"start": 100.0, "end": 110.0}], placed)
    focused = covers([{"name": "Before", "zoom": False, "focus": {"scale": 2, "beats": 2}},
                      {"name": "Sheet", "zoom": False}],
                     [{"start": 90.0, "end": 100.0}, {"start": 100.0, "end": 110.0}], placed)
    check("S24 zoomed", zoomed == [] and focused == [], f"zoomed {zoomed}, focused {focused}")


def s24_time():
    rows = covers([{"name": "Sheet", "zoom": False}], [{"start": 100.0, "end": 110.0}],
                  [(20.0, 22.0, {"text": "Hello there."})])
    check("S24 time", rows == [], f"{rows}")


def s25():
    got = [cues.plot_at(0, 0.5), cues.plot_at(1, 0.5), cues.plot_at(0, 0, well=1),
           cues.plot_at(1, 0, well=2)]
    want = [[24 / 224, 0.5], [1.0, 0.5], [92 / 224, 0], [1.0, 0]]
    close = all(abs(a - b) < 1e-9 for g, w in zip(got, want) for a, b in zip(g, w))
    try:
        cues.plot_at(0, 0, well=3)
        bad_well = "not refused"
    except ValueError:
        bad_well = "refused"
    sources = REPO / "app" / "Sources"
    swift = []
    for file, name in (("ScopesPanelView.swift", "width"), ("ScopeSlotView.swift", "inset"),
                       ("WaveformTraceView.swift", "gutter"), ("ParadeView.swift", "gap")):
        found = re.search(rf"static let {name}: CGFloat = (\d+)", (sources / file).read_text())
        swift.append(int(found.group(1)) if found else None)
    constants = [cues.SCOPE_PANEL, cues.SCOPE_INSET, cues.SCOPE_GUTTER, cues.PARADE_GAP]
    check("S25", close and bad_well == "refused" and swift == constants,
          f"{got}, well 3 {bad_well}, Swift {swift}, cues {constants}")


def media_story(steps, unimported=("b.png",), media=("a.png",)):
    return ({"slug": "t", "title": {}, "intro": "x", "outro": {"say": "y"}, "about": {},
             "beats": [], "media": list(media), "unimported": list(unimported)},
            [{"name": "Go", "say": "Hi.", "steps": steps}])


def s26():
    beat = {"steps": [{"action": "panel", "answer": "open", "file": "$MEDIA/b.png", "ahead": True},
                      {"action": "panel", "answer": "save", "file": "$EXPORTS/c.mp4",
                       "ahead": True}]}
    sent = cues.segments(beat, "/take/Exports", "/take/media")[0][2]
    resolved = [s["file"] for s in sent] == ["/take/media/b.png", "/take/Exports/c.mp4"]

    def open_step(file):
        return {"action": "panel", "answer": "open", "file": file, "ahead": True}

    cases = [
        ("exports", media_story([open_step("$EXPORTS/a.png")]), "an open panel's file is"),
        ("unlisted", media_story([open_step("$MEDIA/zzz.png")]), "an open panel's file is"),
        ("shared", media_story([], unimported=("a.png",)), "which media lists too"),
        ("cancel", media_story([{"action": "panel", "answer": "cancel"}]),
         "a take never shows a system file panel"),
    ]
    whys = {tag: refused(lambda story=story: cues.validate(*story), words)
            for tag, story, words in cases}
    taken = refused(lambda: cues.validate(*media_story([
        open_step("$MEDIA/a.png"), open_step("$MEDIA/b.png"),
        {"action": "panel", "answer": "save", "file": "$EXPORTS/c.mp4", "ahead": True}])), "")
    ok = resolved and all(why is None for why in whys.values()) and taken == "not refused"
    check("S26 media", ok, f"resolved {[s['file'] for s in sent]}, refusals "
          f"{ {tag: why or 'refused' for tag, why in whys.items()} }, accepted {taken}")


def s27():
    log = [{"kind": "dialog", "t": 1.0, "title": "Open", "controller": "NSOpenPanel",
            "file_panel": True},
           {"kind": "dialog", "t": 2.0, "title": "Export", "controller": "ExportSheet",
            "file_panel": False},
           {"kind": "dialog", "t": 3.0, "title": "Old", "controller": "OldRow"},
           {"kind": "step", "t": 4.0, "file_panel": True}]
    got = cues.system_panels(log)
    check("S27 panels", got == [{"title": "Open", "controller": "NSOpenPanel", "t": 1.0}],
          f"{got}")


def s28():
    reasons = {name: take.private_reason(path) for name, path in (
        ("home", take.REAL_HOME / "x"), ("temp", Path(tempfile.gettempdir()) / "x"),
        ("private", Path("/private/x")), ("var", Path("/var/x")), ("tmp", Path("/tmp/x")),
        ("root", take.DEMO_ROOT))}
    words = {"home": "home folder", "temp": "temporary folder", "private": "under /private",
             "var": "under /var", "tmp": "under /tmp"}
    defaults = all(words[n] in (reasons[n] or "") for n in words) and reasons["root"] is None
    injected = {"home": SCRATCH / "home", "temp": SCRATCH / "temp", "system": ()}
    root = SCRATCH / "demo-root"
    (root / "attempt-1").mkdir(parents=True)
    (root / "spend").write_text("x")
    made = take.demo_folder(root, **injected)
    emptied = made == root and not list(root.iterdir())
    mode = stat.S_IMODE(root.stat().st_mode)
    under_home = refused(lambda: take.demo_folder(SCRATCH / "home" / "demo", **injected),
                         f"cannot hold a take: it is under the home folder {SCRATCH / 'home'}")
    link = SCRATCH / "demo-link"
    link.symlink_to(root)
    linked = refused(lambda: take.demo_folder(link, **injected), "it is a symlink")
    ok = defaults and emptied and mode == 0o700 and under_home is None and linked is None
    check("S28 root", ok, f"reasons {reasons}; emptied {emptied}, mode {oct(mode)}; under the "
          f"home {under_home or 'refused'}; symlink {linked or 'refused'}")


def s29_shown():
    folder = SCRATCH / "take"
    (folder / "media").mkdir(parents=True)
    outside = []
    for path in (folder / "media" / ".." / ".." / "elsewhere", SCRATCH / "take-2" / "a.png"):
        try:
            take.shown(path, folder)
            outside.append(f"{path} taken")
        except ValueError:
            pass
    inside = take.shown(folder / "media" / "a.png", folder) == (folder / "media" / "a.png").resolve()
    project = {"media": [
        {"path": str(folder / "media" / "a.png"),
         "original": {"path": str(SCRATCH / "orig.webm")},
         "cursor": {"path": str(SCRATCH / "a.fjcursor"), "in_picture": False}},
        {"path": str(SCRATCH / "b.png")}]}
    found = record.outside_media(project, folder)
    want = [str(SCRATCH / "orig.webm"), str(SCRATCH / "a.fjcursor"), str(SCRATCH / "b.png")]
    check("S29 shown", not outside and inside and found == want,
          f"outside taken {outside}, inside {inside}, found {found}")


def s29_layout():
    shown, private = SCRATCH / "Frame Job Demo", SCRATCH / "fj-take-x"
    exe = shown / "subject" / "Frame Job.app" / "Contents" / "MacOS" / "Frame Job"
    attempt, secrets, spend_folder = shown / "attempt-1", private / "secrets", shown / "spend"
    story = {"slug": "t", "launch": ["-FrameJobInspectorWidth", "320"]}
    paths = record.subject_paths(story, shown, exe, secrets, spend_folder, attempt)
    root = shown.resolve()
    inside = sorted(paths) == ["bundle", "exports", "home", "media", "project", "spend"] and all(
        root in path.parents for path in paths.values())

    def refusal(body, words):
        try:
            body()
        except ValueError as error:
            return None if words in str(error) else str(error)
        return "not refused"

    misread = refusal(lambda: record.subject_paths(story, attempt, exe, secrets, spend_folder,
                                                   attempt), "Frame Job.app")
    launched = refusal(lambda: record.subject_paths(dict(story, launch=["-X", "/etc/hosts"]),
                                                    shown, exe, secrets, spend_folder, attempt),
                       "/etc/hosts")
    keys = refusal(lambda: record.subject_paths(story, shown, exe, shown / "secrets",
                                                spend_folder, attempt),
                   "the lent keys' folder is inside the shown folder")
    check("S29 layout", inside and misread is None and launched is None and keys is None,
          f"inside {inside} ({sorted(paths)}); attempt as shown {misread or 'refused'}; launch "
          f"{launched or 'refused'}; keys inside {keys or 'refused'}")


def s30():
    beats = [{"steps": [{"action": "scroll", "target": {"section": "Filters"}},
                        {"action": "click", "target": {"button": "OK"}},
                        {"action": "wait", "until": {"section": "Filters"}}]}]
    got = cues.targets(beats)
    check("S30 targets", got == [{"button": "OK"}, {"section": "Filters"}], f"{got}")


def main():
    print("feature-video pipeline selftest (no app, no ffmpeg)")
    for name, body in (("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4), ("S5", s5), ("S6", s6),
                       ("S7", s7), ("S8", s8), ("S9", s9), ("S10", s10), ("S11", s11),
                       ("S12", s12), ("S13", s13), ("S14", s14), ("S15", s15), ("S16", s16),
                       ("S17", s17), ("S18", s18), ("S19", s19), ("S20", s20),
                       ("S21 keycap", s21_keycap), ("S21 crowded", s21_crowded),
                       ("S21 refused", s21_refused), ("S22", s22), ("S23 exact", s23_exact),
                       ("S23 slack", s23_slack), ("S23 kinds", s23_kinds), ("S24 box", s24_box),
                       ("S24 point", s24_point), ("S24 covers", s24_covers),
                       ("S24 zoomed", s24_zoomed), ("S24 time", s24_time), ("S25", s25),
                       ("S26 media", s26), ("S27 panels", s27), ("S28 root", s28),
                       ("S29 shown", s29_shown), ("S29 layout", s29_layout),
                       ("S30 targets", s30)):
        row(name, body)
    import shutil
    shutil.rmtree(SCRATCH, ignore_errors=True)
    failed = [name for name, ok in results if not ok]
    print(f"{len(results) - len(failed)}/{len(results)} rows passed"
          + (f"; FAILED {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
