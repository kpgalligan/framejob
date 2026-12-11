"""The pure arithmetic of a feature-video build (road map "feature-videos" FV0, spec §11
FV-29, FV-30): how long a step takes, how a beat splits at its cues, which waits come out of the
recording and where a host time lands in the cut, the caption cues, an overlay's marks, a focus's
points, the dialog report, the listen spans, the crop, a key step's keycap chip and the chips
thinned, a show's fit, a caption bar over a press, a scope's plot fractions, the system file
panels a take showed, and the story's validation.

Cut from Doctored's `scripts/demo-video/build.py`; no app, no ffmpeg and no network here, so
`selftest.py` runs every function in `make test`. Times are host seconds (the run's log) or
seconds of the cut; points are global (top-left origin, y down) or the movie's pixels.
"""

import json
import math
import os
from pathlib import Path

import fjcursor
import voice

WARMUP = 2.0       # seconds of recording before the first beat
VOICE_LEAD = 0.35  # a beat's narration starts this long after the beat
CARD_OVERLAP = 0.5
HOLD = 0.6         # a caption cue holds this long past its sentence when the next is far
BUILDER_KEYS = ("chip", "cut", "expect", "late")  # step keys the builder reads, never sent
EXPORTS = "$EXPORTS"  # a save panel step's `file` folder: the take's own Exports folder
MEDIA = "$MEDIA"  # an open panel step's `file` folder: the attempt's media folder (FV-59)
CANVAS = (1920, 1080)
DEFAULT_CONTENT = (1280, 720)
# A story's `format`: "long" (90-110 s: title, 2-3 explainer beats, app beats, outro) or
# "short" (30-60 s: title, at most one explainer beat, 2-4 app beats, outro). The least seconds
# of each format's title card, and the length each aims at, which --plan checks against.
INTRO_FLOOR = {"long": 4.5, "short": 3.0}
FORMAT_SECONDS = {"long": (90, 110), "short": (30, 60)}
# Doctored's story keys that Frame Job's pipeline does not take (FV-29), refused by name.
DROPPED = ("photo", "document", "make_document", "open", "files", "view", "models",
           "working_limit_gib", "alerts", "relaunch", "unsaved_session", "terminal",
           "app_folder", "youtube")
STORY_KEYS = {"slug", "format", "pages", "media", "make", "setup", "launch", "content", "title",
              "intro", "explain", "beats", "outro", "about", "captions", "cloud", "assistant",
              "assistant_budget", "cloud_seconds", "voice", "music", "music_volume", "chip_at",
              "unimported"}
APP_BEAT_KEYS = {"name", "say", "steps", "tail", "min", "zoom", "focus", "chip", "caption",
                 "listen", "tone", "show"}
EXPLAIN_KEYS = {"name", "say", "overlays", "tail", "min"}
# A beat's `show` (spec §11 FV-37): a file the take wrote, shown over the beat's last `seconds`,
# ending SHOW_TAIL before the beat does, faded in and out over SHOW_FADE. The file's window fits
# SHOW_BOX (canvas pixels) at most SHOW_MAX_SCALE, under a SHOW_HEADER of label and text with
# SHOW_PAD at its sides and foot, the plate centred in SHOW_BAND (y from, to).
SHOW_SECONDS = 3.0
SHOW_MIN = 2.0
SHOW_TAIL = 0.2
SHOW_FADE = 0.3
SHOW_BOX = (1224, 688)
SHOW_BAND = (60, 880)
SHOW_HEADER = 112
SHOW_PAD = 20
SHOW_MAX_SCALE = 2.0
SHOW_KEYS = {"file", "seconds", "label", "text"}
SHOW_KINDS = {".png": "still", ".jpg": "still", ".jpeg": "still", ".heic": "still", ".gif": "gif",
              ".mp4": "movie", ".mov": "movie"}


# ---------------------------------------------------------------- steps

GLIDE = 0.55  # the middle of the driver's 0.25…0.8 s glide (DemoRunPlan.glide)
POINTER = ("move", "click", "slide", "drag", "choose", "scroll", "pick")  # steps that glide
# A step's own press, as the driver plans it: a click's, a drawn click's and a key's.
PRESS = {"click": 0.15, "slide": 0.15, "drag": 0.15, "choose": 0.35, "pick": 0.35, "key": 0.06}
DRIVER_SECONDS = {"slide": 0.8, "drag": 0.8, "scroll": 0.8}  # the driver's defaults


def step_seconds(step, cut=False):
    """A step's length as the driver plans it (spec §11 FV-36): its own seconds (the driver's
    default for a slide, a drag or a scroll, 1 s for a bare wait), its settle, a pointer step's
    glide and press, and a `type` step's text at its rate. A wait for work the take cannot time
    says how long it expects to wait (`expect`), so the recording is long enough. With `cut`, a
    wait that carries `cut` counts only the seconds it keeps (`wait_cuts`), as the video will. A
    cue step takes no time of its own (`beat_seconds` places it on the narration)."""
    if "cue" in step:
        return 0.0
    action = step["action"]
    if "seconds" in step:
        seconds = step["seconds"]
    elif action in DRIVER_SECONDS:
        seconds = DRIVER_SECONDS[action]
    elif action == "wait" and "until" not in step:
        seconds = 1.0
    else:
        seconds = 0
    expect = step.get("expect", 0)
    if cut and "cut" in step:
        expect = min(expect, step["cut"].get("keep", 1.5))
    typing = (len(step.get("text", "")) * max(1 / step.get("rate", 10), 0.06)
              if action == "type" else 0)
    glide = step.get("glide", GLIDE) if action in POINTER else 0
    return (seconds + expect + typing + step.get("settle", 0.3) + glide
            + PRESS.get(action, 0))


def beat_seconds(beat, cut=False):
    """A beat's length as the take schedules it (spec §11 FV-36): its steps in order from 0, a
    cue moving the clock on to when the narration reaches its words (`VOICE_LEAD` plus the
    words' time, less the cue's lead, 0.15 s by default), never back, its word found after the
    last cue's as `record.record` finds it. A beat with a `show` is held its `show_hold` past its
    last step (FV-37)."""
    now, cursor = 0.0, 0
    for step in beat["steps"]:
        if "cue" in step:
            at, cursor = voice.word_time(beat["_wav"], beat["say"], beat["_vo"], step["cue"],
                                         cursor)
            now = max(now, VOICE_LEAD + at - step.get("lead", 0.15))
        else:
            now += step_seconds(step, cut)
    return now + show_hold(beat)


# ---------------------------------------------------------------- shows (FV-37)

def show_name(show):
    """The `<name>` of a show's `"$EXPORTS/<name>"`."""
    return show["file"][len(EXPORTS) + 1:]


def show_hold(beat):
    """How long the take holds a beat past its last step for its show: the show's seconds and
    SHOW_TAIL, 0.0 with no show."""
    show = beat.get("show")
    return show.get("seconds", SHOW_SECONDS) + SHOW_TAIL if show else 0.0


def beat_end(start, floor, done, beat):
    """When the take ends a beat (host seconds): its least length from its start, or its show's
    hold after its last step ended at `done`, whichever is later."""
    return max(start + floor, done + show_hold(beat))


def show_span(beat, mark, run_log):
    """A show's (from, to) in host seconds: the beat's last `seconds`, ending SHOW_TAIL before it
    does. A beat whose last step began after `from` was not held for its show: refused."""
    seconds = beat["show"].get("seconds", SHOW_SECONDS)
    to = mark["end"] - SHOW_TAIL
    start = to - seconds
    steps = [e["t"] for e in run_log if e["kind"] == "step"
             and mark["start"] <= e["t"] <= mark["end"]]
    if steps and steps[-1] > start:
        raise SystemExit(f"beat {beat['name']!r}: no room for its {seconds:g} s show of "
                         f"{show_name(beat['show'])}: its last step began {steps[-1] - start:.2f} s "
                         "after the show would; record a new take")
    return start, to


def shown_file(beat, exports, folder):
    """The file a beat shows, in the take's kept Exports folder (`folder`, work/exports):
    refused by name when `exports` (take.json's rows) does not list it or the folder lacks it."""
    name = show_name(beat["show"])
    listed = [row["name"] for row in exports or []]
    if name not in listed:
        raise SystemExit(f"beat {beat['name']!r}: its show's file {name} is not among the take's "
                         f"exports {listed}")
    path = Path(folder) / name
    if not path.is_file():
        raise SystemExit(f"beat {beat['name']!r}: the take wrote {name}, but {folder} does not "
                         "hold it (a take before FV-37 kept no Exports folder); record a new take")
    return path


def show_layout(size, canvas=CANVAS):
    """A shown file of `size` (pixels) on the canvas: {"scale", "x", "y" (set_video's offset from
    the canvas's centre, y down), "window": [x, y, w, h] (canvas pixels)}. The window fits
    SHOW_BOX at most SHOW_MAX_SCALE; the plate (header, window, pad) is centred in SHOW_BAND and
    on the canvas's width."""
    w, h = size
    scale = min(SHOW_BOX[0] / w, SHOW_BOX[1] / h, SHOW_MAX_SCALE)
    width, height = w * scale, h * scale
    middle = (SHOW_BAND[0] + SHOW_BAND[1]) / 2 + (SHOW_HEADER - SHOW_PAD) / 2
    return {"scale": scale, "x": 0.0, "y": middle - canvas[1] / 2,
            "window": [canvas[0] / 2 - width / 2, middle - height / 2, width, height]}


SHOW_SLACK = 0.1  # seconds a shown movie may end before its show does (FV-54)


def show_fit(still, clip_end, show_end):
    """What the assembly does with a shown clip ending at `clip_end` (cut seconds) for a show
    ending at `show_end` (FV-54): "trim" a clip past the show, or a still ending before it
    (`trim_end` stretches it); "whole" for a movie ending at the show's end or up to SHOW_SLACK
    before it (a `trim_end` there makes no change); "short" for a movie ending earlier."""
    if clip_end > show_end + 1e-6:
        return "trim"
    if still:
        return "trim" if clip_end < show_end - 1e-6 else "whole"
    return "whole" if clip_end >= show_end - SHOW_SLACK - 1e-6 else "short"


# ---------------------------------------------------------------- chips and lines

def chip_time(run_log, entry, beat_end):
    """Where a step's chip goes (FV-38): its first `down` row inside its own window, from its
    `step` row `entry` to the next `step` row, never past `beat_end` (a beat's last step ends
    with its beat, not at the next beat's first step, FV-42); with none, its last `move` row
    there (where its glide came to rest); else its begin."""
    later = [e["t"] for e in run_log if e["kind"] == "step" and e["t"] > entry["t"]]
    end = min(min(later), beat_end) if later else beat_end
    inside = [e for e in run_log if entry["t"] <= e["t"] < end]
    press = next((e["t"] for e in inside if e["kind"] == "down"), None)
    if press is not None:
        return press
    moves = [e["t"] for e in inside if e["kind"] == "move"]
    return moves[-1] if moves else entry["t"]


# A shortcut's keycap (FV-52): the modifiers in this order, then the key.
KEY_GLYPHS = (("ctrl", "⌃"), ("opt", "⌥"), ("shift", "⇧"), ("cmd", "⌘"))
KEY_NAMES = {"return": "Return", "tab": "Tab", "space": "Space", "delete": "Delete", "esc": "Esc",
             "left": "Left", "right": "Right", "up": "Up", "down": "Down"}
CHIP_FLOOR, CHIP_GAP = 0.5, 0.15  # a chip's shortest life, and the gap before the next chip or show


def keycap(keys):
    """A shortcut's keycap ("ctrl+cmd+u" is "⌃⌘U", "cmd+up" "⌘Up"), or None for a key that is
    no shortcut (`fjcursor.is_shortcut`: a bare key, opt with a letter)."""
    if not fjcursor.is_shortcut(keys.lower()):
        return None
    tokens = keys.lower().split("+")
    key = tokens[-1]
    glyphs = "".join(glyph for name, glyph in KEY_GLYPHS if name in tokens[:-1])
    return glyphs + KEY_NAMES.get(key, key.upper() if len(key) == 1 else key.capitalize())


def key_chip(step):
    """The props a `key` step's chip lays over the chip base, or None for no chip (FV-52): none
    for `"chip": False`; a dict chip over the keycap's; with no `chip`, the keycap's, or none
    for a bare key (which needs its own `chip`)."""
    chip = step.get("chip")
    if chip is False:
        return None
    cap = keycap(step["keys"])
    if isinstance(chip, dict):
        return {"label": "KEY", **({"text": cap} if cap else {}), **chip}
    return {"label": "KEY", "text": cap} if cap else None


def thin_chips(planned, show_starts=()):
    """The planned chips, [(at, seconds, props, automatic)] sorted by `at`, with each automatic
    one (a key step's keycap chip it did not ask for) left out when the next kept chip, or the
    first show starting after it, begins less than CHIP_FLOOR + CHIP_GAP after it (FV-52);
    decided from the last to the first. Answers the kept rows as (at, seconds, props)."""
    kept = []
    for at, seconds, props, automatic in reversed(planned):
        if automatic:
            following = [kept[0][0]] if kept else []
            following += [start for start in show_starts if start > at]
            if following and min(following) - at < CHIP_FLOOR + CHIP_GAP - 1e-6:
                continue
        kept.insert(0, (at, seconds, props))
    return kept


def slash_lines(story, beats):
    """Every narration line holding "/", which the voice reads aloud (FV-38): [(where, line)],
    `where` "intro", "explainer beat 'n'", "beat 'n'" or "outro"."""
    lines = [("intro", story.get("intro"))]
    lines += [(f"explainer beat {b.get('name')!r}", b.get("say")) for b in story.get("explain", [])]
    lines += [(f"beat {b.get('name')!r}", b.get("say")) for b in beats]
    lines.append(("outro", (story.get("outro") or {}).get("say")))
    return [(where, text) for where, text in lines if isinstance(text, str) and "/" in text]


def sent_step(step, exports=None, media=None):
    """A step as the driver sees it: the builder's keys taken out, and a panel's
    `"$EXPORTS/<name>"` file resolved to the take's Exports folder and its `"$MEDIA/<name>"`
    file to the attempt's media folder (FV-59)."""
    sent = {k: v for k, v in step.items() if k not in BUILDER_KEYS}
    if sent.get("action") == "panel" and isinstance(sent.get("file"), str):
        for prefix, folder in ((EXPORTS, exports), (MEDIA, media)):
            if sent["file"].startswith(prefix + "/"):
                name = sent["file"][len(prefix) + 1:]
                sent["file"] = str(Path(folder or prefix) / name)
                break
    return sent


def segments(beat, exports=None, media=None):
    """A beat's steps split at its cues: [(cue or None, lead, steps)]. A cue step,
    `{"cue": "words", "lead": seconds}`, is the builder's own: the steps after it start when the
    narration reaches those words (less `lead`, 0.15 s by default)."""
    out = [(None, 0.0, [])]
    for step in beat["steps"]:
        if "cue" in step:
            out.append((step["cue"], step.get("lead", 0.15), []))
        else:
            out[-1][2].append(sent_step(step, exports, media))
    if not out[0][2]:  # a beat that opens on a cue still needs a run to mark its start
        out[0] = (None, 0.0, [{"action": "wait", "seconds": 0, "settle": 0}])
    return [seg for seg in out if seg[2]]


def driver_steps(beat, exports=None, media=None):
    """Every step of a beat the driver would run, in order, cues left out (`--check`)."""
    return [sent_step(s, exports, media) for s in beat["steps"] if "cue" not in s]


def targets(beats):
    """Every distinct target the beats name (a step's `target`, `from`, `to`, and a wait's
    `until` object), in first-seen order, leaving out a step marked `late` (its target appears
    only mid-take) and a `scroll` step's target (bringing an off-screen target on screen is the
    step's point, FV-61)."""
    seen, out = set(), []
    for beat in beats:
        for step in beat["steps"]:
            if "cue" in step or step.get("late"):
                continue
            for key in ("target", "from", "to", "until"):
                if key == "target" and step.get("action") == "scroll":
                    continue
                value = step.get(key)
                if isinstance(value, dict):
                    text = json.dumps(value, sort_keys=True)
                    if text not in seen:
                        seen.add(text)
                        out.append(value)
    return out


# ---------------------------------------------------------------- the cut

def wait_cuts(beats, marks, run_log):
    """The stretches of the recording to cut, [(host from, host to, waited, step)]: one per
    `wait {until}` step that carries `cut {keep, chip}`. The run logs such a step when its
    condition holds, with how long it `waited`. The cut keeps the wait's first two thirds of
    `keep` seconds (1.5 by default) and its last third, and never starts before the beat's
    narration has ended."""
    cuts = []
    for beat, mark in zip(beats, marks):
        waits = [s for s in beat["steps"] if s.get("action") == "wait" and "until" in s]
        if not any("cut" in s for s in waits):
            continue
        held = [e for e in run_log if e["kind"] == "step" and e.get("action") == "wait"
                and "waited" in e and mark["start"] <= e["t"] <= mark["end"]]
        for step, entry in zip(waits, held):
            if "cut" not in step:
                continue
            keep = step["cut"].get("keep", 1.5)
            spoken = mark["start"] + VOICE_LEAD + beat.get("_vo", 0.0) + 0.4
            a = max(entry["t"] - entry["waited"] + keep * 2 / 3, spoken)
            b = entry["t"] - keep / 3
            if b - a > 0.5:
                cuts.append((a, b, entry["waited"], step))
    return cuts


def on_timeline(host, cuts, app_at, first):
    """A host time's place in the cut: everything after a cut wait slides left by it, and a time
    inside one lands on its cut point. `first` is the first beat's host start, which lands at
    `app_at`."""
    removed = sum(max(0.0, min(host, b) - a) for a, b, _, _ in cuts)
    return app_at + host - first - removed


def listen_spans(beats, marks, timeline):
    """Each listen beat's span in the cut's seconds: [{"beat", "from", "to", "hz"}], `hz` its
    `tone` or None. `timeline` maps a host time into the cut (`on_timeline`)."""
    spans = []
    for beat, mark in zip(beats, marks):
        if beat.get("listen"):
            spans.append({"beat": beat["name"], "from": round(timeline(mark["start"]), 3),
                          "to": round(timeline(mark["end"]), 3), "hz": beat.get("tone")})
    return spans


def caption_cues(lines):
    """The narration as caption cues, [(start, end, sentence)] in the cut's seconds, one per
    sentence (`voice.sentences`). `lines` holds (start, text, wav, spoken seconds). A cue holds
    until the next begins when that is within `HOLD` seconds, else `HOLD` past its sentence,
    and never past the next cue's start, so held cues touch with no gap: Doctored's 40 ms gap
    blanked the caption bar for a frame at every change."""
    cues = []
    for at, text, wav, spoken in lines:
        for start, end, sentence in voice.sentences(wav, text, spoken):
            cues.append([at + VOICE_LEAD + start, at + VOICE_LEAD + end, sentence])
    cues.sort(key=lambda cue: cue[0])
    for i in range(len(cues) - 1):
        a, b, _ = cues[i]
        following = cues[i + 1][0]
        cues[i][1] = min(max(b, min(following, b + HOLD)), following)
    return [tuple(cue) for cue in cues]


def srt(cues, path):
    """Writes `cues` as an .srt."""

    def stamp(seconds):
        millis = int(round(seconds * 1000))
        return "%02d:%02d:%02d,%03d" % (millis // 3600000, millis // 60000 % 60,
                                        millis // 1000 % 60, millis % 1000)

    with open(path, "w") as f:
        for i, (a, b, text) in enumerate(cues, 1):
            f.write(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n")
    return path


def mark_fractions(beat, words, start, seconds):
    """An explainer overlay's `mark_words` as its graphic's `marks` prop: for each of the words,
    in order, the fraction of the overlay's clip (`start` seconds into the beat, `seconds` long)
    where the narration begins to speak it, from the voice's character timestamps when it has
    them (`voice.word_time`)."""
    at, out = 0, []
    for word in words:
        spoken, at = voice.word_time(beat["_wav"], beat["say"], beat["_vo"], word, at)
        out.append(round(min(max((VOICE_LEAD + spoken - start) / seconds, 0.0), 1.0), 3))
    return ",".join(str(m) for m in out)


def focus_points(run_log, start, end, on_moves=False, presses=False):
    """The global points a beat's `focus` centers on, from the run log between host times
    `start` and `end`: a drag's pointer between its press and release, or for `on_moves` where
    each `move` step's glide came to rest. `presses` also takes every click's pointer from its
    press to its release, the press included."""
    pressing = ("drag", "click") if presses else ("drag",)
    points, dragging, pressed, moving, rest = [], False, False, False, None
    for entry in run_log:
        if not start <= entry["t"] <= end:
            continue
        if entry["kind"] == "step":
            if rest:
                points.append(rest)
            rest = None
            moving = on_moves and entry.get("action") == "move"
            dragging, pressed = not on_moves and entry.get("action") in pressing, False
        elif entry["kind"] in ("down", "up"):
            pressed = dragging and entry["kind"] == "down"
            if pressed and presses:
                points.append((entry["x"], entry["y"]))
        elif entry["kind"] == "move" and moving:
            rest = (entry["x"], entry["y"])
        elif entry["kind"] == "move" and pressed:
            points.append((entry["x"], entry["y"]))
    if rest:
        points.append(rest)
    return points


def dialog_report(run_log, default_height=DEFAULT_CONTENT[1]):
    """The sheets and modal windows the take showed, from the run's `dialog` rows: one row per
    dialog and size, with its height and how far it reached past each edge of the recorded
    content (points, positive: past it). The second list keeps those taller or wider than the
    content or past an edge by more than a point, or taller than the default content though
    the story recorded more: each is a `dialog-too-tall` finding (FV-32)."""
    rows = {}
    for entry in run_log:
        if entry["kind"] != "dialog":
            continue
        _, _, width, height = entry["frame"]
        _, _, content_w, content_h = entry["content"]
        past = {edge: round(value, 1) for edge, value in entry["past"].items()}
        panel = entry.get("panel", False)
        row = {"title": entry["title"] or entry["controller"], "controller": entry["controller"],
               "modal": entry["modal"], "panel": panel,
               "width": round(width), "height": round(height),
               "content": [round(content_w), round(content_h)], "past": past,
               "too_tall": not panel and height > content_h + 1,
               "too_wide": not panel and width > content_w + 1,
               "taller_than_default": not panel and height > default_height + 1}
        key = (row["title"], row["controller"], row["width"], row["height"])
        if key not in rows or max(past.values()) > max(rows[key]["past"].values()):
            rows[key] = row
    dialogs = list(rows.values())
    overflows = [d for d in dialogs if d["too_tall"] or d["too_wide"] or d["taller_than_default"]
                 or any(value > 1 for value in d["past"].values())]
    return dialogs, overflows


def system_panels(run_log):
    """Each system open or save panel a take showed (FV-59): `{title, controller, t}` of every
    `dialog` row whose `file_panel` is true."""
    return [{"title": e.get("title"), "controller": e.get("controller"), "t": e.get("t")}
            for e in run_log if e.get("kind") == "dialog" and e.get("file_panel") is True]


def crop(geometry, content, canvas=CANVAS):
    """The recording cropped to `content` ([x, y, w, h] global points: the window's content) and
    fitted to the canvas: {left, top, right, bottom, width, height (movie pixels), ppp (pixels a
    point), scale, patch (set_video's: scale, x, y, crop)}. A content taller than 16:9 is fitted
    to the canvas's height, black at its sides; a 16:9 one fills it."""
    sx, sy, sw, _ = (v / 100 for v in geometry["source_frame"])
    movie_w, movie_h = geometry["movie_size"]
    ppp = movie_w / sw
    cx, cy, cw, ch = content
    left, top = (cx - sx) * ppp, (cy - sy) * ppp
    right = movie_w - left - cw * ppp
    bottom = movie_h - top - ch * ppp
    scale = min(canvas[0] / (cw * ppp), canvas[1] / (ch * ppp))
    patch = {"scale": scale, "x": -(left - right) / 2 * scale, "y": -(top - bottom) / 2 * scale,
             "crop": {"l": round(left), "t": round(top), "r": round(right), "b": round(bottom)}}
    return {"left": left, "top": top, "right": right, "bottom": bottom, "width": cw * ppp,
            "height": ch * ppp, "ppp": ppp, "sx": sx, "sy": sy, "scale": scale, "patch": patch}


# ---------------------------------------------------------------- a caption over a press (FV-55)

# `fj-caption.js`'s bar, estimated: pixels a character at its 44 px type, its pads, its line,
# its default wrap width and y; and the margin a press is checked with.
CAPTION_CHAR, CAPTION_PAD, CAPTION_LINE, CAPTION_WIDTH, CAPTION_Y, CAPTION_MARGIN = \
    21.0, (28, 16), 56, 1536, 410, 8


def canvas_point(shown, x, y, canvas=CANVAS):
    """A global point (points) on the unzoomed canvas (pixels), from `crop`'s answer `shown`."""
    scale = shown["scale"]
    return (((x - shown["sx"]) * shown["ppp"] - shown["left"]) * scale
            + (canvas[0] - shown["width"] * scale) / 2,
            ((y - shown["sy"]) * shown["ppp"] - shown["top"]) * scale
            + (canvas[1] - shown["height"] * scale) / 2)


def caption_box(text, where=None, canvas=CANVAS):
    """The caption bar of `text` at a caption's `where` (its `x`, `y`, `width`), estimated
    from `fj-caption.js`'s constants: (left, top, right, bottom) canvas pixels."""
    where = where or {}
    pad_x, pad_y = CAPTION_PAD
    inner = where.get("width", CAPTION_WIDTH) - 2 * pad_x
    estimate = len(text) * CAPTION_CHAR
    lines = max(1, math.ceil(estimate / inner))
    width = (estimate if lines == 1 else inner) + 2 * pad_x
    height = lines * CAPTION_LINE + 2 * pad_y
    cx = canvas[0] / 2 + where.get("x", 0)
    cy = canvas[1] / 2 + where.get("y", CAPTION_Y)
    return cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2


def caption_covers(beats, marks, run_log, shown, timeline, placed):
    """Every caption bar over a press (FV-55): [{"beat", "at", "point", "box", "text"}], one per
    beat and caption, its first covered press. Only a `"zoom": False` beat under no beat's
    `focus` is checked, where the screen is unzoomed. `placed` holds each placed caption's
    (start, end, props) in cut seconds; `timeline` maps a host time into the cut."""
    focused = set()
    for index, beat in enumerate(beats):
        if beat.get("focus"):
            focused.update(range(index, index + beat["focus"].get("beats", 1)))
    out = []
    for index, (beat, mark) in enumerate(zip(beats, marks)):
        if beat.get("zoom", True) or index in focused:
            continue
        found = {}
        for entry in run_log:
            if entry["kind"] != "down" or "x" not in entry or "y" not in entry \
                    or not mark["start"] <= entry["t"] <= mark["end"]:
                continue
            at = timeline(entry["t"])
            px, py = canvas_point(shown, entry["x"], entry["y"])
            for n, (start, end, props) in enumerate(placed):
                if n in found or not start <= at < end:
                    continue
                left, top, right, bottom = caption_box(props.get("text", ""), props)
                if (left - CAPTION_MARGIN <= px <= right + CAPTION_MARGIN
                        and top - CAPTION_MARGIN <= py <= bottom + CAPTION_MARGIN):
                    found[n] = {"beat": beat.get("name"), "at": round(at, 3),
                                "point": [round(px), round(py)],
                                "box": [round(v) for v in (left, top, right, bottom)],
                                "text": props.get("text", "")}
        out += [found[n] for n in sorted(found)]
    return out


# ---------------------------------------------------------------- a scope's plot (FV-56)

# ScopesPanelView.width, ScopeSlotView.inset, WaveformTraceView.gutter, ParadeView.gap.
SCOPE_PANEL, SCOPE_INSET, SCOPE_GUTTER, PARADE_GAP = 248, 12, 24, 4


def plot_at(x, y, well=None):
    """The `at` of `{"id": "scopes.<slot>.trace"}` for fractions `x`, `y` of a waveform's plot
    (`well` None) or of a parade's well 0, 1 or 2 (red, green, blue): past the trace's gutter."""
    body = SCOPE_PANEL - 2 * SCOPE_INSET
    plot = body - SCOPE_GUTTER
    if well is None:
        return [(SCOPE_GUTTER + x * plot) / body, y]
    if well not in (0, 1, 2):
        raise ValueError(f"well {well!r}: a parade's well is 0, 1 or 2")
    side = (plot - 2 * PARADE_GAP) / 3
    return [(SCOPE_GUTTER + well * (side + PARADE_GAP) + x * side) / body, y]


# ---------------------------------------------------------------- validation

def _refuse(slug, text):
    raise SystemExit(f"story {slug}: {text}")


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _validate_show(slug, name, show, saved):
    """A beat's `show` (FV-37), each refusal naming its file."""
    if not isinstance(show, dict):
        _refuse(slug, f"beat {name!r}: show is {{\"file\": \"{EXPORTS}/<name>\", \"seconds\", "
                      "\"label\", \"text\"}")
    file = show.get("file")
    stray = sorted(set(show) - SHOW_KEYS)
    if stray:
        _refuse(slug, f"beat {name!r}: show {file} takes no {stray}")
    if not (isinstance(file, str) and file.startswith(EXPORTS + "/")
            and "/" not in file[len(EXPORTS) + 1:] and file[len(EXPORTS) + 1:]):
        _refuse(slug, f"beat {name!r}: show's file {file!r} is \"{EXPORTS}/<name>\", a file the "
                      "take saved into its own Exports folder")
    if Path(file).suffix.lower() not in SHOW_KINDS:
        _refuse(slug, f"beat {name!r}: show {file}: not one of {sorted(SHOW_KINDS)}")
    if file not in saved:
        _refuse(slug, f"beat {name!r}: show {file}: no panel step with answer \"save\" saves it "
                      "in this beat or an earlier one")
    if "seconds" in show and (not _number(show["seconds"]) or show["seconds"] < SHOW_MIN):
        _refuse(slug, f"beat {name!r}: show {file}: seconds is a number of at least "
                      f"{SHOW_MIN:g} s")
    for key in ("label", "text"):
        if key in show and not isinstance(show[key], str):
            _refuse(slug, f"beat {name!r}: show {file}: {key} is a string")


def validate(story, beats):
    """Refuses, by name, a story or beat the pipeline cannot build (SystemExit). Reads nothing
    from disk: whether a media file exists is the builder's to check."""
    slug = story.get("slug", "?")
    for key in DROPPED:
        if key in story:
            _refuse(slug, f"{key} is not taken by Frame Job's pipeline (FV-29)")
    unknown = sorted(set(story) - STORY_KEYS)
    if unknown:
        _refuse(slug, f"unknown story keys {unknown}")
    for key in ("slug", "title", "intro", "beats", "outro", "about"):
        if key not in story:
            _refuse(slug, f"needs {key}")
    if story.get("format", "long") not in INTRO_FLOOR:
        _refuse(slug, f"format {story['format']!r}: \"long\" or \"short\"")
    media = story.get("media", [])
    if not isinstance(media, list) or not all(isinstance(m, str) and m and os.sep not in m
                                              for m in media):
        _refuse(slug, "media is a list of file names in footage/")
    unimported = story.get("unimported", [])
    if not isinstance(unimported, list) or not all(isinstance(m, str) and m and os.sep not in m
                                                   for m in unimported):
        _refuse(slug, "unimported is a list of file names in footage/, cloned beside media's "
                      "and not imported")
    shared = sorted(set(unimported) & set(media))
    if shared:
        _refuse(slug, f"unimported names {shared}, which media lists too")
    footage = set(media) | set(unimported)
    extra = sorted(set(story.get("make", {})) - footage)
    if extra:
        _refuse(slug, f"make names {extra}, which neither media nor unimported lists")
    for provider in story.get("cloud", []):
        if provider != "assemblyai":
            _refuse(slug, f"cloud {provider!r}: only \"assemblyai\"")
    content_w, content_h = story.get("content", DEFAULT_CONTENT)
    tall = abs(content_w * 9 - content_h * 16) > 16
    if tall and content_w * 9 > content_h * 16:
        _refuse(slug, f"content {content_w} x {content_h}: wider than 16:9")
    has_cut = False
    saved = set()  # every "$EXPORTS/<name>" a panel saves, in this beat or an earlier one
    for beat in story.get("explain", []):
        stray = sorted(set(beat) - EXPLAIN_KEYS)
        if stray:
            _refuse(slug, f"explainer beat {beat.get('name')!r} takes no {stray}")
        if not beat.get("say"):
            _refuse(slug, f"explainer beat {beat.get('name')!r} needs say")
    for beat in beats:
        name = beat.get("name", "?")
        if "document" in beat:
            _refuse(slug, f"beat {name!r}: document is not taken by Frame Job's pipeline (FV-29)")
        stray = sorted(set(beat) - APP_BEAT_KEYS)
        if stray:
            _refuse(slug, f"beat {name!r} takes no {stray}")
        if tall and (beat.get("zoom", True) or beat.get("focus")):
            _refuse(slug, f"content {content_w} x {content_h} is taller than 16:9, so beat "
                          f"{name!r} takes zoom False and no focus")
        steps = beat.get("steps", [])
        cue_steps = [s for s in steps if "cue" in s]
        cut_waits = [s for s in steps if s.get("action") == "wait" and "cut" in s]
        has_cut = has_cut or bool(cut_waits)
        for step in steps:
            if "late" in step and not isinstance(step["late"], bool):
                _refuse(slug, f"beat {name!r}: late is true or false")
            if step.get("chip") is False and step.get("action") != "key":
                _refuse(slug, f"beat {name!r}: \"chip\": False is a key step's alone (it drops "
                              "the keycap chip)")
            if step.get("action") == "panel" and step.get("answer") == "cancel":
                _refuse(slug, f"beat {name!r}: a panel's answer \"cancel\" is not taken: a take "
                              "never shows a system file panel (answer it ahead)")
            if step.get("action") == "panel" and step.get("answer") == "open":
                file = step.get("file")
                base = (file[len(MEDIA) + 1:] if isinstance(file, str)
                        and file.startswith(MEDIA + "/") else "")
                if not base or "/" in base or base not in footage:
                    _refuse(slug, f"beat {name!r}: an open panel's file is \"{MEDIA}/<name>\", "
                                  "<name> a file media or unimported lists")
            elif step.get("action") == "panel" and "file" in step and not (
                    isinstance(step["file"], str) and step["file"].startswith(EXPORTS + "/")
                    and "/" not in step["file"][len(EXPORTS) + 1:]
                    and step["file"][len(EXPORTS) + 1:]):
                _refuse(slug, f"beat {name!r}: a panel's file is \"{EXPORTS}/<name>\", written "
                              "into the take's own Exports folder")
            if step.get("action") == "panel" and step.get("answer") == "save":
                saved.add(step.get("file"))
        if "show" in beat:
            _validate_show(slug, name, beat["show"], saved)
        if beat.get("listen"):
            if "say" in beat:
                _refuse(slug, f"beat {name!r}: a listen beat has no say (its sound is the take's)")
            if not _number(beat.get("min")) or beat["min"] <= 0:
                _refuse(slug, f"beat {name!r}: a listen beat needs min (seconds)")
            if cue_steps:
                _refuse(slug, f"beat {name!r}: a listen beat takes no cue step (a cue is timed "
                              "from the beat's narration, which a listen beat has none of)")
            if cut_waits:
                _refuse(slug, f"beat {name!r}: a listen beat takes no cut wait (its sound would "
                              "be cut)")
            if "tone" in beat:
                if not _number(beat["tone"]) or beat["tone"] <= 0:
                    _refuse(slug, f"beat {name!r}: tone is a frequency in Hz")
                if beat["min"] < 2:
                    _refuse(slug, f"beat {name!r}: a tone beat needs min of at least 2 s")
        else:
            if "tone" in beat:
                _refuse(slug, f"beat {name!r}: tone is only on a listen beat")
            if not beat.get("say"):
                _refuse(slug, f"beat {name!r} needs say (or listen: True)")
    if has_cut and any(b.get("focus") for b in beats):
        _refuse(slug, "a focus and a cut wait in one story (a focus is placed in uncut time)")
