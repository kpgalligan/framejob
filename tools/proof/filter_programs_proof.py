#!/usr/bin/env python3
"""FE3b part 2, phase 2b-1 (#903; `designs/filters-engine.md` §10.4; spec §11 WF-27) — a written
filter's program: which texts get one, where it is compiled, who waits for it (WF-29), what it is handed,
what it draws, and what is said of one that cannot be (WF-30). No app is launched; `filter_doors_proof.py` drives one.

    python3 tools/proof/filter_programs_proof.py [--only ROWS]
    python3 tools/proof/filter_programs_proof.py --mutant NAME

`filter_programs_probe.swift` is built over `app/Sources` and run five times, a group of rows each,
with `MTL_DEBUG_LAYER=1`: Metal's own validation ends a run whose pipeline and target disagree. A run
that ends other than 0, or past its bound, fails every row of its group and no other. Its own texts are
the three Frame Job bundles, `copy` and `soft_glow` of the crate's fixtures, and four written here; the
textures are 8 × 6 or smaller.

P1  the probe builds and its first run answers.

The cache:
O1  the three bundled texts reach `ready`; one with a byte added, and a filter that is not Frame Job's
    own, are `notOwn` and never checked;
T1  the first ask, on the main thread, answers `compiling`; `wait` off it answers `ready`; no text was
    checked on the main thread;
N1  one notification a compile, on the main thread;
B1  a file with a blur step is `failed` with its sentence;
F1  a file by name: a bundled text under any name is `ready`, a missing one nil, another text
    `notOwn`, and a file replaced by a text of another length is read again.

The waits, each on a cache of its own (spec §11 WF-29 (c), (d)):
G1  a wait whose deadline is now answers `compiling`, and one of 10 s `ready`;
G2  `waitForFilters` over three texts that take 0.6 s each, with a limit of 1 s, returns by 1.5 s with the
    first drawn and the third not: one deadline for them all;
G3  a failed compile is tried again by a wait that asks and by no other, once a wait;
G4  a compile already running at the first ask, which then fails, is tried again by a call that asks.

The blocks:
D1  each of the six settings at its offset, a choice as its place;
D2  defaults for what an entry lacks or holds wrongly, a number out of range held to it;
D3  skipped at `amount` 0 and below, not at 0.5, and never without one;
D4  in an HLG project a color is `liftSDR`'s, its fourth number as set.

The drawing:
E1  `copy` returns its input within half a 16-bit level;
E2  Posterize is its file's formula, within 1 of 65,535;
E3  a value that is not a number, 2 and −1 are drawn as 0, 1 and 0 by the last pass, and kept by an
    earlier one;
E4  the second pass reads the first's picture as `previous` and the input as `picture`, the first the
    input as both; the first's target is half the size, rounded up, in `rgba16Float`, the last's the
    input's size in `rgba16Unorm`;
E5  all nine numbers of `frame`.

What cannot be drawn (spec §11 WF-30, WF-31):
U1  every reason's words, in a sentence and as the inspector's row; `render_frame`'s sentences in order; an
    export's for one filter and for two, for a wait that ran out, and for both kinds at once, each against a
    literal here;
U2  `filterUses`, the filters an export's range can show, over projects of `uses()`, each asked with its range
    and with none;
U3  the counted work of each bundled filter, printed, each at most 720 of the check's 18,000.

`--mutant NAME` makes one edit in a copy of `app/Sources`, builds the probe from it and passes when
exactly the mutant's rows fail. Exit 0 when every row passes (or a mutant failed exactly its rows), 1
otherwise, 2 when a mutant could not be run.
"""

import argparse
import json
import math
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/proof"))
sys.path.insert(0, str(ROOT / "tools/proof/graphics_spike"))
import bounded  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/filter-programs"
BUNDLED = ROOT / "app/Resources/Filters"
GOOD = ROOT / "filter/tests/fixtures/good"
RUN_BOUND = 60
HALF, UNORM = 115, 110  # MTLPixelFormat's rgba16Float and rgba16Unorm
TOP = 65535
SENTENCE = "This version of Frame Job does not draw a blur step yet."

GROUPS = {
    "cache": ("O1", "T1", "N1", "B1", "F1"),
    "waits": ("G1", "G2", "G3", "G4"),
    "blocks": ("D1", "D2", "D3", "D4"),
    "drawing": ("E1", "E2", "E3", "E4", "E5"),
    "undrawn": ("U1", "U2", "U3"),
}
ROWS = ("P1", *(row for rows in GROUPS.values() for row in rows))

PROGRAM = "app/Sources/WrittenFilterProgram.swift"
PROGRAMS = "app/Sources/WrittenFilterPrograms.swift"
WAITS = "app/Sources/Exporter+Filters.swift"
# name: (the rows that fail, and no other; the edits)
MUTANTS = {
    "own-any": (["O1", "F1"], [(
        PROGRAMS, "guard own.contains(text) else", "guard own.contains(text) || true else")]),
    "check-on-caller": (["T1"], [(
        PROGRAMS, "queue.async { self.make(text, key, device) }",
        "queue.sync { self.make(text, key, device) }")]),
    "result-float": (["E3", "E4"], [(
        PROGRAM, "resultFormat: MTLPixelFormat = .rgba16Unorm",
        "resultFormat: MTLPixelFormat = .rgba16Float")]),
    "last-pass-float": (["E1", "E2", "E3", "E4", "E5"], [(
        PROGRAM, "= isLast ? Self.resultFormat : Self.passFormat", "= Self.passFormat")]),
    "choice-first": (["D1"], [(PROGRAM, "{ place = found }", "{ place = found * 0 }")]),
    "default-zero": (["D2"], [(PROGRAM, "var number = fallback", "var number = fallback * 0")]),
    "amount-drawn": (["D3"], [(PROGRAM, "{ skips = true }", "{ skips = false }")]),
    "previous-input": (["E4"], [(
        PROGRAM, "draw.setFragmentTexture(previous, index: 1)",
        "draw.setFragmentTexture(input, index: 1)")]),
    "blur-step-made": (["B1"], [(
        PROGRAM, "throw ReelCoreError(message: WrittenFilterPrograms.blurStepSentence)", "continue")]),
    "memo-kept": (["F1"], [(
        PROGRAMS, "if let read = locked({ files[path] }), read.size == size, read.date == date {",
        "if let read = locked({ files[path] }) {")]),
    "deadline-off": (["G1", "G2"], [(
        PROGRAMS, "guard condition.wait(until: deadline) else { break }", "condition.wait()")]),
    "deadline-each": (["G2"], [(
        WAITS, "        for name in names {\n",
        "        for name in names {\n            let deadline = Date(timeIntervalSinceNow: limit)\n")]),
    "retry-off": (["G3", "G4"], [(
        PROGRAMS, "if retrying, case .failed = asked {", "if retrying, false, case .failed = asked {")]),
    "range-all": (["U2"], [(
        WAITS, "if let range, clip.start >= range.upperBound || clip.end <= range.lowerBound { continue }", "")]),
    "end-missed": (["U2"], [(
        WAITS, "                    entries += action.end.video?.filters ?? []\n", "")]),
    "hidden-counted": (["U2"], [(WAITS, "if hidden.contains(clip.track) { continue }", "")]),
    "end-anytime": (["U2"], [(
        WAITS, "if let range, clip.start + action.start >= range.upperBound { continue }", "")]),
}

# ---- the texts ----------------------------------------------------------------

ROOT_FN = """
// What is not a number while the setting is below 0, then two values outside 0 to 1.
fn root(uv: vec2f) -> vec4f { return vec4f(sqrt(settings.value), 2.0, -1.0, 1.0); }
"""
VALUE = '{"name": "value", "label": "Value", "min": -2, "max": 2, "default": 1}'


def text(name, settings, passes, body):
    head = json.dumps({"format": 1, "name": name, "author": "Frame Job"})[:-1]
    return f'/*filter\n{head}, "settings": [{settings}], "passes": {json.dumps(passes)}}}\n*/\n{body}'


def own_texts():
    """The probe's own texts but the bundled ones, by name."""
    blur = '{"blur": {"reach": 12, "by": "width", "angle": "tilt"}}, '
    every = (GOOD / "every_type.fjfilter").read_text()
    if every.count(blur) != 1:
        raise RuntimeError("every_type.fjfilter's passes have moved")
    return {
        "copy": (GOOD / "copy.fjfilter").read_text(),
        "soft-glow": (GOOD / "soft_glow.fjfilter").read_text(),
        "every-type": every.replace(blur, ""),
        "root": text("Root", VALUE, [{"fn": "root"}], ROOT_FN),
        "root-first": text("Root First", VALUE, [{"fn": "root"}, {"fn": "second"}], ROOT_FN + """
fn second(uv: vec2f) -> vec4f { return previous(uv); }
"""),
        "halves": text("Halves", "", [{"fn": "first", "scale": 0.5}, {"fn": "second"}], """
fn first(uv: vec2f) -> vec4f { return previous(uv) * 0.25 + picture(uv) * 0.25; }
fn second(uv: vec2f) -> vec4f { return vec4f(previous(uv).rg, picture(uv).ba); }
"""),
        "frame-floats": text("Frame Floats", '{"name": "row", "label": "Row", "min": 0, "max": 2, "default": 0}',
                             [{"fn": "floats"}], """
fn floats(uv: vec2f) -> vec4f {
    if settings.row < 0.5 { return vec4f(frame.size, frame.origin); }
    if settings.row < 1.5 { return vec4f(frame.unit, frame.frame, frame.time, frame.seed); }
    return vec4f(frame.white, 0.0, 0.0, 1.0);
}
"""),
    }


def other_texts():
    """Filters the check passes that are not the probe's own."""
    return {"grain": (GOOD / "grain.fjfilter").read_text(),
            "posterize-longer": (BUNDLED / "posterize.fjfilter").read_text() + "\n"}


# ---- the drawing's cases --------------------------------------------------------

def half(value):
    return struct.unpack("<H", struct.pack("<e", value))[0]


def number(bits):
    return struct.unpack("<e", struct.pack("<H", bits))[0]


def level(target, index):
    """One stored value of a target as 0 to 65,535, whatever its format."""
    bits = target["values"][index]
    return bits if target["format"] == UNORM else number(bits) * TOP


FRAME = [k / 16 for k in range(1, 10)]
RAMP = [((i * 37) % 192) / 191 for i in range(8 * 6 * 4)]
POSTERIZE = [(steps, white) for steps in (2, 5) for white in (1.0, 0.5)]


def posterized(steps, white, rgba):
    """`posterize.fjfilter` at `amount` 1, one texel."""
    *rgb, a = rgba
    even = math.floor(steps) - 1
    stepped = [math.floor(max(c / max(a, 0.000001) / white, 0) * even + 0.5) / even * white for c in rgb]
    return [min(max(c * a, 0), 1) for c in (*stepped, 1)]


def colors():
    """Eight texels, opaque and half opaque, no channel near where a step changes."""
    shades = [0.03, 0.17, 0.30, 0.42, 0.55, 0.69, 0.80, 0.97]
    out = []
    for i in range(8):
        a = 1.0 if i < 4 else 0.5
        out += [shades[i] * a, shades[(i + 3) % 8] * a, shades[(i + 5) % 8] * a, a]
    return out


def cases():
    def one(name, filter_name, width, height, values, settings=None, frame=None):
        return {"name": name, "text": filter_name, "width": width, "height": height,
                "texels": [half(v) for v in values], "settings": settings or {},
                "frame": frame or [width, height, 0, 0, 1, 0, 0, 0, 1]}

    flat = [0.25, 0.5, 0.75, 1.0]
    return [
        one("copy", "copy", 8, 6, RAMP),
        *(one(f"posterize {steps} {white}", "posterize", 4, 2, colors(),
              {"amount": 1, "steps": steps}, [4, 2, 0, 0, 1, 0, 0, 0, white])
          for steps, white in POSTERIZE),
        one("root", "root", 2, 2, flat * 4, {"value": -1}),
        one("root first", "root-first", 2, 2, flat * 4, {"value": -1}),
        one("halves", "halves", 7, 5, flat * 35),
        *(one(f"frame {row}", "frame-floats", 2, 2, flat * 4, {"row": row}, FRAME) for row in range(3)),
    ]


# ---- the projects `filterUses` is asked about -------------------------------------

SEC = 600_000


def uses():
    """(name, project, the uses in the second second, the uses with no range)."""
    listed = {"filters": [{"kind": "blur", "amount": 1},
                          {"kind": "custom", "filter": "fade", "settings": {"amount": 0}}]}

    def clip(number, start, until, source="text", track=1, **more):
        return {"id": number, "track": track, "start": int(start * SEC), "duration": int((until - start) * SEC),
                "source": {"kind": source}, **more}

    def named(*where, **more):
        return clip(*where, video=listed, **more)

    def ending(number, start, until, at):
        return clip(number, start, until, actions=[
            {"id": 90, "start": int(at * SEC), "duration": SEC // 2, "end": {"video": listed}}])

    def nest(number, start, until, track=1, **more):
        return {**clip(number, start, until, track=track, **more), "source": {"kind": "nest", "project": 50}}

    def project(*clips, inside=()):
        tracks = [{"id": 1}, {"id": 2, "hidden": True}]
        return {"tracks": tracks, "clips": clips,
                "nests": [{"id": 50, "tracks": tracks, "clips": inside}] if inside else []}

    off, none = {"enabled": {"video": False, "audio": True}}, {}
    return [
        ("in range", project(named(7, 1, 2)), {"fade": 7}, {"fade": 7}),
        ("before it", project(named(7, 0, 1)), none, {"fade": 7}),
        ("after it", project(named(7, 2, 3)), none, {"fade": 7}),
        ("an end inside", project(ending(7, 0, 3, 1.5)), {"fade": 7}, {"fade": 7}),
        ("an end at the range's end", project(ending(7, 0, 3, 2)), none, {"fade": 7}),
        ("an end later", project(ending(7, 1, 4, 1.5)), none, {"fade": 7}),
        ("in a nest, outside its window", project(nest(7, 1, 2), inside=[named(8, 10, 11)]),
         {"fade": 8}, {"fade": 8}),
        ("an end in a nest, past the range", project(nest(7, 1, 2), inside=[ending(8, 0, 12, 9)]),
         {"fade": 8}, {"fade": 8}),
        ("a nest out of range", project(nest(7, 2, 3), inside=[named(8, 0, 1)]), none, {"fade": 8}),
        ("an adjustment clip", project(named(7, 1, 2, "adjustment")), none, none),
        ("a nest clip's own list", project(nest(7, 1, 2, video=listed), inside=[clip(8, 0, 1)]), none, none),
        ("a picture off", project(named(7, 1, 2, **off)), none, none),
        ("a hidden track", project(named(7, 1, 2, track=2)), none, none),
        ("a hidden track in a nest", project(nest(7, 1, 2), inside=[named(8, 0, 1, track=2)]), none, none),
        ("behind a nest clip that is off", project(nest(7, 1, 2, **off), inside=[named(8, 0, 1)]), none, none),
        ("behind a nest clip on a hidden track", project(nest(7, 1, 2, track=2), inside=[named(8, 0, 1)]),
         none, none),
        ("behind a hidden nest clip, then a shown one",
         project(nest(6, 1, 2, track=2), nest(7, 1, 2), inside=[named(8, 0, 1)]), {"fade": 8}, {"fade": 8}),
        ("on two clips", project(named(9, 1, 1.5), named(7, 1.5, 2)), {"fade": 7}, {"fade": 7}),
    ]


# ---- the rows -------------------------------------------------------------------

def score_cache(got):
    titles = {"posterize": "Posterize", "solarize": "Solarize", "threshold": "Threshold"}
    ready = got["bundled"] == {stem: f"ready {title}" for stem, title in titles.items()}
    foreign = got["others"] == {name: "notOwn" for name in other_texts()}
    files = {"any-name": "ready Posterize", "absent": "nil", "another": "notOwn",
             "replaced": "ready Threshold", "replaced again": "ready Solarize"}
    return {
        "O1": (ready and foreign and got["checks_moved"] == 0,
               f"bundled {got['bundled']}; others {got['others']}, {got['checks_moved']} checked"),
        "T1": (got["first"] == "compiling" and got["waited"] == "ready Posterize"
               and got["checks_on_main"] == 0,
               f"first {got['first']}, waited {got['waited']}, {got['checks_on_main']} on main"),
        "N1": (got["posts"] == got["checks"] == got["posts_on_main"] >= 4,
               f"{got['checks']} compiles, {got['posts']} posts, {got['posts_on_main']} on main"),
        "B1": (got["blur"] == f"failed {SENTENCE}", got["blur"]),
        "F1": (got["files"] == files, f"{got['files']}"),
    }


def score_waits(got):
    fault = "failed a compile failed as a proof asked"
    first, *_, last = got["names"]
    left, title = got["left"], "ready Posterize"
    running, plain = got["running asked"], got["running plain"]
    return {
        "G1": (got["now"] == ["compiling", title], f"at once {got['now'][0]}, then {got['now'][1]}"),
        "G2": (got["took"] <= 1.5 and first not in left and left.get(last) == "compiling",
               f"{got['took']:.2f} s for {got['names']}, left {left}"),
        "G3": (got["once"] == [fault, fault, title] and got["moved"] == 0
               and got["twice"] == [fault, fault, title],
               f"one failure: {got['once']}, {got['moved']} compiled unasked; two: {got['twice']}"),
        "G4": (running == {"left": {}, "checks": 2} and plain == {"left": {first: fault}, "checks": 1},
               f"asking: {running}; not asking: {plain}"),
    }


def block(amount, tilt, invert, mode, tint, width):
    """`every-type`'s `Settings` as WGSL lays it out: four floats, a vec4f, a float, 48 bytes."""
    return list(struct.pack("<4f4ff12x", amount, tilt, invert, mode, *tint, width))


def score_blocks(got):
    offsets = {"amount": 0, "tilt": 4, "invert": 8, "mode": 12, "tint": 16, "width": 32}
    laid = got["offsets"] == offsets and got["size"] == 48
    exact = got["set"]["bytes"] == block(0.25, 30, 1, 2, (0.25, 0.5, 0.75, 0.4), 12)
    fallback = block(0.5, 45, 0, 1, (1, 128 / 255, 64 / 255, 1), 8)
    defaults = {name: got[name]["bytes"] == fallback for name in ("empty", "none", "wrong")}
    held = got["outside"]["bytes"] == block(1, 0, 0, 1, (1, 0, 0.5, 0.5), 40)
    skips = {name: one["skips"] for name, one in got["skips"].items()}
    tint = list(struct.unpack("<4I", bytes(got["hlg"]["bytes"][16:32])))
    raw = list(struct.unpack("<4I", struct.pack("<4f", 0.25, 0.5, 0.75, 0.4)))
    lifted = tint == [*got["lifted"], raw[3]] and all(a != b for a, b in zip(tint[:3], raw))
    return {
        "D1": (laid and exact, f"offsets {got['offsets']}, {got['size']} bytes; as set: {exact}"),
        "D2": (all(defaults.values()) and held, f"the defaults: {defaults}; held to range: {held}"),
        "D3": (skips == {"0": True, "-1": True, "0.5": False, "copy": False}, f"skips {skips}"),
        "D4": (lifted, f"lifted, the fourth as set: {lifted}"),
    }


def furthest(target, wanted):
    """The most any stored value is from `wanted` (0 to 1), in 65,535ths."""
    if len(target["values"]) != len(wanted):
        return math.inf
    gaps = [abs(level(target, i) - want * TOP) for i, want in enumerate(wanted)]
    return math.inf if any(math.isnan(gap) for gap in gaps) else max(gaps)


def score_drawing(got):
    copied = furthest(got["copy"][-1], [number(half(v)) for v in RAMP])
    texels = [number(half(v)) for v in colors()]
    stepped = {}
    for steps, white in POSTERIZE:
        wanted = [c for i in range(0, len(texels), 4) for c in posterized(steps, white, texels[i:i + 4])]
        stepped[f"{steps} {white}"] = round(furthest(got[f"posterize {steps} {white}"][-1], wanted), 3)
    cut = [round(level(got["root"][0], i), 1) for i in range(4)]
    first = got["root first"][0]
    kept = [number(bits) for bits in first["values"][:4]] if first["format"] == HALF else []
    unfinished = len(kept) == 4 and math.isnan(kept[0]) and kept[1:] == [2, -1, 1]
    sizes = [(one["width"], one["height"], one["format"]) for one in got["halves"]]
    asked = sizes == [(4, 3, HALF), (7, 5, UNORM)]
    passes = [furthest(one, wanted * (one["width"] * one["height"])) if one else math.inf
              for one, wanted in zip(got["halves"], ([0.125, 0.25, 0.375, 0.5], [0.125, 0.25, 0.75, 1]))]
    rows = [FRAME[:4], FRAME[4:8], [FRAME[8], 0, 0, 1]]
    nine = max(furthest(got[f"frame {i}"][-1], row * 4) for i, row in enumerate(rows))
    return {
        "E1": (copied <= 0.501, f"at most {copied:.3f} of a level away"),
        "E2": (max(stepped.values()) <= 1, f"levels away, by steps and white: {stepped}"),
        "E3": (cut == [0, TOP, 0, TOP] and unfinished, f"drawn {cut}; kept by the first of two: {kept}"),
        "E4": (asked and max(passes) <= 1, f"targets {sizes}; the passes at most {passes} levels away"),
        "E5": (nine <= 1, f"at most {nine:.3f} of a level away"),
    }


def score_undrawn(got):
    clauses = {
        "no file": 'this project has no filter named "warm-fade"',
        "not own": "this version of Frame Job draws only its own filters",
        "blur": "this version of Frame Job does not draw a blur step yet",
        "failed": "the card said no", "failed, no stop": "line 3: no such name",
        "compiling": "it was still being compiled after 10 seconds", "ready": "nil"}
    rows = {
        "no file": 'This project has no filter named "warm-fade".',
        "not own": "This version of Frame Job draws only its own filters.",
        "blur": SENTENCE,
        "failed": "This filter does not draw: the card said no.",
        "failed, no stop": "This filter does not draw: line 3: no such name.",
        "compiling": "nil", "ready": "nil"}
    frame = ['Clip 3\'s filter "a" is not drawn: this project has no filter named "a".',
             'Clip 3\'s filter "b" is not drawn: it was still being compiled after 10 seconds.',
             'Clip 12\'s filter "warm-fade" is not drawn: this version of Frame Job draws only its own filters.']
    one = 'Clip 12\'s filter "warm-fade" cannot be drawn: no. Fix it, or take it off the clip.'
    two = ('Clip 3\'s filter "a" cannot be drawn: yes. Clip 12\'s filter "warm-fade" cannot be drawn: no. '
           "Fix them, or take them off their clips.")
    # A wait that ran out has nothing to fix, so it comes before the filters the ending is about.
    late = 'Clip 12\'s filter "warm-fade" cannot be drawn: slow.'
    exports = {
        "one": one, "two": two, "late": f"{late} Export again in a moment.",
        "two late": f'{late} Clip 20\'s filter "b" cannot be drawn: slow. Export again in a moment.',
        "one and late": f'{late} Clip 3\'s filter "a" cannot be drawn: yes. Fix it, or take it off the clip.',
        "two and late": f'{late} Clip 3\'s filter "a" cannot be drawn: yes. Clip 30\'s filter "c" cannot be drawn: '
                        "no. Fix them, or take them off their clips."}
    wrong = [f"{what}: {got[what]}" for what, want in (
        ("clauses", clauses), ("rows", rows), ("row, no folder", rows["no file"]), ("frame", frame),
        *exports.items()) if got[what] != want]
    wanted = {name: {"range": ranged, "every": every} for name, _, ranged, every in uses()}
    missed = {name: got["uses"].get(name) for name, want in wanted.items() if got["uses"].get(name) != want}
    work = got["work"]
    return {
        "U1": (not wrong, "; ".join(wrong) or "each reason's words, the frame's and the export's"),
        "U2": (not missed, f"{len(wanted) - len(missed)} of {len(wanted)} projects" + (
            f"; not {missed}" if missed else "")),
        "U3": (set(work) == {"posterize", "solarize", "threshold"} and max(work.values()) <= 720,
               f"RECORD the work of each, of 18,000: {dict(sorted(work.items()))}"),
    }


SCORES = {"cache": score_cache, "waits": score_waits, "blocks": score_blocks, "drawing": score_drawing,
          "undrawn": score_undrawn}


def folder(path, files=None):
    """`path`, made afresh, holding `files`."""
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    for name, body in (files or {}).items():
        (path / f"{name}.fjfilter").write_text(body)
    return path


def run_group(binary, group, out):
    """One run's rows, each of them failed when the run did not end well."""
    scratch = folder(out / f"{group}-scratch")
    (scratch / "cases.json").write_text(json.dumps(cases()))
    (scratch / "uses.json").write_text(json.dumps([
        {"name": name, "project": project, "range": [SEC, 2 * SEC]} for name, project, *_ in uses()]))
    ran = bounded.run([str(binary), group, str(out / "own"), str(BUNDLED), str(out / "others"), str(scratch)],
                      RUN_BOUND, env=bounded.child_env({"MTL_DEBUG_LAYER": "1"}))
    (out / f"{group}.log").write_text(f"rc {ran['rc']}\n{ran['stderr']}\n{ran['stdout']}")
    if ran["rc"] != 0 or ran["expired"]:
        said = " ".join(ran["stderr"].split())[-300:]
        why = f"the {group} run ended {ran['rc']}{', past its bound' if ran['expired'] else ''}: {said}"
        return {row: (False, why) for row in GROUPS[group]}
    try:
        return SCORES[group](json.loads(ran["stdout"]))
    except (KeyError, ValueError, TypeError, struct.error) as error:
        return {row: (False, f"{type(error).__name__}: {error}") for row in GROUPS[group]}


def proof(sources, out, selected):
    """Scores the selected rows; answers the names of those that failed."""
    groups = [group for group, rows in GROUPS.items()
              if selected & set(rows) or (group == "cache" and "P1" in selected)]
    rows = {}
    try:
        folder(out / "own", own_texts())
        folder(out / "others", other_texts())
        entry_point, binary = out / "main.swift", out / "filter-programs-probe"
        shutil.copyfile(ROOT / "tools/proof/filter_programs_probe.swift", entry_point)
        swift_build.build(sources=[*swift_build.app_sources(sources), entry_point], output=binary)
    except Exception as error:  # noqa: BLE001 — an instrument that cannot run is a FAIL
        rows = {row: (False, f"{type(error).__name__}: {error}"[:600]) for row in selected}
        groups = []
    for index, group in enumerate(groups):
        rows.update(run_group(binary, group, out))
        if index == 0:
            log = (out / f"{group}.log").read_text()
            rows["P1"] = (log.startswith("rc 0\n"), f"built; the {group} run: {log.splitlines()[0]}")
    failed = set()
    for name in ROWS:
        if name in selected:
            ok, detail = rows[name]
            print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)
            failed |= set() if ok else {name}
    return failed


def run_mutant(name):
    rows, edits = MUTANTS[name]
    out = WORK / name
    if out.exists():
        tree_copy.remove_tree(str(out))
    tree = out / "tree"
    shutil.copytree(ROOT / "app/Sources", tree / "app/Sources")
    for file, anchor, replacement in edits:
        body = (tree / file).read_text()
        if body.count(anchor) != 1:
            print(f"mutant {name}: it could not be run — the anchor occurs {body.count(anchor)} times in {file}")
            return 2
        (tree / file).write_text(body.replace(anchor, replacement))
    failed = proof(tree / "app/Sources", out, set(ROWS))
    tree_copy.remove_tree(str(tree))
    exact = failed == set(rows)
    print(f"MUTANT {'PASS' if exact else 'FAILURE'}: {name} — failed {sorted(failed)}, its rows {rows}")
    return 0 if exact else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.mutant:
        return run_mutant(args.mutant)
    selected = {one.strip() for one in (args.only or ",".join(ROWS)).split(",") if one.strip()}
    if selected - set(ROWS):
        print(f"unknown rows: {sorted(selected - set(ROWS))}")
        return 2
    failed = proof(ROOT / "app/Sources", WORK / "app", selected)
    print(f"\n{len(selected) - len(failed)}/{len(selected)} rows passed"
          + (f"; failed {sorted(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
