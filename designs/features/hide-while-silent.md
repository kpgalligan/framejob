# Hide While Silent

Covers: Hide While Silent
Decision records: `designs/spec/11-decisions/creator-jobs-8b.md` (CO-90..CO-95, and CO9's opening
paragraph for the owner's answer CO-95 indexes); `audio-4.md` (AU-110 and AU-111, the saved speech
it reads, AU-110 amended by CO-90); `effects-motion.md` (R5-4, amended by CO-90); `deepening-7.md`
(#736 (b)); `deepening-8.md` (#758 (c), (d)); `stage-3d.md` (ST-14); spec §4.3b, §4.4, §5.2a, §6c,
§6e, §7.2; no ADR (road map "creator-jobs" is open: `designs/creator-jobs.md`, CO9's record and
"The owner's answers (2026-11-01)"); issue #889 (the owner's answer of 2026-12-31)

## Intent
Someone who records themselves talking over a screen recording (CJ-2's lead group; MAP.md's "who
Frame Job is for") puts the camera on screen while they talk and out of the way while they do not,
without cutting the camera clip or drawing a fade by hand (`effects/hide-while-silent`). It runs on
the Mac with no key and no upload (CO9's opening paragraph, the page). How it must feel is written
only in the person's check JOB-65, an agent's text; see Open.

## Promises
- P1 [owner 2026-11-01, CO-95] When the speech falls silent the camera fades. It does not switch
  the layout to Screen Only.
- P2 [agent, CO-90] A clip with a picture can follow the speech of one file of the project: it is
  fully shown through each run of words, fades out in the pauses and is fully back before the next
  words. The fade is in the preview and in every export.
- P3 [agent, CO-91] Three times set it, each 0 to 5 s: Pre-roll 0.2 s, Hold 1.5 s and Fade 0.3 s by
  default. They are kept as typed and do not snap to the frame grid (its own twist on X9). A value
  outside the range is refused naming the key, the range and the number.
- P4 [agent, CO-90] Each run of words is widened by Pre-roll before and Hold after, and widened
  runs that overlap or touch are one. Fade comes on top of both, and a Fade of 0 is a cut. So a
  pause no longer than Pre-roll plus Hold never dips the clip (1.7 s at the defaults), and the
  clip is fully hidden only in a pause of at least Pre-roll plus Hold plus two Fades (2.3 s).
- P5 [agent, CO-90] Only speech that plays counts: words in a part of the file that is trimmed or
  cut away do not bring the clip back, and after an edit moves the followed clips the fade follows
  them. A followed clip that is disabled, or on a muted or hidden track, still counts.
- P6 [agent, CO-90] Where no clip of the followed file plays, the clip shows, with no fade at that
  edge. It also shows wherever the file has no saved speech. A file whose saved speech is empty
  hides the clip wherever the file plays.
- P7 [agent, CO-90] With nests, the file is read in the nearest place that plays it at that moment:
  the clip's own timeline or nest, then each nest around it, outward. A camera inside a nest still
  follows a microphone outside it.
- P8 [agent, CO-90] The fade touches only the picture Frame Job draws. The clip's own Opacity keeps
  its value and is multiplied by it (a clip at 50 % peaks at 50 %), and every edit, the inspector
  and `get_project` read the clip without the fade. No action animates it (`actions.md` P14).
- P9 [agent, ST-14] A clip filmed in 3D still fades.
- P10 [agent, CO-94] The Hide While Silent section is in the Clip tab's Picture sub-tab, after
  Layout, closed until opened. It is offered when every selected clip draws a picture and none is
  a nest clip, inside an open nest too. Its header reads "off", the followed file's name, or "on"
  for several clips that disagree (#758 (c)).
- P11 [agent, CO-94] Ticking "Hide while silent" gives each selected clip that has none the first
  file in Speech from, at the defaults; clips already on keep theirs. Unticking, or Reset, turns
  it off. Every row is one undo step named "Hide While Silent".
- P12 [agent, CO-94] Speech from lists the files with sound that play at the same time as a
  selected clip in the timeline or nest that is open, the clip's own file among them. Files with
  no picture come first (the microphone), then the longest overlap. A file already chosen stays
  listed when it no longer plays with the clip.
- P13 [agent, CO-94] The first time a file is followed, its runs of speech, found on the Mac, are
  saved in the project in the same undo step, from the section and from `set_video` alike. They
  are the runs Duck by Speech reads (AU-110). (That saved runs are never detected again, and how
  an agent replaces them, AU-111: `ducking.md` P23 and L2.)
- P15 [agent, CO-94] While the first file's speech has not been found yet, the checkbox is greyed
  and its tooltip says "<name>'s speech has not been detected yet, so a clip cannot hide while it
  is silent. Try again in a moment." Picking such a file in Speech from changes nothing, and the
  section's note says the same. When the sound could not be read, the sentence says that instead
  (`media-analysis.md` P39).
- P16 [inferred] With nothing that has sound playing alongside the selection, the checkbox is
  greyed and its tooltip says "No clip with sound plays under the selection."
- P17 [agent, CO-92] An agent sets it with `set_video {hide_silent}`, and may name any file of the
  project that has sound, playing alongside the clip or not. The call is refused, each in its own
  sentence, when no file is named, the file is not in the project, the file has no sound
  ("video.hide_silent.media 4 has no sound to follow"), or the clip is a nest clip ("clip 9 shows
  a nest and cannot hide while silent: set it on the clips inside").
- P18 [agent, CO-94] `set_video` is also refused while the file's speech has not been found, in
  P15's sentence. Its undo step is "Video Properties", not the section's name.
- P19 [agent, CO-93] The timeline draws a teal line across the picture part of the clip: at the
  top the clip shows, at the bottom it is hidden. Inside an open nest, the line of a clip that
  follows a file outside the nest stays flat at the top, though the clip still fades.
- P20 [inferred] The line is drawn once the followed file has saved speech, and only on a clip at
  least 8 pt tall.
- P21 [agent, CO-92] A split keeps it on both halves. What a paste, Paste Attributes, a blurred
  backdrop and New Project from Range do with it is theirs (`copy-paste-and-paste-attributes.md`
  P16, `backgrounds.md` P21, `new-project-from-range.md` P16).
- P22 [agent, CO-92] Removing the followed file from the project turns Hide While Silent off on
  every clip that followed it, on the timeline and in every nest. The clips stay, and the removal
  is not refused or questioned on their account.
- P23 [agent, #758] Reset to default on Pre-roll, Hold and Fade puts that row back to its default,
  with one clip selected or several.
- P24 [owner 2026-12-31, #889] The section says "no speech found" when no speech was found in the
  file. (Accepted as recommended. Not yet built.)
- P25 [owner 2026-12-31, #889] The Remove question names what removing the followed file clears.
  (Accepted as recommended. Not yet built: today the setting is turned off without a word.)

## Not wanted
- N1 [owner 2026-11-01, CO-95] A switch to the Screen Only layout when the speech falls silent: the
  owner chose the fade. (The reason was the question's, an agent's: a switch driven by silence
  would write actions and fight a person's own layout switches.)

## Deferred
- D1 [agent, CO-90] Following one audio track or one channel of a file that has several: today
  the clip follows the file's default sound. It waits on road map "creator-jobs" phase SW4b, which
  is not built.

## Open
- Intent: no record says how it must feel. JOB-65 (an agent's wording) says the camera stays
  through short breaths, fades in a real pause and never cuts off the first word. Is that the bar?
- The defaults (0.2 s, 1.5 s, 0.3 s) and the 0 to 5 s range in CO-91 are an agent's numbers; the
  owner was asked only fade or Screen Only. `co9_proof.py` scores the fade on a white camera, and
  no record says a person has run JOB-65 on a real face.
- For #889's fix, not decided: the Remove question's words, and whether a file that only a Hide
  While Silent setting follows, with no clip of its own, now gets a question (read from the
  code: today it gets none).
- A file in which no speech was found hides the clip for as long as the file plays (the P6 line,
  CO-90); `effects/hide-while-silent` says only that the clip shows where the file has no saved
  speech. The section is to say "no speech found" (P24); whether a camera that never appears is
  the right answer for such a file was not asked.
- With a nest open, Speech from cannot list a microphone outside the nest, though the clip may
  follow it (the P7 and P12 lines); the page tells a person to choose it before nesting or to ask
  an agent. By X3 that is a gap in the UI. Is it wanted closed?
- Several clips ticked at once all take the first file of one shared list (CO-94), which may not
  play alongside every one of them. Nobody was asked.
- The feature has no menu item and no tool of its own: `set_video` and `set_media_speech` sit in
  other MAP entries, which is why this entry lists neither.
