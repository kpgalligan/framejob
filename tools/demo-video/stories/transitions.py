"""Transitions (road map "feature-videos", batch 1): a transition added at a cut with Clip ▸
Transition ▸, its Kind and Duration changed in the Clip tab's Transition section, and three
styles played that look nothing alike: Cross Dissolve, Zoom and Push Left. A short video.

The media are three photos from Doctored's photos folder (their rows are in footage/CREDITS.md):
`harbor-ferry.jpg` (Justin Leibow, a ferry on grey water, 1820 x 2305, portrait),
`red-umbrella.jpg` (Gabriel Santiago, a red umbrella on a night street, 5000 x 3333) and
`fjord-cliff.jpg` (Alexey Topolyanskiy, a cliff over a blue fjord, 5000 x 3333). `setup` puts
them back to back on the first track, 4 s each, each scaled to fill the 16:9 canvas (the ferry
lowered so its horizon sits under the frame's middle), named Ferry, Umbrella and Fjord. The two
cuts are hard cuts: neither has a transition until the take adds one.

The beats follow the editor's own paths:
- A click on a clip selects it; Clip ▸ Transition ▸ <style> is
  `EditorViewController.setTransitionKindCommand` (`AppDelegate+ClipMenus.transitionMenu`). A
  clip at a HARD CUT gets `add_transition` with half a second, centred on the cut; a clip that
  already overlaps its predecessor gets `set_transition` (one undo step "Set Transition"). A
  still has no file to run out of, so the half second is always there (site:
  `motion/add-a-transition`, "At a hard cut"); the overlap draws as a hatched zone.
- The Clip tab's Clip sub-tab shows the Transition section only for one selected clip that
  overlaps the clip before it (`ClipPane.makeSections`, `VideoPane.transitionSection`); it starts
  closed. Kind is an `OptionPopupControl` (`set_transition`, "Set Transition"; changing the style
  keeps the curve and the crossfade); Duration is a value field (`set_transition_duration`,
  "Transition Duration"), which MOVES the later clip to make the overlap that long. Only that clip
  moves, so the take changes the duration of the SECOND cut: Fjord is last, and nothing after it
  can open a gap. Changing the first cut's would move Umbrella earlier and pull it off Fjord.
- Space plays and stops (`handleEditorCharacter`).

The menu's half second makes Fjord start at 7.733 s (15 frames at 30 fps, the odd one from the
incoming clip); two seconds moves it to 6.233 s, inside the overlap rule (half the shorter clip:
Umbrella, then 4.233 s long). Two seconds rather than one, so the eased zoom reads: take 1 had
one, and the sentence describing it outran it. That beat's Space is cued on the sentence, and the
pointer rests on the widened overlap after Return (take 1's rested on the field's value).

Zoom: the outgoing clip grows from 100 % to 125 % while the incoming one grows into place from
75 %, the two dissolving (`motion/transition-styles`). Push Left: both move together, the
outgoing clip leaving to the left. The Cross Dissolve is the menu's first style and what Frame Job
adds unasked.

The layout is the pilots': 1600 x 900 pt recorded, the timeline asked for 200 pt. Every app beat
takes `"zoom": False` and none a `focus`: the result reads on the canvas, and a focus on the
inspector would clamp to the window's right and crop the canvas.
"""

import shutil
from pathlib import Path

FERRY, UMBRELLA, FJORD = "harbor-ferry.jpg", "red-umbrella.jpg", "fjord-cliff.jpg"
TICKS = 600000
SECONDS = 4  # each photo's length on the timeline
# Each photo's scale to fill 1920 x 1080 (its width onto the canvas's: all three are taller than
# 16:9), and the ferry lowered (canvas pixels) so its horizon sits under the frame's middle.
PLACE = {
    FERRY: ("Ferry", {"scale": round(1920 / 1820, 4), "y": 300}),
    UMBRELLA: ("Umbrella", {"scale": round(1920 / 5000, 4)}),
    FJORD: ("Fjord", {"scale": round(1920 / 5000, 4)}),
}
CAPTION = {"x": -184, "y": 310, "width": 1300}  # over the canvas's foot, clear of the ruler


def make_photo(name):
    def make(path):
        """The photo copied from Doctored's photos folder (its row is already in CREDITS.md)."""
        shutil.copy2(Path("~/devel/doctored-videos/photos").expanduser() / name, Path(path))
    return make


def setup(client, take):
    """The three photos back to back on the first track, 4 s each, filling the canvas, named."""
    project = take["project"]
    track = client.call_with("get_project", {"project": project})["project"]["tracks"][0]["id"]
    for index, photo in enumerate((FERRY, UMBRELLA, FJORD)):
        name, patch = PLACE[photo]
        at = index * SECONDS * TICKS
        clip = client.call_with("add_clip", {"project": project, "track": track,
                                             "media": take["media"][photo],
                                             "at": at})["new_clips"][0]
        client.call_with("trim_end", {"project": project, "clip": clip,
                                      "to": at + SECONDS * TICKS})
        client.call_with("set_video", {"project": project, "clips": [clip], "patch": patch})
        client.call_with("set_clip", {"project": project, "clips": [clip],
                                      "patch": {"name": name}})


def play(seconds, settle=1.0):
    """Space, a wait while it plays, Space again; each key chipped (a bare key has no keycap)."""
    return [
        {"action": "key", "keys": "space", "settle": 0,
         "chip": {"label": "KEY", "text": "Space  ·  play"}},
        {"action": "wait", "seconds": seconds},
        {"action": "key", "keys": "space", "settle": settle,
         "chip": {"label": "KEY", "text": "Space  ·  stop"}},
    ]


def beats():
    return [
        {
            "name": "Add a transition",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the clip after a cut. Choose Clip, Transition, Cross Dissolve. It "
                   "plays where the two clips overlap.",
            "steps": [
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.3},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Fjord", "at": 0.4}, "settle": 0.3},
                {"cue": "Choose Clip", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Transition", "Cross Dissolve"],
                 "settle": 0.5},
                {"cue": "It plays", "lead": 0.2},
                {"action": "click", "target": {"ruler": 7.3}, "settle": 0.2},
                *play(1.5, settle=0.8),
            ],
        },
        {
            "name": "Its style and length",
            "zoom": False,
            "caption": CAPTION,
            "say": "In the Clip tab, open Transition. Change Kind to Zoom, and Duration to two "
                   "seconds.",
            "steps": [
                {"cue": "In the Clip tab", "lead": 0.2},
                {"action": "click", "target": {"inspector": "Clip/Clip"}, "settle": 0.3,
                 "late": True},
                {"cue": "open Transition", "lead": 0.1},
                {"action": "click", "target": {"section": "Transition"}, "state": True,
                 "settle": 0.4, "late": True},
                {"cue": "Change Kind", "lead": 0.2},
                {"action": "choose", "target": {"label": "Kind", "in": "Transition"},
                 "item": "Zoom", "settle": 0.4, "late": True,
                 "chip": {"label": "KIND", "text": "Zoom"}},
                {"cue": "Duration to", "lead": 0.2},
                {"action": "click", "target": {"label": "Duration", "in": "Transition"},
                 "settle": 0.2, "late": True},
                {"action": "key", "keys": "cmd+a", "settle": 0.1},
                {"action": "type", "text": "2", "rate": 8, "settle": 0.2},
                {"action": "key", "keys": "return", "settle": 0.3,
                 "chip": {"label": "KEY", "text": "Return  ·  Duration 2 s"}},
                # Off the field, onto the overlap it widened (left of the zone's label).
                {"action": "move", "target": {"timeline": {"time": 6.6, "track": 0}},
                 "settle": 1.6},
            ],
        },
        {
            "name": "Zoom",
            "zoom": False,
            "caption": CAPTION,
            "say": "Play it. The umbrella grows toward you as the fjord grows into place.",
            "steps": [
                {"cue": "Play it", "lead": 0.2},
                {"action": "click", "target": {"ruler": 5.8}, "settle": 0.2},
                # The zoom starts 0.43 s after Space, so it runs under the sentence.
                {"cue": "The umbrella grows", "lead": 0.5},
                *play(3.3, settle=1.2),
            ],
        },
        {
            "name": "Push Left",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the umbrella, and choose Push Left. It shoves the ferry off the "
                   "canvas.",
            "steps": [
                {"cue": "Select the umbrella", "lead": 0.2},
                {"action": "click", "target": {"clip": "Umbrella", "at": 0.5}, "settle": 0.3},
                {"cue": "choose Push Left", "lead": 0.2},
                {"action": "menu", "path": ["Clip", "Transition", "Push Left"], "settle": 0.4},
                {"action": "click", "target": {"ruler": 2.9}, "settle": 0.2},
                {"cue": "It shoves", "lead": 0.5},
                *play(2.0, settle=1.2),
            ],
        },
    ]


STORY = {
    "slug": "transitions",
    "format": "short",
    "pages": ["motion/transitions", "motion/add-a-transition", "motion/transition-styles",
              "motion/transition-settings"],
    "media": [FERRY, UMBRELLA, FJORD],
    "make": {FERRY: make_photo(FERRY), UMBRELLA: make_photo(UMBRELLA),
             FJORD: make_photo(FJORD)},
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "200"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "MOTION",
        "title": "Transitions",
        "subtitle": "Carry one clip into the next, across their overlap.",
    },
    "intro": "Here's transitions, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's transitions, in Frame Job."},
    "about": {
        "title": "Transitions in Frame Job",
        "description": "Transitions in Frame Job: Clip ▸ Transition ▸ Cross Dissolve at a cut, "
                       "the overlap it makes, Kind and Duration in the Clip tab's Transition "
                       "section, and three styles played: Cross Dissolve, Zoom and Push Left. "
                       "Photos: Justin Leibow, Gabriel Santiago and Alexey Topolyanskiy on "
                       "Unsplash.",
        "tags": ["Frame Job", "video editing", "transitions", "cross dissolve", "push", "zoom",
                 "macOS"],
    },
}
