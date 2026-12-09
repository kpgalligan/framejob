"""Graphic modules (road map "feature-videos", batch 1): what is inside a graphic. Its Source
section names the module, a JavaScript file in the project; its Properties rows are the module's
schema made into controls; and when the module's code changes, the clip redraws. Custom graphics
are best written by an AI agent, over MCP or with the Assistant in the app (the owner's note,
2026-12-08). A short video.

The media is `misty-hills.jpg` (Andrew Ridley on Unsplash, from Doctored's photos folder; its row
is in footage/CREDITS.md): green ridges under low cloud, a wet road at the foot, 1400 x 990, so
it fills the 16:9 canvas at scale 1.3714 (FILL). `setup` places it on the first track at 0 for
20 s, scaled to fill, and names it "Hills".

The graphic is `graphics/fj-forecast.js`, a forecast card for a made-up hill road ("Ridge Road",
11°) with mist drifting across the frame and rain as thick as its `rain` property says. It is not
Motion graphics' trail map and no template draws it. An AI agent (the one that wrote this story)
wrote it in two drafts, and `setup` puts both into the project over MCP as that route does:
`write_graphic` of the first draft (`DRAFT` below: the place and the temperature as plain dark
text, and straight rain; three properties) as `hill-forecast`, `add_graphic_clip` at 0 for 20 s
on a new front track named "Forecast", then `write_graphic` of the revision (fj-forecast.js: the
card, its cloud, the units, the accent and the mist; six properties). Frame Job keeps the code a
write replaces (site: `graphics/edit-a-module`, "Kept versions"), so the first draft is kept and
the take starts on the revision. Each write is checked: it must compile with no problem.

The beats follow the editor's own paths:
- A click on the clip's bar selects it; with every selected clip a graphic the Clip tab shows its
  Graphic sub-tab (`GraphicPane`). Source starts collapsed; a click on its header opens it
  (`click {section, state: true}`). Its rows are `GraphicPane.sourceSection`: Name (`meta.name`),
  File (`hill-forecast.js`), Revision (the first eight characters of the file's SHA-256), Open in
  Editor, Reveal in Finder, Duplicate as New Graphic…, and "No errors or warnings at the clip's
  first frame". Open in Editor is never pressed: it would open the owner's own editor.
- The Properties rows are `GraphicSchemaRows.row`, one per schema entry: a string is a field, a
  number with a min and a max a slider, an enum a pop-up, a colour a swatch, a boolean a
  checkbox. With no action selected a row writes `set_graphic` to the clip ("Graphic Rain").
  Rain is in both drafts' schemas, so the value the take sets is never a leftover (no warning).
- File ▸ Restore Graphic Version… (`AppDelegate+GraphicMenu`, `GraphicFileSheetController`,
  act `.restore`) opens on the selected clip's module when it has a kept version and says
  "1 version kept"; Restore (`graphicfile.confirm`) is `restoreGraphic(named:revision: nil)`,
  the newest kept text written back. The code it replaces is kept in its turn, so a second
  Restore swaps back (site: `graphics/manage-graphics`). A restore is not an undo step, so the
  take's history is the one property edit. Live reload redraws the clip, and the inspector's
  Properties and Revision follow the restored code.
- Space plays and stops (`handleEditorCharacter`); the rain and the mist move with `ctx.time`.

"Best written by an AI agent" is the owner's advice, said in the last beat over the revision
playing; it is not shown as the only way (the Source section's Open in Editor is a person's way).
The Assistant needs the person's own Anthropic key (`assistant/set-up`); the line says so. The
proof on screen is this graphic itself and its kept first draft, not Motion graphics' closing beat
(Source and a chip, the Assistant tab's no-key note, the MCP chip); no Settings window is shown,
because its MCP pane prints the take copy's path.

The layout is Motion graphics' (1600 x 900, the timeline asked for 200 pt at the small track
height). Every beat takes `"zoom": False` and none a `focus`: the inspector's rows and the canvas
must both stay on screen, since each beat's point is the two changing together. With the Source
section open, all six Properties rows still fit above the inspector's foot (the trial of
2026-12-09). Every sentence is kept to two caption lines: take 1's two longest wrapped to three,
and the bar then covered the timeline bar and met the chips' foot. The chips sit over the canvas's
lower left, since at the default top left they cover the card; in the restore beats the sheet is
centred over the canvas, clear of both.
"""

import shutil
from pathlib import Path

PHOTO = "misty-hills.jpg"
TICKS = 600000
FILL = 1920 / 1400  # the photo's width onto the canvas's; its height then covers 1080
MODULE = "hill-forecast"
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler
# Chips (the menu's and Space's) over the canvas's lower left, above a two-line caption: at the
# default top left they would cover the forecast card.
CHIPS = {"x": 140, "y": 760}

# The agent's first draft: the place and the temperature as plain dark text over the sky, and
# straight rain. The revision is graphics/fj-forecast.js.
DRAFT = """// Hill forecast, first draft: the place and the temperature, and the rain.
export const meta = { name: "Hill forecast", durationInFrames: 600 };

export const schema = {
  place: { type: "string", default: "Ridge Road", label: "Place" },
  temp:  { type: "number", default: 11, min: -20, max: 40, step: 1, label: "Temperature" },
  rain:  { type: "number", default: 0, min: 0, max: 100, step: 1, label: "Rain" },
};

export function render(frame, props, ctx) {
  const W = ctx.width, H = ctx.height, u = Math.min(W, H) / 1080, t = ctx.time;
  let rain = "";
  for (let i = 0; i < Math.round(props.rain * 1.6); i++) {
    const len = 70 * u, span = H + len;
    const y = ((random(`y${i}`) * span + t * 1300 * u) % span) - len;
    const x = random(`x${i}`) * W;
    rain += `<line x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${x.toFixed(1)}" y2="${(y + len).toFixed(1)}"
      stroke="#ffffff" stroke-opacity="0.4" stroke-width="${3 * u}"/>`;
  }
  return svg(ctx, `${rain}
    <text x="${96 * u}" y="${150 * u}" font-family="'Source Sans 3'" font-weight="700"
      font-size="${48 * u}" fill="#1c2622">${escapeXml(props.place)}</text>
    <text x="${92 * u}" y="${282 * u}" font-family="'Source Sans 3'" font-weight="800"
      font-size="${128 * u}" fill="#1c2622">${Math.round(props.temp)}°</text>`);
}
"""


def make_photo(path):
    """The photo copied from Doctored's photos folder; its row in footage/CREDITS.md was
    appended when it was first copied (this only checks it is there)."""
    path = Path(path)
    shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / PHOTO, path)
    if f"`{PHOTO}`" not in (path.parent / "CREDITS.md").read_text():
        raise RuntimeError(f"footage/CREDITS.md has no row for {PHOTO}")


def write(client, project, source, what):
    """`write_graphic` of `source` as MODULE; it must compile with no problem."""
    written = client.call_with("write_graphic", {"project": project, "name": MODULE,
                                                 "source": source})
    if not written.get("ok") or written.get("diagnostics"):
        raise RuntimeError(f"{MODULE} ({what}): {written.get('diagnostics') or written}")
    return written


def setup(client, take):
    """The photo on the first track at 0 for 20 s, filling the canvas, named Hills; the agent's
    first draft written, placed at 0 for 20 s on a new front track and named Forecast; then its
    revision written over it, so Frame Job keeps the first draft."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][PHOTO], "at": 0})["new_clips"][0]
    client.call_with("trim_end", {"project": project, "clip": clip, "to": 20 * TICKS})
    client.call_with("set_video", {"project": project, "clips": [clip],
                                   "patch": {"scale": round(FILL, 4)}})
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Hills"}})
    write(client, project, DRAFT, "first draft")
    front = client.call_with("add_track", {"project": project, "name": "Track 2"})["new_tracks"][0]
    forecast = client.call_with("add_graphic_clip", {
        "project": project, "track": front, "name": MODULE, "at": 0,
        "duration": 20 * TICKS})["new_clips"][0]
    client.call_with("set_clip", {"project": project, "clips": [forecast],
                                  "patch": {"name": "Forecast"}})
    revision = (Path(__file__).resolve().parent.parent / "graphics" / "fj-forecast.js").read_text()
    write(client, project, revision.replace('name: "Frame Job forecast"', 'name: "Hill forecast"'),
          "revision")


def restore(cue=None, settle=0.8):
    """File ▸ Restore Graphic Version… and its Restore (the newest kept code written back), the
    click on `cue`'s words when given, so the sheet's "1 version kept" stays up until then."""
    return [
        {"action": "menu", "path": ["File", "Restore Graphic Version…"], "settle": 0.5},
        *([{"cue": cue, "lead": 0.3}] if cue else []),
        {"action": "click", "target": {"id": "graphicfile.confirm"}, "settle": settle,
         "late": True},
    ]


def beats():
    return [
        {
            "name": "Its module",
            "zoom": False,
            "caption": CAPTION,
            "say": "Every graphic is drawn by a module: a small JavaScript program in your "
                   "project. Select the clip, and Source names its file.",
            "steps": [
                {"action": "click", "target": {"ruler": 3}, "settle": 0.4},
                {"cue": "Select the clip", "lead": 0.3},
                {"action": "click", "target": {"clip": "Forecast", "at": 0.5}, "settle": 0.4},
                {"cue": "Source names", "lead": 0.3},
                {"action": "click", "target": {"section": "Source"}, "state": True,
                 "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "Its properties",
            "zoom": False,
            "caption": CAPTION,
            "say": "Its schema names the properties, and each one becomes a control. Raise Rain, "
                   "and the program draws more of it.",
            "steps": [
                {"cue": "each one becomes", "lead": 0.2},
                {"action": "move", "target": {"label": "Place", "in": "Properties"},
                 "settle": 0.3, "late": True},
                {"action": "move", "target": {"label": "Accent", "in": "Properties"},
                 "settle": 0.2, "late": True},
                {"cue": "Raise Rain", "lead": 0.2},
                {"action": "slide", "target": {"slider": "Rain", "in": "Properties"},
                 "value": 85, "seconds": 1.6, "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "Its first draft",
            "zoom": False,
            "caption": CAPTION,
            "say": "An AI agent wrote this module over MCP, then revised it. Frame Job kept the "
                   "first draft. Choose File, Restore Graphic Version, and the clip redraws from "
                   "it, with the three rows its schema names.",
            "steps": [
                {"cue": "wrote this module", "lead": 0.2},
                {"action": "move", "target": {"viewer": [560, 300]}, "settle": 0.3},
                {"cue": "Choose File", "lead": 0.3},
                *restore(cue="the clip redraws", settle=2.4),
            ],
        },
        {
            "name": "Agents write them",
            "zoom": False,
            "caption": CAPTION,
            "say": "Restore again, and the revision is back. Custom graphics are best written by "
                   "an AI agent. Ask the Assistant in the app, with your own Anthropic key, or "
                   "connect your own agent over MCP.",
            "steps": [
                {"cue": "Restore again", "lead": 0.3},
                *restore(settle=0.6),
                {"cue": "Custom graphics", "lead": 0.2},
                {"action": "key", "keys": "space", "settle": 0,
                 "chip": {"label": "KEY", "text": "Space  ·  play"}},
                {"action": "wait", "seconds": 7.5},
                {"action": "key", "keys": "space", "settle": 1.0,
                 "chip": {"label": "KEY", "text": "Space  ·  stop"}},
            ],
        },
    ]


STORY = {
    "slug": "graphic-modules",
    "format": "short",
    "pages": ["graphics/write-a-module", "graphics/edit-a-module", "graphics/module-api",
              "graphics/agents-and-graphics", "graphics/graphic-tab", "graphics/manage-graphics"],
    "media": [PHOTO],
    "make": {PHOTO: make_photo},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200", "-FrameJobTimelineTrackHeight", "0"],
    "content": [1600, 900],
    "captions": True,
    "chip_at": CHIPS,
    "title": {
        "kicker": "GRAPHICS",
        "title": "Graphic modules",
        "subtitle": "Inside every graphic, a small program.",
    },
    "intro": "Here's what's inside a graphic, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's graphic modules, in Frame Job."},
    "about": {
        "title": "Graphic modules in Frame Job",
        "description": "What is inside a graphic in Frame Job: the Source section names its "
                       "module, a small JavaScript program in your project; the Properties rows "
                       "come from the module's schema; and when the module's code changes, the "
                       "clip redraws, shown with File ▸ Restore Graphic Version… and an AI "
                       "agent's first draft. Custom graphics are best written by an AI agent: "
                       "the Assistant in the app, with your own Anthropic key, or your own agent "
                       "over MCP. Photo: Andrew Ridley on Unsplash.",
        "tags": ["Frame Job", "video editing", "motion graphics", "JavaScript", "AI agents",
                 "MCP", "macOS"],
    },
}
