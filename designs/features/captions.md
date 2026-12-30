# Captions

Covers: Generate Captions and subtitles; Cloud transcription with AssemblyAI; Word captions
Decision records: `designs/spec/11-decisions/`: `cloud-captions.md` (R6-1..R6-24),
`word-captions.md` (W-1..W-17), `speed-ramps-3.md` (SR-27), `cut-by-transcript.md` (TR-1, TR-8),
`assistant.md` (AI-7), `creator-jobs.md` (CJ-3), `creator-jobs-9b.md` (TX-35), `creator-jobs-11.md`
(VR-40, VR-45), `deepening-7.md` (#733, #832), `deepening-8.md` (#766, #784, #785, #791);
`designs/adr/`: `roadmap-06-cloud-captions.md`,
`roadmap-08-word-captions.md`

## Intent
Someone who records speech and publishes it turns the words in their clips into captions with one
command: two-line subtitles, or the large captions of shorts and reels where each word is lit as it
is said, from this Mac's engine (free, nothing uploaded) or AssemblyAI's on the person's own key
(both ADRs' "Context"). What it must feel like is not recorded; Open has the question.

## Promises
- P1 [agent, R6-1] Every caption is an ordinary text clip, whichever engine and style made it: on a
  new track at the front, placed in one undo step, burned into the preview, a rendered frame and
  every export. Engine and style are a pop-up and an argument of one command, never a second (W-1).
- P2 [agent, R6-2] On this Mac is the default for the sheet's first open and for every `transcribe`
  call naming no engine. A tool never reads what the sheet remembers and never downloads a speech
  model (W-8). Audio leaves the Mac only when AssemblyAI is named, after the sheet has stated the
  files, duration, destination, rate, estimate and deletion; never in the background or at import.
- P3 [agent, R6-3] Each media file is uploaded once and billed whole, whatever part the clips use.
  Its words are kept verbatim in the package, so a re-cut, restyle or re-run costs nothing; only a
  changed file, another language, Speakers or Vocabulary, or Transcribe again uploads again (R6-15).
- P4 [agent, R6-4] Frame Job deletes the transcript at AssemblyAI in the same run, records whether
  that worked and retries a failure at the start of the next keyed run. A file whose delete is
  unconfirmed is held: not uploaded again, its kept transcript still served (R6-11). Where no retry
  is possible the report sends the person to their AssemblyAI dashboard.
- P5 [owner 2026-10-01, R6-24] A transcript the person's key cannot delete holds its file for ever.
  Accepted: such an id comes only from a hand-edited or imported cache file.
- P6 [owner 2026-11-01, CJ-3] Cloud captions need the person's own AssemblyAI key. Without it every
  control that would send is disabled with a tooltip naming the key, and every tool call that would
  send refuses in that sentence. A transcript already made stays usable with no key (R6-16).
- P7 [agent, R6-12] No tool reads or writes the key or the region, and the key is never a tool or
  launch argument, a default, part of the package or a log line (R6-5). The built-in Assistant
  cannot run cloud transcription at all; an MCP caller can (AI-7).
- P8 [measured, W-8] On this Mac there is no length ceiling and no permission prompt: spike W0 got
  99.81 % of a 613 s file back in one pass, and no grant was asked for.
- P9 [owner 2026-09-22, W-7] A word-caption page is filled to the width its text measures when
  drawn, not to a word count, on one row, wrapping only when unavoidable. Confirmed 2026-09-28
  (W-11): Karaoke alone pages to two lines, four bundled faces, an over-wide word shrinks to 80 %.
- P10 [owner 2026-09-22, W-10] A style is chosen at generation. Restyling means generating again
  with Replace, which swaps the earlier caption tracks in the same undo step; no inspector section
  sets a word style. `set_text` is the agent's door, with no promise that the page still fits.
- P11 [owner 2026-10-05, W-15] The three looks are off until ticked, each remembered by a click; a
  box that does not apply to the style is greyed, not hidden, and keeps its tick. `transcribe`
  refuses by name a look set `true` that would show nothing and always accepts `false`. Accepted
  (W-13): a word fills in at most 0.6 s, and on generated captions the dim is a page's fading tail.
- P12 [agent, W-3] A text edit that keeps a page's word count keeps every word's timing; one that
  changes it drops the timing and the page draws plainly, "Not timed" (W-2). Trim, split and drag
  keep each word on its speech: times are rebased, never rescaled.
- P13 [agent, VR-45] Re-lay Captions for This Canvas re-pages word-caption tracks from the words
  they hold, transcribing nothing and keeping typed corrections. It reads only tracks named Captions
  or Captions N; one it does not recognise is kept as placed, with the reason (VR-40).
- P14 [owner 2026-09-30, R6-22] With Speakers on, each speaker's Subtitles cues take their own
  colour (white, yellow, cyan, green, then round again), with no label and no setting. Word styles
  keep their colours; there a speaker change only starts a new page.
- P15 [owner 2026-10-25, SR-27] A speed or ramp edit of a clip with sound re-times the caption
  clips over it in the same undo step, for a person and an agent alike.
- P16 [owner 2026-09-30, TR-1] Fillers (um, uh and the rest of TR-8's list) never show in a caption:
  one made from a transcript that holds them is identical to one made without.
- P17 [agent, #832] The sheet follows an edit an agent makes under it, and a run's
  captions are fitted to the timeline as it is when the run ends, nothing uploaded or paid twice.
  `transcribe` places nothing on a project that changed under it (#733).
- P18 [agent, TX-35] Whole timeline, In/out range and a `transcribe` naming no clips read only
  clips that can be heard; Selected clips and named clips read every clip, muted or not.
- P19 [owner asked 2026-12-28, #766] When an AssemblyAI run's captions have no room in the project,
  nothing is placed and `transcribe`'s error adds what was billed, that the same call is not billed
  again when every transcript was kept, and any delete still owed. The sheet's card adds the run's
  report lines there, and no bill.
- P20 [owner asked 2026-12-28, #791] Captions made with a nest open are tried on the whole project before anything is
  placed, so its 4,096 clips and 64 tracks are answered on the card or in `transcribe`'s error,
  never in an alert after the edit.
- P21 [agent, #784] A request AssemblyAI does not answer says "AssemblyAI did not answer in time.",
  in a run and at Settings' Verify, and is retried or recovered as before. "AssemblyAI did not
  finish the transcript in the time allowed." is only the wait for a transcript (R6-18).
- P22 [agent, #785] A Remove of the key that fails says "The API key could not be removed: …" and
  the saved key stays; "could not be saved" is a failed Save only.

## Not wanted
- N1 [owner 2026-10-05, W-10] Restyling a placed track in place: regenerating is not slow for them.
- N2 [owner 2026-09-30, #95] Uploading only the part a clip plays: every re-cut would bill again.
- N4 [owner 2026-09-30, R6-22] AssemblyAI's "A"/"B" label on a cue: it would read as a bug, so
  colour only.
- N5 [agent, W-9] Keyword emphasis or emoji chosen by a language model: a word is styled by its
  time, never its meaning. The assistant restyles only when a person asks it to (AI-6).
- N6 [agent, W-1] One clip per word, or a caption source kind of its own: no row in two styles, the
  4,096-clip ceiling after about 25 minutes of speech, a blink between clips.
- N7 [agent, R6-2] Transcription in the background or at import: it costs money and needs consent.
- N8 [measured, R6-5] The key in the Keychain on an ad-hoc signed build: spike C0 found the next
  build blocked on a modal and unable to delete the item. A signed build's Keychain is #126.

## Deferred
- D1 [owner 2026-09-21, R6-5] A relay paying AssemblyAI with a key of Frame Job's (C2): it must
  know who is calling, and people bring their own key. Waits on an integrated AI offering (#125).
- D2 [owner 2026-09-30, #192] Real speaker names on captions, with a way to say who "A" is: iced,
  "May do it. May not."
- D3 [owner 2026-12-29, #847] Captions drawn by a graphic module, to be built again. The
  owner's decisions of 2026-11-21/22 stand, from session notes only: captions stay text clips,
  the built-in styles stay the default, the style lives on the track, and three looks are bundled
  (Marker, Bounce, Speakers).

## Open
- Intent: is this the feel? One pass from speech to captions good enough to post, with nothing
  uploaded unless the person chose it and saw the price first.
- R6-5's note (2026-09-30) says no relay is planned. A session note of 2026-11-13/14, in no repo
  document, has the owner raising prepaid credits through a gateway, then putting it on hold.
- The ADR for road map 8 says "no re-page command" under W-10; VR-45 has since added Re-lay
  Captions, and `restyle-captions.mdx` sends a person there. VR-40 says W-10 stands.
- On a page, no decision record found: Replace offered only with a word style; an on-device clip
  stopped after four times its audio's length; captions never reusing the Transcript tab's words.
- Never decided: the per-engine lead on word captions (+270 ms on this Mac, −60 ms AssemblyAI),
  "starting points for a person to adjust by eye"; whether a 404 on delete means deleted (R6-24).
- #832 and #733 are recorded "Asked for by the owner" (2026-12-28, 2026-12-25): the ask is the
  owner's, the behaviour chosen is not attributed, so P17 is tagged `agent`. Owner to confirm.
- R6-11, R6-18 and R6-21 are recorded as "accepted" without saying who accepted them.
- Captions drawn by a graphic module (road map "caption-graphics", built 2026-11-22) were on a
  branch that was never pushed and no longer exists; issues #632–#641 described that lost build and are closed.
  The owner wants it built again (D3, #847). The new design says up front how each text tool behaves on
  a styled caption (the Text sections, typing on the canvas, rescale, actions, Make Vertical, the
  retime after a speed change), by principle X4.
