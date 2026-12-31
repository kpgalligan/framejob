# 9. Keyboard map and menus

| Keys | Action |
|---|---|
| Space | Play / pause — from any focus but a field being typed into (§11 K-1) |
| J / K / L | Reverse / pause / forward; L again for 2×, 4× |
| ← / → | Previous / next frame (⇧: 10 frames). On a focused canvas with a selected clip showing: nudge it 1 px (⇧: 10 px), §4.2, §11 K-5 |
| ↑ / ↓ | Previous / next edit point. On a focused canvas with a selected clip showing: nudge it 1 px (⇧: 10 px), §4.2, §11 K-5 |
| Home / End | Start / end |
| ⌘T | Split at playhead |
| W / E | Trim start / end to playhead |
| ⌫ | Delete the selection, leaving a gap — or LIFT the in/out range when nothing is selected. With an action selected (§11 CI-1) it removes THAT action instead |
| esc | Leave crop mode if it is on (§11 K-6); otherwise leave the selected action (§11 CI-1) — the Clip tab's fields go back to the clip's base props. With neither the key is not consumed |
| ↩ (canvas text editor) | Apply the text and leave the editor; ⇧↩, ⌘↩, ⌥↩ or ⌃↩ insert a new line (§11 K-2) |
| esc (canvas text editor) | Leave an unchanged edit; with the text changed, ask Cancel / Revert / Apply (§11 K-2) |
| esc (timeline rename field) | Close the field and keep the old name; no undo step. Return, Tab or a click elsewhere commits, as its own undo step even when that click also edits |
| esc (canvas drag) | Cancel the drag in progress — move, scale, rotate, crop, endpoint or region grip: the project goes back to the press's state, with no undo step (§11 CI-16) |
| esc, return, keypad enter (crop mode) | Leave crop mode, from any focus but typing, ⇧ ⇪ allowed (§11 K-6) |
| ⌘⌫ | Ripple delete (selection, or the in/out range) |
| ⇧⌘F | Freeze frame |
| ⌥⌘D | Detach audio |
| ⇧⌥⌘D | Attach audio (§11 AU-95, AU-97) |
| ⌥⌘K | Add action at playhead |
| M | Add marker |
| I / O / ⌥X | Set in / set out / clear range |
| N | Toggle snapping |
| T | Add text clip at playhead |
| C | Crop mode on the selected clip, if it has source pixels or sits on a matte track; a beep otherwise (§11 K-7) |
| Z | Region mode on the canvas — drag a rectangle over the selected clip to zoom to it (⇧ fills instead of fits), Esc cancels. Z again disarms it, and so does moving the selection or the playhead leaving the clip (§11 #781): one key in and out, because a modal overlay that has lost focus can no longer be dismissed by Esc |
| ⇧Z | Fit timeline |
| ⌘= (⌘+ too) / ⌘- / ⌘0 | Zoom the canvas in / out / fit — the timeline zooms by pinch and ⌥/⌘-scroll, and ⇧Z fits it |
| ⇧⌘N | New track |
| ⇧⌘I | Add media… |
| ⌘G / ⇧⌘G | Nest / un-nest (M3) |
| ⌘↓ / ⌘↑ | Open / close nest (road map 2's phase 9) — go inside the selected nest clip, and come back OUT one level. Two items rather than one toggle, unlike ⇧⌘P: in and out are different distances, since a stack can be eight deep, so a single checkmarked row could not say what it would do |
| ⇧⌘R | Rename the selected clip — an inline field over its name strip |
| ⌥⌘V | Paste Attributes — the copied clip's look onto the selection |
| ⌘E | Export… |
| ⌥⌘E | Save Frame… — the frame under the playhead as a PNG, JPEG or HEIC still (road map 2's phase 7a). Export…'s still-image sibling, under the same letter |
| ⌥⌘N | New Recording… — the recorder panel (road map 3). The same item reads Stop Recording while one starts or runs, paused included, and stops it (§11 #478); a nil-target action on `AppDelegate`, so it resolves with no document open, as New Project does. Pause Recording and Resume Recording are the status item's rows (R2) and File ▸ Pause Recording, directly under this item, retitled Resume Recording while paused, with no key (#98). While a recording records shortcuts (§11 CU-61), the status item shows a keyboard mark ⌨︎ after the dot or ❚❚ and its menu's first row is a disabled "Recording keyboard shortcuts" and a separator |
| ⌘, | Settings… — Frame Job ▸ Settings…, the app's one window for something PERSISTED beyond view state (road map 6 §5d): five panes, "MCP" (§11 MC-7), holding a visible blurb on how an MCP client reaches Frame Job, the bundled helper's path and the Copy MCP Command button, then "Assistant" (road map 12 A2), holding the Anthropic key and the model (§11 AI-8, AI-11) with no Verify, the chat settings (§11 AI-20) and the month's spend line and its note (§11 P-7), under it "Transcription", holding the AssemblyAI key, the region and a Verify button, then "Playback", holding Background render and its delay (§11 G-38), and last "Contributions", holding one sentence, the toggle for the editor's Contribute button and the yearly reminder, and a Contribute… button that opens the Contribute window (§11 TIP-6, TIP-9); the Assistant, Transcription and Playback headings each carry an info button whose popover holds the pane's explanation (§11 SH-5). macOS's own place for the item and its own key; the nudge pair below is the BARE `,` and `.`, so nothing is displaced. A nil-target selector on `AppDelegate`, so it resolves with no document open, as New Project does |
| ⌥⌘I | Toggle inspector |
| ⌃⌘T | View ▸ Transcript — show the inspector, pick its Transcript tab and make its view first responder (road map "creator-jobs" TX2a, §11 TX-20). ⌘T is Split; ⌃⌘T was free. Not a toggle. In the view (§11 TX-21): ← → select one word and seek to it, ↑ ↓ the word nearest in x on the line above or below, ⇧ with any of them extends the selection without seeking, ⌘A selects every word, Esc clears the selection (with none it closes the find bar when that is open, else reaches the editor); a drag selects a run; every selection's cut is the in/out range; ⌫, ⌦, Edit ▸ Delete and Edit ▸ Ripple Delete with words selected ripple them out as one step "Delete Words" (TX3a, §11 TX-31; on the timeline ⌫ lifts); every other key, Space, J, K, L, I, O and M included, works as on the timeline |
| ⌘F | Edit ▸ Find… — the Transcript tab's find bar (§4.3e, §11 TX-37), enabled while that tab shows: its field takes the keys with its text selected; typing marks every match of the words shown and scrolls the current one into sight; Return steps to the next match and ⇧Return to the previous, wrapping, the field keeping the keys; ⌘Return selects the current match, moves the playhead to it and gives the keys to the text, as a click on its word does (§11 TX-43); Esc closes the bar and hands the keys back. While the Media tab shows its Search by name field, ⌘F gives that field the keys with its text selected (§4.3c, §11 TX-45); disabled on the other tabs. ⌘F was free (⇧⌘F is Freeze Frame); ⌘G and ⇧⌘G are Nest and Un-nest, so there is no Find Next key. It edits nothing |
| ⌃⌘A | View ▸ Assistant — show the inspector, pick its Assistant tab and focus the composer (road map 12 A2, §11 AI-4). ⌘A is Select All and ⌥⌘A Select After Playhead; ⌃⌘A was free. Not a toggle: pressed on the Assistant tab it only refocuses the composer |
| ⇧⌘P | Preview Window — a second window showing the same picture as the canvas, with no overlay (road map 2's phase 8b). A TOGGLE: the item carries a checkmark and the key both opens the window and puts it away |
| ⌃⌘U | View ▸ Show Ungraded — the preview (and the Preview Window) as if no clip were graded, with an "Ungraded" tag (grading GR3, §11 GR-4). A checkmark toggle; view state, not persisted; never an export or Save Frame… |
| ⌃⌘W | View ▸ Scopes — the scopes panel beside the preview, two slots each picking Waveform, Parade, Vectorscope or Histogram (grading GR3, grading-2 G2-1, §11 GR-5, GR-10). A checkmark toggle; view state, not persisted, and the picks have no item or key |
| ⌃⌘L | View ▸ Loudness Meter — the live loudness column left of Scopes: momentary, short-term and integrated LUFS and the true-peak maximum of the mix as the preview plays it at ×1, with a Reset (road map "audio" AP7, §11 AU-75, AU-76). A checkmark toggle; view state, not persisted |
| `,` / `.` (⇧ ×10) | Nudge the selection one frame: by the key, not the character ⇧ makes of it (§11 #777) |
| ⌥-drag clip | Duplicate |
| Drag a clip's volume line | Set the level in force there, in dB, one step "Set Volume" (road map "audio" AP8a, §11 AU-82); ⇧ and a double-click on the line act on the clip |
| ⌥-click / ⌥-drag a clip's volume line | Add a volume point there as an action (or split the volume action under it), then drag it; one step "Add Volume Point" (§11 AU-83) |
| ⌥⇧-drag clip | Slip — the source under a fixed clip |
| ⌥-drag a media clip's END edge | Rate stretch (on the start edge ⌥ trims like a bare drag) |
| ⌥⇧-drag clip edge | Roll — the hard cut that edge sits on |
| Double-click an empty lane span | Close that gap |
| Double-click a clip | Rename it in place — EXCEPT a nest clip, which opens (road map 2's phase 9); rename it with ⇧⌘R, Clip ▸ Rename… or the Clip tab's header field |
| Click the breadcrumb | Come out one level, while a nest is open — the corner over the track headers, which is inert otherwise |
| ⌥-drop / ⇧⌥-drop from the Media tab | Insert / overwrite at the drop |
| ⌥-click a track header | Select every clip on that track |
| ⌘-drag | Suppress snapping |

**Proposed, not yet bound** — the keys `archive/roadmap-2.md` asks
for, kept here so a phase that binds one checks this table for a conflict
first and then promotes its row into the one above. A row here is a claim on
a key, nothing more.

| Keys | Action | Phase |
|---|---|---|
| — | Nothing. Phase 9 took the ⌘↓ / ⌘↑ this table claimed for it, for Clip ▸ Open Nest and Clip ▸ Close Nest, and the row has been promoted into the bound table above. Carrying a modifier does NOT keep either off the first responder — every main-menu key equivalent is offered the key-down before the window dispatches it, and what a modifier changes is only WHICH field-editor binding it displaces (here `moveToBeginningOfDocument:` / `moveToEndOfDocument:`). So the pair is validated DEAD while text is being edited, the Delete pair's precedent — otherwise ⌘↑ in an inline rename would leave the nest and discard the open field | — |

Menus: Frame Job (About Frame Job, Check for Updates… (Distribution only, §11 PUB-7 —
directly under About, no key; Sparkle's check of the published build's feed), Settings… ⌘, — road map 6 §5d's window, in a
separator group of its own between About and Hide, which is where macOS puts
one; a WINDOW and not a sheet, because the key and the region belong to the
person rather than to a document and the item has to work with no document
open, Hide Frame Job, Hide Others, Show All, Quit Frame Job),
File (New Project, New Recording… (road map 3 — directly under New
Project with no separator, because both make a document out of nothing),
Pause Recording (#98 — under New Recording…, live only while a recording
runs, retitled Resume Recording while paused, no key), New Project from
Range… (§11 CJ-52 — under Pause Recording, on only with an In–Out range,
no nest open and no sheet, no key), Make Vertical Version… (§11 VR-39 —
under New Project from Range…, on only with a clip, no nest open, no sheet
and no recording, no key), Open…, Open Recent, Close, Save, Save As…,
Add Media…, Import Captions… (M3), Generate Captions… and Export
Captions… (road map 2's phase 4 — the three caption items sit
together, in the order a caption track comes into being and leaves again,
and none of them takes a key equivalent), Re-lay Captions for This Canvas
(§11 VR-45 — directly after Export Captions…, no key; on only with a word
caption track `CaptionRelayout.survey` recognises in the container being
edited, no sheet and no recording; one undo step "Re-lay Captions", then an
informational sheet naming each caption track kept as placed), Consolidate
Media… (M3),
Rename Graphic…, Delete Graphic… and Restore Graphic Version… (issue batch
B84, §11 G-30 — a separator group of their own under the two Add … to
Graphics… items named below; each puts up one small sheet with a pop-up of
the project's graphics, none takes a key equivalent, and Rename Graphic… is
greyed while a nest is open),
Export…, Save Frame… (road map 2's phase 7a — the frame under the playhead
written as a PNG, JPEG or HEIC still, at ⌥⌘E because it is Export…'s
still-image sibling and belongs under the same letter; the format is chosen
in the save panel's own accessory view rather than in a sheet, and the panel
says which of the three keeps the canvas's alpha, because phase 7b makes a
transparent canvas reachable and JPEG cannot carry one — it flattens onto
black. One writer serves the menu item and `render_frame` alike
(`FrameWriter.swift`), which is what makes the two produce the same bytes for
one frame rather than merely being meant to)),
Edit (Undo, Redo, Cut, Copy, Paste, Paste Attributes, Paste Graphic
Properties (no key equivalent; the copied graphic's props onto the selected
clips drawn by the same graphic, §11 G-32), Duplicate, Delete,
Ripple Delete, Insert at Playhead, Overwrite at Playhead, Select All,
Select After Playhead, Select All on Track, Find… ⌘F (the Transcript tab's find bar
while that tab shows, §11 TX-37; the Media tab's search field while it shows, TX-45)), Clip (Split, Split at Shot Changes (road map
"creator-jobs" CJ2b, §11 CJ-28, CJ-29: right after Split, no key equivalent; the selected
clips of a video file split at every hard cut inside them as one undo step, under the
Analyzing sheet while the cuts are found on this Mac; its mirror `split_at_shots`), Trim
Start to Playhead,
Trim End to Playhead, Freeze Frame, Detach Audio, Attach Audio (⇧⌥⌘D, road map "audio"
AP9, §11 AU-95: each linked pair in the selection merged back), Normalize (following the Volume
section's Normalize mode, Peak or Loudness, its title unchanged, §11 AU-15; road map 2's phase 5, beside
Detach Audio because those two are the menu's only sound commands; no key
equivalent, and it duplicates the Audio section's button deliberately —
a command reachable from a pane alone can be lost; in Loudness mode a clip
with processing is measured through it under the Measuring Sound sheet, §11
AU-64, AU-65), Enhance Voice (road map "audio" AP6, §11 AU-60…AU-65: right
after Normalize, no key equivalent, enabled where Normalize is; each
selected clip set up for speech from its own measurements in one undo step,
its volume measured through the new settings under the Measuring Sound sheet
— a bar, "Clip n of N…" and Cancel, which changes nothing — and refused at
the inspector's foot if the project changed meanwhile; its mirror is
`enhance_voice`), Match Audio… (road map "audio" AP12, §11 AU-121, AU-128:
right after Enhance Voice, no key equivalent, enabled with two or more
selected clips Normalize could measure; the Match Audio sheet picks the
reference among them in timeline order and Loudness and EQ, both on each
time, then the others are matched under the Measuring Sound sheet in one undo
step, a refusal or a changed project said at the inspector's foot; its mirror
is `match_audio`), Synchronize Audio (road
map "audio-sync" AS-1 and AS-2, §11 SY-1..SY-10: the selected clips that play
sound lined up by their sound, one anchor kept, each mover's clock drift
corrected by a speed change in the same undo step; it shows no drift figure,
the inspector's speed is what changes; enabled with two or more such clips;
no key equivalent; its mirror is `sync_audio`; since road map
"audio-sync-2" AS-3, §11 SY-18 and SY-19, a WEAK match — one found only near
where the clip sits — is asked about first in the Weak match alert sheet,
Apply (Return) or Cancel (Escape), and Cancel changes nothing; since round 3,
§11 SY-29, either tier — the sheet included — comes only when the two
waveforms line up there (a clear GCC-PHAT peak), else the command is refused
at the inspector's foot), Switch by Speaker… (road map creator-jobs SW2b, §11
SW-23, SW-26: right after Synchronize Audio, which it needs first; no key
equivalent; enabled with no sheet up when the selection holds two or more
angle tracks — tracks holding a selected clip with a picture — and a selected
clip with its sound on, inside a nest too; the Switch by Speaker sheet pairs
each microphone with a camera and takes the wide, Minimum shot, Cut before
speech, Crosstalk shows, Ignore bleed, the wide after a long shot (off), Mute
the cameras' own sound and, when an earlier Program track qualifies, Write to;
Switch writes the Program track as one undo step "Switch by Speaker", a
refusal staying in the sheet's summary; its mirror is `switch_by_speaker`),
Add Action, Auto Zoom… (road map creator-jobs CU7, §11 CU-76: a sheet
with Zoom, Arrive before the click, Stay after the last activity, Follow the cursor while zoomed,
Zoom on typing, Replace existing zooms and Motion blur (CU11b, §11 CU-118 (d): on by default, the
zoomed clips given a 50 % `motion_blur`) over the selected clips' cursor files; Zoom is one
"Auto Zoom" step of ordinary zoom actions; enabled with at least one selected clip, each a media
clip whose media has a cursor file, and no sheet up, inside a nest too; no key equivalent; its
mirror is `auto_zoom`), Follow Subject… (road map creator-jobs VR2b2, §11 VR-29: a sheet with Follow
(Subject, Faces, People, Salient Region, Center), Zoom 100–400 % (100 %, or 125 % when the
picture is already the canvas's shape; never remembered) and Where Empty (Show Whole, Center;
off at Center), Follow and Where Empty remembered when changed; Follow is one "Follow
Subject" step of `reframe_clip` with `replace: true` per selected movie clip and a
"Backgrounds" track at the back as `backdrop`, removed when no copy needed it, after the
Analyzing sheet when an analysis is missing (never for Center); enabled with a selected clip
of a movie with pictures and no sheet up, inside a nest too; no key equivalent; its mirror is
`reframe_clip`), Add Shortcut Overlays (road map creator-jobs CU8, §11 CU-84: no sheet; one
Keyboard keys clip per recorded shortcut of the selected clips' cursor files on a front
"Shortcuts" track, bottom and dark, as one "Add Shortcut Overlays" step; enabled as Auto Zoom… is
and while no run is reading files; an informational sheet for a refusal, nothing placed or a
dropped shortcut; no key equivalent; its mirror is `add_shortcut_overlays`), Speed Up Typing…
(road map creator-jobs CU9b, §11 CU-93: a sheet with Rate ×2–×8, Shortest stretch 1–30 s and Keep
pitch over the selected clips' cursor files, remembered when changed; its Apply is one "Speed Up
Typing" step of `set_media_speech` and `retime_range` ops through the ×12 question; it waits, at
most 300 s, for speech detection; enabled as Auto Zoom… is; no key equivalent; its mirror is
`speed_up_typing`), Speed… (on a ramped clip it sets the base rate and
scales the ramp with it, §11 SR-19 (a), SR-21 (f)), Speed Ramp… (#340, §11 SR-24: the
speed ramp presets on the one selected media clip, over the in/out range when it lies inside the
clip; enabled with exactly one such clip selected; no key equivalent; its mirror is
`add_speed_ramp`),
Close Gap, Retime Range… (road map creator-jobs CU9a, §11 CU-90: a sheet with Rate,
×2 to start, and Preserve pitch over the In–Out range; Apply is one `retime_range` step, undo
"Retime Range", asking first through Set Speed's question when a clip with sound would pass the
audio ceiling; enabled with an In–Out range and no sheet up, inside a nest too; no key
equivalent; its mirror is `retime_range`), Remove
Silences…, Remove Filler Words… (cut-by-transcript CT-3, §11 TR-10: a sheet over
`detect_fillers`' answer whose Remove is one `ripple_delete_ranges` step, undo
"Remove Filler Words", and whose rows' Transcribe is `transcribe_for_fillers`;
enabled when a clip plays sound from a media file and either an AssemblyAI key
is present or a media in scope has a current filler transcript — greyed for the
key alone, with `ModelKeys`' sentence as its tooltip and " (needs your
AssemblyAI key)" on its title, §11 CJ-12; no key equivalent, for
Remove Silences…' reason), Transition ▸, Motion ▸ (In ▸ / Out ▸ / During ▸, each the kinds
and None; for the selected clips that show a picture, §11 #772; no key equivalent), Look ▸ (the eight looks, a separator, then the
project's `.cube` LUTs in media-list order and a second separator when there
are any, then None — §11 GR-8 [b]; a LUT item is named by its file less
`.cube`; a checkmark on the kind or LUT every grading target carries, a dash
on one only some carry; for the selected clips that take a grade and whose picture is on (#772), off
when none do; no key equivalent; undo "Look"; §11 GR-7), Voice ▸ (§11 AU-158, the menu half of
the Sound tab's Voice Effect section and a UI path `set_audio`'s `voice` mirrors: the headers
Voice, Tone, Character and Space, each over its kinds — Pitch, High, Deep, Robot; Bass, Treble,
Bright, Telephone, Radio; Lo-Fi, Distorted; Echo, Room, Hall, Plate, Cathedral — a separator,
then None; for the selected clips with sound, off when there are none; a checkmark on the kind
every such clip carries, a dash on one only some carry, None likewise for no effect; a kind
keeps each clip's amount (1 with none) and clears a stored pitch; no key equivalent; undo
"Voice Effect"), Remove Background (road map
creator-jobs CO3, §11 CO-30 (e): enabled when the selection in the open scope holds a media
or still clip of a video file with pictures, or an image clip (CO10b, §11 CO-108), its picture on (#772); checked when every such clip has Remove
Background on, a dash when some do; all on turns every one off, otherwise the ones without
it on, each clip's own values kept; one undo step "Remove Background"; no key equivalent, the
owner's answer; its mirrors are `set_video`'s `cutout` and `analyze_cutout`), Film in 3D (road
map "stage-3d" ST2, §11 ST-15: enabled when the selection holds a clip showing a picture (#772) that is not
an adjustment clip and not put behind a subject; checked when every such clip is filmed, a
dash when some are; all filmed writes one `set_video {stage: null}` on them all, otherwise one
`set_video {stage: {}}` on those without, each filmed clip's camera kept; one undo step "Film in
3D"; no key equivalent — bare Z is Zoom to Region; its mirror is `set_video`'s `stage`), Aim 3D
Camera (road map "stage-3d" ST7, §11 ST-15 as amended at ST7 (f): arms the canvas's aim mode, §4.2 —
a drag aims the camera at a region, an ⌥-click sets the focus, each one `add_camera_action` at
the playhead; enabled for exactly one selected clip with a base `video.stage` drawing at the
playhead on an unlocked track; no key equivalent; its mirror is `add_camera_action`), Camera Layout ▸
(road map creator-jobs CO6, §11 CO-66: Corner ▸, Rounded Corner ▸ and Circle ▸, each Bottom
Right · Bottom Left · Top Right · Top Left, a separator, then Side by Side · Stacked · Camera
Full · Screen Only; one selector, `switchCameraLayout:`; two selected picture clips on
different tracks are the camera (the front one) and the screen, one is the camera and the core
finds the screen, none takes the clip at the playhead on the front-most track named "Camera";
enabled when that yields a camera containing the playhead and no sheet is up; `switch_layout`
at the playhead, one undo step "Camera Layout", a refusal in the inspector's refusal strip,
the camera's crop centred on the person when its person masks are cached for every frame it
plays (CO7, §11 CO-70); a switch refused because a clip in its reach zooms or moves offers a
sheet, "Lay out the clips in a nest?", whose Nest and Switch sends `switch_layout {nest: true}`
as one undo step and whose Cancel changes nothing (§11 CO-72); no key equivalent; its mirror is
`switch_layout`; the Picture sub-tab's Layout section sends the same op), Switch Angle ▸ (road map creator-jobs SW1, §11
SW-13, SW-15: filled when it opens with one row per track of the container covering the ONE
selected clip's span with media clips that have a picture, front first, by name — a name two
rows share gets " (n)", n the track's position from the back — up to nine; else the one
disabled row "No Covering Angle"; one selector, `switchAngle:`, the track id as the row's
represented object; enabled when exactly one clip is selected, its track is unlocked, it is not
linked, the row's track still covers it and no sheet is up; allowed inside a nest; re-picks the
shot from that track as one undo step "Switch Angle" (or "Switch Angle (transition removed)")
and selects the new pieces, a refusal or an error (§11 #791) in the inspector's refusal strip; no key equivalent, the
owner's answer (bare 1–9 come with the Angle Viewer); its mirror is `switch_angle`), Add Background ▸ (Solid Color · Image… — road map
2's phase 6c, a submenu rather than one dialog because the two are
different commands: the colour takes no dialog at all and is re-coloured
afterwards in the Shape section's Fill row, which is also how a
full-canvas gradient is reached, while the image needs a file chooser) and
Add Blurred Background, in a group of their own since neither edits the
selection — both put a clip on a new back-most track — and neither takes a
key equivalent, Rename…, Label ▸ (the six colours and None),
Nest, Un-nest, Open Nest ⌘↓, Close Nest ⌘↑ — road map 2's phase 9, in the
grouping group because going inside a nest is the third thing you do with
one), Track (New Track,
Remove Track, Remove Empty Tracks, Hide/Mute/Lock/Solo, Mix… (the
current track's mix popover, no key — §11 AU-105, AU-155), Matte ▸ (Off · Alpha
· Inverted Alpha · Luma · Inverted Luma, on the current track, checked for
its mode, undo "Track Matte", no key — §11 MT-7)), Mark (Add Marker,
Set In, Set Out, Clear Range, Next/Previous Marker), View (Zoom, Fit,
Snapping, Safe Areas, Inspector, Transcript ⌃⌘T (road map "creator-jobs"
TX2a: the Transcript tab, shown with its view first responder), Assistant ⌃⌘A
(road map 12 A2: the Assistant tab, shown and focused), Timeline Track Height,
and — road map 2's
phase 8, in a group of their own after a separator because both are about the
PREVIEW rather than about the editor's panes — Preview Quality ▸ (Full · Half ·
Quarter, a tagged submenu with a checkmark for the current row and no key
equivalents: it scales the render size of the PLAYER's video composition alone,
always at the canvas's exact aspect ratio, and export and `render_frame` are
unreachable from it) and Preview Window ⇧⌘P (a second `AVPlayerLayer` on the
same player in an `NSPanel` — a panel because a titled window would become MAIN
and every ⌘-item whose action lives on the editor would stop resolving while
the preview was focused; its window sets `isExcludedFromWindowsMenu` for the
export queue's reason and autosaves its frame, which the queue's deliberately
does not, so it stays on the display it was put on), then Show Ungraded ⌃⌘U,
Show Selection (no shortcut), Show SDR Version (no shortcut), Show Subjects
(no shortcut, road map "creator-jobs" VR1, §11 VR-13: always enabled, draws
the selected clip's cached faces, people and salient regions) and Scopes ⌃⌘W
(grading GR3 and grading-2 G2-1 and G2-4, §11 GR-4, GR-5, GR-10, GR-13; hdr
H-3, §11 HD-7, HD-14 (g): five checkmark toggles about the preview, view state
that nothing persists — none writes a default; Show Selection is disabled
while off with no adjustment clip selected, Show SDR Version is always
enabled and shows an HLG project's SDR version with an "SDR Version" tag),
then Loudness Meter ⌃⌘L (road map "audio" AP7, §11 AU-75: a checkmark toggle,
always enabled, view state that writes no default)),
Window (Minimize,
Zoom, Export Queue — road map 2's phase 7e, the export sheet's Add to Queue
button's other end, with no key equivalent because §9's "proposed, not yet
bound" table claims no row for it and every bare letter belongs to the
editor's own `keyDown`; the queue's window sets
`isExcludedFromWindowsMenu`, since this menu is `NSApp.windowsMenu` and
AppKit would otherwise list it a second time under its own title — Bring All
to Front), Help (Frame Job Help — §11 PUB-14: the documentation site opened
in the person's browser, with no document needed; Graphics Reference — road
map 10's G5b: the bundled `GraphicsAPI.md` opened in the person's own app,
live while the bundle holds it, with no document needed).
Road map 10's G5b adds **Insert**, right after Edit, and File gains **Add
Font to Graphics…** and **Add Image to Graphics…** right after Consolidate
Media…. Since §11 G-45 Insert holds one graphics item, **Graphic…**, which
puts up the graphic browser: a sheet listing This Project (when the package
holds a module) and the bundled templates by category, the chosen
graphic's looping preview, title and description, Export… at the bottom
left (§11 G-46: the chosen graphic as a `.fjgraphic` package, in a save
panel shown as a sheet on the browser, which stays up; enabled when the
graphic compiles), From File… to its right (a `.js` chosen in an open panel
once the sheet is down, or a `.fjgraphic`, which §11 G-47's Import Graphic
sheet asks about before importing it), and Cancel (Esc) and Insert (Return; a double-click
on a graphic is Insert) at the right. None of these items takes a key
equivalent, for the caption items' reason; §11 G-16, G-45, G-46 and G-47
have the rules. A `.fjgraphic` opened from the Finder imports through the same
sheet (G-47); no menu item imports one, and File ▸ Open does not list it.
Issue batch B84 (#103) adds, after a separator straight under Add Image to
Graphics… and before the separator above Export…, **Rename Graphic…**,
**Delete Graphic…** and **Restore Graphic Version…**, in that order and
with no key equivalents: each is one small sheet over the body its tool
runs (`rename_graphic`, `delete_graphic`, `restore_graphic`). Rename and
Delete are greyed in a project with no graphics, Restore when no version
of any graphic is kept, and Rename also while a nest is open; §11 G-30 has
the rules.
Grading GR4b puts **Adjustment Clip** first in Insert, above
Graphic…, with no key equivalent: one adjustment clip over the In/Out range,
else the selected clips' span, else the whole timeline, on the front track
when it takes the clip and is not a matte, else on a new front track named
"Adjustment"; one undo step, "Add Adjustment Clip", the new clip selected and
the inspector on Clip ▸ Color. It is greyed while a nest is open and when
there is nothing to cover (no range, no selection and an empty timeline);
§11 GR-6 has the rules.
Road map creator-jobs CO5 puts **Text Behind Subject** last in Insert, with no
key equivalent: a title (the default title) on a new "Behind Subject" track
directly above the cut-out clip at the playhead — the front-most selected clip
of a video file or picture there, else the front-most with Remove Background, else the
front-most, on a shown track that is not a matte track — and above any matte
tracks in front of it, at the playhead for 4 s or the clip's rest, already
behind the person; a clip with no cutout is given one that keeps its
background. One undo step, "Text Behind Subject", the new title selected. It
is greyed while a nest is open and when no such clip plays at the playhead;
§11 CO-53 has the rules and `text_behind_subject` (§7.9g) mirrors it.
All menu items are nil-target selectors validated in
`validateUserInterfaceItem`. A keyed item (`ModelKeys.keyed`, §11 CJ-12)
validates off only for its key when it would send, with the key's sentence as
its tooltip and its title suffix; a key saved in Settings clears the suffix
at once. View ▸ Assistant stays enabled with no key.
