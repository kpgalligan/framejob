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

Exit 1 on any failed row.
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

import cues  # noqa: E402
import fjcursor  # noqa: E402
import record  # noqa: E402
import spend  # noqa: E402
import take  # noqa: E402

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


def main():
    print("feature-video pipeline selftest (no app, no ffmpeg)")
    for name, body in (("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4), ("S5", s5), ("S6", s6),
                       ("S7", s7), ("S8", s8), ("S9", s9), ("S10", s10), ("S11", s11),
                       ("S12", s12), ("S13", s13)):
        row(name, body)
    import shutil
    shutil.rmtree(SCRATCH, ignore_errors=True)
    failed = [name for name, ok in results if not ok]
    print(f"{len(results) - len(failed)}/{len(results)} rows passed"
          + (f"; FAILED {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
