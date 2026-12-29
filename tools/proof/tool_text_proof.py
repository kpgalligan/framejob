#!/usr/bin/env python3
"""The docs audit's second batch (#762, #763, #767; spec §11 in `deepening-8.md`): what the published
tools say, against what the app does.

    python3 tools/proof/tool_text_proof.py [--only D1,N1,…]

The built app (`proof_app`'s choice, Debug by default) in an instance of its own; no network.
`(c)` marks a control.

- C1  no string of a product tool in `tools/list` cites a design document: no "§", no "spec" as a
      word, no decision ID (`docs_site_proof.INTERNAL`'s). (c) the same reading finds one in a dev tool.
- C2  nor does what the app answers: a bad `click_color`'s refusal and a bad cursor file's.
- D1  `scope`'s text names the ops the core refuses (`phase9_probe` holds the list against the core),
      set_track's two keys among them, and no longer offers a tick in project time: `add_marker` with a
      nest open is refused at any tick, a `set_track` limiter there too. (c) `set_canvas` lands.
- D2  `relink_media`: the cursor file beside the new movie. Text only: `cu5_proof.py` runs the rule.
- D3  `get_cursor_events`' region is `width` and `height`: `add_zoom_action` refuses `w` and `h` and
      (c) takes the published shape.
- D4  `set_video`'s cutout names image clips, and an image clip takes `foreground`; (c) a video doesn't.
- D5  the qualifier's fade with chroma, text only.
- D6  `detect_silence` says both lengths are used as sent, and echoes 300001 and 7.
- D7  `ripple_delete_ranges`: an empty list is an error; (c) a list that merges to
      nothing gets the no-change answer instead, and the clips are as they were.
- N1  `set_media_color`'s `color` and `set_media_cursor`'s `cursor` publish object and null, both
      required; null clears a Camera Log and detaches a cursor file.
- Z1  (c) the startup parity check logged nothing.
"""
import argparse
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import docs_site_proof  # noqa: E402
import mcp  # noqa: E402
import proof_app  # noqa: E402

WORK = HERE / "work/tool-text"
SEC = 600_000
ROWS = "C1 C2 D1 D2 D3 D4 D5 D6 D7 N1 Z1".split()
DECISION = docs_site_proof.INTERNAL[0][0]
CITES = (re.compile(r"§"), re.compile(r"\bspec\b"), DECISION)


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def cited(text):
    return next((found.group(0) for found in (rule.search(text) for rule in CITES) if found), None)


def make(name, *given):
    path = WORK / name
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *given, str(path)], check=True)
    return str(path)


class Bench:
    def __init__(self, client):
        self.client = client
        self.schemas = client.schemas()
        self.path = str(WORK / "tools.framejob")
        client.call_with("new_project", {"path": self.path})
        self.movie = self.op("import_media", path=make(
            "movie.mov", "-f", "lavfi", "-i", "testsrc=s=640x360:d=4:r=30", "-f", "lavfi", "-i",
            "sine=440:d=4", "-pix_fmt", "yuv420p", "-shortest"))["media"]
        self.image = self.op("import_media", path=make(
            "still.png", "-f", "lavfi", "-i", "testsrc=s=320x180", "-frames:v", "1"))["media"]
        self.track = self.op("get_project")["project"]["tracks"][0]["id"]
        self.clip = self.add(self.movie, 0)
        self.still = self.add(self.image, 5 * SEC)
        self.op("save_project")

    def op(self, tool, **arguments):
        return self.client.call_with(tool, {"project": self.path, **arguments})

    def add(self, media, at):
        return self.op("add_clip", track=self.track, media=media, at=at)["new_clips"][0]

    def error(self, tool, **arguments):
        try:
            self.op(tool, **arguments)
            return None
        except mcp.ToolError as why:
            return str(why)

    def text(self, tool):
        return "\n".join(strings(self.schemas[tool]))

    def media(self, media):
        return next(m for m in self.op("get_project")["project"]["media"] if m["id"] == media)


def c1(b):
    leaks, dev = [], []
    for name, tool in b.schemas.items():
        found = next((f"{name}: {hit!r}" for hit in map(cited, strings(tool)) if hit), None)
        if found:
            (dev if "DEV TOOL" in str(tool.get("description")) else leaks).append(found)
    return not leaks and bool(dev), f"{len(b.schemas)} tools; product {leaks}; (c) dev {dev[:2]}"


def c2(b):
    color = b.error("set_video", clips=[b.clip], patch={"cursor": {"click_color": "#ffg"}}) or ""
    bad = WORK / "bad.fjcursor"
    bad.write_text('{"format": "framejob-cursor", "version": 1, "keys": {"typed": {"t": [], "label": []}}}')
    file = b.error("set_media_cursor", media=b.movie, cursor={
        "path": str(bad), "in_picture": True}) or ""
    good = "must be a CSS color, not" in color and "holds a typed key's time only" in file
    return good and not cited(color) and not cited(file), f"{color!r}; {file!r}"


def d1(b):
    text = b.schemas["trim_start"]["inputSchema"]["properties"]["scope"]["description"]
    old = [x for x in ("Eight ops", "pass the tick in project time") if x in text]
    new = [x for x in ("a compressor or limiter on set_track", "set_media_color, set_media_cursor, "
                       "set_media_speech", "refused whatever tick you send") if x not in text]
    b.op("nest", clips=[b.still])
    made = b.op("get_project")["project"]["nests"][0]
    b.op("set_scope", nest=made["id"])
    try:
        marker = b.error("add_marker", at=0)
        later = b.error("add_marker", at=6 * SEC)
        limiter = b.error("set_track", track=made["tracks"][0]["id"], limiter={})
        canvas = b.op("set_canvas", width=1280, height=720)
        b.op("undo")
    finally:
        b.op("set_scope")
    b.op("undo")
    ok = (marker and marker == later and "no meaning inside nest" in marker and limiter
          and "no meaning inside nest" in limiter and "set_canvas" in str(canvas.get("document_ops")))
    return not old and not new and bool(ok), (
        f"old left {old}, new missing {new}; add_marker {marker!r}; limiter {limiter!r}; (c) "
        f"set_canvas document_ops {canvas.get('document_ops')}; {len(text)} characters")


def said(b, tool, old, new):
    text = b.text(tool)
    problems = [f"still {x!r}" for x in old if x in text] + [f"lacks {x!r}" for x in new if x not in text]
    return problems


def d2(b):
    wrong = said(b, "relink_media", ["also clears the entry's cursor file"],
                 ["The entry takes the cursor file beside the new movie"])
    return not wrong, wrong or "old gone, new there"


def d3(b):
    wrong = said(b, "get_cursor_events", ["{x: qx, y: qy, w, h}"], ["{x: qx, y: qy, width, height}"])
    short = b.error("add_zoom_action", clip=b.clip, region={"x": 0, "y": 0, "w": 100, "h": 56}, at=0,
                    duration=SEC) or ""
    whole = b.error("add_zoom_action", clip=b.clip, region={"x": 0, "y": 0, "width": 100, "height": 56},
                    at=0, duration=SEC)
    return not wrong and "unknown field" in short and whole is None, f"{wrong}; {short!r}; (c) {whole!r}"


def d4(b):
    wrong = said(b, "set_video", ["taken by media and still clips only"],
                 ["taken by media, still and image clips only"])
    patch = {"cutout": {"subject": "foreground"}}
    image = b.error("set_video", clips=[b.still], patch=patch)
    video = b.error("set_video", clips=[b.clip], patch=patch)
    return not wrong and image is None and video is not None, f"{wrong}; image {image!r}; (c) {video!r}"


def d5(b):
    wrong = said(b, "set_video", ["chroma under about 0.06"], ["full from 0.06 and none at 0.02 or less"])
    return not wrong, wrong or "the fade is there"


def d6(b):
    keys = b.schemas["detect_silence"]["inputSchema"]["properties"]
    texts = [keys[k]["description"] for k in ("min_length", "padding")]
    wrong = [t for t in texts if "Rounded to" in t or "used exactly as sent" not in t]
    answer = b.op("detect_silence", min_length=300001, padding=7, mode="level")
    sent = (answer.get("min_length"), answer.get("padding"))
    return not wrong and sent == (300001, 7), f"{wrong}; echoed {sent}"


def d7(b):
    wrong = said(b, "ripple_delete_ranges", ["An empty list, and a list"], ["an empty list is an error"])
    empty = b.error("ripple_delete_ranges", ranges=[])
    before = b.op("get_project")["project"]["clips"]
    nothing = b.error("ripple_delete_ranges", ranges=[[SEC, SEC]])
    same = b.op("get_project")["project"]["clips"] == before
    return not wrong and empty and "empty" in empty and same and "made no change" in (nothing or ""), (
        f"{wrong}; [] → {empty!r}; (c) [[1 s, 1 s]] → {nothing!r}, clips unchanged {same}")


def n1(b):
    seen = {}
    for tool, key in (("set_media_color", "color"), ("set_media_cursor", "cursor")):
        schema = b.schemas[tool]["inputSchema"]
        seen[tool] = (schema["properties"][key].get("type"), key in schema["required"])
    b.op("set_media_color", media=b.movie, color={"log": "apple_log"})
    had = b.media(b.movie).get("color")
    b.op("set_media_color", media=b.movie, color=None)
    now = b.media(b.movie).get("color")
    import cu5_proof
    file = cu5_proof.write_cursor(WORK / "movie.fjcursor")
    b.op("set_media_cursor", media=b.movie, cursor={"path": str(file), "in_picture": False})
    held = bool(b.media(b.movie).get("cursor"))
    b.op("set_media_cursor", media=b.movie, cursor=None)
    cursor = (held, b.media(b.movie).get("cursor"))
    good = cursor == (True, None) and all(value == (["object", "null"], True) for value in seen.values())
    return good and bool(had) and not now, f"{seen}; Camera Log {had} → {now}; cursor attached, then {cursor}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    args = parser.parse_args()
    wanted = [r for r in ROWS if not args.only or r in args.only.split(",")]
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    scores = {}
    launched = mcp.launch(proof_app.binary())
    try:
        if launched.client is None:
            print("FAIL — the app did not come up")
            return 1
        bench = Bench(launched.client)
        for row in wanted:
            if row == "Z1":
                continue
            try:
                good, detail = globals()[row.lower()](bench)
            except Exception as why:  # noqa: BLE001 — a row's throw is its answer
                good, detail = False, f"{type(why).__name__}: {why}; " + \
                    traceback.format_exc(limit=2).splitlines()[-2].strip()
            scores[row] = bool(good)
            print(f"{row} {'pass' if good else 'FAIL'} — {detail}")
        bench.op("close_project", discard=True)
        if "Z1" in wanted:
            lines = [x for x in Path(launched.log_path).read_text(errors="replace").splitlines()
                     if "Frame Job: " in x]
            scores["Z1"] = not lines
            print(f"Z1 {'pass' if not lines else 'FAIL'} — {lines[:2]}")
    finally:
        launched.stop()
        mcp.remove_scratch(launched.socket_path)
    print(f"scores: {sum(scores.values())}/{len(wanted)}")
    return 0 if all(scores.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
