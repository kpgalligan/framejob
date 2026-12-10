"""Split at Shot Changes (road map "feature-videos", batch 2): a montage of five shots in one clip,
cut into one clip per shot by Clip ▸ Split at Shot Changes, and one of the pieces ripple-deleted to
show they are clips of their own. A short video.

The media is `S2-montage.mov`, made by `make_montage` from five of the owner's stock clips (its row
is in footage/CREDITS.md): 3.6 s of each, joined with hard cuts at 3.6, 7.2, 10.8 and 14.4 s, 1920 x
1080 at 30 fps, 18 s, H.264 SDR BT.709, no sound and no metadata. The order is the bridge's
underside, the snow leopard on the rocks, the bridge with the sun and water, the crowned pigeon, the
snow leopard among the trees, so no two neighbours share their colours (the shots kind compares
colour histograms, `editing/split-at-shot-changes`). The three HLG clips are converted to SDR by
macOS `avconvert` (AVFoundation's HDR-to-SDR conversion, an H.264 preset) before ffmpeg crops them:
a portrait clip gives a 16:9 band. Every shot was looked at four times a second for people: the
bridge-b band is the top-left 3200 x 1800 of 4.2-7.8 s, clear of the hands and phones at that clip's
edges; the pigeon band is 630 px wide, clear of something at the clip's right edge at 1.2-1.8 s.
Nothing in it shows a face. Frame Job's cut rule run over it in Python (`AnalysisShots`: a 4 x 4 x 4
histogram at long side 256, L1 distance, T 0.34, m 12) finds exactly the four cuts, the weakest at
0.996 and nothing inside a shot above 0.10.

`setup` places it on the first track at 0 and names the clip "Montage"; every piece of a split keeps
the name, so a piece is named by `nth`. The project is `new_project`'s 1920 x 1080 at 30 fps.

The beats follow the editor's own paths:
- A click on the ruler moves the playhead (`TimelineContentView`, the ruler band), so the viewer
  shows the shot under it.
- A click on a clip selects it. Clip ▸ Split at Shot Changes is
  `EditorViewController.splitAtShotChanges` (`EditorViewController+ShotSplit.swift`): the
  selection's targets (`ShotSplit.targets`, a media clip showing a video's picture), then
  `ShotSplit.wants`. The take's project is new, so the shots analysis misses the cache and the
  Analyzing sheet (`AnalyzingSheetController`) comes up, one row for S2-montage.mov reading
  "Waiting", then a percentage with its bar, then "Done"; when it lands the sheet dismisses itself
  and `finishShotSplit` applies the plan as one grouped step, "Split at Shot Changes"
  (`performGroupedEdit`): one `split` per cut, latest first. The beat waits for the sheet to go
  (`wait {until: "no-sheet"}`). Reading the 18 s file took about a second in the trial of
  2026-12-10 (the sheet was snapped at 92 %), so the sheet is up only briefly and the line
  names the menu item, then the split, not the sheet.
- Clicking each piece selects it alone: five clips, each a clip of its own.
- Edit ▸ Ripple Delete (⌘⌫) is `EditorViewController.rippleDeleteClips`: the selected clip goes
  and the hole closes, one step "Ripple Delete". The playhead is parked inside the pigeon's piece
  first, so the viewer shows the pigeon, then the leopard among the trees once that shot closes
  up under the playhead.

Every app beat takes `"zoom": False`: auto zoom chases ruler clicks and loses the picture. No
`focus`: the five pieces read at 1080p with the timeline fitted (`timelinebar.fit`). The layout
is pinned in the argument domain (FV-47's inspector width and track height; the timeline at 220
pt, so the viewer is larger). Captions sit over the canvas's foot, clear of the timeline's clips,
which the lines name.
"""

import subprocess
import tempfile
from pathlib import Path

MONTAGE = "S2-montage.mov"
SHOT = 3.6  # seconds a shot, 108 frames at 30 fps
# A ruler time inside each shot, at its middle.
MIDDLES = [1.8, 5.4, 9.0, 12.6, 16.2]
PIGEON = 3  # the fourth piece
CAPTION = {"x": -185, "y": 250, "width": 1150}

# (source clip, start s, crop) for each shot, in order. The HLG clips are read from their SDR
# conversion, the SDR ones as they are; crop is ffmpeg's w:h:x:y on the source's displayed frame.
SHOTS = [
    ("S1-bridge-a.mov", 0.0, None),
    ("S1-leopard-rocks.mov", 1.0, "1080:608:0:360"),
    ("S1-bridge-b.mov", 4.2, "3200:1800:0:0"),
    ("S1-pigeon.mov", 0.3, "630:354:0:540"),
    ("S1-leopard-trees.mov", 18.5, "1080:608:0:330"),
]
HLG = {"S1-leopard-rocks.mov", "S1-leopard-trees.mov", "S1-pigeon.mov"}


def make_montage(path):
    """S2: the five shots, 108 frames each, cut together, and its row in footage/CREDITS.md."""
    path = Path(path)
    footage = path.parent
    with tempfile.TemporaryDirectory(prefix="fj-s2-") as scratch:
        inputs, chains = [], []
        for i, (name, start, crop) in enumerate(SHOTS):
            source = footage / name
            if name in HLG:
                # AVFoundation converts HDR to SDR for an H.264 preset; the rotation is applied.
                sdr = Path(scratch) / name
                subprocess.run(["avconvert", "-s", str(source), "-p", "Preset1920x1080",
                                "-o", str(sdr), "--replace"], check=True,
                               stdout=subprocess.DEVNULL)
                source = sdr
            inputs += ["-ss", f"{start}", "-i", str(source)]
            first = f"crop={crop}," if crop else ""
            chains.append(f"[{i}:v]{first}scale=1920:1080:flags=lanczos,setsar=1,fps=30,"
                          f"trim=end_frame={round(SHOT * 30)},setpts=PTS-STARTPTS[s{i}]")
        joined = "".join(f"[s{i}]" for i in range(len(SHOTS)))
        graph = ";".join(chains) + f";{joined}concat=n={len(SHOTS)}:v=1:a=0,format=yuv420p[v]"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]",
             "-an", "-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264",
             "-preset", "slow", "-crf", "16", "-r", "30", "-color_primaries", "bt709",
             "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
             "-movflags", "+faststart", str(path)], check=True)
    credits = footage / "CREDITS.md"
    if f"`{MONTAGE}`" not in credits.read_text():
        with open(credits, "a") as f:
            f.write(f"| `{MONTAGE}` | the owner | five of the owner's stock clips above, cut "
                    "together by tools/demo-video/stories/split_at_shots.py's make_montage for the "
                    "Split at shot changes video: S1-bridge-a 0-3.6 s; S1-leopard-rocks 1.0-4.6 s, "
                    "1080 x 608 from 360 px down; S1-bridge-b 4.2-7.8 s, its top-left 3200 x 1800 "
                    "(clear of the hands at its edges); S1-pigeon 0.3-3.9 s, 630 x 354 from 540 px "
                    "down (clear of its right edge); S1-leopard-trees 18.5-22.1 s, 1080 x 608 from "
                    "330 px down. The HLG clips converted to SDR by macOS avconvert first; 3.6 s "
                    "each, hard cuts, 1920 x 1080 at 30 fps, 18 s, H.264 SDR, no sound, no "
                    "metadata, no face |\n")


def setup(client, take):
    """The montage on the first track at 0, named Montage."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    clip = client.call_with("add_clip", {"project": project, "track": track,
                                         "media": take["media"][MONTAGE], "at": 0})["new_clips"][0]
    client.call_with("set_clip", {"project": project, "clips": [clip],
                                  "patch": {"name": "Montage"}})


def ruler(seconds, settle=0.45):
    return {"action": "click", "target": {"ruler": seconds}, "glide": 0.35, "settle": settle}


def piece(nth, settle=0.45, late=True):
    step = {"action": "click", "target": {"clip": "Montage", "nth": nth, "at": 0.5},
            "glide": 0.35, "settle": settle}
    if late:
        step["late"] = True
    return step


def beats():
    return [
        {
            "name": "A montage",
            "zoom": False,
            "caption": CAPTION,
            "say": "This clip is a montage: five shots, joined with hard cuts.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "This clip", "lead": 0.2},
                *[ruler(t) for t in MIDDLES],
                ruler(0.6, settle=0.6),
            ],
        },
        {
            "name": "Split at Shot Changes",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select it, and choose Clip, Split at Shot Changes. The clip is split at "
                   "every cut.",
            "steps": [
                {"cue": "Select it", "lead": 0.2},
                piece(0, settle=0.4, late=False),
                {"cue": "choose Clip", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Split at Shot Changes"], "settle": 0.2},
                {"action": "wait", "until": "no-sheet", "timeout": 120, "expect": 4,
                 "settle": 1.2},
            ],
        },
        {
            "name": "One clip per shot",
            "zoom": False,
            "caption": CAPTION,
            "say": "Five shots, five clips, and each one is a clip of its own.",
            "steps": [
                {"cue": "Five shots", "lead": 0.2},
                *[piece(n, settle=0.5) for n in range(5)],
                {"action": "wait", "seconds": 0.8},
            ],
        },
        {
            "name": "A clip of its own",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the pigeon, and choose Edit, Ripple Delete. It's gone, and the shot "
                   "after it closes up.",
            "steps": [
                {"cue": "Select the pigeon", "lead": 0.2},
                ruler(MIDDLES[PIGEON], settle=0.3),
                piece(PIGEON, settle=0.5),
                {"cue": "choose Edit", "lead": 0.3},
                {"action": "menu", "path": ["Edit", "Ripple Delete"], "settle": 2.4},
            ],
        },
    ]


STORY = {
    "slug": "split-at-shots",
    "format": "short",
    "pages": ["editing/split-at-shot-changes", "editing/splitting"],
    "media": [MONTAGE],
    "make": {MONTAGE: make_montage},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "220", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "EDITING",
        "title": "Split at Shot Changes",
        "subtitle": "One clip per shot, with the cuts found on your Mac.",
    },
    "intro": "Here's Split at Shot Changes, in Frame Job.",
    "explain": [
        {
            "name": "Hard cuts",
            "say": "A hard cut is a new picture from one frame to the next. A dissolve isn't one, "
                   "and neither is a single flash frame. Frame Job finds them on your Mac, with no "
                   "key and no upload.",
            "tail": 1.0,
            "overlays": [{
                "name": "fj-card",
                "props": {"title": "SHOT CHANGES",
                          "rows": "Hard cut|A new picture from one frame to the next;"
                                  "Not a cut|A dissolve, or a single flash frame;"
                                  "On your Mac|No key and no upload, kept in the project's cache",
                          "footer": "CLIP  ▸  SPLIT AT SHOT CHANGES", "x": 360, "y": 190,
                          "width": 1200},
                "mark_words": ["A hard cut", "A dissolve", "on your Mac"],
            }],
        },
    ],
    "beats": beats,
    "outro": {"say": "That's Split at Shot Changes, in Frame Job."},
    "about": {
        "title": "Split at Shot Changes in Frame Job",
        "description": "Clip ▸ Split at Shot Changes in Frame Job: a montage of five shots in one "
                       "clip, the hard cuts found on your Mac with no key and no upload, the clip "
                       "split into one clip per shot in one undo step, and one shot taken out with "
                       "Edit ▸ Ripple Delete. Footage: the owner's own clips.",
        "tags": ["Frame Job", "video editing", "split", "shot changes", "scene detection",
                 "montage", "macOS"],
    },
}
