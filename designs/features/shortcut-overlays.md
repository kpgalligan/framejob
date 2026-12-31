# Shortcut overlays

Covers: Shortcut overlays
Decision records: `designs/spec/11-decisions/creator-jobs.md` (CJ-4, CU-1, CU-3, CU-5, CU-6, CU-7),
`creator-jobs-6.md` (CU-60..CU-63), `creator-jobs-7.md` (CU-80..CU-85), `creator-jobs-7b.md`
(CU-91 (2b)), `creator-jobs-10.md` (CU-100..CU-102), `deepening-7.md` (#744), `deepening-8.md`
(#760 (c)); no ADR yet: the road map `designs/creator-jobs.md` is open, and its "CU6's record" and
"CU8's record" hold what was built, measured and reviewed; issues #844 and #856 (the owner's
answers of 2026-12-30)

## Intent
Someone who publishes screen tutorials and is not an editor (MAP.md, "Who Frame Job is for") shows
their viewers which keys they pressed, "so nobody has to guess how you did that"
(`recording/shortcut-overlays`), without placing a single keycap by hand: the recorder notes each
shortcut, and one command, or a box ticked before recording, puts them on screen as ordinary
graphic clips. It is part of the second of six jobs the creator road map says "now define a
creator editor", screen recordings with the cursor as data, built for its lead segment, people
who record themselves (`designs/creator-jobs.md`, Goal). The owner's words are "Add all: 1-6" and
"The recorder can ask for input monitoring" (CU-1, CJ-4). Because the recorder listens to the
keyboard for this, keys are "private by construction" (CU-7): what a person types is never
recorded. How the overlays must look and feel is not recorded; see Open.

## Promises
Recording the keys
- P1 [owner 2026-11-01, CJ-4] Recording keys is opt-in.
- P34 [agent, CU-62] Nothing listens to the keyboard unless Record shortcuts is ticked in the
  recorder panel, or an agent gives `record_screen` `keys: "shortcuts"`. How the permission is
  asked for is the Screen recording brief's (P7–P10).
- P2 [agent, CU-60] Record shortcuts is off to begin with and remembered (CU-63). It is greyed for
  Camera and Microphone Only and keeps its tick (CU-62). A note under it says what is recorded.
- P3 [agent, CU-7] A key pressed with ⌘ or ⌃ held is a shortcut, stored with its keys spelled out.
  Every other key press is a typing mark: a time and nothing else. No character, key code or label
  of a typed key is stored, so none can reach a tool's answer, the project or the Assistant.
- P4 [owner 2026-11-01, CU-60] ⌥ with an arrow, Delete, Forward Delete, Return, Enter, Tab or Esc
  is a shortcut too (accepted as recommended). ⇧ alone, and ⌥ with any other key, never makes one.
- P5 [agent, CU-7] Nothing is recorded, not even a time, while any application holds secure input,
  as a password field does. A password field that does not turn secure input on leaves typing
  marks only.
- P6 [agent, CU-60] A key held until it repeats gives typing marks, even when it began as a
  shortcut. A key pressed while the recording is paused is not recorded.
- P7 [agent, CU-60] A shortcut is spelled with its modifiers in the order `cmd`, `ctrl`, `opt`,
  `shift`, then the key: a named key (`return`, `tab`, `space`, `left`, `f5`), else the character
  the key types on the person's layout with no modifier, in lower case. `+` is spelled `plus`.
- P8 [owner 2026-11-01, CU-61] While keys are recorded the menu-bar item shows a keyboard mark,
  and its menu has a row saying so.
- P35 [agent, CU-61] The mark is before the time, and the row is the menu's first, dimmed:
  "Recording keyboard shortcuts".
- P9 [measured, CU-3] macOS shows no prompt for Input Monitoring and does not list Frame Job in
  that pane until a person adds it by hand; once granted, no relaunch is needed (the owner's run of
  2026-11-02).
- P10 [agent, CU-62] So a press of Record without the permission does not start: System Settings
  opens at Input Monitoring and the panel's note says to turn Frame Job on, adding it with + when
  it is not listed. `record_screen` with `keys` never asks or opens anything; it is refused naming
  the pane, and `keys` is refused by name with a voice-over or a camera alone.
- P11 [measured, CU-6] In the owner's run of the capture spike every key pressed reached the
  recorder: 302 of 302.

Adding the overlays
- P12 [owner asked 2026-11-01, CU-1] Overlays are made as ordinary edits from what was recorded:
  one Keyboard keys graphic clip per shortcut, which can be moved, trimmed, deleted and restyled
  like any graphic clip (X4). A recording with no cursor file, or an imported screen video, gets
  none: nothing is reconstructed from the picture.
- P13 [agent, CU-84] Clip ▸ Add Shortcut Overlays has no sheet, no key equivalent and needs no AI
  key. It is offered with at least one clip selected, each a media clip whose media has a cursor
  file, no sheet up and no earlier run still reading. It is one undo step, "Add Shortcut
  Overlays", and works in an open nest, where the track and the overlays go in the nest.
- P14 [owner 2026-11-01, CU-80] Overlays sit at the bottom of the picture, in the dark theme.
- P15 [agent, CU-84] The menu command places with bottom, dark and 1.5 s, and remembers nothing.
  `add_shortcut_overlays` can also set `duration` (0.5–10 s), `position` (`bottom`, `center`,
  `top`), `theme` (`dark`, `light`) and a `from`/`to` stretch of the open timeline; it takes no
  `scope` key and reads no remembered setting. The tool takes more than the menu offers (X3).
- P16 [agent, CU-80] An overlay starts on the frame where its press plays, through the clip's
  speed and any ramp. Only the part of the clip that plays counts: a shortcut in a trimmed-away
  part gets no overlay.
- P17 [agent, CU-80] An overlay lasts its duration and never less than (10 × keycaps + 25) frames
  of the project's rate, the time its keycaps need to press in turn and fade. At 30 fps a
  three-key shortcut therefore shows for 55 frames, not 1.5 s.
- P18 [agent, CU-80] The same shortcut pressed again before its overlay ends makes no second
  overlay: the first stays until its duration after the last press and carries the label "×2",
  "×3" and so on. Otherwise the label is empty.
- P19 [agent, CU-80] Overlays never overlap. A different shortcut pressed while one shows begins
  once the first has had its minimum, and the first ends there. If that would show it more than
  0.5 s after its press, it is left out and counted.
- P20 [agent, CU-84] Shortcuts left out are said (X1): the menu command puts up a sheet, "1
  shortcut came too close to show." or "N shortcuts came too close to show.", and the tool answers
  `dropped` with the same sentence as a `note`.
- P21 [agent, CU-83] Overlays go on the front-most track named exactly "Shortcuts" when it is in
  front of every given clip's track, unlocked (X14), shown, not a matte and empty from the first
  overlay's start to the last one's end. Otherwise a new "Shortcuts" track is added at the front.
- P22 [inferred] Running the command again on the same clips does not replace the overlays: the
  Shortcuts track is no longer free, so a second Shortcuts track gets the same overlays
  (`recording/shortcut-overlays`).
- P23 [agent, CU-81] The overlays are drawn by the project's own copy of the bundled Keyboard keys
  template. A copy whose text still equals the bundled one is reused; otherwise the template is
  copied in once, and only when something is placed. A copy the person edited is left alone and a
  fresh one is written beside it. Undo removes the clips, not the copy.
- P24 [inferred] The keycaps pop in one after another, each is pressed in turn, and the group
  fades out at the clip's end. ⌘, ⇧, ⌥, ⌃ and the arrows are drawn as symbols, a single character
  as its capital and a named key as its word (`recording/shortcut-overlays`).
- P25 [agent, CU-82] A shortcut spelled with `plus` draws a + keycap.
- P26 [agent, CU-84] With no shortcut in the clips' played windows nothing changes: no undo step,
  no template copied. The menu's sheet says "No shortcut was recorded in the selected clips'
  played windows, so nothing was added."; the tool answers `ok` with that note.
- P27 [agent, CU-84] Refused, each in its own sentence and by name: a clip that is not a media
  clip, one whose media has no cursor file, a cursor file that is missing or cannot be read, and a
  clip that plays reversed ("…Add Shortcut Overlays places only clips that play forward", CU-5).
  The tool also refuses a `duration` outside 0.5–10 and a `to` that is not after `from`.
- P36 [owner 2026-12-30, #844] Add Shortcut Overlays refuses a clip whose picture is switched
  off, such as a screen recording's detached sound: the menu item is dimmed, as #772 dims its
  commands, and `add_shortcut_overlays` refuses in a sentence (how it appears was accepted as
  recommended). (Not yet built.)
- P38 [owner 2026-12-30, #844] On a non-Latin keyboard a shortcut overlay shows the Latin letter
  macOS uses for Command shortcuts on that layout, the rule the owner chose for the editor's own
  keys (#846); accepted as recommended. (Not yet built.)
- P28 [agent, CU-84] The cursor files are read off the main thread, with the menu item dimmed
  meanwhile. If the project changed, or a nest was opened or left, before the read came back,
  nothing is added and the sentence says to choose the command again.
- P29 [owner asked 2026-12-28, #760] Overlays that cannot be placed are refused before the
  template is copied into the project, through the menu, the tool and Show shortcuts alike: a
  canvas or nest over 8,192 px a side, or a project with no room for the clips or the track.
- P30 [agent, CU-84] The tool answers `added`, `dropped`, `merged`, `track`, `new_track`,
  `module`, `written` and `overlays`, each with its time, duration, keys and label.

When a recording lands, and beside Speed Up Typing
- P31 [agent, CU-102] Show shortcuts, under "When it lands:" in the recorder panel, is live only
  with a display or window source and Record shortcuts ticked; greyed, it keeps its value.
  `record_screen`'s `shortcut_overlays: true` needs `place: true` and `keys: "shortcuts"`, and is
  refused in a sentence naming which, before any permission is read. Its default and its place
  in the order of steps are the Screen recording brief's (P41, P42).
- P32 [agent, CU-101] On landing the step uses what the menu command uses (bottom, dark, 1.5 s), as
  its own undo step "Add Shortcut Overlays". With nothing to place it says nothing, and it says
  nothing of a shortcut left out (until P37 is built).
- P37 [owner 2026-12-30, #856] When overlays are added as a recording lands, shortcuts left out
  for coming too close are said, as the menu command and the tool say how many (X1; accepted as
  recommended). (Not yet built.)
- P33 [agent, CU-91] Speed Up Typing keeps each shortcut's overlay at normal speed, and finds the
  overlays by the track's exact name, "Shortcuts": only what is drawn there counts, not footage or
  an adjustment clip (#744). With no overlay it keeps 1.5 s after the press.

## Accepted limits
- L1 [inferred] The keys stay out of the file, but the movie is still a picture of the screen: a
  password that shows on screen as it is typed is in the recording (`recording/record-shortcuts`).
- L2 [agent, CU-84] An unknown `position` or `theme` is refused in the decoder's own sentence,
  which starts in lower case where the tool's other refusals do not. The review of CU8 left it.
- L3 [agent, CU-84] With nothing placed and no copy of the template to reuse, the tool's answer
  still names `keyboard-keys` as `module`, though none was written (`written` is false). The
  review of CU8 left it.

## Not wanted
- N1 [agent, CU-7] An "all keys" mode: it would put typed text, passwords included, into the
  project.
- N2 [agent, CU-3] Asking for Accessibility, or posting a key event: Frame Job only listens.
- N3 [agent, CU-84] A sheet for the menu command, or a remembered position and theme (the road
  map's first plan): the command applies its defaults and there is nothing to write a choice into.
- N4 [agent, CU-84] Offering the menu command only when the file holds a shortcut: the menu never
  reads a file, so the test moved to the run, which says in a sheet that nothing was added.
- N5 [agent, CU-5] Marking an overlay as generated: nothing a command makes is tagged, so a later
  run cannot find the overlays an earlier run placed (P22).
- N6 [agent, CJ-4] A global shortcut added on the strength of this permission: it is not in the
  six bets, and is the Screen recording brief's deferred line.

## Open
- Intent: how the overlays must look and feel is in no record. Best reading: a tutorial maker who
  wants every shortcut shown at the right moment, never a typed word, and never has to place a
  keycap by hand. Is that right, and is "bottom, dark, 1.5 s" the whole of the look that matters?
- No person has judged the result. CU-85 says "the look is judged at CU12's trial"; the road map
  has no record of CU12, and CU8's record still owes real data (the owner's sample S-ST3, a
  recording with Record shortcuts on). JOB-23 and JOB-24 in `docs/manual-checks.md` have no
  recorded run either.
- Where a shortcut left out on landing is said (#856) is not decided: the panel's step reports
  only a refusal today (CU-101 (h)). The panel's note or the inspector's foot?
- Running the command twice stacks a second set of overlays (P22). Auto Zoom has a Replace
  choice; this command has none, and N5 is why it cannot find its own clips. Is the duplicate
  wanted, or should a second run replace or be refused?
- A person cannot choose the duration, the position, the theme or a stretch before placing; only an
  agent can (P15), and a person restyles the clips afterwards. X3 calls that a gap in the UI, not a
  breach. Does the owner want a sheet, which N3 turned down without asking?
- What counts as a shortcut (P3, P4) leaves out every key pressed alone: Esc, Return, Tab, F5 and
  the arrows without a modifier are typing marks and can never be shown. Only the ⌥ arm was put to
  the owner. Is that the rule wanted for a tutorial?
- The key in a shortcut is spelled from the layout's character with NO modifier (P7). Read from
  CU-60, not run: on a layout where ⌘ changes the letter (Dvorak – QWERTY ⌘) or a non-Latin layout
  (Russian), the overlay would show a different letter from the shortcut macOS performed. The
  owner's answer of 2026-12-30 (the P38 line) settles a non-Latin layout; a Latin layout where ⌘
  changes the letter was not asked.
- `recording/shortcut-overlays` says the command needs every selected clip to be "a movie with a
  cursor file"; CU-84 says a media clip whose media has one, which a detached sound half also is.
- The numbers a person meets were all chosen by an agent and put to nobody: 1.5 s, the 0.5 s a
  shortcut may be shown late before it is left out, the "×k" label, the track's name.
- MAP.md's `decisions:` line for this entry reads "CU"; the series is shared, and the records
  above are this entry's share.
