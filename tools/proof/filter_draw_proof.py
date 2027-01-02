#!/usr/bin/env python3
"""FE3b part 2, phase 2b-2 (#903; `designs/filters-engine.md` §10.4; spec §11 WF-28) — the written
filters' stage: PREPARE, each filter's passes in the list's order, PLACE. No app is launched, and no
frame in the app draws a written filter yet: nothing hands the compositor a project's folder.

    python3 tools/proof/filter_draw_proof.py [--only ROWS]
    python3 tools/proof/filter_draw_proof.py --frames DIR
    python3 tools/proof/filter_draw_proof.py --mutant NAME
    python3 tools/proof/filter_draw_proof.py --timing [--smoke]

`filter_draw_probe.swift` is built over `app/Sources`, the tree's `Compositor.metal` beside it, and run
once a row with `MTL_DEBUG_LAYER=1`: Metal's own validation ends a run that misuses it, and fails that
row alone. It draws a layer as `encodeLayers` does, `hideFirst`, `blurFirst`, `filterFirst`,
`drawLayer`, and reads the 16-bit-float target back. Its filters are the three Frame Job bundles,
`copy` of the crate's fixtures and five written here.

The pattern of S1, S2 and S10 is 320 × 180: one-pixel lines, a checker and a ramp, opaque on its left
half, clear on its right with the left's colors inverted stored under it. Each of the three runs
twice: straight, and premultiplied. Differences are in 255ths.

P1  the probe builds and answers; the layer's block is 656 bytes.
S1  `copy` against no filter at scale 1 on whole pixels, uncropped, cropped 120/60/90/40 and with a
    40-pixel corner radius: every channel within 1.
S2  the same at scale 0.5 turned 30°, and with a reflection: within 1 but on a cropped edge's rim, the
    pixels whose samples cross it (WF-28 (i)), printed. A straight source's color is also let off
    within 1.5 source pixels of the line where its alpha changes ((j)), printed with its pixels and
    held to 64 + 1; its alpha there is within 1.
S3  [invert, half], [half, invert] and [half, invert, half] are their formulas, and a Blur draws the
    same bytes either side of `half`. The last list again, at opacity 0.5 with a 40-pixel corner on a
    linear-light canvas, is a picture already worked out drawn with no filter. CONTROL: at opacity 1
    it is not.
S4  `hide_first_proof.py`'s pair under a Pixelate region at 100 % with `smear`, which reads 40 pixels
    away, and with Blur 100 % before it: the same bytes. CONTROL: with no region they differ.
S5  the nine numbers of `frame`, cropped, on an HLG canvas, at quality 0.5 and past the size limit; a
    crop moved 60 pixels keeps `grid`'s lines on their own columns and makes no texture.
S6  every target the cropped picture's size, 6,144 × 88 for 7,000 × 100, half at quality 0.5; a pass at
    half size in `rgba16Float`; three textures at most for four filters.
S7  after a frame of another size the pool holds that size alone, and a second of it makes none.
S8  with a pool that can make no texture the stage throws `noTarget` and nothing is drawn.
S9  every filter at `amount` 0, not Frame Job's own or missing, no folder, and a slate: the bytes of the
    layer with none, and no texture made. CONTROL: `half` is not.
S10 S1 on a linear-light canvas and on an HLG one.
F1  with `--frames DIR` alone: a card under no filter and under each bundled one, at its defaults and at
    `amount` 1, as PNGs in DIR: seven different pictures.

`--timing`, alone: milliseconds a frame on the graphics card and to encode, at 3840 × 2160, for a plain
clip, one filter, four, four under a fixed crop and four under a crop whose size changes every frame,
beside the owner's lines. RECORD rows, nothing scored; on a quiet Mac. `--smoke` only shows that the
command works.

`--mutant NAME` makes one change in a copy of `app/Sources`, builds the probe from it and runs its rows:
CAUGHT (exit 0) when the probe answers and each of them fails, else SURVIVED (exit 1). Exit 0 when every
row passes, 1 otherwise, 2 when a mutant could not be run.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "graphics_spike"))
import bounded  # noqa: E402
import hide_first_proof as hide  # noqa: E402
import smooth_blur_proof as blur  # noqa: E402
import swift_build  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/filter-draw"
BUNDLED = ROOT / "app/Resources/Filters"
GOOD = ROOT / "filter/tests/fixtures/good"
RUN_BOUND = 120
CARD = (640, 360)
ROWS = ("P1", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S10")
LINES = {"one filter": 2, "four": 8}

STAGE = "app/Sources/Compositor+Filters.swift"
POOL = "app/Sources/FilterPool.swift"
# name: (the rows that fail; the edits)
MUTANTS = {
    "place-flag-off": (["S1"], [(STAGE, "        u.hideBound = 3\n", "        u.hideBound = 0\n")]),
    "hide-after": (["S4"], [
        (STAGE, "        u.obscureEnabled = 0\n", ""),
        (STAGE, "        u.reflectionPass = 0\n", "        u.reflectionPass = 0\n        u.obscureEnabled = 0\n")]),
    "point-order": (["S3"], [
        (STAGE, "!filter.isPoint || index < first ? filter", "!filter.isPoint || index > last ? filter"),
        (STAGE, "filter.isPoint && index > last ? filter", "filter.isPoint && index < first ? filter")]),
    "between-as-place": (["S3"], [(
        STAGE, "            prepare(u, filters: [], width: width, height: height), filters: [filter])",
        "            u, filters: [filter])")]),
    "fault-falls-back": (["S8"], [(
        STAGE, "        var picture = try filterTarget(plan)\n",
        "        guard var picture = try? filterTarget(plan) else { return }\n")]),
    "pool-keeps": (["S7"], [(POOL, "let keep = most[key] ?? 0", "let keep = most[key] ?? textures.count")]),
    "origin-zero": (["S5"], [(
        STAGE, "origin: SIMD2(uniforms.cropL, uniforms.cropT)", "origin: SIMD2(0, 0)")]),
    "cap-off": (["S6"], [(STAGE, "static let maxSide = 6144", "static let maxSide = 16384")]),
}

# ---- the texts ------------------------------------------------------------------


def text(name, settings, passes, body):
    head = json.dumps({"format": 1, "name": name, "author": "Frame Job"})[:-1]
    return (f'/*filter\n{head}, "settings": {json.dumps(settings)}, "passes": {json.dumps(passes)}}}\n*/\n'
            f"{body}")


WHICH = [{"name": "which", "label": "Which", "type": "choice",
          "options": ["Size", "Origin", "Clock", "Rest"], "default": "Size"}]
TEXTS = {
    "half": text("Half", [], [{"fn": "halved"}], """
fn halved(uv: vec2f) -> vec4f {
    let source = picture(uv);
    return vec4f(source.rgb * 0.5, source.a);
}
"""),
    "smear": text("Smear", [], [{"fn": "smeared"}], """
fn smeared(uv: vec2f) -> vec4f {
    let reach = vec2f(40.0 * frame.unit / frame.size.x, 0.0);
    return (picture(uv - reach) + picture(uv + reach)) * 0.5;
}
"""),
    "show": text("Show", WHICH, [{"fn": "shown"}], """
// `frame`'s numbers, each over a round one that brings it under 1.
fn shown(uv: vec2f) -> vec4f {
    if settings.which < 0.5 { return vec4f(frame.size / 8192.0, 0.0, 1.0); }
    if settings.which < 1.5 { return vec4f(frame.origin / 8192.0, 0.0, 1.0); }
    if settings.which < 2.5 { return vec4f(frame.frame / 1024.0, frame.time / 64.0, 0.0, 1.0); }
    return vec4f(frame.unit / 8.0, frame.seed / 65536.0, frame.white, 1.0);
}
"""),
    "grid": text("Grid", [], [{"fn": "lined"}], """
fn lined(uv: vec2f) -> vec4f {
    let on = select(0.0, 1.0, floor(pixel(uv).x) % 64.0 == 0.0);
    return vec4f(on, on, on, 1.0);
}
"""),
    "two": text("Two", [], [{"fn": "first", "scale": 0.5}, {"fn": "second"}], """
fn first(uv: vec2f) -> vec4f { return previous(uv); }
fn second(uv: vec2f) -> vec4f { return previous(uv); }
"""),
}


def folder(path, files):
    """`path`, made afresh, holding `files`: a name and its text."""
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    for name, body in files.items():
        (path / name).write_bytes(body if isinstance(body, (bytes, bytearray)) else body.encode())
    return path


def card():
    """Ramps across the top third, bars below it, noise at the foot."""
    width, height = CARD
    grain, out = hide.noise(width, height), bytearray()
    bars = [(255, 255, 255), (255, 255, 0), (0, 255, 255), (0, 255, 0),
            (255, 0, 255), (255, 0, 0), (0, 0, 255), (0, 0, 0)]
    for y in range(height):
        for x in range(width):
            level = x * 255 // (width - 1)
            if y < height // 3:
                out += bytes([(level, level, level), (level, 128, 255 - level)][y * 6 // height])
            elif y < height * 2 // 3:
                out += bytes(bars[x * 8 // width])
            else:
                at = (y * width + x) * 3
                out += grain[at:at + 3]
    return out


# ---- the probe --------------------------------------------------------------------

def build(sources, out, optimize=False):
    """The probe over `sources` beside the tree's shader, and the folders it reads."""
    texts = {f"{name}.fjfilter": body for name, body in TEXTS.items()}
    texts["copy.fjfilter"] = (GOOD / "copy.fjfilter").read_text()
    texts |= {path.name: path.read_bytes() for path in BUNDLED.glob("*.fjfilter")}
    folder(out / "own", texts)
    # A file the check passes that is not one of the cache's own.
    folder(out / "project", texts | {"grain.fjfilter": (GOOD / "grain.fjfilter").read_text()})
    hide.WORK = out
    library = blur.library(ROOT / blur.SHADER, "probe")
    entry, binary = library.parent / "main.swift", library.parent / "filter-draw-probe"
    shutil.copyfile(HERE / "filter_draw_probe.swift", entry)
    swift_build.build(sources=[*swift_build.app_sources(sources), entry], output=binary, optimize=optimize)
    return binary


def run(binary, out, arguments, files=None, bound=RUN_BOUND, validate=True):
    """What one run of the probe answers, and its scratch folder."""
    scratch = folder(out / f"{arguments[0]}-{arguments[1]}", files or {})
    env = bounded.child_env({"MTL_DEBUG_LAYER": "1"} if validate else {})
    ran = bounded.run([str(binary), *map(str, arguments), str(out / "own"), str(out / "project"),
                       str(scratch)], bound, env=env)
    (scratch / "run.log").write_text(f"rc {ran['rc']}\n{ran['stderr']}\n{ran['stdout']}")
    if ran["rc"] != 0 or ran["expired"]:
        raise RuntimeError(f"the run ended {ran['rc']}{', past its bound' if ran['expired'] else ''}: "
                           + " ".join(ran["stderr"].split())[-400:])
    return json.loads(ran["stdout"]), scratch


# ---- the rows ---------------------------------------------------------------------

def at_rest(got):
    """S1's rule over every case of `got`."""
    worst = {name: round(max(one["color"], one["alpha"]), 3) for name, one in got.items()}
    return len(got) == 6 and max(worst.values()) <= 1 and all(one["drawn"] > 2000 for one in got.values()), worst


def s2(got):
    ok, said = len(got) == 12, []
    for name, one in got.items():
        straight = name.endswith("straight")
        ok &= max(one["color"], one["alpha"]) <= 1 and one["edge_alpha"] <= 1 and one["edge"] <= 65
        ok &= (one["rims"] > 0) == name.startswith("cropped") and (one["edges"] > 0) == straight
        part = f"{name}: color {one['color']:.3f}, alpha {one['alpha']:.3f}"
        if one["over"]:
            part += f", {one['over']} pixels over 1"
        if one["rims"]:
            part += f"; the rim {one['rim']:.1f} over {one['rims']} pixels"
        if one["edges"]:
            part += f"; the line {one['edge']:.1f} over {one['edges']} pixels, alpha {one['edge_alpha']:.3f}"
        said.append(part)
    return ok, "\n         " + "\n         ".join(said)


def s3(got):
    lists = {name: got[name] for name in ("invert, half", "half, invert", "half, invert, half")}
    between = max(got["between"]["color"], got["between"]["alpha"])
    control = max(got["between, opaque"]["color"], got["between, opaque"]["alpha"])
    return (max(lists.values()) <= 1 and got["blur either side"] and got["the blur blurs"] and between <= 1
            and got["between"]["drawn"] > 50000 and control > 1,
            f"from their formulas { {name: round(worst, 3) for name, worst in lists.items()} }; a Blur either "
            f"side the same bytes: {got['blur either side']}; the draw between {between:.3f}, CONTROL at "
            f"opacity 1 {control:.1f}")


def s4(got):
    ok = all(one["region on"] and not one["region off"] for one in got.values())
    return ok and len(got) == 2, f"the pair drawn alike: {got}"


def s5(got):
    def near(values, size, origin, white):
        wanted = [size[0] / 8192, size[1] / 8192, 0, origin[0] / 8192, origin[1] / 8192, 0,
                  45 / 1024, 1.5 / 64, 0, 0.5 / 8, 40000 / 65536, white]
        return len(values) == 12 and max(abs(a - b) for a, b in zip(values, wanted)) <= 1 / 65535

    told = {"cropped": near(got["cropped"], (110, 80), (120, 60), 1),
            "hlg": near(got["hlg"], (110, 80), (120, 60), got["lifted"]) and 0 < got["lifted"] < 0.99,
            "half": near(got["half"], (110, 80), (120, 60), 1),
            "wide": near(got["wide"], (7000, 100), (0, 0), 1)}
    lines = got["columns"] == {"60": [64, 128], "120": [128, 192]}
    still = got["grid sizes"] == [[110, 80]] * 2 and got["made"][0] == got["made"][1] > 0
    return (all(told.values()) and lines and still,
            f"as WF-28 (e) has them: {told}; white in HLG {got['lifted']:.3f}; lines at {got['columns']}; "
            f"textures made {got['made']}")


def s6(got):
    wanted = {"cropped": ["110x80 float", "110x80 unorm"], "half": ["55x40 float", "55x40 unorm"],
              "wide": ["6144x88 float", "6144x88 unorm"],
              "two": ["110x80 float", "110x80 unorm", "55x40 float"]}
    four = len(got["four"]) <= 3 and {one.split()[0] for one in got["four"]} == {"110x80"}
    return all(got[name] == held for name, held in wanted.items()) and four, f"{got}"


def s7(got):
    return (got["first"] == ["110x80 float", "110x80 unorm"]
            and got["second"] == ["320x180 float", "320x180 unorm"] and got["made"] == 0,
            f"held {got['first']}, then {got['second']}; the next frame made {got['made']}")


def s8(got):
    return (got["sound"] == "drawn" and got["something"] and got["broken"] == "noTarget" and got["nothing"],
            f"{got['broken']}, nothing drawn: {got['nothing']}; CONTROL {got['sound']}")


def s9(got):
    return (len(got["same"]) == 6 and all(got["same"].values()) and got["made"] == 0 and got["control"],
            f"the layer's own bytes: {got['same']}; {got['made']} textures; CONTROL differs: {got['control']}")


def s10(got):
    each = {name: at_rest(one) for name, one in got.items()}
    return len(each) == 2 and all(ok for ok, _ in each.values()), f"{ {name: worst for name, (_, worst) in each.items()} }"


SCORES = {
    "P1": lambda got: (got["block"] == 656, f"built; a block of {got['block']} bytes; {got['card']}"),
    "S1": at_rest, "S2": s2, "S3": s3, "S4": s4, "S5": s5, "S6": s6, "S7": s7, "S8": s8, "S9": s9, "S10": s10,
}


def pair():
    """S4's pictures and region, in the probe's own shapes."""
    grain = hide.noise(hide.W, hide.H)
    return {"noise.rgb": grain, "raised.rgb": hide.raised(grain, hide.W, hide.box_spans(hide.HIDDEN)),
            "region.json": json.dumps(hide.region(hide.HIDDEN))}


def say(name, ok, detail):
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}", flush=True)


def proof(sources, out, selected):
    """Scores the selected rows; answers the names of those that failed, and the probe."""
    try:
        binary = build(sources, out)
    except Exception as error:  # noqa: BLE001 — an instrument that cannot run is a FAIL
        for name in (row for row in ROWS if row in selected):
            say(name, False, f"{type(error).__name__}: {error}"[:600])
        return set(selected), None
    failed = set()
    for name in (row for row in ROWS if row in selected):
        try:
            got, _ = run(binary, out, ["row", name], pair() if name == "S4" else None)
            ok, detail = SCORES[name](got)
        except Exception as error:  # noqa: BLE001
            ok, detail = False, f"{type(error).__name__}: {error}"[:600]
        say(name, ok, detail)
        failed |= set() if ok else {name}
    return failed, binary


def frames(binary, out, into):
    """F1: the card under no filter and each bundled one, as PNGs in `into`."""
    try:
        got, scratch = run(binary, out, ["frames", *CARD], {"card.rgb": card()})
        into.mkdir(parents=True, exist_ok=True)
        pictures = {name: (scratch / f"{name}.rgb").read_bytes() for name in got["frames"]}
        for name, pixels in pictures.items():
            hide.write_png(into / f"{name}.png", *CARD, pixels)
        ok, detail = len(set(pictures.values())) == len(pictures) == 7, f"{sorted(pictures)} in {into}"
    except Exception as error:  # noqa: BLE001
        ok, detail = False, f"{type(error).__name__}: {error}"[:600]
    say("F1", ok, detail)
    return ok


def timing(smoke):
    out = WORK / "timing"
    binary = build(ROOT / "app/Sources", out, optimize=True)
    size = (640, 360, 5, 1) if smoke else (3840, 2160, 60, 5)
    got, _ = run(binary, out, ["bench", *size], bound=600, validate=False)

    def middle(name, kind):
        rounds = sorted(got[name][kind])
        return rounds[len(rounds) // 2]

    print(f"  RECORD {size[0]} × {size[1]}, {size[3]} round(s) of {size[2]} frames"
          + (": a smoke run, no figure to read" if smoke else ""))
    plain = middle("a plain clip", "gpu")
    for name in ("a plain clip", "one filter", "four", "four, a fixed crop", "four, a crop whose size changes"):
        gpu, encode = middle(name, "gpu"), middle(name, "encode")
        line = LINES.get(name.split(",")[0])
        print(f"  RECORD {name}: {gpu:.3f} ms on the card, {encode:.3f} to encode"
              + (f"; {gpu - plain:.3f} over the plain clip, the owner's line {line}" if line else ""), flush=True)
    return 0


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
    failed, _ = proof(tree / "app/Sources", out, {"P1", *rows})
    tree_copy.remove_tree(str(tree))
    caught = failed == set(rows)
    print(f"{'CAUGHT' if caught else 'SURVIVED'}: {name} — failed {sorted(failed)}, its rows {rows}")
    return 0 if caught else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    parser.add_argument("--frames", type=Path, metavar="DIR")
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.timing:
        return timing(args.smoke)
    if args.mutant:
        return run_mutant(args.mutant)
    selected = {one.strip() for one in (args.only or ",".join(ROWS)).split(",") if one.strip()}
    if selected - set(ROWS):
        print(f"unknown rows: {sorted(selected - set(ROWS))}")
        return 2
    failed, binary = proof(ROOT / "app/Sources", WORK / "app", selected)
    count = len(selected)
    if args.frames:
        count += 1
        if binary is None or not frames(binary, WORK / "app", args.frames.expanduser()):
            failed |= {"F1"}
    print(f"\n{count - len(failed)}/{count} rows passed" + (f"; failed {sorted(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
