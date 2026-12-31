# Save Frame

Covers: Save Frame
Decision records: `designs/spec/11-decisions/precision.md` (PR-4), `precision-2.md` (PR-7, PR-9,
PR-11, PR-12), `precision-3.md` (PR-14), `precision-4.md` (PR-20, PR-21), `hdr.md` (HD-2),
`hdr-2.md` (HD-14), `grading.md` (GR-4), `grading-2.md` (GR-13), `deepening-6.md` (#685),
`deepening-7.md` (#841), `deepening-8.md` (#734); spec §9 and §7.3b;
`designs/adr/roadmap-02-ten-phases.md` (phases 7 and 9), `app-file-history.md`; issues #681 and
#862 (the owner, 2026-12-30). Save Frame has no decision series of its own: most of what is
recorded is the precision series' rules for a rendered frame, which name it beside
`render_frame`.

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner 2026-12-29) takes one frame of
the timeline out as a picture: "a thumbnail, a poster frame or a picture for a document"
(`export/save-frame`). It is Export…'s still-image sibling (spec §9): the frame as an export draws
it, at the canvas's full size, whatever the preview is set to show. An agent gets the same file
from `render_frame`. Which of those jobs matters most, and how it must feel, are not recorded; see
Open.

## Promises

*The command*

- P1 [agent, spec §9] File ▸ Save Frame… (⌥⌘E) writes the frame under the playhead as one PNG,
  JPEG or HEIC file. The format is chosen in the save panel itself, in a Format: pop-up; there is
  no sheet of settings.
- P2 [agent, app-file-history] It is greyed out only while the timeline being edited has no
  length, so a timeline of nothing but text, shapes or images can be saved.
- P3 [inferred] The panel suggests the project's name and the frame's timecode, spelled as the
  toolbar spells it with `-` in place of `:`, such as `Board 00-00-12-05.png`.
- P4 [agent, app-file-history] Choosing a format changes the name's extension and keeps a name
  that was typed. Only `.png`, `.jpg`, `.jpeg` and `.heic` count as extensions, so `Board v1.2`
  becomes `Board v1.2.jpg`.
- P5 [inferred] Format: opens on PNG every time. The last choice is not remembered.
- P6 [inferred] The frame saved is the one the playhead was on when the panel opened, which is the
  time in the suggested name.
- P7 [agent, app-file-history] The picture is the project's as it stands when Save is pressed, so
  an edit an agent makes under the panel is in the file (X10); the time stays P6's.
- P8 [owner 2026-12-30, #681] After a save that works, Save Frame shows a line naming the file it
  wrote; accepted as recommended. (Not yet built: today a save that works shows nothing.)
- P34 [owner 2026-12-30, #681] P8's line shows in the editor window for a few seconds and can be
  clicked to show the file, with no sheet to dismiss. It carries the warnings an agent already
  gets, such as a clip drawn as a placeholder (accepted as recommended). (Not yet built.)
- P9 [agent, app-file-history] A save that cannot write puts up an alert naming the format and the
  path, and tells a format this Mac's image encoders do not offer from a file that could not be
  created there.
- P10 [inferred] When no frame can be drawn the alert reads "There is no frame at the playhead. The
  time is past the end of the timeline, the timeline is empty, or the media is missing."
- P11 [agent, #685] A frame whose picture does not arrive in 120 seconds is given up: "The frame at
  the playhead could not be read: no picture arrived in 120 seconds. Nothing was saved."
- P12 [agent, #685] A frame on an open-GOP file's leading picture is read from the nearest earlier
  clean frame of its clip, so the file holds the frame at the playhead and not a black canvas.

*The picture*

- P13 [inferred] The frame is drawn as an export draws it, at the canvas's full size. Preview
  Quality never changes it.
- P14 [agent, GR-4] The window's view switches never reach the file: Show Ungraded, Show Selection
  (GR-13) and Show SDR Version (HD-14) change the preview only.
- P15 [agent, spec §7.3b] It never carries a timecode burn-in, even when the exports use one (N1).
- P16 [inferred] With a nest open the saved frame is the nest's own picture, at the nest's size and
  the nest's time, the timecode in the suggested name is the nest's, and the command is greyed in
  an empty nest. An export always writes the whole timeline.
- P17 [agent, #841] Inside a nest a reversed clip is saved reversed and a cut-out clip cut out, as
  the canvas shows them.
- P18 [owner asked 2026-12-28, #734] A reversed clip whose backwards copy is not ready is saved as
  its slate and Save Frame says nothing, since the canvas shows the slate. An edit made while the
  save waits never turns that clip forwards in the file.

*The file*

- P19 [agent, spec §9] PNG and HEIC keep a transparent canvas. JPEG cannot: it is flattened onto
  black, and a line under Format: says which the chosen format does.
- P20 [inferred] PNG is lossless. JPEG and HEIC are written at 90 % quality.
- P21 [owner 2026-10-14, PR-11] Every saved frame's file is labelled BT.709, whatever its sources
  (an HLG project's is P31's).
- P22 [owner 2026-12-30, PR-4, #862] A saved frame's depth follows its sources: 8 bits a channel
  when every source is 8-bit, more when one is deeper ("Confirm").
- P23 [agent, PR-4] JPEG is always 8-bit.
- P24 [measured, PR-9] A frame saved deep is a 16-bit PNG or a 10-bit HEIC: the HEIC writer keeps
  10 bits of the 16 it is handed.
- P25 [owner 2026-10-13, PR-9] A frame showing a still deeper than 8 bits a channel is saved deep
  as PNG or HEIC.
- P26 [owner asked 2026-10-14, PR-12] A frame showing a VP9 clip of more than 8 bits is saved deep
  as PNG or HEIC.
- P27 [agent, PR-14] A frame showing a 10-bit HEVC or ProRes clip is saved deep whatever is on the
  tracks under it.
- P28 [owner 2026-11-12, PR-20] A graphic is a deep source: a frame showing one is saved deep as
  PNG or HEIC.
- P29 [owner 2026-11-13, PR-21] A frame showing a shape with a gradient is saved deep as PNG or
  HEIC.
- P30 [agent, PR-20] A deep source counts only when it is drawn on that frame, and then beside
  anything, over 8-bit video too. A graphic's error card counts; a frame of flat shapes, lines,
  arrows, text or captions stays 8-bit (PR-21).
- P31 [agent, HD-2] In an HLG project every PNG and HEIC is deep and labelled BT.2100 HLG, whatever
  its sources.
- P32 [agent, HD-14] In an HLG project a JPEG is the project's SDR version, 8-bit and labelled
  BT.709.

*For an agent*

- P33 [agent, roadmap-02-ten-phases] Save Frame has no tool of its own: `render_frame` is its
  mirror (X3) and writes through the same writer, so the same frame in the same format is the same
  bytes from either.

Held by neighbours and not restated: the wait of up to 30 s for masks and its sheet "Saved without
Remove Background" (`remove-background.md` P24), the wait for a cursor file and a clip drawn
without its cursor (`recorded-cursor.md` P25, P26), a broken graphic's error card
(`motion-graphics.md` P56), how a graphic is drawn in a deep frame (`motion-graphics.md` P55), and
what `render_frame` takes and answers (`agent-access.md` P46 to P51).

## Accepted limits
- L1 [owner 2026-10-11, PR-7] A reversed clip counts by its 10-bit backwards copy, so a frame of a
  project whose only video is a reversed 8-bit clip is saved 16-bit. The picture's content is still
  the 8-bit source's.
- L2 [measured, PR-14] The depth of a frame Frame Job does not read again follows the lowest track
  that has video, so a frame showing nothing deep is still saved deep when that track holds a
  10-bit HEVC or ProRes clip elsewhere on the timeline (`export/save-frame`).
- L3 [agent, PR-14] AV1 is left out of the deep-source rule: it did not decode on the Mac the rule
  was measured on, so the depth of a saved frame of a 10-bit AV1 clip is unmeasured.
- L4 [agent, #685] A frame read from an earlier clean frame (P12) is a 16-bit PNG even from an
  8-bit source, at those frames only.
- L5 [agent, #685] A clip whose in point is a leading picture, with no earlier clean frame inside
  the clip, is not fixed: that frame is read as before, the black canvas or P11's alert.
- L6 [measured, PR-20] A deep frame is a bigger file: a 1920 × 1080 title over 8-bit camera footage
  is 4,170,643 bytes as a 16-bit PNG against 1,743,875 at 8 bits.

## Not wanted
- N1 [agent, spec §7.3b] A timecode burn-in in Save Frame: it wants the picture, not a review
  deliverable. `render_frame` carries the option for an agent.
- N2 [agent, PR-4] A depth choice for the file, in the panel or as a `render_frame` argument: the
  depth follows the sources (kept through PR-9, PR-12, PR-14 and PR-20).

## Open
- Intent: no record says which job Save Frame is for or how it must feel. Best reading: a
  thumbnail for the video being published, taken in two steps, that looks exactly like the export.
  Is that right, and should it then offer the thumbnail sizes a site asks for?
- The line that names the saved file (the P8 and P34 lines): exactly how long it stays, and what
  happens when the masks sheet is also due, are not decided. `export/save-frame` says "When the
  save works, nothing else appears" until the fix edits it, and P18's "Save Frame says nothing"
  about a slate changes with it.
- `export/save-frame`'s table of alerts leaves out P11's alert and "Could not flatten the frame
  onto black for <path>.", which only the code holds. The page also leaves out L1 and L4.
- Spec §7.3b says Save Frame "wants the picture rather than a deliverable"; GR-4 calls it "a
  deliverable, like an export". Both give today's behaviour, graded and with no burn-in, and they
  would part on a new view switch or export option. Which is the rule?
- `app-file-history` says the panel "is not a sheet and the document stays editable while it is
  open"; today the panel is a sheet on the editor window, and only an agent can edit under it (P7).
- The nest rule (P16) is in two pages and the code only: road map 2's phase 9 records the two
  views of a project, not that Save Frame takes the nest's.
- Nobody was asked about PNG as the default with nothing remembered (P5), the 90 % quality (P20),
  the 120 seconds (P11), or the limits L2 to L5. For L3: Frame Job's own AV1 exports are 10-bit,
  and no record measures the rule again on a Mac that decodes AV1.
- Not in a repo document: a session note of 2026-09-06 says the owner asked for a review of
  missing features and Save Frame was one of the gaps that review found. No repo document says who
  asked for it; road map 2's ADR says only that phase 7 built it.
