# Motion graphics

Covers: Motion graphics
Decision records: `designs/spec/11-decisions/`: `graphics.md` (G-1, G-3..G-5, G-7..G-10, G-13..G-16,
G-18, G-19), `graphics-2.md` (G-24, G-26..G-29), `graphics-3.md` (G-30, G-32), `graphics-5.md`
(G-34, G-36), `graphics-6.md` (G-37, G-38, G-40..G-42, G-45), `graphics-7.md` (G-48),
`creator-jobs-11b.md` (VR-42, VR-44), `precision-3.md` (PR-13, PR-15), `mattes.md` (MT-4),
`deepening-5.md` (#524), `deepening-7.md` (#740), `deepening-8.md` (#730, #732, #754, #760);
`designs/adr/roadmap-10-graphics.md`

## Intent
A person puts animated graphics (a lower third, a chart, a countdown) on the timeline as clips and
changes what each shows with ordinary inspector controls, without touching code. The code is a
small module in the project, and the ADR expects that "an AI over MCP would create and edit most of
these clips". The owner asked for "something like Remotion: motion graphics made from code" (ADR,
2026-09-24). The bar the records hold it to: the same frame is the same pixels in the preview and
in every export, and a broken graphic is shown, never hidden. How using one must feel is not
recorded; see Open.

## Promises

*What a graphic is*
- P1 [owner asked 2026-09-24, roadmap-10-graphics] A graphic is a clip's content, drawn fresh on
  every frame by a JavaScript module kept in the project's `graphics` folder. It is transparent
  where it draws nothing, and it is not an effect on another clip (G-1).
- P2 [agent, G-5] The same frame is the same pixels. A graphic depends only on its module's text,
  its properties, the frame, its size and timing and the project's fonts and pictures, with no
  clock, network or outside randomness, so the preview and an export agree.
- P3 [agent, G-3] Many clips may be drawn by one module, each with its own properties, size and
  timeline. A change to the module's file changes every clip it draws at once, is not an undo step
  and does not mark the project edited; undo covers a clip's module, size, timeline and properties.
- P4 [agent, G-14] Opening or saving a project never adds a `graphics` folder: it appears at the
  first write into it. An untitled project's graphics are lost when it is closed unsaved.
- P5 [agent, G-7] A graphic draws at its own size, 1 to 8192 whole pixels a side: the module's,
  else the canvas's when the clip was made. A later change of canvas never re-sizes it (P51 is the
  one exception), and scale in the Picture sub-tab scales the picture already drawn.
- P6 [agent, G-8] A module that is missing or does not compile, or a frame that throws or runs
  over its time (250 ms in the preview, 2 s in an export, G-5), draws a red error card with the
  first diagnostic in the preview.
- P7 [agent, G-10] A graphic clip takes what any layer takes (transform, actions, transitions,
  motion presets, blend). It has no speed and no speed ramp (G-9).
- P8 [owner 2026-11-06, #524] Crop, corner radius and chroma key are refused on a graphic clip,
  and Paste Attributes leaves them alone; a crop on a matte track is the exception.
- P9 [owner 2026-10-07, MT-4] On a matte track a graphic is not drawn: it decides where the track
  behind it shows. Its position, scale, rotation, opacity and actions still shape it; its blend
  mode, drop shadow and reflection do nothing and are kept.

*Insert ▸ Graphic…*
- P10 [owner asked 2026-10-29, G-45] Insert ▸ Graphic… is a sheet of categories, the chosen
  category's graphics and a looping preview. This Project comes first when the project holds a
  module, then the bundled categories by name; graphics go by title, and two of one title in This
  Project read "<title> — <module name>". `list_graphics` answers the same order.
- P11 [inferred] The sheet opens on the first category's first graphic every time (until P67 is
  built). Its preview
  plays the graphic's default properties at the project's canvas shape and frame rate.
- P12 [agent, G-45] Insert places one clip as one undo step, "Insert Graphic". A bundled template
  is first copied into the project under a free name (`lower-third`, then `lower-third-2`), never
  over a module that is there; a This Project graphic gets another clip and no copy. Undo removes
  the clip and leaves the copied file.
- P13 [agent, G-16] The clip starts at the playhead, on the front track when it fits there, else
  on a new track above everything, so the item is never dimmed for want of a track. It takes the
  module's own length and size, else 5 s (a whole number of frames, #740) and the canvas's size.
- P14 [inferred] A length that is not a whole number of at least 1 frame, or a side that is not a
  whole number from 1 to 8192, places no clip and names the value.
- P15 [agent, G-16] From File… copies a `.js` file in under its file name made a module name
  (lowercased, each run of other characters one `-`), with `-2`, `-3` and so on when it is taken.
- P16 [agent, G-45] A module that does not compile places no clip. "graphics/<name>.js does not
  compile: <first diagnostic> (line N)" shows in the sheet's message line, the sheet staying open,
  or in an alert after From File…; a copy already written stays in the project (G-16).
- P17 [inferred] On the timeline a graphic clip is teal, with a `{}` mark and no thumbnails, and
  reads "Graphic" until it is given a name, whatever module draws it (until P66 is built).
- P62 [owner asked 2026-12-28, #760] A graphic that cannot be placed is refused before anything is
  written, so no template copy is left: a length or size out of range (P14), a module with no size
  of its own on a canvas, or in an open nest, over 8192 a side (the sentence says which), and a
  project with no room for another clip or track. The sentence shows in the sheet, which stays
  open, and `insert_graphic` answers the same; From File… still copies its file first.

*The Graphic sub-tab and properties*
- P18 [agent, G-15] The Graphic sub-tab shows when every selected clip is a graphic clip. Source
  and Size always show, Properties only when one module draws them all, Timeline only for one
  clip; with several modules, Source names them and says to select one module's clips.
- P19 [agent, G-15] Properties has one row for each property the module declares, in the module's
  order. A value set to the module's default is cleared from the clip, which then follows a later
  change of that default; Reset clears every stored value.
- P20 [agent, G-4] A value is checked against the module as it stands (type, range, options) and
  refused naming the property. A clip stores at most 64 values, a text value at most 4,096
  characters.
- P21 [agent, G-4] A clip keeps drawing after its module changes: a stored value the module no
  longer declares is passed through and listed with ⌫ (G-15), and one of the wrong type draws the
  default, each as a warning in Source, never an error.
- P22 [owner 2026-10-02, G-24] A graphic's warnings show where its other messages do: the module's
  compile warnings in Source, the folder's skipped files under "In the graphics folder", an
  export's on its finish line and its Export Queue row.
- P23 [owner asked 2026-10-30, G-48] A one-line text property's field takes the inspector row's
  width, giving way only to an "at end" tag; longer text scrolls inside it.
- P63 [owner asked 2026-12-28, #730] With several clips selected, a Properties row marked mixed
  takes the value it shows once that is typed or picked, a one-line text included, and writes it
  to every clip as one undo step. A multi-line text property is left out: it changes only when
  its text does.

*Size and timing*
- P24 [agent, G-9] A graphic has a timeline of its own, In and Length. Follow Clip is on for a new
  clip: the timeline ends with the clip, so lengthening the clip moves the outro to the new end.
  Typing a Length, or unticking Follow Clip, pins it, at no less than one frame.
- P25 [agent, G-9] Trimming a graphic cuts into its animation as trimming footage does. A front
  trim or a roll moves In and leaves Length, an end trim never changes a pinned Length, and the
  start can be dragged back with no source to run out of, In stopping at 0.
- P26 [agent, G-9] A split carries the animation on across the cut and pins both halves' Length to
  the original's, so the outro plays once, at the true end. Past a pinned Length the module still
  gets frames, its progress held at the end (G-19).
- P27 [agent, G-18] A transition that gives the clip frames at its head moves In back by as much,
  stopping at 0. A change of frame rate snaps In and a pinned Length to the nearest frame.
- P28 [inferred] Fit to Canvas sets every selected graphic's size to the canvas's and centres it
  at scale 1, as one undo step; on a canvas over 8192 a side it is refused with the reason.

*Animating properties*
- P29 [owner 2026-10-07, G-34] An action animates a graphic's properties: with one selected, the
  Properties rows write the action's end. A number and a colour ramp along its curve; text, a
  checkbox and a pop-up hold, then switch as the action ends, their rows reading "at end".
- P30 [owner 2026-10-07, G-34] A ramped number arrives with its fraction, never rounded or snapped
  to the property's step: 64 to 129 is 96.5 halfway. A module that needs a whole number rounds it,
  or those frames draw the error card and stop an export.
- P31 [owner 2026-10-22, G-40] A colour blends in OKLab, its transparency blended on its own and
  never premultiplied: `#00000000` to `#ffffff` is `#63636380` halfway.
- P32 [owner 2026-10-07, G-34] An action starts from the value in force. The first action to name
  a property the clip does not hold writes the module's current default into the clip in the same
  undo step, so a later change of that default does not move the animation. A split inside an
  action is invisible: the second half starts from the values at the cut.
- P33 [agent, G-41] A property its module marks `animate: false` cannot be animated: an action
  refuses a value for it by name, and its row shows ⊘ and edits the clip. A picture property can
  be: it switches as the action ends, and None there means no picture from then on (G-42).
- P34 [agent, G-34] Size and timing are never animated. A value put in an action is checked
  against the module and refused when it does not fit; one already stored is not checked again.

*Copying properties*
- P35 [owner 2026-10-05, G-32] Edit ▸ Paste Graphic Properties sits under Paste Attributes, with
  no key, and is on when Frame Job clips are on the clipboard and a graphic clip is selected. Of
  several copied clips the earliest is read, and if that one is not a graphic nothing is pasted.
- P36 [agent, G-32] Every selected clip drawn by the copied clip's module takes exactly that
  clip's properties, as one undo step. Each target keeps its module, size, In, Length and
  everything outside Properties.
- P37 [owner 2026-10-05, G-32] Clips of another module are skipped. When nothing matches it beeps
  and changes nothing, and properties that cannot be stored are refused in an alert.
- P38 [owner 2026-10-04, G-32] Paste Attributes (⌥⌘V) never carries a graphic's properties,
  because they hold its words as well as its look.
- P39 [owner 2026-10-07, G-34] A paste keeps a target's property that the copied clip leaves unset
  when an action on the target animates it, so the animation keeps its start.
- P40 [owner 2026-10-05, G-32] An agent names the group, `paste_attributes` with
  `groups: ["graphic"]`. There a clip of another module refuses the whole paste, naming both
  modules, unless `skip_missing` is set, which does what the menu item does.

*Managing graphics*
- P41 [agent, G-28] Rename Graphic… moves the file, its kept versions and every clip that names
  it, on the timeline and in nests, as one undo step, "Rename Graphic"; Undo renames the file
  back. A module no clip uses makes no undo step. The last 32 renames are remembered for this.
- P42 [agent, G-28] A rename is refused onto a name a file has ("graphics/<to>.js already
  exists"), onto a name that clips of a deleted module still draw, and while a nest is open, where
  the menu item is dimmed.
- P43 [agent, G-27] Delete Graphic… is refused while any clip draws the module, on the timeline or
  in a nest, naming the clips. The code is kept, not sent to the Trash; deleting is not an undo
  step, and the sheet's Delete button is its only confirmation (G-30).
- P44 [agent, G-29] The last 10 texts of each module are kept inside the package. Restore Graphic
  Version… puts back the newest, for a deleted module too, and keeps what it replaced, so
  restoring again returns to where it was. The sheet lists no versions; an agent may name any one.
- P45 [owner 2026-10-04, G-30] A refusal shows inside the sheet, which stays open, in the sentence
  an agent reads, its hint `(set_graphic {name})` included.
- P46 [inferred] Duplicate as New Graphic… writes a copy of the module under a new name and
  switches the selected clips to it as one undo step; Undo leaves the copy in the folder.
- P47 [inferred] An agent can do three things the app's controls cannot (X3): `set_graphic` with a
  `name` points clips at a module already in the project, `add_graphic_clip` places a clip on the
  track and at the time it chooses, and `render_graphic` draws frames of a module without placing
  a clip. No tool sets In (G-9).

*Exports and a vertical version*
- P48 [agent, G-13] An export draws each module as it stood when the export was started or queued,
  whatever is edited afterwards.
- P49 [agent, G-8] An export is not started when a graphic in its range, or in any nest reached
  from it, is missing or does not compile; the message names each. A frame that fails later stops
  the export, naming the graphic and its frame, and leaves no file. An error card is never written
  into a video.
- P50 [agent, G-24] Warnings do not stop an export. Each distinct one is reported once when the
  file is done, with the graphic and the first frame it happened on, up to 64.
- P64 [owner asked 2026-12-28, #754] A GIF or an APNG reports its graphics' warnings as every other
  export does (P50).
- P51 [agent, VR-42] Make Vertical Version re-sizes a top-level graphic that is exactly the old
  canvas's size, each side, to the new canvas, moving its position and its actions' positions by
  the two sides' ratios and leaving its scale. Any other graphic keeps its size.
- P52 [owner 2026-11-01, VR-44] In a vertical copy, an older copy of one of six bundled templates
  is rewritten with the current template, not only listed.
- P53 [agent, VR-44] An older copy is known by its text, never its name, and its earlier text is
  kept as a version; made in place, nothing is rewritten and the summary names each. A module that
  sizes itself by `ctx.height / 1080` is named as one that may not fit, and is never rewritten.
- P65 [agent, #732] End screen's and Donut chart's older copies are rewritten in a vertical copy as
  the six's are (P52, P53), because Make Vertical Version is how a landscape one reaches 4:5. The
  other fifteen of the seventeen are never rewritten.
- P54 [owner 2026-10-27, PR-13] At 8 bits a graphic's gradients carry a fixed fine pattern so that
  they do not band; flat colour, pictures, text and transparency are drawn exactly.
- P55 [owner asked 2026-11-10, PR-15] In an export or a saved frame that keeps more than 8 bits, a
  graphic is drawn at 16 bits a channel with no pattern.
- P56 [inferred] Save Frame… does not stop for a broken graphic: the error card is what is saved.

*Playback and memory*
- P57 [agent, G-36] While a preview plays forward over a project with a graphic, upcoming frames
  are drawn ahead on all active cores but one, starting again on play, a seek and an edit, and
  never in reverse. An export draws ahead the same way (G-26). Drawing ahead changes when a frame
  is ready, never its pixels.
- P58 [agent, G-37] A window keeps the graphic frames it has drawn, so a stretch played again
  comes from memory; they go when the window closes or newer frames need the room. Each playing
  window or export holds at most 1,024 pictures ahead.
- P59 [owner 2026-10-21, G-37] Frames drawn ahead and frames kept share one budget for all of
  Frame Job: a quarter of the Mac's memory, with no fixed cap (X12), given back when memory runs
  short (an eighth, then nothing).
- P60 [owner 2026-10-21, G-38] Settings ▸ Playback ▸ Background render is on by default, after 5
  seconds: once Frame Job is left alone, a paused window draws its graphics ahead of the playhead,
  and keeps drawing while Frame Job is hidden.
- P61 [agent, G-38] Background render is a person's setting with no agent tool; its wait is 1 to
  60 seconds. Any key, click, drag, scroll or gesture, any edit and any play, pause or seek stops
  the pass and starts the wait again; moving the pointer, another app and an agent's read-only
  call do not. It never runs while a window plays.
- P66 [owner 2026-12-30, #656] A graphic clip with no name of its own reads its template's name on
  the timeline, in place of "Graphic" (P17). (Accepted as recommended; not yet built.)
- P67 [owner 2026-12-30, #671] The Insert Graphic sheet reopens on the category last used, for as
  long as Frame Job stays open; a new launch starts on the first category (P11). (Accepted as
  recommended; not yet built.)

## Accepted limits
- L1 [owner 2026-10-07, G-34] One action has one span and one curve for everything it animates,
  and a clip's actions do not overlap. A property the module later renames or drops stays in the
  action and is passed through with a warning.
- L2 [owner 2026-10-07, G-34] An animated property costs a full draw on every frame of its action,
  so a graphic that had settled can stutter there. Nothing was built for it.
- L3 [measured, roadmap-10-graphics] A heavy scene's first play with no idle wait still falls
  behind. On the owner's project 0.279 of the frames were composed at Full with drawing ahead
  (0.126 without), 0.668 on a replay from kept frames, and every frame after a Background render
  pass.
- L4 [agent, G-38] Left alone, Background render can keep all cores but one busy, even hidden, and
  up to the budget stays held after a play until the window closes or memory runs short (G-37).
- L5 [agent, G-27] Undo can bring back a clip whose module was deleted after the clip was; it
  shows the error card until the module is restored by hand.
- L6 [agent, G-28] A rename made outside Frame Job, a crash inside one, or an undo further back
  than the 32 remembered can leave clips naming a module with no file, on the error card.
- L7 [agent, G-29] An edit made while the project was closed, or two saves within a tenth of a
  second, keeps no extra version, and an eleventh text drops the oldest for good.

## Not wanted
- N1 [owner 2026-10-22, G-40] A setting, or a choice per action, of how a colour blends: the
  owner's answer was "OKLab always".
- N2 [owner 2026-10-21, G-36] A fixed limit, such as 1 GiB, on the frames drawn ahead: limits are
  relative to the Mac's memory.
- N3 [owner 2026-10-04, roadmap-10-graphics] A second wording of each refusal for people: the
  owner chose one wording, the agent's.
- N4 [agent, G-8] The last good frame in place of the error card: it would hide the error from a
  person scrubbing.
- N5 [agent, G-27] Deleting a module to the Trash, or bringing its file back on Undo: an agent
  cannot reach the Trash, and a file write would become an undo step (G-3).
- N6 [agent, G-32] Pasting some of a graphic's properties, or its look without its words: it
  would need the module's schema sent with the edit.
- N7 [measured, roadmap-10-graphics] Drawing a frame in place to save its copies: they are 0.3 %
  of a heavy frame's time, under the 3 % rule written before the run.
- N8 [owner 2026-12-30, #655] Moving the playhead after an insert to a frame where the graphic is
  drawn, or making a template draw on its first frame: a graphic's first frame need not draw
  anything where that makes no sense, and the playhead stays on the frame the clip landed at.

## Deferred
- D1 [owner 2026-10-07, #251] Video as an input a graphic can draw, blurred, warped or recoloured
  by the graphic: iceboxed, not dropped. It waits on the matte (P9) proving short of a picture the
  owner wants. Still iced (the owner, 2026-12-30).
- D2 [owner 2026-10-22, #328] Faster drawing of a heavy scene (L3): kept open in the "Frame Job —
  Performance" project. It waits on existing features being finished. Still parked (the owner,
  2026-12-30); whether a faster renderer may ever differ by a pixel is to be decided before
  anyone starts, and is not.

## Open
- Intent: how using a graphic must feel is in no record. Best reading: someone who wants titles
  and charts that look designed, filled in from the inspector in seconds, with an agent writing
  anything new, and who must never export a frame that differs from the preview. Is that right?
- Not in a repo document: D2's parking of #328 behind feature work is in a session note of
  2026-10-22 only; the issue itself says nothing of it.
- G-24 cites "owner decision 3" of #105 for P22, but neither the entry nor the issue says what the
  owner was asked or answered.
- G-16 (b) cuts a From File… name at 63 characters; `graphics/insert-a-graphic` says 60, which
  leaves room for a `-2`. The record was not amended.
- `graphics/properties` says a number typed past a property's range is held to the range's end,
  while `set_graphic` refuses the same value (G-4). No record decides the field's clamp against
  principle X1.
- `graphics/vertical-graphics` does not say that a graphic inside a nest is left alone (VR-42 (c)).
- The ADR is stale in four places: its status line has G6 "deferred by the user" though G-26 and
  G-36..G-39 built it; "Open items" lists #72's three defects, which G-18 settled; "Known limits"
  says an export's warnings are dropped, which G-24 (c) ended; "no LRU cap on engines" predates
  G-21.
- No record was found for seven lines the pages state: the sheet's opening row and its preview
  (P11), the insert's refusal of a bad length or size (P14), the "Graphic" strip name (P17), Fit
  to Canvas (P28), Duplicate as New Graphic… (P46), what an agent can do that the controls cannot
  (P47) and Save Frame's card (P56).
- G-34 (l)'s inspector answers (the "at end" tag, the stale row of an action's end, the band's
  label, the ◆N counts) are the owner's, "all as recommended"; the brief leaves them to the
  record. Should any be a promise here?
- GR-8..GR-11, CT-8 and JOB-34 (an animated property at 4K, a heavy project playing, the replay
  from memory, Background render, the keyed rows, re-laid graphics) are a person's checks, and no
  record says they have been run.
