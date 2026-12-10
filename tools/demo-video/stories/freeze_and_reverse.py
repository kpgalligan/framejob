"""Freeze and reverse (road map "feature-videos", batch 2): a freeze frame on a moving clip,
played through its hold, and a clip reversed through the Clip tab's Timing section, played
backwards. A short video on the owner's stock clip.

The media is `S1-leopard-rocks.mov` (a snow leopard walking along rocks, portrait 1080 x 1920,
HLG, 31.37 s at 30 fps; the owner's own, already in footage/CREDITS.md). Its first 12 s show the
leopard walking left to right along the top rock, and no one (looked at a frame a second,
2026-12-10). The project is `new_project`'s 1920 x 1080 at 30 fps, SDR, so the clip shows
converted; nothing on screen or in the narration says HDR. The footage table's F10 (120 fps) is
not recorded: the walk at 30 fps serves.

`setup` puts two clips of the file on Track 1, each filling the canvas's width and lowered so the
rock the leopard walks along sits across the frame (scale 1920/1080, y 410, as
markers_and_range.py frames it): Leopard, the file's 4-10 s at 0-6 s, and Leopard 2, the file's
T-10 to T-4 s at 6-12 s (T the media's own duration). A reversed clip keeps its in point and
measures it in the REVERSED stream (`ReverseMirror`: it shows the forward file at T - in back to
T - in - duration), so once the take reverses Leopard 2 it plays the file's 10 s back to its 4 s:
the leopard walks back along the rock from where Leopard ends. Unreversed, Leopard 2 shows the
lower rocks, which the take never plays; nothing says the two clips are one. Both ranges keep
clear of the two places the file's filmstrip draws no frames (about its 12.9-15.4 s and
28.3-29.1 s: editor-tour's and timeline-basics' finding).

The freeze sits at 3 s, the file's 7 s (its frame at 6.968 s). The file is open-GOP HEVC whose
three frames before each keyframe are leading pictures that `render_frame` draws black (the hdr
video's finding); the keyframes are 0.933 s apart (6.535, 7.468 s), so 7 s is clear of them.

The beats follow the editor's own paths:
- A click on a clip selects it (`TimelineView`'s clip press); a click on the ruler moves the
  playhead. Clip > Freeze Frame (shift-cmd-F) is `EditorViewController.freezeFrame` ->
  `freezeSelection`: the SELECTED clip under the playhead (`freezableUnderPlayhead`, which the
  validator dims the item without), one `freeze_frame {clip, at: playhead}`, undo name "Freeze
  Frame". The core (`edit_time.rs` `freeze_frame`) splits the clip at the playhead, opens 2 s on
  every unlocked track (`insert_time`, so Leopard's second piece and Leopard 2 move 2 s later)
  and fills the gap with a `still` of the source frame, with no sound; it has no name, so the
  timeline shows its media's, "S1-leopard-rocks.mov", with a snowflake (the trial).
- Fit Timeline (`timelinebar.fit`, `EditorViewController.fitTimeline`) fits the 14 s project
  across the pane once the still is in, so the 2 s hold reads at 1080p.
- Space plays and stops (`handleEditorCharacter`).
- The Clip tab's Clip sub-tab, its Timing section (`ClipPane.timingSection`, id clip.timing;
  the sub-tab's first section, which `makeSections` opens when every section is shut, so the
  take only points at it) and its Reverse checkbox (`reverseRows`, an `OptionCheckboxControl`
  clicked without `state`): one `set_reversed {clip, reversed: true}`, undo name "Reverse". The
  file has no backwards copy yet, so `ProjectDocument.ensureReversedMedia` puts up the Reversing
  sheet (`ReverseProgressSheetController`), which renders a 10-bit copy of the whole file into
  the package's cache and closes itself; the Reversed frames row then reads Rendered. The wait
  for it is cut.

Left out: changing the frozen frame (an opt-shift drag of the still's body, a slip) and the
hold's length (a trim), for length; Render Reverse (only after a cancelled render).

Every app beat takes `"zoom": False`. No focus: the render's wait is cut (a story cannot have
both). Captions sit over the canvas's foot, clear of the timeline and the inspector.
"""

TICKS = 600000
LEOPARD = "S1-leopard-rocks.mov"
FORWARD = (4.0, 10.0)   # Leopard: the file's 4-10 s, at 0 s
BACKWARD = (10.0, 4.0)  # Leopard 2, reversed: the file's 10 s back to 4 s, at 6 s
FREEZE_AT = 3.0         # the file's 7 s
STILL = LEOPARD         # the still's shown name: it has none, so the timeline shows its media's
FILL = {"scale": round(1920 / 1080, 4), "y": 410}
# Over the canvas's foot, clear of the timeline bar and the inspector.
CAPTION = {"x": -185, "y": 129, "width": 1300}


def setup(client, take):
    """Leopard and Leopard 2 on Track 1, framed and named (see the docstring)."""
    project = take["project"]

    def call(tool, arguments):
        return client.call_with(tool, dict(arguments, project=project))

    media = take["media"][LEOPARD]
    proj = call("get_project", {})["project"]
    track = proj["tracks"][0]["id"]
    total = next(m for m in proj["media"] if m["id"] == media)["duration"]

    def place(source_in, source_out, at, name):
        """The media's source_in..source_out (ticks) at `at` (ticks) on Track 1."""
        park = 60 * TICKS
        clip = call("add_clip", {"track": track, "media": media, "at": park})["new_clips"][0]
        call("trim_start", {"clip": clip, "to": park + source_in})
        call("trim_end", {"clip": clip, "to": park + source_out})
        call("move_clip", {"clips": [clip], "delta": at - park - source_in})
        call("set_clip", {"clips": [clip], "patch": {"name": name}})
        call("set_video", {"clips": [clip], "patch": FILL})
        return clip

    length = int((FORWARD[1] - FORWARD[0]) * TICKS)
    place(int(FORWARD[0] * TICKS), int(FORWARD[1] * TICKS), 0, "Leopard")
    # Reversed, an in point of T - 10 s shows the file's 10 s first (see the docstring).
    back_in = total - int(BACKWARD[0] * TICKS)
    place(back_in, back_in + int((BACKWARD[0] - BACKWARD[1]) * TICKS), length, "Leopard 2")


def key(keys, text, settle=0.3):
    """A bare key, chipped (it has no keycap)."""
    return {"action": "key", "keys": keys, "settle": settle,
            "chip": {"label": "KEY", "text": text}}


def beats():
    return [
        {
            "name": "Freeze Frame",
            "zoom": False,
            "caption": CAPTION,
            "say": "Select the clip, put the playhead on the moment to hold, and choose Clip, "
                   "Freeze Frame. The clip splits there. A two-second still of that frame fills "
                   "the gap.",
            "steps": [
                {"action": "wait", "seconds": 0.3},
                {"cue": "Select the clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Leopard", "at": 0.25}, "settle": 0.3},
                {"cue": "put the playhead", "lead": 0.2},
                {"action": "click", "target": {"ruler": FREEZE_AT}, "settle": 0.3},
                {"cue": "choose Clip", "lead": 0.3},
                {"action": "menu", "path": ["Clip", "Freeze Frame"], "settle": 0.8,
                 "chip": {"text": "Clip ▸ Freeze Frame  ·  ⇧⌘F"}},
                {"cue": "The clip splits", "lead": 0.2},
                {"action": "click", "target": {"id": "timelinebar.fit"}, "settle": 0.6,
                 "chip": {"label": "TIMELINE BAR", "text": "Fit Timeline"}},
                {"cue": "A two-second still", "lead": 0.2},
                # The still has no name, so the timeline shows its media's (the trial); the
                # pointer rests right of that name (take 1's covered its end).
                {"action": "move", "target": {"clip": STILL, "at": 0.85}, "glide": 0.6,
                 "settle": 2.0, "late": True},
            ],
        },
        {
            "name": "Play the hold",
            "zoom": False,
            "caption": CAPTION,
            "say": "Play it, and the leopard stops for two seconds, then walks on.",
            "steps": [
                {"action": "click", "target": {"ruler": 1.5}, "settle": 0.2},
                {"cue": "Play it", "lead": 0.2},
                key("space", "Space  ·  play", settle=0),
                {"action": "wait", "seconds": 5.0},
                key("space", "Space  ·  stop", settle=1.0),
            ],
        },
        {
            "name": "Reverse",
            "zoom": False,
            "caption": CAPTION,
            "say": "Now select the second clip, and open its Clip sub-tab. Under Timing, tick "
                   "Reverse. Frame Job renders a backwards copy of the file. The clip plays from "
                   "it.",
            "steps": [
                {"cue": "select the second clip", "lead": 0.2},
                {"action": "click", "target": {"clip": "Leopard 2", "at": 0.3}, "settle": 0.3},
                {"cue": "open its Clip sub-tab", "lead": 0.3},
                {"action": "click", "target": {"inspector": "Clip/Clip"}, "settle": 0.4,
                 "late": True},
                # Timing is the sub-tab's first section, opened by default when every section
                # is shut (`ClipPane.makeSections`), so the pointer only shows it.
                {"cue": "Under Timing", "lead": 0.2},
                {"action": "move", "target": {"section": "Timing"}, "glide": 0.5, "settle": 0.2,
                 "late": True},
                {"cue": "tick Reverse", "lead": 0.2},
                {"action": "click", "target": {"button": "Reverse", "in": "Timing"},
                 "settle": 0.2, "late": True},
                {"action": "wait", "until": {"button": "Cancel"}, "timeout": 10, "settle": 0.3,
                 "late": True},
                # Off the checkbox's label (take 1's pointer rested on it), onto the clip whose
                # filmstrip turns to the reversed frames when the copy lands.
                {"action": "move", "target": {"clip": "Leopard 2", "at": 0.6}, "glide": 0.7,
                 "settle": 0.2},
                # The render took 4.8 s in the rig (load 4); the cut takes only what runs past
                # the line.
                {"action": "wait", "until": "no-sheet", "timeout": 240, "expect": 6,
                 "settle": 1.8,
                 "cut": {"keep": 2.0, "chip": ["REVERSING", "{seconds:.0f} s of rendering "
                                                            "shortened"]}},
            ],
        },
        {
            "name": "Backwards",
            "zoom": False,
            "caption": CAPTION,
            "say": "Play across the cut. The leopard walks on, then walks back the way it came.",
            "steps": [
                # One second before the cut, so most of the play is the reversed walk.
                {"action": "click", "target": {"ruler": 7.0}, "settle": 0.2},
                {"cue": "Play across", "lead": 0.2},
                key("space", "Space  ·  play", settle=0),
                {"action": "wait", "seconds": 5.0},
                key("space", "Space  ·  stop", settle=1.2),
            ],
        },
    ]


STORY = {
    "slug": "freeze-and-reverse",
    "format": "short",
    "pages": ["speed/freeze-frame", "speed/reverse"],
    "media": [LEOPARD],
    "setup": setup,
    "launch": ["-FrameJobTimelineHeight", "300", "-FrameJobInspectorWidth", "304",
               "-FrameJobTimelineTrackHeight", "1"],
    "content": [1600, 900],
    "captions": True,
    "title": {
        "kicker": "SPEED",
        "title": "Freeze and reverse",
        "subtitle": "Hold a moment, and play a clip backwards.",
    },
    "intro": "Here's freeze frame and reverse, in Frame Job.",
    "explain": [],
    "beats": beats,
    "outro": {"say": "That's freeze frame and reverse, in Frame Job."},
    "about": {
        "title": "Freeze frame and reverse in Frame Job",
        "description": "Freeze Frame and Reverse in Frame Job: a clip selected, the playhead "
                       "on the moment to hold, and Clip ▸ Freeze Frame, which splits the clip "
                       "and fills a two-second gap with a still of that frame; the hold played; "
                       "then a second clip reversed from the Clip tab's Timing section, the "
                       "Reversing sheet rendering a backwards copy, and the clip played "
                       "backwards. Footage: the owner's own clip.",
        "tags": ["Frame Job", "video editing", "freeze frame", "reverse", "speed", "macOS"],
    },
}
