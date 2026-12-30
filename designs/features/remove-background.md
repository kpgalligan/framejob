# Remove Background

Covers: Remove Background
Decision records: `designs/spec/11-decisions/creator-jobs-3.md` (CO-1..CO-9), `creator-jobs-3b.md`
(CO-10..CO-15, CO-20, CO-21, CO-23), `creator-jobs-4.md` (CO-24..CO-29), `creator-jobs-4b.md`
(CO-22, CO-30..CO-32), `creator-jobs-5.md` (CO-40..CO-43, CO-100..CO-104), `creator-jobs-12.md`
(CO-105..CO-109), `creator-jobs-14.md` (CO-44..CO-46), `creator-jobs-13.md` (#438),
`chrome-inspector-keys-2.md` (#540), `deepening-6.md` (#726), `deepening-7.md` (#831),
`deepening-8.md` (#772); the open road map `designs/creator-jobs.md` (CO0 to CO4 and CO10, and
"The owner's answers (2026-11-01)", Batch 6); `designs/adr/effects-survey.md` (E9, D5)

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) records themselves
talking, on a camera beside a screen recording or alone, and wants the room behind them gone
without a green screen. The road map's first users are "people who record themselves talking:
talking-head YouTube and screen tutorials" (`designs/creator-jobs.md`, "What it delivers first"),
and the survey's pitch is one tick: "The creator ticks Remove Background on a camera clip"
(`designs/creator-survey.md`, bet 6, which calls it mostly catch-up with other recorders). The
owner deferred it as E9 on 2026-09-15 and took it back with "Add all: 1-6" on 2026-11-01. The
masks are "the result the person is waiting to see" (CO1's question). How good the edge must be,
and how it must feel, are not recorded; see Open.

## Promises
- P1 [agent, CO-1] Remove Background keeps the person in a clip and makes the rest transparent,
  from person masks Apple's Vision makes on the Mac. No green screen, no key, no upload, and no
  model shipped or downloaded: it is never greyed for a missing key (CJ-3), so X5 and X7 never ask.
- P2 [agent, CO-2] The cutout is the clip's own property, so it follows a trim, split, slip, speed
  change, ramp, reverse, freeze and nest, and the outline never slides off the person. A project
  with no cutout saves and draws exactly as it did before (CO-23).
- P3 [agent, CO-20] It goes on a clip of a video file that has a picture and on a freeze frame of
  one. A text, shape, graphic or adjustment clip is refused "clip N is a text clip and cannot take
  a cutout" (by its kind) and a nest "clip N shows a nest and cannot take a cutout"; Paste and
  Paste Attributes meet the same refusals.
- P4 [owner 2026-11-01, CO-102] An image clip can be cut out too (taken as recommended: pictures
  in the road map, built last).
- P5 [agent, CO-100] Only an image clip has a Subject choice: Person, the default, or Foreground,
  every foreground subject Vision finds. Foreground on a video or freeze clip is refused "clip N
  is a media clip and cannot take a foreground cutout: only an image clip can". A picture gets one
  mask, made from the picture as it is drawn, the right way up (CO-105).
- P6 [agent, CO-20] The defaults are Background Remove, Edge 0 (−1 to 1) and Feather 0 % (0 to
  100 %). A value outside is refused: "video.cutout.edge must be between -1 and 1, not 2".
  Background Keep draws the clip whole and still knows where the subject is, which Text Behind
  Subject uses; the masks are made either way.
- P7 [agent, CO-40] Raising Edge never removes anything a lower value kept. With Feather 0 the
  outline sits where the mask is 7/8, 3/4, half, 1/4 and 1/8 sure at Edge −1, −0.5, 0, 0.5 and 1,
  so ±1 moves it about three eighths of the band where the mask fades.
- P8 [owner 2026-12-27, CO-44] A video's mask is first fitted to the edges in the picture itself
  (a guided filter read from the picture's brightness), and Edge and Feather then work on that.
- P9 [agent, CO-44] The fit is for video only: a picture's one mask is drawn as it is. It reads the
  picture before the clip's own grade, so a look never moves an outline.
- P10 [owner 2026-12-27, CO-45] A video larger than 1920 px on its long side is read at 1920 to
  make its masks. Masks stored before this were made again, which the owner accepted.
- P11 [owner 2026-11-01, CO-15] The masks start at once when a clip is cut out; the person never
  starts them, and nothing waits out the background-render delay (taken as recommended).
- P12 [agent, CO-22] Masks are made only for the frames a cut-out clip plays, again after every
  edit, at the open and when a reverse lands, never during a live drag. They are kept per media in
  the project's cache, and a frame that has been analysed is never analysed again.
- P13 [owner 2026-11-01, CO-22] Until a frame has its mask the preview draws the clip whole, never
  blank, and the Status says so (taken as recommended).
- P14 [agent, CO-22] A paused frame redraws cut by itself when its mask lands; no play is needed.
- P15 [measured, CO-12] Making masks never pauses or slows playback: 600 of 600 frames composed
  with a masks job running, so there is no "paused while playing" state.
- P16 [measured, CO-11] Masks are made for every frame, faster than the video plays: 1.23× realtime
  at 1080p30 when the rate was fixed, 1.67× on an M6 since (CO-43).
- P17 [agent, CO-5] A clip in which no frame holds a person (at least 0.5 % of a mask above half)
  draws whole and reads "No person found". Once any frame it plays holds one, every frame honours
  its mask, so a person who walks out leaves the clip empty there.
- P18 [agent, CO-30] The Background section sits right after Chroma Key, shut, and shows only when
  every selected clip can be cut out. Ticking gives the defaults to the clips without a cutout and
  keeps the others' values; unticking, or Reset, removes it from all. Background, Edge and Feather
  stay greyed until every selected clip is cut out. There is no Quality row.
- P19 [agent, CO-30] Status reads Off, No picture to analyze, Analyzing N % (never above 99), Ready,
  No person found, No subject found (a Foreground picture, CO-108), "Failed:" and why, or — for
  several clips. A shut section's header follows it (#438). Analyze Now is live only while a clip
  is analysing or failed; it asks again and retries a failed run.
- P20 [agent, CO-30] Clip ▸ Remove Background turns every target off when all are cut out, else
  turns on the ones that are not; it shows a check, a dash or nothing, and is one undo step,
  "Remove Background". Its targets are the selected clips that can be cut out and whose picture
  is on (#772); the inspector's section still shows for a clip whose picture is off.
- P21 [agent, CO-20] Inside an action Edge and Feather animate to the action's end and Background
  switches there. The cutout itself and its Subject are the clip's own: an end naming them is
  refused ("video.cutout cannot be keyed off at an action's end; set_video {cutout: null} removes
  it"), and ticking the box never sends the cutout's presence to a first-frame cut (#540).
- P22 [agent, CO-22] An export waits for every mask its range draws, with no time limit, reading
  "Preparing", and can be cancelled; a GIF and an APNG wait too. A mask that cannot be made fails
  it: "Clip N's person masks could not be made: <why>." ("foreground masks" for such a picture).
- P23 [inferred] A failed export writes no file, and a sound-only export does not wait for masks.
- P24 [agent, CO-6] File ▸ Save Frame… and `render_frame` wait up to 30 s, then draw the clip
  whole and say so: a sheet "Saved without Remove Background", and "Clip N is drawn uncut: its
  person masks were not ready within 30 s." The eyedropper, the look gallery and thumbnails never
  wait.
- P25 [agent, CO-28] The preview, `render_frame` and every export draw the same cutout, the same in
  SDR, HLG and linear-light projects (CO-7). A shadow and a reflection follow the cut outline
  (CO-8). Add Blurred Background's copy drops the cutout (CO-20).
- P26 [agent, CO-31] An agent turns it on with `set_video {cutout: {}}`. `analyze_cutout` mirrors
  Status and Analyze Now in the open timeline or nest: it waits up to `wait` seconds (0 to 60, 0
  by default) and running out of time is an answer, never a refusal. It refuses "wait must be from
  0 to 60 seconds." and a named clip with no cutout, "Clip N has no Remove Background; set_video
  {cutout: {}} turns it on." Its `centroid`, the subject's mean centre, is shown nowhere in the
  app (X3's one-way case).
- P27 [owner asked 2026-12-25, #831] Masks go on being made and added to after the project has
  been saved; a save no longer leaves the mask files read-only.
- P28 [agent, CO-81] The recorder's "Remove the camera's background when it lands" (off by default)
  runs this on the camera's clips as its own undo step, "Remove Background"; the Screen recording
  brief holds its rules.

## Accepted limits
- L1 [measured, CO-4] The masks take about 62 MB for a minute of 1080p video, stored losslessly, so
  an hour of camera is a few gigabytes in the package. Measured as a risk with no rule; #432.
- L2 [measured, CO-43] Where the person and the background are alike (a dark shirt on a dark wall)
  the outline is less exact: the grey guide scored 0.0613 there against 0.0546 overall. All of it
  was measured on one person, one shoot and one camera.
- L3 [measured, CO-44] The edge fit costs preview time: composing a frame took 4.1 ms against 2.9
  on a 1080p clip and 5.9 against 5.1 at 4K, with no frame lost.
- L4 [measured, #124] Person segmentation misses backlit figures, people seen from behind and small
  figures (the E9 spike).
- L5 [agent, #726] A cut-out clip whose media is relinked while an export waits has its masks made
  again, and an edit during that write can take them away.

## Not wanted
- N1 [owner 2026-11-01, CO-30] A keyboard shortcut for Clip ▸ Remove Background (taken as
  recommended: the key table is crowded and the checkbox is one click).
- N2 [owner 2026-11-01, CO-41] Best quality as the default on a short clip, or picked by a clip's
  length: were Best ever made, Standard is on every clip and Best only where chosen per clip.
- N3 [measured, CO-43] A Best quality today: Vision's accurate masks scored only 7.3 % better at
  the edge where the rule asks 15 %, at 0.53× realtime. So `best` is refused, "video.cutout.quality
  must be standard: Best masks are not made yet".
- N4 [agent, CO-1] A GPL-3.0 or AGPL matting model (Robust Video Matting, Concat's): Frame Job is
  Apache-2.0 and cannot ship one.
- N5 [measured, #124] Vision's fast setting, which carries state between frames, and Foreground on
  video, which flickers (up to 57 % of pixels flip between masks 0.1 s apart); CO-1 adopts both.
- N6 [agent, CO-2] The mask on a matte track: it has no link to the camera clip, so a trim, split,
  slip or speed change would slide the outline off the person.
- N7 [measured, CO-3] The masks stored as a video track: decoded HEVC masks matched Vision's at a
  mean 0.9829 where the rule asked 0.995, so the lossless per-media pack was kept.
- N8 [agent, CO-6] An "Analyzing" sheet over the window: the person keeps editing and the
  Background section says what is happening.

## Deferred
- D1 [agent, CO-1] A matting model, shipped or downloaded: allowed, not built, and filed as a
  candidate only if the person's look at real edges (JOB-60) asks for it.
- D2 [agent, CO-43] Judging the mask rate on moving hands: it stays every frame until the owner's
  keyed sample has a gesturing segment (#439).

## Open
- Intent: how good the edge has to be and how the feature must feel are in no record. Best
  reading: a talking-head or screencast creator ticks one box and the room is gone on hair,
  glasses and hands, with nothing to wait for or tune. Is that right?
- No record says a person has run JOB-60 (edges on hair, hands, glasses), JOB-61 (smooth
  playback), JOB-62 (a paused frame redraws) or JOB-66 (a portrait photo's hair). The line on what
  backlit and small figures do rests on a spike nobody accepted in words.
- The numbers a person meets were agents' defaults nobody was asked about: Edge 0 and Feather 0,
  their quick picks, the 0.5 % "person found" threshold, the 30 s wait of Save Frame and
  `render_frame`, and `analyze_cutout`'s 60 s.
- A person who walks out of shot leaves an empty picture, not the whole frame (CO-5). Is that what
  the owner wants, or should those frames draw whole?
- Mask size: is a few gigabytes for an hour of camera acceptable, and if not, may a smaller store
  lose a little at the edge (#432)?
- Speed when Frame Job is not the front app is promised nowhere; #838 measured about 0.8× realtime
  there against the line on 1.23×.
- `effects/remove-background` says the section's Reset is hidden while an action is selected;
  CO-30 (b) says Reset writes the clip itself and shows ⊘ inside an action. Which is the rule?
- #124 is still open as a candidate although CO-1 built it; its shape (10 masks a second, PNG
  files, Feather alone) is superseded by CO-4, CO-11 and CO-20.
- MAP boundaries: `get_media_analysis {kind: masks}` and the mask store sit under On-device media
  analysis, the recorder's box under Screen recording, and Background Keep exists for Text Behind
  Subject. This brief points at them and holds none of their rules.
