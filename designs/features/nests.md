# Nests

Covers: Nests
Decision records: no §11 series of its own; the rules are the spec's: §4.4 (Nest, Un-nest, entering
a nest), §5.2 (`nests`), §5.3 (how a nest draws), §6a (the `scope` key), §6b (`nest`, `unnest`,
`paste`), §7.9 (`set_scope`), §9 (the keys). §11: `deepening-5.md` (#536), `deepening-7.md` (#739,
#841), `deepening-8.md` (#791), `audio-3.md` (AU-91, AU-102, AU-104), `audio-4.md` (AU-150, AU-155),
`grading.md` (GR-6), `mattes.md` (MT-5, whose lines `matte-tracks.md` holds, P28 to P34). ADRs
`roadmap-01-m1-m3` (the nest, M3), `roadmap-02-ten-phases` (phase 9, inside the nest),
`roadmap-05-transitions-motion` (a nest's handles), `remaining-closed` (§1); issues #876 and #877
(the owner's answers of 2026-12-30, and of 2026-12-31 on #877; the answer on #680, the blend note,
is `blend-modes.md` P20)

## Intent
No source holds an intent for nests in the owner's words. What the records support: a nest, which
other editors call a compound clip, folds several clips into one clip that "moves, trims, fades
and transforms as one thing" (spec §4.4) while the clips inside stay as built, and opening it
changes the contents without losing the nest clip's own transform, opacity, fades and volume, which
un-nesting throws away (spec §4.4). Editing inside came from road map 2's question, "what does a
cutter reach for and not find?" (`roadmap-02-ten-phases`). Who reaches for a nest among the people
MAP.md names, and how it must feel, are under Open.

## Promises
- P1 [agent, spec §6b] Clip ▸ Nest (⌘G) and `nest` replace the selected clips with one nest clip
  on the front-most track the selection used, running from the earliest start to the latest end.
  The nest clip is selected (spec §4.4). (With a matte track in the selection, or a matte's clips
  without the track they cut: `matte-tracks.md` P31, P33 and P34.)
- P2 [agent, spec §6b] The clips go in whole, with their ids, properties, actions, transitions,
  relative times (the earliest at 0) and stacking order, onto new tracks that copy each source
  track's name and its hidden, muted, locked and solo state.
- P3 [agent, AU-102] The new tracks copy their source tracks' volume and pan, except the copy of
  the track the nest clip lands on, which is at full volume and centred: that track still applies
  over the nest clip, so a selection from one track sounds the same nested. A track compressor or
  limiter is never copied inside (AU-150).
- P4 [agent, AU-91] A clip's linked sound on an unlocked track goes into the nest with its clip.
- P5 [agent, spec §5.2] A nest's size is the project's size at the moment it is made. Changing the
  project's size later never re-lays-out what is inside, and nothing inside a nest changes its
  size.
- P6 [agent, spec §6b] Nest is refused, in the overlap rule's sentence, when the nest clip would
  overlap an unselected clip on its track by more than the rule allows. A selection that is only
  one nest clip changes nothing.
- P7 [agent, GR-6] A selection holding an adjustment clip is refused: "clip 12 is an adjustment
  clip, and an adjustment clip cannot go inside a nest".
- P8 [inferred] In the app a refused Nest beeps, changes nothing and gives its reason at the foot
  of the inspector. Clip ▸ Nest is greyed with nothing selected and when the only selected clip
  is a nest clip. The undo step is "Nest".
- P9 [inferred] A new nest is named `Nest 1`, `Nest 2` and so on, or by `nest`'s `name`. The nest
  clip starts at the default position and scale, at full opacity (its name and renaming:
  `timeline.md` P20, P21).
- P12 [agent, spec §5.2] A nest clip's length is its own and trims the nest: it plays the nest
  from the nest's first frame for as long as the clip lasts. What is done inside never changes the
  nest clip's length.
- P13 [inferred] Dragging a nest clip's end out past its contents shows nothing there, with no
  limit from the contents; dragging its start edge moves the whole nest with it. Each piece of a
  split nest clip, or of one a range delete cuts through, starts again from the nest's first frame.
- P14 [agent, spec §5.3] A nest clip takes a position, scale, rotation and opacity. It refuses a
  blend mode other than Normal, and `add_blurred_background` refuses it (the Blend modes and
  Backgrounds entries hold the controls; the note about blending and where it sits:
  `blend-modes.md` P19 to P21).
- P15 [owner 2026-11-07, #536] A nest clip refuses a chroma key, as it refuses a corner radius and
  keeps a crop (`picture-layout.md` P7).
- P16 [agent, #536] The refusals read "clip 7 is a nest clip and cannot take a corner radius" and
  "… cannot take a chroma key", from `set_video` and at an action's end. Clearing is allowed,
  Paste Attributes leaves a nest clip's own two and gives it the crop, and one already stored in a
  file is kept and does nothing.
- P17 [inferred] A nest clip has a Sound tab only when something inside can make a sound.
- P18 [inferred] A nest clip is a view of a nest. Edit ▸ Duplicate, an ⌥-drag and Clip ▸ Split
  leave clips that show one nest, so an edit inside reaches every one; each clip keeps its own
  place, length, position, scale, opacity, fades and volume.
- P19 [agent, spec §6b] Copy (or Cut) and Paste make an independent copy: the pasted clip shows a
  new nest of its own, with its own copy of every nest inside it, and a paste into another project
  brings the nest and its media. An agent's `paste` does the same when its payload carries the
  nests.
- P20 [agent, spec §4.4] Clip ▸ Un-nest (⇧⌘G) opens every nest clip in the selection in one undo
  step and selects what came out. `unnest` takes one nest clip, and any other clip is an error.
- P21 [agent, spec §6b] The clips return at the nest clip's start plus their own times, with new
  ids, on tracks counted back from the nest clip's track, with missing tracks added behind. A clip
  the overlap rule refuses lands on a new track in front, so un-nest is never refused for room.
  (Where carried matte tracks go: `matte-tracks.md` P32.)
- P22 [agent, spec §6b] A nest clip trimmed shorter than its contents gives all of them back.
  Other clips showing the nest keep it, and the nest leaves the project when the last clip showing
  it is un-nested.
- P23 [agent, spec §4.4] Un-nest drops the nest clip's own transform, opacity, fades and volume.
  The settings of the tracks inside do not come out: the clips take those of the tracks they land
  on (AU-102).
- P24 [agent, spec §4.4] A double-click on a nest clip, or Clip ▸ Open Nest (⌘↓), opens it.
  Clip ▸ Close Nest (⌘↑) or a click on the breadcrumb goes out one level and selects the nest clip
  gone in through. Neither is an undo step or an unsaved change.
- P25 [inferred] Open Nest is greyed unless exactly one nest clip is selected, and Close Nest on
  the timeline (while typing: `editor-window.md` P20). Going in clears the selection and stops
  playback, and a project always opens on its timeline.
- P26 [agent, spec §4.4] Inside, the timeline shows the nest's own tracks and clips from the
  nest's zero, and the canvas shows the nest at its own size without the nest clip's transform.
- P27 [inferred] Inside, what the nest clip's trim hides is shown too, and the nest is seen and
  heard without the nest clip's opacity, fades and volume.
- P28 [agent, spec §4.4] The breadcrumb, in the corner above the track headers, shows the last two
  levels ("Timeline › Intro"), a long name shortened in the middle, with the full path as its
  tooltip.
- P29 [agent, spec §4.4] The playhead keeps its frame on the way in and out: the time inside is
  the time outside less the nest clip's start. (The in/out range: `timeline.md` P16.)
- P30 [agent, spec §4.4] Every clip edit works inside a nest as on the timeline, Nest and Un-nest
  included, each as one step on the project's one undo history.
- P31 [inferred] When an undo or an edit takes away the nest that is open, the window falls back
  to the deepest level that still exists.
- P32 [agent, spec §6a] The project's limits count the timeline and every nest together, and the
  depth from the timeline down (the caps: `projects.md`), so an edit that fits inside a nest can
  still be refused naming the limit: "too many clips", "too many tracks", "nests are more than 8
  deep at nest N".
- P33 [agent, #791] A command that plans its edit inside an open nest tries it on the whole
  project before it selects or reports anything, so a limit is said where the command speaks and
  not in a later alert.
- P34 [inferred] A nest's contents count once however many clips show it. Deleting the last clip
  that shows a nest leaves its clips and tracks counted; un-nesting that clip takes them out.
- P35 [agent, spec §4.4] With a nest open, what belongs to the project goes on working on the
  project: adding, relinking and removing media (`media-import.md` P16), the Document tab, the
  markers list (`markers.md` P21) and the export (`export.md` P2).
- P36 [agent, #841] Save Frame, `render_frame` and a pick from the canvas with a nest open draw
  what the canvas shows: the nest, with a reversed clip backwards and a cut-out clip cut out.
- P37 [inferred] Off while a nest is open: the marker commands, Insert ▸ Adjustment Clip, Insert ▸
  Text Behind Subject, File ▸ New Project from Range…, File ▸ Make Vertical Version…, File ▸
  Rename Graphic…, and Track ▸ Mix…'s Compressor and Limit peaks (AU-155). Each one's own entry
  holds its reason.
- P38 [agent, spec §7.9] `set_scope` opens a nest as the double-click does. `clip` names the nest
  clip to go in through, the precise choice since two clips can show one nest; `nest` names a
  nest; neither means the timeline.
- P39 [inferred] `set_scope` with no arguments goes all the way out in one call. `clip` works at
  any depth; `nest` reaches only a nest a timeline clip shows, and where two show it the earlier
  is entered, a tie going to the lower id. It answers `scope`, `scope_clip`, `scope_path`, the
  playhead in the nest's time and the project summary.
- P40 [inferred] `set_scope` refuses both arguments at once ("Pass nest or clip, not both…"), an
  unknown clip or nest, a clip that shows no nest ("Clip 17 does not show a nest, so there is
  nothing to open inside it…") and a nest no timeline clip shows ("No clip on the timeline shows
  nest 4, so the view cannot reach it in one step…").
- P41 [agent, spec §6a] An edit tool's `scope` (`agent-access.md` P20) reaches any nest in the
  project, shown or not, without opening it: ids are looked up in that nest and times count from
  its zero. An unknown one is answered before anything else, "no nest with id N", and a value
  that is not an id, "scope must be a nest id, not …".
- P42 [owner asked 2026-12-25, #739] `paste`, `split` and `freeze_frame` refuse, naming `at`, when
  `at` is left out and `scope` names a nest that is not the one open.
- P43 [agent, spec §6a] The marker, canvas and media edit tools and `add_adjustment_clip` are an
  error with a `scope`, each naming itself and the nest ("add_marker has no meaning inside nest
  4"); so is `set_track` with a compressor or limiter (AU-150).
- P44 [inferred] With a nest only open and no `scope`, nine of those land on the project and the
  answer lists them under `document_ops`; `add_marker`, `set_marker` with a `time` and
  `add_adjustment_clip` are refused (`markers.md` P23).
- P45 [inferred] A tool that is not a plain edit takes no `scope` and works in the open nest, else
  the timeline. One that takes a while stops and changes nothing when the project or the open
  nest changed meanwhile. An edit's answer carries `scope`, the nest it landed in.
- P47 [owner 2026-12-30, #877] Controls that do nothing on a nest clip (its filters, colour
  controls, shadow, reflection, spotlight and hidden regions) are refused with a sentence, as a
  corner radius is (#536), and the pages say so (accepted as recommended). (Not yet built.)
- P48 [owner 2026-12-31, #877] The inspector hides those sections on a nest clip, as it hides
  Corner Radius and Chroma Key. (Accepted as recommended. Not yet built. The rest of that
  answer is with its features: the sound controls refused too, `clip-sound-tools.md` P57; a
  blend mode at an action's end refused, `blend-modes.md` P28; Paste Attributes telling the
  person what it left out, `copy-paste-and-paste-attributes.md` P35.)

## Accepted limits
- L1 [agent, spec §5.3] A nest clip's opacity fades each layer inside separately, so overlapping
  layers show through each other; the group is not faded as one picture. Film in 3D
  (`film-in-3d.md` P22) and a Cross Dissolve or Zoom (`transitions.md` P24) are the exceptions.
- L2 [agent, spec §5.3] A nest clip's own filters, colour controls, shadow, reflection, spotlight
  and hidden regions reach nothing: a nest has no picture of its own for them. They are allowed
  and do nothing (until P47 is built).
- L3 [agent, spec §5.3] A blend mode on a clip inside a nest blends against everything drawn under
  it, the tracks behind the nest included, not against the nest alone.
- L4 [agent, spec §6b] A nest clip has no in point: a trim cannot hide a nest's opening, and a
  piece cut from one replays from the first frame. Opening the nest and editing inside is the way.
- L5 [agent, roadmap-02-ten-phases] A solo on a selected track that is not the front-most stays
  behind when the selection is nested, and then silences the nest. Checked as still true on
  2026-09-26.
- L6 [agent, spec §5.2] A nest clip's own pan, limiter, EQ, hum filter and voice isolation reach
  nothing; its volume, fades and mono apply to the whole nest's sound.

## Not wanted
- N1 [agent, spec §5.3] An offscreen picture of a nest for the nest clip's opacity, effects and
  blend to work on: drawing each inner layer in place exists to avoid that pass. A blend is refused
  on a nest clip so that it never does nothing silently.
- N2 [agent, spec §5.2] A nest that follows the project's size: it is fixed on purpose, so a
  canvas change never silently re-lays-out a nest.
- N3 [agent, spec §6b] An un-nest refused because a returning clip has no room: the clip goes on a
  new track in front, "so a group can always be opened".
- N4 [agent, #739] The playhead mapped into a nest that is not open, for a `scope` with no `at`:
  two clips can show one nest, and a nest inside a nest has no single path.
- N5 [agent, spec §9] One checkmarked menu item for going in and out: "in and out are different
  distances", since nests go eight deep.

## Deferred
- D1 [owner 2026-12-30, #876] A nest that fades as one picture (its opacity, the L1 line): a
  candidate for later (accepted as recommended). It waits on nothing named.

## Open
- Intent: who nests are for and how they must feel are in no record. Best reading: a person
  building a title card, a picture-in-picture or a camera layout out of several clips, who wants
  to move and fade it as one thing and still change a piece of it later. Is that right, and does
  the person MAP.md names reach for a nest by hand, or mostly through a command that offers one
  (`camera-layouts.md` P21, `auto-zoom.md`)?
- Only the chroma key and corner radius refusal (#536) and the matte selection nested as asked
  (MT-5, `matte-tracks.md` P33) carry an owner's decision. Nobody asked the owner about the rest, in
  particular: a nest's size fixed at the moment it is made (P5); Duplicate and Split sharing one
  nest while Paste copies it (P18, P19); no in point on a nest clip (L4); un-nest dropping the nest
  clip's own settings (P23).
- Deleting the last clip that shows a nest leaves the nest in the project, unseen and still
  counted against the caps (P34); only `editing/inside-a-nest` says so, and no record decided it.
  Should a nest no clip shows leave the project, or stay?
- The counts disagree: spec §6a has twelve ops refused with a `scope` (`keep_range`, which has no
  tool, among them), `mcp/nests` eleven tools, `roadmap-02-ten-phases` seven. Spec §4.4 says the
  app sends "the first eleven" unscoped with a nest open, while `mcp/nests` and `markers.md` P23
  have `add_marker` and `set_marker` with a `time` refused there.
- Spec §6b says `nest` "refuses" an empty selection and a selection of one nest clip;
  `mcp/tools-copy-and-nest` says the one nest clip "changes nothing" and an empty list is an error.
- The entry's four pages do not say that a nest clip's opacity fades each layer separately or that
  its filters, colour, shadow and other effects do nothing (L1, L2); the owner's answer has the
  pages say so (the P47 line, #877), and the inspector hide those sections (P48). The solo limit
  (L5) is on no page, and `editing/nests` says each track keeps its solo state.
- The Sound tab rule (P17), the shared-copy table (P18), every `set_scope` sentence (P40) and
  `document_ops` (P44) are on pages only; no record holds them.
- `docs/manual-checks.md` PB-5 (a nest plays once open) and TL-20 (a nest clip by hand): no record
  says a person has run them.
