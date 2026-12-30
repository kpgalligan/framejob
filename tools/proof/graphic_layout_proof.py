#!/usr/bin/env python3
"""Text that fits, blank lines, 4:5 and small values in graphics (spec §11 #731, #759, #732, #761).

    python3 tools/proof/graphic_layout_proof.py [--app SOCKET] [--only F1,A2,…] [--mutant NAME]

The engine's rows are `graphic/`'s own tests, run by name:
F1  `text_test_js`: fitText's size fits and the next does not, with letter spacing either way, in
    Source Serif 4 with none, at whole and broken bounds; textLines' steps past blank lines.
B1  `a_blank_line_keeps_its_height`: the same steps read back from the pixels.
E1  the seventeen templates inside title-safe at every fifth frame, 1080 × 1350 among the sizes,
    with every enum option and a donut of nine slices.
E2  the same with long text and six slices.
C1  `chart_scales_follow_values_below_one`: 0.1, 0.2, 0.3 at the heights of 10, 20, 30, the figures'
    decimals, the size they share, a figure that holds at 30 and 60 fps, Line chart's callout, no range.
C2  End screen's circle at the top of its spring on four portrait shapes, and the ring's share.
V1  the six fixtures' text inside a 1080 × 1920 and a 1080 × 1350 frame, their frames at 1920 × 1080
    and 1080 × 1080 the shipped ones, and the revision table holding every current text.

The app's, over SOCKET (its own instance when none is given):
A1  a module that prints fitText's size and its width: "HELLO WORLD" in 300 with spacing 10 is 24, and
    the text is no wider than 300.
A2  a landscape project holding the End screen and Donut chart shipped before #732, renamed: Make
    Vertical at 4:5 in a copy re-sizes both and updates both, and the copy's End screen has its title,
    both spaces and the circle with its label inside title-safe. In place both are listed, not written.
Z0  no "Frame Job: " line in the instance's log (own instance only).

`--mutant` edits a clone of the engine, never the tree, and runs the rows it names there.
Exit: a plain run 0 iff every row passed; a mutant run 1 when every row it names failed (caught),
0 when one passed (survived), 2 when the control could not be performed.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import mcp  # noqa: E402
import proof_app  # noqa: E402
import tree_copy  # noqa: E402

WORK = ROOT / "tools/proof/work/graphic-layout"
SEC = 600_000
CARGO = {
    "F1": ("stdlib", ["text_test_js"]),
    "B1": ("render", ["a_blank_line_keeps_its_height"]),
    "E1": ("templates", ["every_template_draws_cleanly_inside_title_safe",
                         "every_enum_option_draws_cleanly_inside_title_safe"]),
    "E2": ("templates", ["long_text::long_text_draws_cleanly_inside_title_safe"]),
    "C1": ("templates", ["chart_scales_follow_values_below_one"]),
    "C2": ("templates", ["end_screens_circle_springs_inside_title_safe",
                         "donut_charts_ring_keeps_its_share"]),
    "V1": ("vertical_templates", ["portrait_text_inside_the_frame",
                                  "landscape_and_square_unchanged",
                                  "revision_table_holds_every_current_template"]),
}
APP = ["A1", "A2", "Z0"]
ROWS = list(CARGO) + APP
SHIPPED = "b71e20b5"  # the last text of both before #732

TEXT = "graphic/src/text.js"
GRAPHICS = "graphic/tests/graphics"
MUTANTS = {
    "fit-unmeasured": (["F1"], [
        (TEXT, "  if (guess >= max && isFinite(max) && width(max) <= maxWidth) return max;\n",
         "  return Math.max(min, Math.min(max, guess));\n")]),
    "max-taken-to-fit": (["F1"], [
        (TEXT, "  if (lo + 1 >= max && width(max) <= maxWidth) return max;\n",
         "  if (lo + 1 >= max) return max;\n")]),
    "bounds-as-text": (["F1"], [
        (TEXT, "const min = o.min === undefined ? 8 : Number(o.min);",
         "const min = o.min === undefined ? 8 : o.min;"),
        (TEXT, "const max = o.max === undefined ? 400 : Number(o.max);",
         "const max = o.max === undefined ? 400 : o.max;")]),
    "blank-height-lost": (["F1", "B1"], [
        (TEXT, "        dy = Number(dy) + owed;\n", "")]),
    "spaces-draw": (["F1", "B1"], [
        (TEXT, "if (adds && !/\\S/.test(String(l))) {", "if (adds && String(l) === \"\") {")]),
    "unit-added-up": (["F1"], [
        (TEXT, "  const adds = isFinite(Number(lineHeight));\n", "  const adds = true;\n")]),
    "column-by-width": (["E1", "E2"], [
        (f"{GRAPHICS}/end-screen.js",
         "    boxW = Math.max(0, Math.min(W * 0.8, "
         "(Math.max(room / 2.62, (room - 260 * u) / 2) * 16) / 9));\n",
         "    boxW = W * 0.8;\n")]),
    "legend-has-no-room": (["E1"], [
        (f"{GRAPHICS}/donut-chart.js",
         "    : Math.min(560 * u, room - 2 * columnR - thick)) / Math.max(1, n));\n",
         "    : 560 * u) / Math.max(1, n));\n")]),
    "no-room-to-spring": (["C2"], [
        (f"{GRAPHICS}/end-screen.js", "const room = safeH - 48 * u", "const room = safeH - 40 * u")]),
    "ring-without-a-share": (["C2"], [
        (f"{GRAPHICS}/donut-chart.js", "(Math.max(room - rows, room * 0.55) - thick)",
         "(room - rows - thick)")]),
    "no-range-divides": (["C1"], [
        (f"{GRAPHICS}/bar-chart.js", "  const top = highest > 0 ? highest : 1;\n",
         "  const top = highest;\n")]),
    "arrival-at-one-rate": (["C1"], [
        (f"{GRAPHICS}/bar-chart.js", "  let arrival = 1;\n  while (arrival < 3 * ctx.fps && ",
         "  let arrival = 11;\n  while (false && ")]),
    "bars-scale-from-one": (["C1"], [
        (f"{GRAPHICS}/bar-chart.js", "  const top = highest > 0 ? highest : 1;\n",
         "  const top = Math.max(1, highest);\n")]),
    "line-scale-from-one": (["C1"], [
        (f"{GRAPHICS}/line-chart.js", "  const span = highest > lo ? highest - lo : 1;\n",
         "  const span = Math.max(1, highest - lo);\n")]),
    "figures-whole": (["C1"], [
        (f"{GRAPHICS}/bar-chart.js", "places ? v.toFixed(places) : `${Math.round(v)}`",
         "`${Math.round(v)}`")]),
    "figure-dips": (["C1"], [
        (f"{GRAPHICS}/bar-chart.js", "figure(frame - 10 - i * 8 >= arrival ? v : ", "figure(")]),
    "figures-one-size": (["C1"], [
        (f"{GRAPHICS}/bar-chart.js", "font-size=\"${figureSize}\"", "font-size=\"${34 * u}\"")]),
    "callout-one-decimal": (["C1"], [
        (f"{GRAPHICS}/line-chart.js",
         "    const decimals = Math.min(3, (String(values[n - 1]).split(\".\")[1] || \"\").length);\n",
         "    const decimals = Number.isInteger(values[n - 1]) ? 0 : 1;\n")]),
}

results = {}
selected = set(ROWS)


def check(row, ok, detail):
    if row in selected:
        results[row] = bool(ok)
        print(f"{row} {'pass' if ok else 'fail'} — {detail}", flush=True)


# ---------------------------------------------------------------- the engine's rows

def clone(edits):
    """The engine and what its tests read, cloned under a scratch folder with `edits` made."""
    top = Path(tempfile.mkdtemp(prefix="graphic-layout-"))
    for name in ["graphic", "app/Sources", "app/Resources/Fonts", "docs/graphics-api.md",
                 "docs/graphics-api.d.ts", "project.yml"]:
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-cR", str(ROOT / name), str(top / name)], check=True)
    for file, before, after in edits:
        path = top / file
        text = path.read_text()
        if text.count(before) != 1:
            raise RuntimeError(f"{file}: `{before.strip()[:60]}` found {text.count(before)} times")
        path.write_text(text.replace(before, after))
    # A test binary has its own tree's path compiled in: the cloned ones would read ROOT's files.
    for test in (top / "graphic/tests").rglob("*.rs"):
        test.touch()
    return top


def engine_rows(top):
    wanted = [row for row in CARGO if row in selected]
    for binary in sorted({CARGO[row][0] for row in wanted}):
        ran = subprocess.run(["cargo", "test", "--release", "--test", binary], cwd=top / "graphic",
                             capture_output=True, text=True)
        text = ran.stdout + ran.stderr
        for row in [r for r in wanted if CARGO[r][0] == binary]:
            answers = {}
            for name in CARGO[row][1]:
                found = re.search(rf"^test {name} \.\.\. (?:.*\n)*?(ok|FAILED)$", text, re.M)
                listed = re.search(rf"^    {name}$", text, re.M)
                answers[name] = None if found is None else not listed
            if None in answers.values():
                print(text[-1500:])
                continue  # not scored: the build failed or the test is gone
            why = re.findall(r"^(?:\S+\.js: |\S+ .*outside title-safe|assertion|\d+x).*$", text, re.M)
            check(row, all(answers.values()),
                  "; ".join(f"{n} {'ok' if a else 'FAILED'}" for n, a in answers.items())
                  + (f" ({why[0][:160]})" if why and not all(answers.values()) else ""))


# ---------------------------------------------------------------- the app's rows

FIT = """export const meta = { name: "Fit", width: 1000, height: 400, durationInFrames: 30 };
export const schema = {};
export function render(frame, props, ctx) {
  const f = { family: "Montserrat", weight: 800, letterSpacing: 10 };
  const s = fitText("HELLO WORLD", 300, f);
  return svg(ctx, `<text x="0" y="200" font-size="20">${s}|${measureText("HELLO WORLD", { ...f, size: s }).width}</text>`);
}
"""


def shipped(stem):
    return subprocess.run(["git", "show", f"{SHIPPED}:{GRAPHICS}/{stem}.js"], cwd=ROOT,
                          capture_output=True, text=True, check=True).stdout


def a1(call):
    call("write_graphic", name="fit", source=FIT)
    svg = call("render_graphic", name="fit", frame=0, format="svg")["svg"]
    size, width = re.search(r">([\d.]+)\|([\d.]+)</text>", svg).groups()
    check("A1", float(size) == 24 and float(width) <= 300, f"size {size}, {width} px wide in 300")


def inside(svg, width, height):
    """Every text, space and circle of the End screen's `svg` that is not inside title-safe."""
    left, right, top, foot = width * 0.05, width * 0.95, height * 0.05, height * 0.95
    wrong = []
    number = r'="([-\d.e]+)"'
    title = re.search(rf'<text x{number} y{number}[^>]*font-size{number}[^>]*>Watch next<', svg)
    if not title or float(title[2]) - float(title[3]) * 0.75 < top:
        wrong.append(f"title {title and title[2]}")
    spaces = re.findall(rf'<rect x{number} y{number} width{number} height{number} rx', svg)
    if len(spaces) != 2:
        wrong.append(f"{len(spaces)} spaces")
    for x, y, w, h in [tuple(map(float, s)) for s in spaces]:
        if x < left or x + w > right or y < top or y + h > foot:
            wrong.append(f"space {x:.0f},{y:.0f} {w:.0f}×{h:.0f}")
    circle = re.search(r'translate\(([-\d.e]+) ([-\d.e]+)\) scale\([^)]*\)">\s*(?:<circle[^>]*/>)?\s*'
                       r'<circle cx="0" cy="0" r="([-\d.e]+)"', svg)
    label = re.search(rf'<text x="0" y{number}[^>]*>Subscribe<', svg.replace("\n", " "))
    if not circle or not label or float(circle[2]) + float(label[1]) > foot:
        wrong.append(f"circle {circle and circle[2]} label {label and label[1]}")
    return wrong


def a2(client, folder):
    def make(name, **arguments):
        path = folder / f"{name}.framejob"
        client.call("new_project", path=str(path))

        def call(tool, **more):
            return client.call_with(tool, {"project": str(path), **more})
        canvas = call("get_project")["project"]["canvas"]
        if (canvas["width"], canvas["height"]) != (1920, 1080):
            call("set_canvas", width=1920, height=1080, fps=[30, 1])
        for index, (module, stem) in enumerate([("ending", "end-screen"), ("shares", "donut-chart")]):
            call("write_graphic", name=module, source=shipped(stem))
            call("add_track", index=index + 1, name=module)
            track = call("get_project")["project"]["tracks"][index + 1]["id"]
            call("add_graphic_clip", track=track, at=0, name=module, width=1920, height=1080,
                 duration=8 * SEC)
        call("save_project")
        return path, call, call("make_vertical_version", shape="4:5", **arguments)

    copy = folder / "tall.framejob"
    wide, _, answer = make("wide", path=str(copy))
    graphics = answer["graphics"]
    problems = []
    if graphics["updated"] != ["ending", "shares"] or graphics["resized"] != 2 or graphics["listed"]:
        problems.append(f"a copy: {graphics}")
    for module, stem in [("ending", "end-screen"), ("shares", "donut-chart")]:
        if (copy / f"graphics/{module}.js").read_text() != (ROOT / GRAPHICS / f"{stem}.js").read_text():
            problems.append(f"{module} in the copy is not the current text")
        if (wide / f"graphics/{module}.js").read_text() != shipped(stem):
            problems.append(f"{module} in the source changed")
    drawn = client.call_with("render_graphic", {"project": str(copy), "name": "ending", "frame": 200,
                                                "format": "svg"})
    size = (drawn["ctx"]["width"], drawn["ctx"]["height"])
    problems += inside(drawn["svg"], *size) if size == (1080, 1350) else [f"drawn at {size}"]
    place, _, there = make("place", copy=False)
    listed = [x["name"] for x in there["graphics"]["listed"]]
    if listed != ["ending", "shares"] or there["graphics"]["updated"]:
        problems.append(f"in place: {there['graphics']}")
    if (place / "graphics/ending.js").read_text() != shipped("end-screen"):
        problems.append("the in-place module was written")
    old = inside(client.call_with("render_graphic", {
        "project": str(place), "name": "ending", "frame": 200, "format": "svg"})["svg"], 1080, 1350)
    if not old:
        problems.append("CONTROL: the shipped End screen reads as inside too")
    check("A2", not problems, "; ".join(problems) or f"both updated and inside at 4:5; the shipped one "
                                                     f"in place: {'; '.join(old)}")


def app_rows(client, folder):
    fit = folder / "fit.framejob"
    client.call("new_project", path=str(fit))
    for row, body in [
        ("A1", lambda: a1(lambda tool, **more: client.call_with(tool, {"project": str(fit), **more}))),
        ("A2", lambda: a2(client, folder)),
    ]:
        if row in selected:
            try:
                body()
            except Exception as error:  # noqa: BLE001 — a row's failure, never the run's
                check(row, False, f"{type(error).__name__}: {error}")
    for path in folder.glob("*.framejob"):
        try:
            client.call("close_project", project=str(path), discard=True)
        except mcp.ToolError:
            pass


def run_app(socket):
    if WORK.exists():
        tree_copy.remove_tree(str(WORK))
    WORK.mkdir(parents=True)
    if socket:
        app_rows(mcp.MCP(socket), WORK)
        selected.discard("Z0")
        return
    log = WORK / "instance.log"
    launched = mcp.launch(str(proof_app.binary()), [], log_path=str(log), timeout=120)
    try:
        if launched.client is None:
            for row in APP:
                check(row, False, "the app did not listen")
            return
        app_rows(launched.client, WORK)
    finally:
        launched.stop()
    said = [line.strip() for line in log.read_text(errors="replace").splitlines()
            if "Frame Job: " in line]
    check("Z0", not said, f"{said[:3] or 'nothing said'}")


def main():
    global selected
    parser = argparse.ArgumentParser()
    parser.add_argument("--app")
    parser.add_argument("--only")
    parser.add_argument("--mutant", choices=sorted(MUTANTS))
    args = parser.parse_args()
    named, edits = MUTANTS[args.mutant] if args.mutant else ([], [])
    if args.only:
        selected = set(args.only.split(","))
    elif args.mutant:
        selected = set(named)
    if selected - set(ROWS):
        parser.error(f"unknown rows {sorted(selected - set(ROWS))}")
    if selected & set(CARGO):
        top = ROOT
        try:
            top = clone(edits) if args.mutant else ROOT
            engine_rows(top)
        except RuntimeError as error:
            print(f"mutant {args.mutant}: the control could not be performed — {error}")
            return 2
        finally:
            if top != ROOT:
                shutil.rmtree(top)
    if selected & set(APP) and not args.mutant:
        run_app(args.app)
    missing = [row for row in ROWS if row in selected and row not in results]
    print(f"scores: {sum(results.values())}/{len(results) + len(missing)}"
          + (f"; not scored {missing}" if missing else ""))
    if not args.mutant:
        return 0 if results and not missing and all(results.values()) else 1
    if missing:
        print(f"mutant {args.mutant}: the control could not be performed — {missing} not scored")
        return 2
    survived = [row for row in named if results[row]]
    print(f"mutant {args.mutant}: " + (f"SURVIVED — {survived} passed" if survived else "caught"))
    return 0 if survived else 1


if __name__ == "__main__":
    sys.exit(main())
