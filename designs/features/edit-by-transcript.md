# Edit by transcript

Covers: Edit by transcript
Decision records: spec §11 `creator-jobs-2.md` (TX-10..TX-14), `creator-jobs-5.md` (TX-15..TX-19),
`creator-jobs-3.md` (TX-20..TX-23), `creator-jobs-3b.md` (TX-24..TX-27), `creator-jobs-4.md`
(TX-30..TX-33), `creator-jobs-6.md` (TX-34), `creator-jobs-9b.md` (TX-36), `creator-jobs-13.md`
(TX-37..TX-39), `creator-jobs-14.md` (TX-43..TX-48), `creator-jobs.md` (CJ-2, CJ-5, TX-70),
`cut-by-transcript.md` (TR-5, TR-11..TR-14), `deepening-5.md` (#521), `deepening-8.md` (#783,
#787); the open road map `designs/creator-jobs.md` (TX1 to TX3b, CP1, "Questions asked at phase
time"); `designs/adr/cut-by-transcript.md` for `get_transcript`. TX has no ADR: its road map is
open.

## Intent
Someone who records themselves talking reads the whole timeline as text in the inspector, gets to
a moment by what was said, and cuts by deleting words or shortening a pause, with the timeline
shading exactly what will go before they press ⌫ (`captions/delete-words`; the survey's bet 1,
"Everyone who records themselves talking", which the owner added on 2026-11-01 with "Add all: 1-6",
CJ-2). That is the person MAP.md says Frame Job is for (the owner, 2026-12-29): someone who
publishes video, is not an editor, and wants the tool to do the editing work. It costs nothing per
minute and needs no key (TX-14), and an agent reads the same words and makes the same cuts. What
it must feel like has no owner statement, and the owner's own trial of it (CP1) is still owed; see
Open.

## Promises
The tab and its words
- P1 [owner 2026-11-01, TX-20] The Transcript is a fifth inspector tab, and View ▸ Transcript
  (⌃⌘T) shows it.
- P52 [agent, TX-20] The tabs read Clip, Media, Document, Transcript, Assistant.
- P2 [inferred] View ▸ Transcript opens a hidden inspector and gives the text the keyboard, and is
  not a toggle. A click on the tab's title shows the tab without giving the text the keyboard.
- P3 [owner 2026-11-01, TX-20] A click on a clip while the Transcript shows leaves it showing and
  scrolls the text to the clip.
- P53 [agent, TX-20] That scroll puts the clip's first word at the top; the playhead does not move.
- P4 [agent, TX-10] The tab lists every word that would be heard if the open timeline played (the
  open nest when one is open), nested clips included, in timeline order, through trims, speed and
  ramps. A muted, soloed-out or silenced clip's words are left out.
- P5 [agent, TX-36] A clip that can give no words is listed above the text by its timeline name,
  its id beside it, with the reason: "“Interview.mov” (clip 12) — its audio is switched off". Three
  are listed, then "…and N more clips with no words." (TX-24).
- P6 [owner 2026-11-01, TX-10] When two clips carry the same speech, both stay in the text and a
  note names the pair. Nothing is hidden.
- P54 [agent, TX-10] The note reads "… carry the same speech. Mute one, or switch its audio off,
  to read it once."
- P7 [agent, TX-10] That note is for clips of different files that overlap for at least 5 s, when
  at least 60% of the words of the side with fewer words also appear in the other, in order.
- P8 [agent, TR-11] A file's words are its AssemblyAI transcript when it has one, else a reading
  on this Mac. The tab and both tools never make a network request and need no key (TX-14): its
  twist on X5 and X7 is that the cloud is never reached at all.
- P9 [owner 2026-11-01, TX-12] Files are read only while the tab shows or a tool asks for words,
  never at import.
- P10 [owner 2026-11-01, TX-12] Each file is read whole (accepted as recommended).
- P55 [agent, TX-12] A file is read once and kept per file and language in the package's cache. A
  trim, another clip of the file or a speed change reads nothing again.
- P11 [measured, TX-12] A reading takes about 0.68 s per minute of speech on an M2 Max (3,600 s in
  40.8 s), and playback composed 300 of 300 frames while one ran.
- P12 [agent, TX-22] Files are read one at a time, the one under the playhead first, and each
  file's words appear when it is done. Leaving the tab stops the reading; a file that failed is
  named ("“name” could not be transcribed: …", #787) and tried again when the tab is next shown.
- P13 [agent, TX-25] Words from (All tracks, or one track) and Language (Automatic, or an installed
  language) belong to the window and are never saved. A chosen track that goes away falls back to
  All tracks, and an AssemblyAI transcript is shown whichever language is chosen.
- P14 [agent, TX-26] Stop ends only the tab's own reading, never one an agent is waiting on. The
  bar reads "Stopped. N file(s) not read on this Mac." with Read, and stays stopped through edits
  and choices until Read or the tab's next show.
- P15 [agent, TX-22] With no speech model the tab says: "This Mac has no speech model installed.
  Choose File ▸ Generate Captions…, pick a language and press Download."
- P16 [agent, TX-22] A paragraph breaks at a change of track or speaker, at 1.5 s or more between
  two clips' words on one track, and at a pause of 1.5 s or more inside a clip. Each is led by its
  timecode in the project's Timecode style.

Following and moving
- P17 [agent, TX-22] The word being spoken is lit, through the pause after it. While playing, the
  text scrolls to keep it in sight unless the person scrolled within the last 3 s.
- P18 [owner asked 2026-11-06, TX-22] A press or a drag in the text counts as the person's own
  scroll, so dragging to select words while Loop plays never scrolls the text.
- P19 [agent, TX-22] A click on a word moves the playhead to the nearest frame to its start, and
  playback goes on if it was playing; the word clicked is the word lit (#783). A click on a
  timecode moves the playhead to the paragraph's start.
- P20 [agent, TX-21] With the text active, ← and → select the previous or next word and ↑ and ↓ the
  nearest word on the line above or below, each moving the playhead; ⇧ extends without moving it;
  ⌘A selects every word; ⎋ clears. Every other key works as on the timeline (Space, J, K, L, I,
  O, M).
- P21 [agent, TX-22] An edit updates the text at once, or on release after a drag, and the word at
  the top stays where it was. A change of the inspector's width keeps it too (TX-37 (d), #593).

Deleting words
- P22 [owner 2026-11-01, TX-31] Whatever is selected in the text becomes the timeline's in/out
  range, replacing any range, so the timeline shades what will go and Loop plays it.
- P23 [agent, TX-31] ⎋ clears the range only while it is still the one the selection set; a range
  set since with I, O or by an agent is left alone.
- P24 [owner 2026-11-01, TX-31] ⌫ in the transcript closes the gap, as deleting text does; on the
  timeline it lifts and leaves a gap.
- P25 [agent, TX-31] With words selected and the text active, ⌫, ⌦, Edit ▸ Delete and Edit ▸ Ripple
  Delete make one cut through every unlocked track, as one undo step named "Delete Words". The
  range clears and the playhead lands where the cut was.
- P26 [agent, TX-30] A word cut runs from where the first deleted word starts to where the next
  kept word starts, at most 1 s past the last deleted word's end, and never into a clip not read
  yet. Both ends land on whole frames and never pass the start of a word that stays.
- P27 [agent, TX-30] Deleting words one at a time and deleting them together make the same
  timeline, except across a pause of more than 1 s.
- P28 [owner 2026-11-02, TX-15] A word read on this Mac starts where its sound begins, not where
  the recogniser put it, which is often well inside the pause before.
- P29 [agent, TX-15] The start moves to the voice model's first speech, then to the first hundredth
  of a second at −40 dBFS or more and 12 dB over the pause's own noise, looked for from about 0.1 s
  before that speech; never earlier than the recogniser's start. AssemblyAI words and every word's
  end are left as transcribed (TX-19).
- P30 [measured, TX-30] With starts moved, on the synthetic 20-boundary fixture: no kept word's
  onset clipped, starts 0.0 to 9.9 ms early, and no cut edge inside the phrase before.
- P31 [agent, TX-18] Until the voice model has heard a file, its starts are the recogniser's. The
  tab moves them when it has, keeping the selection, and a tool's answer says: "The word starts of
  “<name>” are where this Mac's recognizer put them, often early: it has no voice cache yet. Call
  again once it has."
- P32 [agent, TX-32] A selection widens over any shown word the cut would cut into, such as a word
  on another track that runs into it, so what is highlighted is what the cut takes.
- P33 [agent, TX-11] A word that cannot be cut is shown faint with its reason as a tooltip, the
  first that applies: "Inside nest <name>: open it (⌘↓) to cut its words.", the overlap sentence
  (for a word inside an overlap or up to the overlap's own length either side), then "Track <name>
  is locked: a cut would leave these words in place and move everything after them." A ramped
  clip's words can be cut.
- P34 [owner 2026-11-06, #521] The overlap reason names an overlap, not a transition, since it
  shows with a transition there or not.
- P56 [agent, #521] The overlap reason reads "Near an overlap between two clips: a cut here would
  leave one clip's tail under the other."
- P35 [agent, TX-32] The tab refuses before anything is cut: it beeps, keeps the selection and
  shows the reason at the inspector's foot. In order: a faint word's own reason; "Track <name> is
  locked and has words in this cut: unlock it to cut here." (even a track Words from hides); "This
  cut would make <N> clips; a project holds at most 4096. Lock a track that needs no cut, such as
  a music bed, or cut less."
- P36 [agent, TX-32] A locked track with no words in the cut stays whole and does not move (its
  twist on X14: a locked track's words inside the cut refuse the whole cut).

Shortening a pause
- P37 [owner 2026-11-01, TX-34] A long pause is one of more than 1.0 s, and shortening it keeps
  0.2 s at each end.
- P38 [agent, TX-34] A pause between two words of one clip shows in grey after the word before it,
  as its length in timeline time ("[2.4 s]"), measured by the voice model. A click selects it
  alone, sets the range and moves the playhead; ⌫ shortens it as one undo step named "Delete
  Pause". A drag, ⇧ and ⌘A select words only.
- P39 [owner 2026-11-02, TX-34] A pause cut never takes the start of a word and is always one
  range: no two-range cut and no one-frame slivers.
- P40 [agent, TX-34] No pause is shown where it cannot be cut cleanly: between two clips, beside a
  faint word, where a shown word on another track reaches into the cut, where a clip not read yet
  starts inside it, or where keeping 0.2 s at each end leaves nothing. Its refusals are P35's last
  two.

Find
- P41 [owner asked 2026-11-10, #434] Edit ▸ Find… (⌘F) searches the Transcript tab's words, in a
  bar above the text.
- P42 [agent, TX-37] Find looks through the words shown, never a timecode or a pause length and
  never across a paragraph, ignoring case, accents and width. Every match is marked, the bar
  counts them ("3 of 12", "No matches"), and Return and ⇧Return step and wrap.
- P43 [agent, TX-37] Searching and stepping move only the scroll and the marks: no selection, no
  range, no playhead move and no undo step. The text does not follow playback while the bar is open.
- P44 [owner 2026-11-12, TX-43] ⌘Return in the find field does what a click on the match does
  (accepted as recommended, #559): its words are selected and become the range, the playhead goes
  to its first word, and the text takes the keyboard so ⌫ deletes at once.
- P57 [agent, TX-43] After ⌘Return the bar stays open.
- P45 [agent, TX-37] ⎋ or Done closes the bar, after a first ⎋ that clears a selection; so does
  leaving the tab. What was typed is kept for the window. The keyboard goes back to the text if it
  had it, else to the timeline's keys.
- P46 [owner 2026-11-12, TX-45] The one item "Find…" goes by the tab showing (accepted as
  recommended, #560): the Transcript tab opens its bar, the Media tab focuses its search
  (`media-import.md` P18), and on Clip, Document and Assistant it is disabled.
- P58 [agent, TX-45] Under a sheet "Find…" is disabled on every tab.

For an agent
- P47 [agent, TX-13] `get_timeline_transcript {from?, to?, tracks?, language?}` answers the tab's
  words, each with its clip, track, engine, `editable` and `why`, and an id that survives edits,
  with `no_words` and `notes`. A page is 2,000 words with `next_from`; a window off the timeline is
  refused: "The window <bounds> is outside the timeline, which runs from 0 to <D> ticks."
- P48 [agent, TX-33] Each word carries `cut_start` and `cut_end`, and each of `pauses[]` its own
  (TX-34), the ranges the tab would cut by. An agent cuts with one `ripple_delete_ranges`, whose
  undo step is "Ripple Delete" (TR-12), not "Delete Words".
- P49 [owner 2026-09-30, TR-5] `get_transcript` answers one clip's words in timeline times.
- P59 [agent, TR-5] `get_transcript` flags fillers, and reads the file's kept AssemblyAI transcript
  or else this Mac's recogniser, never the network.
- P50 [agent, TR-13] `get_transcript`'s `from` and `to` answer only the words overlapping that
  window, a word across an edge whole; an empty window or one outside the clip is refused. A clip
  with nothing to read is refused: "Clip <id> has no words to read: <reason>." (TR-11).
- P51 [agent, TR-11] Neither tool edits anything or makes an undo step. The Assistant's Stop ends
  a reading one of them started, with "The transcription was cancelled.", and nothing is kept from
  a stopped reading (TR-14).

## Accepted limits
- L1 [owner 2026-11-12, TX-46] The END of a word read on this Mac is the recogniser's (accepted as
  recommended, #442): up to 227.5 ms late and 315 ms early on a synthetic voice, so a little more
  or less than one second of a long pause can stay (210.8 ms before the next word in one gap of
  101).
- L2 [agent, TX-30] In continuous speech a cut can leave a fragment of a deleted word or take the
  very end of the word before it. JOB-11 is the only judge.
- L3 [agent, TX-20] The transcript gets the inspector's width, 280 to 440 pt, and showing it hides
  the Clip tab.
- L4 [agent, TX-22] An AssemblyAI transcript made while the tab shows appears the next time the
  tab is shown.
- L5 [agent, TX-32] With Words from set to one track, a cut still goes through every unlocked
  track, and words it takes on tracks not shown are not added to the selection.

## Not wanted
- N1 [agent, TX-37] The system find bar (`NSTextFinder`): its Return is spent by the window, it
  shows a match by selecting it, which here would move the in/out range on every keystroke, and
  its search text is the shared find pasteboard. Given up with it: ⌘E, and Find Next on ⌘G (Nest).
- N2 [agent, TX-37] A tool for Find: it edits nothing and is never saved, and an agent reads
  `get_timeline_transcript` (its twist on X3; TX-43's ⌘Return has none either).
- N3 [measured, TX-30] A cut edge moved off the transcript's own word start by the caption lead or
  onto the voice model's silence (E1, E2): each clipped 3 of 20 kept onsets where E0 clipped none.
- N4 [agent, TX-18] Making the voice measurement on demand for a tool call: the tool answers what
  is there now and says so (P31).
- N5 [agent, #783] A click that seeks to the first frame at or after a word's start: it can cut
  the word's onset and light a later word that starts in the same frame.

## Deferred
- D1 [owner 2026-11-01, CJ-2] Cut words left greyed in place and put back (road map TX4, TX5):
  part of bet 1 as the owner added it. (Not yet built.) It waits on the owner's checkpoint CP1.
- D4 [agent, CJ-2] The command that puts cut words back is Restore Words, with `restore_cut` for
  an agent. (Not yet built.)
- D2 [owner 2026-11-01, TX-70] A review pass that strikes long pauses, fillers, restarts, retakes
  and repeats for the person to keep or remove in one step, cutting nothing until they do (TX6,
  TX7). (Not yet built.) It waits on CP1 and on D1's phases. Still wanted, and it strikes for
  review and never cuts (the owner, 2026-12-30, #854).
- D3 [owner 2026-11-12, TX-46] Moving on-device word ends by the evidence that moved the starts
  (#442). (Not yet built.) It waits on the ends' error measured on real speech (S-TH1, S-RT1).

## Open
- Intent: what the feature must feel like is in no record. The owner's checkpoint CP1 (a real
  talking head, S-TH1, cut by deleting words) is still owed: the first attempt crashed and the
  second left one note, the one behind the press-and-drag line. Best reading: reading and cutting
  speech as text must be calm and exact, with no surprise about what a ⌫ takes. Is that right?
- Not in a repo document: session notes of 2026-11-01 say the owner wants Frame Job to lead for
  creators by doing the jobs that send them to Descript and its like, on the Mac and with no
  credits. Is that this feature's intent in the owner's words?
- The owner's answers for TX4, TX5 and TX7 (a restore longer than one track's cut fills what each
  track has and leaves a gap; Restore on Return over a greyed selection; retakes on by default if
  their spike passes) are in the road map's "Questions asked at phase time" and in session notes as
  answered on 2026-11-01, but not in §11: those phases have not begun.
- Real speech: every acceptance number here is from a synthetic voice. On S-TH1 the cut spike
  only recorded 373 edges, 18.50% in non-speech; its real-speech verdict (S-RT1) is owed (#436 was
  closed into it on 2026-12-30: the synthetic fixture reads 0 of 20 since starts were moved), and no
  record says JOB-10, JOB-11 or JOB-67 has been run. Do word cuts sound right to the owner?
- `captions/follow-the-transcript` says only the person's scroll makes the text wait three
  seconds; TX-22 as amended at CP1 says a press or a drag does too.
- No record was found for `captions/transcript-tab`'s rule for Automatic with no model for the
  Mac's language, for "the tab doesn't print a speaker's name", or for `captions/transcript-keys`'s
  beeps at the first and last line; nor for P2.
- `editor-window.md` tags the fifth tab and the click that stays (its P6) as an agent's line under
  AI-14; TX-20's head gives both to the owner's answers of 2026-11-01. The Media half of Find… is
  written in `media-import.md` (P18) and the menu item is this entry's.
- Agent defaults nobody was asked about: the 1.5 s paragraph break, the 3 s wait before the text
  follows again, the 1 s cap on a word cut, the 5 s and 60% of the same-speech note, the page of
  2,000 words, and the undo names "Delete Words" and "Delete Pause" beside an agent's "Ripple
  Delete" for the same cut.
- The limit that a cloud transcript made while the tab shows waits for the next show (TX-22) may
  be out of date: TX-34 remakes the tab's words when a voice measurement lands.
