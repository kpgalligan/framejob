# Reverse

Covers: Reverse
Decision records: spec §4.3b (the Timing section's Reverse rows), §5.2a (`source.reversed`), §5.6
(`cache/reversed/`), §6 (`set_reversed`), §7.8 (what an export waits for);
`designs/spec/11-decisions/foundations.md` ("Speed and pitch"), `deepening.md` (D4-6),
`deepening-6.md` (#726, #743 (f)), `deepening-7.md` (#841), `deepening-8.md` (#734),
`precision-2.md` (PR-7, PR-10), `grading-3.md` (GR-16), `grading-3b.md` (GR-22, GR-23),
`audio-3.md` (AU-94), `creator-jobs-4.md` (CJ-51), `speed-ramps-1b.md` (SR-12);
`designs/adr/roadmap-01-m1-m3.md`, `roadmap-07-deepening.md`, `precision-2.md`; issues #274 and
#873 (the owner's answers of 2026-12-30)

## Intent
A person, or an agent driving Frame Job, plays a clip of a video or audio file back to front,
picture and sound, without moving anything on the timeline (`speed/reverse`, spec §6). The one use
a record names is a boomerang: one file, forwards on one clip and backwards on the next
(`roadmap-01-m1-m3`). The rule the design is built around is that a reversed clip never silently
plays forwards: the Mac cannot play video backwards, so Frame Job renders a backwards copy, and
until it exists the clip shows a slate (spec §4.3b). Why Reverse is wanted by the person MAP.md
names, and how the wait for the copy must feel, are in no record; see Open.

## Promises
- P1 [agent, spec §6] Reverse plays a clip's file back to front, or forwards again. Nothing on the
  timeline moves: the clip keeps its start, its length and its in point.
- P2 [agent, spec §6] The in point counts in the direction the clip plays, so a reversed trimmed
  clip shows the other end of the file: an in point of 0 is the file's last frame. Slip picks
  another part.
- P3 [agent, spec §6] `set_reversed {clip, reversed}` names the direction and is not a toggle. On
  anything but a clip of a video or audio file it is an error.
- P4 [inferred] Text, shapes, graphics, adjustment clips, nests and freeze frames have no Reverse
  rows (a picture: `media-import.md` P20). A clip already playing the way asked changes nothing.
- P5 [agent, AU-94] A clip linked to its detached sound is refused: "clip 12 is linked to clip 13:
  Attach Audio before changing its speed or direction".
- P6 [agent, spec §4.3b] Reverse is a checkbox in the Clip tab's Timing section, above a "Reversed
  frames" readout (Rendered, Rendering…, Not rendered, Media missing) and a Render Reverse button.
- P7 [agent, roadmap-01-m1-m3] The backwards copy is rendered once per file and shared by every
  reversed clip of that file, so one file can play forwards on one clip and backwards on another.
- P8 [agent, spec §4.3b] Until its copy exists a reversed clip draws the missing-media slate, never
  forward frames. It is silent too, and nothing waits for it (spec §7.8; an export: `export.md`
  P36).
- P9 [agent, spec §4.3b] Ticking Reverse for a file with no copy starts the render behind a
  progress sheet with a Cancel, the Reversing sheet. A failed render leaves the clip reversed, on
  the slate, reading Not rendered, and so does a cancelled one until P32 is built.
- P32 [owner 2026-12-30, #873] Cancel on the Reversing sheet puts the clip back as it was, not
  reversed, "since that is what Cancel means everywhere else" (accepted as recommended). This
  changes a recorded decision: spec §4.3b and `speed/reverse` have a cancelled render leave the
  clip reversed, on the slate. (Not yet built.)
- P10 [agent, spec §4.3b] Nothing retries by itself. Render Reverse is live only while the readout
  says Not rendered, and is how a stopped or failed render is asked for again.
- P11 [inferred] The sheet reads "Rendering a reversed copy of “name”…" or "Rendering reversed
  copies of 3 files…". After Cancel it reads "Stopping…", then "Stopped. Clips that are still
  reversed show a slate until their frames are rendered — press Render Reverse in the Timing
  section of the Clip tab to try again."
- P12 [inferred] A failure reads "2 files could not be reversed. Those clips show a slate rather
  than play forwards.", with the first file and its reason. Files that finished are kept either
  way, and editing commands are unavailable while the sheet is up.
- P13 [inferred] Each press of Render Reverse renders one file. Unticking Reverse on every clip of
  a file and ticking it again also starts a render. Not reversed, the readout shows a dash.
- P14 [inferred] With several file clips selected, Timing shows only the Reverse rows and one tick
  is one undo step. Clips that disagree read `mixed`, showing the first clip's state, and a click
  sets them all. A linked clip among them is left out and named at the foot of the inspector.
- P15 [inferred] Across several clips the readout shows the state that needs attention first: Not
  rendered, then Rendering…, Media missing, Rendered.
- P16 [owner asked 2026-12-28, #734] `set_reversed` answers `reversed_copy`: `ready`, or `pending`
  with a `note` saying what the clip shows until then and what will make the copy. A project with
  no window renders nothing. (The slate named: `agent-access.md` P54, P45.)
- P17 [owner asked 2026-12-28, #734] A render asked for while another sheet is up starts when that
  sheet ends, not at the next edit.
- P18 [agent, spec §5.6] The copy lives in the package's `cache/reversed/` and travels with it. It
  is never needed to open a project: when it is gone it is rendered again. An untitled project's
  copy is temporary until the first save copies it in.
- P19 [agent, spec §5.6] A copy belongs to one file as it is, where it is. When the file changes or
  moves, or the clip is relinked, a new copy is rendered and the old one removed. A cancelled
  render never leaves a half-made copy that passes for a finished one.
- P20 [inferred] The copy stays when Reverse is unticked, so ticking it again renders nothing.
  (What New Project from Range does with the copies, CJ-51: `new-project-from-range.md` P20.)
- P21 [owner asked 2026-12-22, #726] An old copy that a waiting or running export still reads is
  removed only when that export ends, and not at all if the project uses it again meanwhile.
- P23 [owner 2026-10-11, PR-7] The backwards copy is 10-bit and carries the source's colour labels.
- P31 [owner 2026-12-30, PR-7, #274] The backwards copy keeps the source's exact size, at L3's
  cost, for now: it is looked at again when #274 measures that cost on camera footage (accepted
  as recommended).
- P24 [measured, PR-7] An even-sized source's copy is HEVC Main 10, and one with an odd width or
  height is ProRes 422, since HEVC returned 1919 × 1079 as 1918 × 1078. An HLG source's copy kept
  its HLG labels and rendered within 0.078 of an 8-bit level of its forward twin.
- P25 [agent, GR-16] A reversed clip is converted as its forward twin is: Camera Log, HDR and the
  file's range follow the media, whatever labels the copy keeps (GR-22, GR-23).
- P26 [measured, PR-10] The copy of an odd-sized full-range file renders within 1 level of the
  forward clip (it was 27 levels off).
- P27 [agent, D4-6] On the timeline a reversed clip's filmstrip and waveform are drawn mirrored,
  so they show what plays.
- P28 [inferred] Reverse combines with Speed, Fit to, the rate stretch and speed ramps: a ramp
  counts in the direction the clip plays. A reversed ramped clip's sound is made from the copy
  (SR-12).
- P29 [agent, #841] With a nest open, Save Frame, `render_frame` and a colour pick draw a reversed
  clip reversed, as the canvas does.
- P30 [inferred] Generate Captions skips a reversed clip, since its words would come out backwards.
  The commands that refuse one hold that line themselves (`auto-zoom.md` N2,
  `synchronize-audio.md` P8, `speed-up-typing.md` P15, `shortcut-overlays.md` P27,
  `recorded-cursor.md` P41).

## Accepted limits
- L1 [owner 2026-10-11, PR-7] An 8-bit source's copy is 10-bit too, so a project whose only video
  is a reversed 8-bit clip renders 16-bit frames.
- L2 [owner 2026-10-14, #280] The HEVC copy moves a log clip's toe up 3 codes (S-Log3 95 → 98,
  Apple Log 196 → 199; about 7 levels after the curve), every other sample within 2.
- L3 [measured, PR-7] An odd-sized source's ProRes 422 copy is several times larger: 6.0× on a
  2 s synthetic 1919 × 1079 file, 5–8× by the codec's own rates. PR-7 takes that cost for the
  exact size; camera footage is unmeasured (#274).
- L4 [agent, D4-6] A whole-file reversed clip's waveform has one blank column at its head. Fixing
  it was declined, because a proof walks the present numbers tick for tick.
- L5 [agent, #743] A package that moves renders the copies of its own files again, as opening a
  moved package always did.
- L6 [inferred] The copy keeps no alpha channel: a reversed ProRes 4444 clip loses its
  transparency.

## Not wanted
- N1 [agent, spec §6] An in point that stays in the file's forward time, so reversing keeps the
  same frames: it would put two conventions into every trim and split.
- N2 [agent, spec §4.3b] Forward frames while the copy is missing: a clip that silently played the
  wrong way was the whole defect the pre-render fixes.
- N3 [agent, spec §4.3b] A stopped render that starts itself again: a render the person stopped
  must not restart on the next keystroke.
- N4 [agent, spec §5.6] The copy kept outside the package, where ffmpeg rewraps go: it can be made
  again from media that is still there, and inside the package a handed-over project arrives ready.
- N5 [measured, PR-7] A higher rate or another codec to hold a log toe within ±1: twice the rate
  left 1–3 codes at twice the file, four times left 1–2, 4:2:2 HEVC was no better and ProRes 422
  HQ cost 32×.
- N6 [agent, AU-94] Reversing both halves of a linked pair together: it would be a second
  implementation of every rate op. Attach Audio, reverse, then Detach Audio is the way.

## Open
- Intent: no record says who reverses a clip or why, beyond the boomerang. Best reading: an
  occasional effect on a short clip, where the wait for the copy is tolerable because it happens
  once. Is that right, and is a sheet that blocks editing during the render what the owner wants?
- The alpha loss (L6) is stated only on `speed/reverse`; no record shows it was seen and accepted.
  Should a reversed clip with transparency keep it?
- #840: a file with no colour labels comes back shifted when reversed (green 0, 218, 0 against
  54, 219, 0). PR-7 promises the source's labels are carried and says nothing of a file with none.
- `docs/manual-checks.md` SE-1 already expects what the P32 line decides; spec §4.3b, the sheet's
  "Stopped." sentence (the P11 line) and `speed/reverse` change with #873's fix. Not asked: what
  Cancel puts back when the render was started by Render Reverse on a clip already reversed, or
  when one tick reversed several clips and some copies had finished.
- #711: the Reversing sheet's hint says "AVFoundation cannot play a clip backwards"; the page says
  "The Mac's playback can't run video backwards". No brief line fixes the sheet's wording.
- The sheet's sentences, the readout's order across several clips and the `mixed` rule (P11 to
  P15) rest on the page alone, with no decision record.
- A project with no window never renders a copy (CJ-51, #734), so an agent working without a
  window can only export a reversed clip as a slate. Nobody was asked whether that is a gap (X3).
- PR-7's figures are from synthetic fixtures. PRC-3, a real HDR or log clip looking like its
  forward twin, is the owner's check, and no record says it has been run. #716 (Reverse's read at
  an open-GOP leading picture) is unverified.
