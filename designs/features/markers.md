# Markers

Covers: Markers
Decision records: spec §11 `deepening.md` (D2-1, D7-3, #88), `deepening-4.md` (#472),
`codec-export.md` (CX-15), `creator-jobs.md` (CJ-50), `creator-jobs-4.md` (CU-90), `graphics-7.md`
(G-48), `feature-videos-3.md` (FV-50); the ADRs `roadmap-01-m1-m3.md`, `roadmap-02-ten-phases.md`
and `remaining-closed.md`; spec §4.3c, §4.4, §5.2b, §5.6, §6a, §6b, §6c and §9, which hold most of
what is recorded: markers have no decision series of their own.

## Intent
A person, or an agent driving Frame Job, flags a moment on the timeline to come back to: "a beat
to cut on, a line to come back to, the start of a chapter" (`timeline/markers`). A marker with
Chapter on becomes a chapter of the exported file, so that someone can jump through a long video
in their player, with nothing to set on the export sheet (`export/chapters`). Markers belong to
the project's own timeline and are "chapter points on the file" (spec §6a). Who the feature is for
and how it must feel are in no record; see Open.

## Promises
- P1 [agent, spec §6c] A marker is a moment on the project's timeline with a name, a colour and a
  Chapter switch. It sits on a whole frame, two markers never share one, and a new one is red.
- P2 [agent, #472] Adding a marker on a frame that holds one, or moving one onto it, is refused
  naming the holder ("marker 4 is already at 600000 ticks; two markers may not share a frame"). A
  person gets a beep and the sentence at the foot of the inspector, never an error alert; an agent
  gets the same sentence; no undo step is made.
- P3 [agent, spec §9] M, the bookmark button in the timeline bar and Mark ▸ Add Marker add a marker
  at the playhead. Mark ▸ Next Marker and Previous Marker have no key.
- P4 [inferred] A new marker is named `Marker N`, N being one more than the markers there are, and
  is not a chapter. An agent's `add_marker` with no `at` uses the playhead, and a time before 0
  becomes 0.
- P5 [agent, spec §4.4] On the ruler a marker is a small flag: an outline, or filled when it is a
  chapter. Double-clicking the flag renames it, dragging it moves it, and clip drags snap to it.
- P6 [inferred] The flag and a thin line down the ruler draw in the marker's colour. The flag can
  be grabbed within 6 points of its line; a drag snaps as the playhead does and never lands on a
  frame another marker holds.
- P7 [inferred] In the ruler's name field Return, Tab or a click elsewhere saves, Esc keeps the old
  name and an empty field saves nothing. Emptying the Document tab's name field does clear the
  name, and the field then shows "Marker" in grey.
- P8 [agent, spec §4.3c] The Document tab's Markers section lists every marker with its name to
  edit, Go, Delete and Chapter.
- P9 [inferred] The list is in time order and shows each marker's time; empty, it reads "No
  markers. Press M to add one." Its Delete is the one way a person removes a marker. Ticking
  Chapter fills the flag, and unticking makes it ordinary.
- P10 [inferred] The undo steps are named Add Marker, Move Marker, Rename Marker, Remove Marker and
  Chapter Marker.
- P11 [inferred] Next Marker and Previous Marker pause playback and move the playhead to the
  marker. They beep when there is none further that way and are dimmed when the project has none.
- P12 [agent, spec §5.2b] A colour is a name: red, orange, yellow, green, blue or purple, the six
  of clip labels. Any other name is kept as given and drawn in the neutral text colour, never
  refused.
- P13 [owner 2026-12-29, #850] A person can change a marker's colour. Decided, not yet built:
  until #850 lands only an agent can (`add_marker`, `set_marker`), the Document tab has no colour
  control, and a person's markers are all red.
- P14 [agent, spec §5.6] A project holds at most 1,024 markers.
- P15 [agent, D2-1] `set_marker` naming none of `time`, `name`, `chapter` and `color` is refused as
  a call that forgot an argument, where the edit itself would answer "no change".
- P16 [agent, spec §6b] Ripple deletes (a clip, a range, Remove Silences' many ranges), a lift and
  Close Gap leave every marker where it is. Insert Time moves each marker at or after its point
  along with the clips.
- P17 [agent, CU-90] Retime Range moves the markers inside the range with the retime and those
  after it with the shift. When two would land on one frame it is refused, naming both markers and
  the time, and nothing changes.
- P18 [agent, CJ-50] New Project from Range keeps the markers inside the range, counted from the
  new project's start, and drops the rest.
- P19 [owner 2026-12-29, #849] Changing the project's frame rate moves every marker to the nearest
  frame of the new rate. A change that would put two markers on one frame is refused, naming the
  two markers, as Retime Range refuses it (N3). Decided, not yet built: until #849 lands the first
  stored is kept and the other is dropped with nothing said (D7-3).
- P20 [agent, spec §6a] A nest has no markers. A marker tool sent with a `scope` is an error naming
  itself and the nest ("add_marker has no meaning inside nest 4").
- P21 [agent, spec §4.4] While a nest is open the three Mark menu marker commands are off, and the
  Document tab's list goes on working: its rename, Chapter and Delete edit the project's markers.
- P22 [inferred] While a nest is open the ruler shows no markers, drags do not snap to them, M
  beeps, and Go in the Document tab's list is disabled.
- P23 [agent, remaining-closed] An agent with a nest open is refused `add_marker` and
  `set_marker`'s `time`, because its ticks would be the nest's. `set_marker`'s name, chapter and
  colour and `remove_marker` still work and edit the project, and their undo lands there too.
- P24 [measured, roadmap-01-m1-m3] Chapter markers become the chapters of an exported MP4, MOV and
  M4A file, listed there by `ffprobe`.
- P25 [agent, CX-15] The three WebM exports carry the same chapters, with no language named.
- P26 [inferred] Chapters are in time order. A chapter takes its marker's name; one with no name,
  or a name of only spaces, is "Chapter N", counted over the chapter markers only.
- P27 [inferred] Each chapter runs to the next and the last to the end of the file. Time before
  the first chapter marker belongs to no chapter.
- P28 [inferred] A range export keeps the chapters inside the range, timed from the file's start.
  The chapter running where the range starts opens the file, one at or after the range's end is
  left out, and an unnamed chapter keeps its number from the whole timeline.
- P29 [inferred] WAV, AIFF, Animated GIF and Animated PNG files and stems carry no chapters. A
  queued export writes the chapters the timeline had when the job was confirmed.
- P30 [owner asked 2026-10-30, G-48] The Document tab's marker name field takes the row's whole
  width at any inspector width, never under 120 points; a longer name scrolls inside it.
- P31 [agent, FV-50] That field is read to VoiceOver as "Marker name".
- P32 [owner 2026-12-30, #701] A marker's name shows on the timeline: beside its flag where there
  is room, in a tooltip otherwise. (Accepted as recommended; not yet built.)
- P33 [owner 2026-12-30, #717] A marker's flag is an accessibility element, so VoiceOver reaches
  it. The track header switches, decided with it, belong to Tracks, which has no brief yet.
  (Accepted as recommended; not yet built.)

## Not wanted
- N1 [agent, spec §6a] Markers of a nest's own: the timeline's markers are project time and
  chapter points on the file, and a time inside a nest counts from the nest's start.
- N2 [agent, spec §5.2b] A colour list that refuses an unknown name: a build that policed it would
  refuse a project written by a newer one.
- N3 [agent, CU-90] A retime that drops one of two markers landing on one frame, as P19's frame
  rate change does: a silent drop is not fixable, so it refuses instead.

## Open
- Intent: who markers are for and how they must feel are in no record. Best reading: a creator
  noting cut points and building the chapter list of a long video without a second tool. Is that
  right?
- No line here is the owner's decision; the nearest is the name field's width (G-48), which the
  record only attributes "(the owner, 2026-10-30)". Every other rule is an agent's or a page's.
- A ripple delete leaves markers where they are while Insert Time and Retime Range carry them
  (P16, P17), so after Remove Silences a marker no longer sits on the moment it marked. The only
  reason given is a code comment in `core/src/edit_time.rs` (a moved marker could land on a held
  frame); no decision record has it, and `timeline/markers` does not mention it. Is it wanted?
- Chapter naming, lengths and the whole range rule (P26 to P29) are on `export/chapters` only; no
  record decides them. One to confirm: with no chapter marker on the first frame the file opens in
  no chapter, which some players and upload sites do not accept. Should the first chapter be
  stretched back to 0, or a chapter added there?
- Next Marker and Previous Marker have no key and a marker cannot be removed from the ruler (P3,
  P9); neither absence has a recorded reason.
- The two name fields treat an empty name differently (P7), on the page only.
- The records disagree on how many ops a nest refuses: spec §6a says twelve, spec §4.4 nine,
  `roadmap-02-ten-phases` seven. The three marker ops are in every count.
- `docs/manual-checks.md` has TL-3 (markers and the range) and the WebM rows' chapter checks; no
  record says a person has run them, or opened an exported file's chapters in a player.
