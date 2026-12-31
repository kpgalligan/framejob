# Text Behind Subject

Covers: Text Behind Subject
Decision records: `designs/spec/11-decisions/creator-jobs-5.md` (CO-50..CO-56, and the owner's
answer for CO5 in the paragraph above them), `creator-jobs-12.md` (CO-108), `deepening-7.md`
(#752), `stage-3d.md` (ST-14 as amended at ST2 and ST3), `creator-jobs-8.md` (CU-111), `mattes.md`
(MT-1, MT-2 and MT-4 as amended by CO5); spec §7.9g, §9 and §4.3b; the open road map
`designs/creator-jobs.md` (CO5, its record, and "The owner's answers (2026-11-01)", Batch 6);
`designs/creator-survey.md` (bet 6); `docs/manual-checks.md` (JOB-63)

## Intent
Someone who publishes video and is not an editor (MAP.md, the owner, 2026-12-29) has a camera clip
or a photo of a person and wants a title to sit between the person and the room, without drawing a
mask. The survey's sentence is "Text Behind Subject follows from cutout: a title sits between the
person and their background" (`designs/creator-survey.md`, bet 6), and the owner took that bet with
"Add all: 1-6" on 2026-11-01. The road map's promise is one command: the title lands "already
behind the person", and any other drawing clip can be put there by hand (`designs/creator-jobs.md`,
CO5). How the edge must look, and how the feature must feel, are not recorded; see Open.

## Promises
- P1 [agent, CO-53] Insert ▸ Text Behind Subject, the last item of Insert, adds a track named
  "Behind Subject" with a title on it, already behind the person, as one undo step "Text Behind
  Subject". The new title is selected. It has no keyboard shortcut.
- P2 [agent, CO-53] The title starts at the playhead and runs 4 seconds, or to the clip's end when
  that is sooner, in the look a new text clip starts with (`text-clips.md`).
- P3 [agent, CO-53] The new track goes directly above the clip's track, and above the unbroken run
  of matte tracks in front of that track, so no matte track takes the new track as its target.
- P4 [agent, CO-53] A clip with no Remove Background is given it with Background Keep, so the
  picture stays whole and the person still hides the title; a picture gets the same, with Subject
  Person (CO-108). A clip that already has a cutout keeps it as it is. `remove-background.md` P1
  and P6 hold where the masks come from and what Keep is.
- P5 [agent, CO-53] The command looks at the top-level clips of a video file or a picture playing
  at the playhead, with their picture on, on a shown track that is not a matte track. It takes the
  front-most selected one, else the front-most with Remove Background, else the front-most.
- P6 [agent, CO-53] The menu item is greyed while a nest is open and when no such clip plays at the
  playhead.
- P7 [owner asked 2026-12-28, #752] Text Behind Subject passes over a clip that is on a 3D card at
  the title's start when the pick is free. When that clip is named, the only kind selected or the
  only one there, it refuses, naming Film in 3D and the nest that films both; a camera that leaves
  flat only later in the title is not refused.
- P8 [agent, #752] That refusal reads "Clip N is filmed in 3D there, so its subject can't cover a
  title. Turn off Film in 3D first. To film the two together, then nest the clip with its title
  and film the nest." The menu item stays on for it, and choosing it puts the sentence at the
  foot of the inspector with nothing added.
- P9 [agent, CO-54] `text_behind_subject` does what the menu item does, as one undo step, and can
  also take the clip, the title's text (`content`, "Title" when left out) and its start (`at`,
  snapped to the frame grid, the playhead when left out). It leaves the selection as it was, needs
  no key, and answers the clip, the new track, the title, its length and whether a cutout was
  added.
- P10 [agent, CO-54] The tool refuses, with nothing done, while a nest is open
  ("text_behind_subject works on the top-level timeline: set_scope with no nest first.") and for
  an empty text ("content must not be empty").
- P11 [agent, CO-108] It refuses when nothing can hold the title: "No clip of a video file or
  picture plays at T on a shown track that is not a matte track, so there is no one to put the
  title behind."; for a named clip of another kind or on a hidden or matte track, "Clip N cannot
  have a title put behind its subject: it must be a clip of a video file or a picture on the
  timeline, on a shown track that is not a matte track."; and for a named clip that does not play
  there, "Clip N does not play at T: pass an at inside it."
- P12 [owner 2026-11-01, creator-jobs-5.md CO5] Behind Subject is a setting of a clip, not of a
  track (taken as recommended).
- P13 [agent, CO-52] Any clip that draws can be put behind a subject, off by default, except an
  adjustment clip ("clip N is an adjustment clip and cannot be put behind a subject") and a nest
  clip ("clip N shows a nest and cannot be put behind a subject"); Paste Attributes meets the same
  refusals. A clip filmed in 3D is `film-in-3d.md` P24's refusal. A project that never uses the
  setting saves exactly as it did before.
- P14 [agent, CO-55] The Picture sub-tab has a Behind Subject section with one checkbox, "Behind
  subject", mixed over a selection that disagrees. Changing it is one undo step, "Behind
  Subject", and Reset turns it off. The section shows only when no nest is open and the selection
  holds no adjustment clip and no nest clip.
- P15 [agent, CO-55] With one clip selected and the box on, the section says "No cut-out clip is
  behind it at the playhead." when nothing cuts the clip there.
- P16 [agent, #752] When a cut-out clip is behind it and only the 3D camera stops the cut, the
  section says instead "The cut-out clip behind it is filmed in 3D, so its subject can't cover
  this one."
- P17 [agent, CO-52] With an action selected the box sets the action's end, and the clip switches
  at the action's end. It is never refused there.
- P18 [inferred] The section is shut until opened and comes after Transform, 3D Camera and 3D
  Look. Its header reads "on" or "off", or "mixed" when the box is on for a selected clip but not
  the first.
- P19 [agent, CO-50] A clip put behind a subject is cut, at every moment, by the person of every
  cut-out clip on a track behind it, with Background Remove or Keep alike. A cut-out clip on a
  track in front of it does not cut it. No clip names another, so a split, a move, a paste, a
  nest and an undo all keep the cut.
- P20 [agent, CO-50] A person inside a nest cuts a top-level title when the nest clip's track is
  behind the title's. A top-level camera never cuts a title inside a nest, and inside a nest the
  setting works among that nest's own clips.
- P21 [inferred] An agent can turn `behind_subject` on for a clip inside a nest with `set_video`,
  where the section is not offered (X3's one-way case).
- P22 [agent, CO-50] The cut multiplies with any matte in front of the clip's track, and the
  clip's shadow and reflection are cut with it. A frame in which nothing is cut is exactly the
  frame without the setting.
- P23 [agent, CO-51] Where a mask is not made yet, is missing for that frame or holds no person,
  the clip draws whole; it is never cut by the whole camera picture.
- P24 [agent, CO-51] The masks a cut needs are asked for as any cut-out clip's are, with
  Background Keep too, so the waits of an export and of a saved frame (`remove-background.md` P22,
  P24) cover a title behind a subject.
- P25 [agent, CO-51] A cut-out camera that cross-dissolves into a clip with no cutout fades its
  cut with it: halfway through, the title is half covered.
- P26 [agent, ST-14] A cut-out clip filmed in 3D, by its own camera or its nest's, cuts only what
  is on the same card. A title in front of the card draws whole; the clip and its title nested
  and filmed as one card still cut.
- P27 [inferred] Film in 3D turned on with its camera and look at their defaults changes nothing
  about the cut.
- P28 [measured, CO-56] A title behind a cut-out 1080p camera plays as smoothly as the same title
  in front: 119, 120 and 120 frames composed against 120, 120 and 120.

## Accepted limits
- L1 [agent, CU-111] A clip cut by a subject, and the person's copy that cuts it, draw sharp:
  neither gets motion blur.
- L2 [agent, CO-53] The command and the section work on the top-level timeline only; with a nest
  open the item is greyed and the section is not shown.

## Not wanted
- N1 [owner 2026-11-01, creator-jobs-5.md CO5] A track flag: a title is placed per moment, and a
  flag on the track would catch every later clip on it (taken as recommended).
- N2 [agent, #752] A title given a 3D camera of its own so that it can go behind a filmed person:
  a title behind a subject takes no camera, so the command refuses and names the nest.

## Open
- Intent: how the edge must look and how the feature must feel are in no record. Best reading: one
  command, the title sits behind the person with no halo and nothing to tune, and the room stays.
  Is that right?
- No record says a person has run JOB-63 (no halo where the soft edge meets the letters, at
  Feather 0 and 25 %). The proof scores the cut on bar-code masks, never on a real person's edge,
  and the sample it names (S-TH1) does not exist yet.
- The numbers and names a person meets were agents' defaults nobody was asked about: the 4
  seconds, the track's name "Behind Subject", the order of the pick, Background Keep for a clip
  with no cutout, and no keyboard shortcut.
- No record gives the reason the section is hidden and the command greyed while a nest is open,
  though the setting works inside a nest for an agent. Should the section show there?
- A named clip whose picture is switched off is refused in the sentence about its kind and its
  track, which does not say the picture is off. #844's rule for five other commands is to say so.
- Nothing says whether the command may turn Remove Background on for a clip on a locked track.
  Today it does: the pick does not look at the lock (X14 names moving, cutting and removing).
- CO-55 puts the section "right after Transform" and gives its header as "on" or "off".
  `effects/text-behind-subject` and spec §4.3b put 3D Camera and 3D Look between, and the page
  adds "mixed". CO-55 was not amended when the 3D sections landed.
- The road map's CO5 draft and its samples table call the person's check JOB-62;
  `docs/manual-checks.md` and CO-56 call it JOB-63, and JOB-62 there is another check.
- MAP boundaries: Background Keep and the masks' waits are Remove Background's, the mask store is
  On-device media analysis's, the blurred copy dropping the setting is `backgrounds.md` P19, and
  the refusal with Film in 3D is `film-in-3d.md` P24. The line on #752 is P7 here.
