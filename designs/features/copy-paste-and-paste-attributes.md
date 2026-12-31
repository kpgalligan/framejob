# Copy, paste and Paste Attributes

Covers: Copy, paste and Paste Attributes
Decision records: spec §6b (`paste`, `paste_attributes`), §6e, §5.5, §9. §11: `grading.md` (GR-6,
GR-8), `grading-2.md` (GR-13), `grading-3.md` (GR-16), `deepening.md` (D4-4, D7-3),
`deepening-5.md` (#524, #534, #536), `deepening-6.md` (#743 (e), (f)), `audio-3.md` (AU-96),
`audio-4.md` (AU-111), `speed-ramps-2.md` (SR-19 (f), (g)), `word-captions.md` (W-6),
`creator-jobs-8b.md` (CO-92), `creator-jobs-2.md` (CU-39), `mattes.md` (MT-1), `rename.md` (NM-5).
ADRs `roadmap-01-m1-m3` (the clipboard), `roadmap-02-ten-phases` (P2, `paste_attributes`),
`roadmap-07-deepening`. Issue #870 (the owner's answers of 2026-12-30 and 2026-12-31); issues
#877, #880 and #879 (the owner's answers of 2026-12-31).

## Intent
A person, or an agent driving Frame Job, carries clips from one place to another, later in the
same timeline, into a nest or into another project, and they arrive in the arrangement they were
copied in (`editing/copy-and-paste`). With Paste Attributes they set up one clip and give its
look and sound to any number of others in one step (`editing/paste-attributes`), which suits
MAP.md's reader, someone who publishes video and is not an editor. A paste at a busy playhead
lands somewhere visible in place of a beep (spec §6b). How it must feel beyond that is in no
record; see Open.

## Promises

*Copy and Cut*
- P1 [inferred] Edit ▸ Copy (⌘C) puts the selected clips on the clipboard with a note of the
  files they show. Edit ▸ Cut (⌘X) copies them and then deletes them as ⌫ does, leaving gaps, as
  one undo step named Cut; when the copy fails it beeps and deletes nothing.
- P2 [inferred] Copy and Cut are greyed out with nothing selected. While a field is being typed
  in, ⌘C, ⌘X and ⌘V act on its text and not on clips.
- P3 [agent, AU-96] Selecting the picture half of a detached pair copies its sound too, so the
  pair pastes as a linked pair. A sound half selected alone is copied alone and pastes with no
  link, and a pasted clip whose partner was not copied has no link.
- P4 [inferred] Pasted into a text editor, a copy reads as one line in the project's timecode,
  such as "Frame Job — 2 clips, 00:00:01:00 to 00:00:04:00".
- P5 [inferred] Copy and Paste work inside an open nest: Copy counts each clip's depth against the
  nest's own tracks and Paste lands in the nest that is open.

*Where a paste lands*
- P6 [inferred] Edit ▸ Paste (⌘V) needs no selection. It is greyed out unless Frame Job clips are
  on the clipboard (their own clipboard type, NM-5): it never pastes another app's text or files.
- P7 [agent, spec §6b] The earliest copied clip lands at the playhead and every other clip keeps
  its distance from it. Each clip keeps its depth counted back from the front track, so two lanes
  paste back onto two lanes, and tracks missing behind are added at the back as ordinary tracks
  (never matte tracks, MT-1).
- P8 [agent, spec §6b] A paste is never turned down for lack of room. A clip the overlap rule
  refuses on its track goes on a new track at the front; an overlap the rule allows stays on its
  track and gets a Cross Dissolve.
- P9 [inferred] The pasted clips are selected and the step is named Paste. What lands is a new set
  of clips, so the same copy pastes any number of times, into the project it came from too.
- P10 [agent, spec §6b] A paste lands whole or not at all. A copied value out of range is an error
  naming the clip, "pasted clip N: …", a file that fails import's checks "pasted media N: …", and
  a paste past the project's caps (`projects.md` P9) is an error.
- P11 [agent, D7-3] Pasted clips are put on this project's frame grid, since a copy may come from
  a project at another frame rate (X9): starts, lengths, action spans, motion and text timings,
  and a graphic's In and Length. A clip never lands longer than its file allows (D4-4).
- P12 [agent, SR-19] A ramped clip pastes with its ramp: its Speed actions are snapped to the grid
  and not clamped into the clip, and the clip's length is held again against them.
- P13 [agent, GR-6] An adjustment clip is copied, cut and pasted on the main timeline like any
  clip. Pasted while a nest is open the paste is an error: "clip 12 in nest 4 is an adjustment
  clip, and an adjustment clip cannot be inside a nest".

Held by neighbours: a nest clip pastes as an independent copy with its nests and their media
(`nests.md` P19); `paste` under a `scope` that is not the open nest needs `at` (`nests.md` P42);
actions travel with a pasted clip (`actions.md` P37), and so do its name and label (`timeline.md`
P19).

*Into another project*
- P14 [agent, spec §6b] Files are matched by path, compared exactly as stored (#534). A file the
  project already has is reused; one it lacks is added to the Media tab after import's own
  checks, with its cursor file (CU-39). Only files the pasted clips use come across.
- P15 [owner 2026-10-10, GR-8] Copy and Paste, and Paste Attributes, into another project bring a
  look's LUT file with the look, matched by path like any media. A look whose file the copy does
  not carry becomes no look, never another file's (choice 11, accepted as recommended).
- P16 [agent, CO-92] Hide While Silent's sound file travels the same way, for Paste and Paste
  Attributes alike. When the copy does not carry that file, Hide While Silent is dropped from the
  clip and the paste is not refused; a copy made with ⌘C always carries it.
- P17 [agent, GR-16] A file's Camera Log LUT comes with the file. A file whose LUT did not come
  loses its Camera Log and keeps what was read of its HDR (HD-12).
- P18 [agent, #743] A copy naming footage kept inside an open project's package follows that
  package when it has moved. Naming a never-saved project's own footage, a paste into another
  project is refused ("… Save it first.", `projects.md` P11). Paste Attributes asks only about
  the files it takes, a look's LUT and Hide While Silent's sound.
- P19 [inferred] A graphic clip brings its graphic's name and not its files. In a project without
  that graphic it draws the red error card until a graphic of that name is added.

*Paste Attributes*
- P20 [inferred] Edit ▸ Paste Attributes (⌥⌘V) is on when Frame Job clips are on the clipboard
  and something is selected. It changes every selected clip in one undo step named Paste
  Attributes; when nothing would change it beeps, and an agent is answered "Paste Attributes
  made no change".
- P21 [agent, spec §6b] Only one copied clip is read: the one that starts earliest, at one start
  the one on the front-most track, then the lower id. It is never simply the first one copied.
- P22 [agent, roadmap-02-ten-phases] Settings travel in four groups, Video, Audio, Text and Shape,
  a group only when both clips have it. Each group replaces the target's whole group and nothing
  is merged, so a shadow on the target goes when the copied clip had none.
- P23 [agent, spec §6b] The Video group includes position and scale, so a clip already placed
  moves to where the copied clip sits. The Audio group includes Mute and Keep pitch.
- P24 [agent, roadmap-02-ten-phases] The target keeps what makes it that clip: its place and
  length, its speed and any ramp (SR-19), which halves are switched on, its actions, its
  transition, its file, its name and its label. A text clip keeps its words and their timings
  (W-6), a shape its kind, its size and a line's two ends.
- P25 [owner 2026-11-06, #524] Onto a text, shape or graphic clip the Video group travels and the
  target keeps its own crop, corner radius and chroma key ("Refuse and skip"; the refusal is
  `picture-layout.md` P6).
- P26 [owner 2026-11-07, #536] An adjustment clip keeps its own crop, corner radius and chroma key
  the same way ("Refuse and skip, as #524").
- P27 [owner 2026-10-11, GR-13] Paste Attributes (choice 10, accepted as recommended): onto a
  picture clip the qualifier is dropped, which `paste_attributes`' description says and its
  answer does not; onto an adjustment clip from a picture clip the target keeps its own; between
  adjustment clips it is copied. (Telling the person: P28.)
- P28 [owner 2026-12-30, #870] Paste Attributes still leaves the Qualifier out when pasting onto
  a picture clip (the P27 line), and the person is told, not only an agent (X1; accepted as
  recommended). (Not yet built.)
- P29 [agent, spec §6e] A copied picture setting that a kind of clip cannot take stops the paste
  with the sentence `set_video` gives, and no selected clip changes. Onto an adjustment clip
  that is a blur, sharpen or pixelate filter or a blend mode (GR-6); the others are their
  features' (`remove-background.md` P3, `freeze-frame.md` P10, and a blend mode, Hide While
  Silent or motion blur onto a nest clip). (What an adjustment clip does with pasted placement
  settings, and why they are not refused: `adjustment-clips.md` L1 and N1.)

Held by neighbours: a nest clip keeps its own corner radius and chroma key and takes the crop
(`nests.md` P16); the grade travels with the Video group (`grading.md` P57), and so do the drawn
cursor's settings (`recorded-cursor.md` P38); a shape's paint (`shape-clips.md` P31); a graphic's
properties never travel by ⌥⌘V and have Edit ▸ Paste Graphic Properties (`motion-graphics.md`
P35 to P40).

*An agent*
- P30 [agent, spec §6b] `paste` takes the clips in the form Copy writes and never touches the
  clipboard. `at` is where the earliest clip lands, the playhead when left out, and `track` is
  where the front-most copied lane lands, the front track when left out. A copy with no clips
  changes nothing; one that is malformed, or names a file or a nest it does not carry, is an
  error.
- P31 [agent, spec §6b] `paste_attributes` takes `groups` (`video`, `audio`, `text`, `shape`,
  `graphic`) to choose what travels, which the menu item cannot do (X3: a gap in the UI). Left
  out it does what the menu item does, and an empty list is refused. A named group that the
  copied clip or a target lacks is an error and nothing changes.
- P32 [agent, spec §6b] `skip_missing`, only with `groups` and off by default, drops a named group
  the copied clip lacks and skips, for that group, a clip that lacks it or cannot take it. When
  nothing changed it answers as no change.
- P33 [owner 2026-12-31, #880] Cut refuses a clip on a locked track and says why, as Delete does,
  and a clip pasted onto a locked track is refused. Paste Attributes onto a clip on a locked
  track stays allowed: it changes how the clip looks or sounds without moving it. (X14;
  `tracks.md` P24 to P26. Not yet built.)
- P34 [owner 2026-12-31, #870] Paste Attributes says, in one sentence, everything it left out:
  the target's own crop, corner radius and chroma key kept where the copied ones cannot apply
  (P25, P26), as well as the Qualifier (P28). (Accepted as recommended. Not yet built.)
- P35 [owner 2026-12-31, #877] Paste Attributes onto a nest clip tells the person what was left
  out. (Accepted as recommended. Not yet built: `nests.md` P47.)
- P36 [owner 2026-12-31, #879] Copy brings a picture's sound even when the sound is on a locked
  track: a copy removes nothing from the locked track. (The page's rule stands, and the record,
  AU-91, is corrected. Accepted as recommended.)

## Accepted limits
- L1 [agent, AU-111] Duck by Speech travels as a setting, without the speech. On a clip whose file
  has no saved speech it reads Speech and ducks nothing, with no warning, until Speech is chosen
  again on that clip.
- L2 [agent, #743] A copy made in an unsaved duplicate that is then saved and closed names a
  folder that is gone. Footage pasted from inside another project's package is lost when that
  package moves (`projects.md` L3).

## Not wanted
- N1 [agent, roadmap-02-ten-phases] Merging a copied group into the target's own settings: a
  group replaces the target's whole, so the target comes out looking like the copied clip.
- N2 [agent, spec §6b] A paste refused, or beeping, because the playhead is busy: it lands on a
  new front track where it can be seen.

## Open
- Intent: what the feature must feel like is in no record. Best reading: copying never asks a
  question and a paste always lands, and Paste Attributes is "make these look and sound like
  that one". Is that right?
- Nobody asked the owner about the base of either command. The owner's lines are the LUT that
  comes with a look (P15), what is skipped on clips with no section for it (P25, P26) and the
  Qualifier (P27, P28). In particular: the Video group always moves and resizes the target
  (P23), which the page warns about; a person cannot choose the groups while an agent can
  (P31); only the earliest copied clip counts (P21); a paste with no room makes a new front
  track (P8).
- Locked tracks: answered on 2026-12-31 (P33). Read from the code and not run: today Cut removes
  a selected clip on a locked track, and Paste lands a clip on a locked track when its copied
  depth falls on one. N2 (a paste always lands, on a new front track when the playhead is busy)
  is not changed by the answer: a locked track in the way is refused, not routed around.
- Telling the person: answered on 2026-12-31 (P34, P35). The sentence's words, and where it
  shows, are left to #870's and #877's fixes.
- A graphic clip pasted into a project without its graphic shows the error card (P19). No record
  says whether a paste should bring the graphic's files as it brings media and LUTs.
- `editing/paste-attributes` lists, under "When a paste stops", a crop "that would leave nothing"
  of a movie, freeze frame, image or nest clip. No decision record for that refusal was found.
- TL-8 in `docs/manual-checks.md` (Paste Attributes by hand) is the one person check; no record
  says it has been run, and no check covers a paste between two projects.
