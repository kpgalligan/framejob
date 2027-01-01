# Manual checks

The standing list of checks only a person at the machine can do: things
that need eyes, ears, a real mouse and keyboard, a second display, a real
network, a real API key or macOS permissions. Everything a script can
measure is already in `tools/proof/` and is not repeated here.

**When to run it.** Run every section before a release. Between releases,
run the sections whose area changed. Unless a check says otherwise, run it
in both appearances (System Settings ▸ Appearance, Light then Dark).

## Setup, once per run

1. Build: `make app`.
2. Open the Release app from the Finder, or with
   `open "build/Build/Products/Release/Frame Job.app"`. **Not from a terminal**:
   a terminal-launched app's permissions (Screen Recording, Microphone)
   belong to the terminal, not to Frame Job. Only REC-3, REC-7, REC-8's
   step 6 and HS-2 launch from a terminal on purpose.
3. Have to hand:
   - **Real footage**: a 1080p movie with sound, a long recording (twenty
     minutes or more), an AAC file and a WAV file.
   - **Synthetic test media**, where a check names it: make it once with the
     `ffmpeg` lines under "Make the test media once" in
     `tools/proof/README.md` (into `tools/proof/media/`).
   - **Graphics projects** (GR): `RC_PROOF_APP=release python3 tools/proof/graphics_playback_samples.py`
     builds `Playback-1080p`, `Playback-4K`, `Error-card` and
     `Playback-4K-animated` into `tools/proof/work/playback-check/`. Rebuild them on a fresh checkout.
   - **Keys**: your own AssemblyAI key for Cloud captions (Frame Job ▸
     Settings… ▸ Transcription) and your own Anthropic API key for the
     Assistant (Frame Job ▸ Settings… ▸ Assistant). No script ever uses a real
     key.
4. **The compositor's timing log** (PB-2, PB-3):
   `defaults write com.kgalligan.FrameJob FrameJobCompositorTiming -bool YES`,
   relaunch, and read it in Console.app filtered on `[framejob] compositor`
   (average and worst milliseconds per 120 frames). Turn it off afterwards
   with `defaults delete com.kgalligan.FrameJob FrameJobCompositorTiming`.

## Reporting a failure

File a GitHub issue naming the check ID in its title, for example
`PB-4: the preview window forgets its display after a relaunch`, with what
you did and what you saw. A check marked **Answer:** asks for a judgement;
put the answer in an issue (or a comment on the issue cited in its Source)
the same way.

## Recording a run

Every check ends with a **Last run:** line, the one place a run is recorded.
After running a check, write the day of the run (YYYY-MM-DD), a space and the
verdict after the colon:

- `2026-12-31 pass`
- `2026-12-31 fail #NNN`, the number of the issue filed as "Reporting a
  failure" says. File the issue first.
- `2026-12-31` and a short note where a bare pass or fail would mislead:
  `pass, Light only`, `skipped, no second display`, `answered in #NNN`.

The line holds the last run only: a new run replaces it, and the file's
history keeps the earlier ones. An empty line means no run is recorded, not
that the check passes or fails. Only a person's run at the machine goes
there: an agent fills one in when you tell it the result, never from a
script's score and never on its own judgement.

---

## Playback and picture

**PB-1 — A clip plays with audio, in sync, frame-exact**
- **Do:** 1. Import a 1080p movie with sound. 2. Play with Space; use J / K / L (L again for 2×, 4×). 3. Scrub the playhead. 4. Pause and step with ← / → and ⇧← / ⇧→.
- **Expect:** sound in sync with the picture; J/K/L reverse, pause and speed up; scrubbing follows the pointer; each arrow press moves exactly one frame (ten with ⇧).
- **Source:** spec §10 step 4; #47.
- **Last run:**

**PB-2 — Playback holds 60 fps**
- **Do:** 1. Turn on the timing log (Setup 4). 2. Play the 1080p movie for a minute at View ▸ Preview Quality ▸ Full.
- **Expect:** no visible stutter; the log's average stays under 16.7 ms and its worst rarely passes it.
- **Source:** spec §10 step 5; #47.
- **Last run:**

**PB-3 — Preview Quality is actually faster**
- **Do:** 1. With the timing log on, play the same span at Full, then at Quarter. 2. Repeat with a drop shadow on the clip.
- **Expect:** Quarter's average is clearly lower than Full's. With a shadow, the gap is smaller (shadow passes run at canvas size; known). At Half and Quarter the picture is Full's, softer: the same framing, nothing shifted or cropped.
- **Source:** #47, #91.
- **Last run:**

**PB-4 — The two previews agree, and the preview window remembers where it was**
- **Do:** 1. Press ⇧⌘P on the real keyboard (View ▸ Preview Window). 2. Play, pause, scrub; compare it with the main preview side by side. 3. Drag the preview window to a second display, quit, relaunch, reopen it.
- **Expect:** both previews show the same frame at every pause; the window comes back on the second display, at the same size.
- **Source:** #47.
- **Last run:**

**PB-5 — A nest plays once open**
- **Do:** 1. Select two clips, Clip ▸ Nest (⌘G). 2. With the nest selected press ⌘↓ on the real keyboard; play. 3. Press ⌘↑.
- **Expect:** inside the nest, sound plays and the frame rate is smooth; ⌘↓ and ⌘↑ open and close it from the keyboard.
- **Source:** #47.
- **Last run:**

**PB-6 — A saved project opens quickly; a relinked clip updates on screen**
- **Do:** 1. Save a project holding the long recording; quit; reopen it. 2. Move one of a project's media files to another folder; reopen the project; relink it in the Relink… sheet it offers. 3. In the Media tab, Relink… a 10 s media to `AV.mov`. 4. Move two of a project's video files away and reopen it; in the Missing media sheet Locate… `toneA.m4a` for one and a video file for the other; press Relink. 5. In the Media tab, Relink… a media with sound (a clip on it showing a waveform) to `A.mov`. 6. File ▸ Add Media… two files that are not media (two text files renamed `.png`).
- **Expect:** the reopen is quick, with no long re-analysis. After relinking, the clip's filmstrip redraws with the file's frames. After step 3, the row reads 5 s, and the whole-file clip ends at 5 s. After step 4, the video file relinks, and then an alert sheet shows the refusal in the core's own words ("… is video media and … is audio: relink it to a file of the same kind …"); with two refused files, a second alert follows the first once it is dismissed. After step 5, the clip's waveform goes at once. After step 6, an alert names the first file, and once it is dismissed a second names the other.
- **Source:** #47; step 3, #63; steps 4–5, #180; step 6, #195.
- **Last run:**

**PB-7 — Waveforms have no gaps**
- **Do:** 1. Import an AAC file, a WAV file and a recording made by Frame Job. 2. Look at each clip's waveform at M and L track height. 3. On the long recording, open Clip ▸ Remove Silences… while it is still being analysed.
- **Expect:** no gap or flat tail where there is sound. While decoding, the sheet names the file ("The waveform is still being analysed for …") until the decode finishes.
- **Source:** #47 (#23).
- **Last run:**

**PB-8 — A project whose media moved opens and offers Relink**
- **Do:** Use the installed or current build, and note which `Frame Job.app` actually opened the file (its path in the Dock menu or Activity Monitor). 1. Save a project with two clips; quit. Move the `.framejob` and its media together into a new folder, then open it from the Finder with right-click ▸ Open With ▸ Frame Job. 2. Move a media file while the project is OPEN in Frame Job, wait for an autosave, quit, and reopen it. 3. Move a media file to another volume (an external drive or a disk image), unmount it, and reopen the project.
- **Expect:** each time, the project opens. Media that is still findable plays. Media that is gone shows slates, with the Missing media sheet offering Locate… and Relink. Never an open failure, a hang or a crash.
- **Source:** #131 (the owner's report of 2026-09-26, not reproduced by the agents). On a failure, add to #131 which app opened the file and exactly what happened: an alert and its text, a hang, a crash, or no window.
- **Last run:**

**PB-9 — A VP9 MP4 plays, in sync, and scrubs**
- **Do:** 1. Make a VP9 MP4 with sound, e.g. `ffmpeg -f lavfi -i testsrc2=size=1280x720:rate=30:duration=10 -f lavfi -i sine=frequency=440:duration=10 -c:v libvpx-vp9 -pix_fmt yuv420p -c:a aac vp9.mp4`, or use a VP9 download from the web in an MP4. 2. Drop it into a project and place it. 3. Play it in the preview, then scrub the playhead across it and step with ← and →.
- **Expect:** it imports with no alert, plays with its sound in sync, and every scrub and step shows the right picture; the filmstrip fills in.
- **Source:** #216 (issue batch B72; `codec_import_proof.py` scripts import, frames and export).
- **Last run:**

**PB-10 — Real WebM and MKV files import, play in sync, scrub and export**
- **Do:** 1. Get three real files: a YouTube VP9 WebM (e.g. from `yt-dlp -f 'bv*[ext=webm]+ba[ext=webm]'`), a Chrome screen recording (a page using `MediaRecorder`, or any site that saves a `.webm` recording) and an OBS recording saved as MKV with sound. On an M3 or later Mac, also an AV1 WebM. Make a Vorbis WebM beside them: `ffmpeg -f lavfi -i testsrc2=size=640x360:duration=10 -f lavfi -i sine=frequency=440:duration=10 -c:v libvpx-vp9 -c:a vorbis -strict -2 -ac 2 v.webm`. 2. Drop each into a project with no ffmpeg setting changed, and place it. 3. Play it, scrub across it and step with ← and →. 4. Export the project as H.264 and play the export.
- **Expect:** each imports with no question and no alert, as a `.mov` under `~/Library/Application Support/Frame Job/Rewrapped/`. It plays with its sound in sync, every scrub and step shows a picture, and the export plays in sync. The Vorbis WebM imports the same way and plays with its sound in sync.
- **Source:** #216 (issue batch B73, spec §11 #216-R; `container_rewrap_probe.py` and `container_import_proof.py` script generated files only); Vorbis by issue batch B77 (spec §11 #228-V).
- **Last run:**

**PB-11 — A long WebM or MKV copy shows its progress and can be cancelled**
- **Do:** 1. Make or get a WebM or MKV of 2 GB or more (e.g. `ffmpeg -f lavfi -i testsrc2=size=1920x1080:rate=30:duration=1200 -f lavfi -i sine=frequency=440:duration=1200 -c:v libvpx-vp9 -b:v 12M -deadline realtime -cpu-used 8 -c:a libopus big.webm`); if a copy of it is already in `~/Library/Application Support/Frame Job/Rewrapped/`, delete it first. 2. In an open project with a text clip, choose File ▸ Add Media… and pick it with a short `.mov`; as soon as the window appears, double-click the text clip on the canvas and type, then press Escape. 3. Click into the copy window, press Escape. 4. Add the same file again and let it finish. 5. Delete its copy, quit, and open the file from the Finder with Open With ▸ Frame Job; press Cancel.
- **Expect:** a small "Copying Movie" window appears about a second after the copy starts, naming the file, with a moving bar, "`<copied>` of `<total>`" and Cancel. It does not take the keyboard: the typing and the first Escape reach the text editor, and the copy goes on. After the click into the window, Escape cancels: the button reads "Cancelling…", the window closes, no alert appears, the `.mov` is added and the WebM is not, and `Rewrapped/` holds no `.partial.mov`. The second import shows the window and ends with the file added; a third import of it adds it at once with no window. The Finder open shows the window in front with the keyboard, and its Cancel opens no project and shows no alert.
- **Source:** #228 (issue batch B76, spec §11 #228-P; `container_rewrap_probe.py` C20–C30 script the copy, the doors and the Cancel, never the window on screen).
- **Last run:**

**PB-12 — A WebM or MKV keeps its own name, Reveal in Finder shows it, and a deleted copy comes back**
- **Do:** 1. Make a WebM of 2 GB or more as in PB-11 (`big.webm`), or use PB-11's; delete any copy of it in `~/Library/Application Support/Frame Job/Rewrapped/`. 2. Add it to a project, place it and save. 3. Look at its row in the Media tab and at the clip's name on the timeline; hold the pointer over the row. 4. Right-click the row ▸ Reveal in Finder. 5. Quit. In the Finder, delete its `.mov` in `Rewrapped/` (Move to Trash; do NOT empty the Trash). 6. Open the project again; let the copy finish. 7. Play the clip.
- **Expect:** the row and the clip are named `big.webm`, not `big-<16 hex>.mov`. The tooltip's first line is "`<the WebM's path>` — copied into Frame Job's Rewrapped folder.", above the drag hint. Reveal in Finder selects the WebM, not the `.mov`. On reopening, the "Copying Movie" window appears about a second in, and when it closes the project shows no missing badge and no Missing media sheet; the clip plays from a new `.mov` in `Rewrapped/` (Reveal in Finder still shows the WebM), and the `.mov` in the Trash is left there.
- **Source:** #228 (issue batch B78, spec §11 #228-O; `container_rewrap_probe.py` O31–O43 and `container_import_proof.py` M8–M11 script the name, the tooltip text, the reveal URL and the re-copy, never the window, the tooltip or Finder on screen).
- **Last run:**

**PB-13 — An MKV the ffmpeg step converts copies its VP9 video, keeps its own name and steps frame by frame**
- **Do:** 1. Make an MKV: `ffmpeg -f lavfi -i testsrc2=size=640x360:rate=30:duration=10 -f lavfi -i sine=frequency=440:duration=10 -c:v libvpx-vp9 -pix_fmt yuv420p -c:a flac v.mkv`. 2. Quit Frame Job and launch it with `open "build/Build/Products/Release/Frame Job.app" --args -RCFFmpegImport ask`. 3. Drop the MKV into a project and read the question; press the first button. 4. Place the clip, play it, scrub across it and step with ← and →.
- **Expect:** the question says the video can be copied as it is and the flac soundtrack has to be re-encoded to AAC. The Media tab row and the clip are named `v.mkv`. It plays with its sound in sync, every scrub shows a picture and every single-frame step shows a new one.
- **Source:** #227, #233 (issue batch B80, spec §11 #227 and #233; `ffmpeg_rewrap_proof.py` scripts the plan, the copy's frame times, the original and the fallbacks on generated files, never the question, the names or playback on screen).
- **Last run:**

**PB-14 — A ruler scrub is heard, without clicks, and goes quiet on a hold and on mouse-up**
- **Do:** 1. Place `samples/Rode-usb-mic.m4a` (or any recording of speech) on the timeline, and a music or tone clip on a second track under it. 2. Drag the playhead slowly along the ruler across a sentence, then quickly, then leftwards. 3. Stop mid-word and hold the mouse still for two seconds; then let go. 4. Click once on the ruler. 5. Mute the speech track and scrub again; unmute it, set the clip's volume to 25 % and scrub again. 6. Play, pause, and press ← and →; click a marker in the Document tab's Markers list.
- **Expect:** each drag plays the speech under the playhead in short pieces, words recognisable at a slow drag, with no clicks or pops between pieces; the music under it is heard as well. Dragging left plays each piece forwards. On the hold, the sound stops within about a tenth of a second and stays silent; nothing plays after the mouse-up. A single click plays one short piece. With the track muted the speech is not heard; at 25 % it is quieter. The level meter does not move while scrubbing. Play, the arrow keys and the marker click play no scrub sound (playback plays as before).
- **Source:** road map "audio" AP13 (spec §11 AU-130…AU-136; `scrub_audio_probe.py` scores the scheduler, the window, the reader and the queue, never the sound on the Mac's output).
- **Last run:**

**PB-15 — Loop goes round at the timeline's end, with its sound**
- **Do:** 1. Put one clip with sound alone on a timeline. 2. Click **Loop** in the toolbar. 3. Press Home, then Space, and watch at least three passes.
- **Expect:** playback goes round until you stop it, and the sound plays across each wrap. The picture shows no black flash at the wrap.
- **Source:** #466 (spec §4.1); `docs_bugs_b1_proof.py` L1–L5 and `playhead_echo_probe.py` `loopend·1`–`·11` score the playhead through Motion Preview, `play_preview` and `editor.toggleLoop`, never the real button, the keys or the sound. #537, #520 (open, held): the playhead still holds about 0.5 s when playback starts from paused (#537), and about 0.5–0.7 s at each wrap (#520); `ai_docs_r2a_proof.py` H rows time the player's clock as MEASURE rows.
- **Last run:**

**PB-16 — A package whose project.json is a folder shows a message, and the app stays open**
- **Do:** 1. With a project open, make a copy of a saved `.framejob` package. In Terminal, replace the copy's `project.json` with a folder of that name. 2. Choose File ▸ Open… and pick the copy. 3. Double-click the copy in the Finder.
- **Expect:** each time an alert reads "`<name>` does not contain a readable project.json.", Frame Job stays running and the other window stays open.
- **Source:** #482; `docs_bugs_b2_proof.py` P1–P7 score `open_project`, whose refusal shows no alert: the proof cannot show this alert without putting a window in front of you.
- **Last run:**

**PB-17 — A folder dropped on the Media tab adds the media files in it**
- **Do:** 1. Make a folder holding two movies, a `.txt`, a subfolder with a movie in it, and a hidden movie (`cp A.mov .h.mov` in Terminal). 2. Drag the folder from the Finder onto the Media tab. 3. Choose Edit ▸ Undo. 4. Drag the folder onto the Media tab together with another movie.
- **Expect:** while dragging, the pointer shows the copy badge; the two movies are added in the Finder's order as one undo step, "Add 2 Media Files", with no alert; the undo takes both out; the mixed drop adds three.
- **Source:** #497; `docs_bugs_b5_proof.py`'s D rows reach the drop's handler through a stub drag, not a Finder drag.
- **Last run:**

**PB-18 — A title after the last video plays, and the playhead stays on it**
- **Do:** 1. Put a 10 s movie on the timeline, then a text clip from 10 s to 15 s on the same track. 2. Click the ruler at 12 s. 3. Press Space, and let it play. 4. Click the ruler at 12 s again, and change the text's position in the inspector while paused there.
- **Expect:** the playhead stays at 12 s after the click and after the edit, the title shows there, and playback runs on to 15 s.
- **Source:** #523; `ai_docs_a1_proof.py` P1–P7 seek over MCP (`set_playhead`, `play_preview`'s `seek_to`), never with a mouse.
- **Last run:**

**PB-19 — Closing projects gives their memory back**
- **Do:** 1. Open Activity Monitor and find Frame Job's Memory and Threads columns. 2. Open five projects that each hold a movie with sound, and play each for a moment. 3. Note both figures. 4. Close four of them by the window's close button, wait ten seconds, and read the figures again.
- **Expect:** Threads falls by about twenty and Memory by tens of megabytes; neither stays where it was with five open.
- **Source:** #568, #592, spec §11 #568 and #592 (`document_close_probe.py` scores the player, the editor leaving its window by `close_project`'s door and by the close button, and the editor freed while the window is held; `open_documents_proof.py` O4 and O5 score the threads and the memory falling, and O6 counts no editor left, all in an instance driven in the background over MCP). A front app with a person at it, closing by the button, is measured only here.
- **Last run:**

**PB-20 — Inserting a graphic keeps the picture on the canvas**
- **Do:** 1. Paused on a photo, choose Insert ▸ Graphic… and insert a Title card. 2. Move the playhead later and insert a Lower third. 3. Press ⌘Z. 4. Insert one more graphic and drag the playhead at once. 5. Open View ▸ Preview Window and repeat steps 1–4 there.
- **Expect:** the old picture stays until the new one appears, with no black frame, no shift in colour or brightness, nothing upside down or resized, and the picture following the drag.
- **Source:** #654, spec §11 #654; `insert_flash_probe.py` reads the player layers and the hold layer, never the screen.
- **Last run:**

**PB-21 — A chroma key on real green-screen footage**
- **Do:** 1. Put S-KEY1 (`samples/README.md`: you before a green cloth; any evenly lit green- or blue-screen clip of your own will do) on a track in front of a photo or another clip. 2. Select it, open Chroma Key in the Clip tab's Picture sub-tab, choose Pick from Canvas and click the cloth beside your shoulder. 3. Play it through standing still, turning and leaning. 4. Tune Tolerance until no cloth is left, then Softness for the edge, then Spill for any green fringe, stepping through hair, shoulders and the cloth's creases and shadows as you go.
- **Expect:** the pick turns the key on at the cloth's colour, and the clip behind shows through it. After tuning, the clip behind shows wherever the cloth was, with no green patches in its creases or shadows and no holes in you; the edge follows hair and shoulders with no hard cut-out line and no green rim; it does not crawl or sparkle while you move or stand still.
- **Answer:** is the key one you would publish? How much of the cloth did the pick alone clear, and which Tolerance, Softness and Spill did you end on, against the 20 %, 10 % and 50 % a new key starts at?
- **Source:** the owner, 2026-12-31 (Chroma Key had no manual check; its defaults were put to nobody); `designs/features/chroma-key.md`; spec §4.3b, §5.2a. The proofs hold the key's arithmetic and the section's chrome, never how an edge looks.
- **Last run:**

**PB-22 — A real click picks the screen, and a second pick still reads it**
- **Do:** 1. On PB-21's keyed clip choose Pick from Canvas again and click where the cloth was, now a hole showing the clip behind. 2. Choose it once more and click a shadowed part of the cloth. 3. Start a pick and press Esc; start another and click outside the canvas, then on the picture. 4. Drag the inspector's edge so the preview changes size, and do step 2 again.
- **Expect:** while a pick is ready the preview reads "Click to pick the key color · Esc to cancel". Step 1 leaves Key Color the cloth's green, not the colour of what shows through the hole, and keeps your Tolerance, Softness and Spill; step 2's swatch turns to the darker green under the pointer; Esc ends the pick; the click outside the canvas beeps and the pick stays ready. At either preview size the colour picked is the one under the pointer's tip.
- **Source:** #753 (the owner's ask of 2026-12-28, spec §11 #753); spec §4.2. No script clicks the real canvas with a real pointer.
- **Last run:**

**PB-23 — A harder key: uneven light, fine hair, phone video, a blue screen**
- **Do:** With whatever you have of these, key each as in PB-21: a screen lit unevenly or creased; loose or fine hair against the screen; hands moving fast; a clip a phone compressed hard; a blue screen (pick it, the key starts green). Then take the key off and choose Clip ▸ Remove Background on the same clips.
- **Expect:** a verdict, not a pass: where the key holds, where no setting of Tolerance, Softness and Spill gives a clean edge, and whether Remove Background does better there.
- **Answer:** should Frame Job handle the cases that failed, or is an evenly lit screen, with Remove Background for the rest, enough? Is a quick way to choose blue wanted?
- **Source:** the owner, 2026-12-31; `designs/features/chroma-key.md` (no record says how good the key must be, and a blue screen is named only in the feature map).
- **Last run:**

**PB-24 — A consolidated project opens with its originals gone**
- **Do:** 1. Save a project that uses real footage from two or more folders; if you have them, include a screen recording made with the cursor Separate, a clip whose look uses a `.cube` LUT, and a WebM or MKV file. Play it once. 2. Choose File ▸ Consolidate Media… and read the sheet's report; choose Show in Finder. 3. Quit Frame Job and move every original out of the folder the project found it in (move, do not delete). 4. Open the package from the Finder, play it through and export it.
- **Expect:** the report's count and size match what the package's `media` folder holds. The project opens with no Missing media sheet and no slates; every clip plays with its sound; the look, the drawn cursor and the WebM or MKV clip are as they were; filmstrips and waveforms are there without being made again; the export looks and sounds like the project did in step 1.
- **Source:** the owner, 2026-12-31 (Consolidate Media had no manual check); `designs/features/consolidate-media.md`; spec §5.6, §4.3c. The proofs consolidate generated files over MCP, never a real project opened from the Finder.
- **Last run:**

**PB-25 — A consolidated package opens on another Mac**
- **Do:** 1. Copy PB-24's consolidated package, and nothing else, to a Mac that has never held the footage (AirDrop, an external drive or a file share). With one Mac only, open the copy from another user account, which cannot reach the originals in your home folder. 2. Open it there in Frame Job (on another Mac, the published build). 3. Play it, scrub it and export it. 4. Rename the package in the Finder and open it again.
- **Expect:** it opens with no Missing media sheet and no slates, and every clip plays with its sound; the Media tab's rows point inside the package (Reveal in Finder shows its `media` folder); the export is whole; the renamed package opens the same way.
- **Answer:** did anything have to be relinked, found or made again on the other Mac? Name it.
- **Source:** the owner, 2026-12-31; spec §5.6 ("the package becomes the whole edit"); spec §11 #743; the site's Consolidate Media page ("move it to another Mac"). No script has a second Mac.
- **Last run:**

**PB-26 — Cancelling a consolidate part way leaves a project that opens, and a second run finishes it**
- **Do:** 1. Save a project with several large files (a few gigabytes) to a volume other than the footage's, such as an external drive, so the copy takes long enough to watch; on the footage's own volume the copies are made at once. 2. Choose Consolidate… at the foot of the Media tab and watch the sheet. 3. Press Cancel while the second file copies; read the report and close it. 4. Play the timeline, save, quit, and reopen the project. 5. Run the command again. 6. Choose Edit ▸ Undo and play.
- **Expect:** the bar moves steadily and the sheet names the file being copied; after Cancel the sheet reads "Stopping…" until that file is done, then "Stopped before the rest."; the project plays every clip, before and after the reopen; the second run copies only the files the first left; after the undo ("Consolidate Media") the project still plays, from the originals.
- **Source:** the owner, 2026-12-31; spec §5.6 ("the project still opens"), §4.3c. The proofs' copies finish too fast for a person's Cancel to land in the middle.
- **Last run:**

**JOB-3 — A short lifted from a real long edit opens at once and plays as the range did**
- **Do:** 1. In a real long edit (S-PC1's when it exists; until then your longest project, with captions, a graphic and a transition) set In and Out around a minute of it, one edge inside a clip and the other, if you can, where music is ducked under speech or inside a transition. 2. Play the range. 3. Choose File ▸ New Project from Range… and note how long the new window takes to appear. 4. Play the new project from its start to its end.
- **Expect:** the window opens in a moment with no sheet, named "<the long edit's name> (range)"; its filmstrips and waveforms are there at once and nothing is measured again; it plays the picture and the sound the range played, with no click, jump in level or missing fade in its first and last half second; the long edit's window is as it was, and its Edit ▸ Undo does not name the command.
- **Answer:** how long did the window take on the real project, and did either edge sound different from the range?
- **Source:** the owner, 2026-12-31 (New Project from Range had no manual check); road map creator-jobs CJ5a and CJ5b, spec §11 CJ-50, CJ-51, CJ-52 (`derived_proof.py` compares exports of generated media away from 0.1 s at each end; the time on a real two-camera project is owed).
- **Last run:**

**JOB-4 — The lifted project stands on its own**
- **Do:** 1. In JOB-3's new project open the Edit menu before touching anything. 2. Make an edit, save the project under a name of its own and close it. 3. Make another from the same range and close it without saving. 4. Quit, open the saved short from the Finder and play it. 5. Open the long edit and play the range again.
- **Expect:** Undo is dimmed until your first edit, so nothing leads back to the whole timeline; closing the unsaved one asks whether to save; the saved short opens from the Finder and plays, from the long edit's own media files (Reveal in Finder on a Media row shows the same file in both; no copy was made); the long edit plays as before.
- **Source:** road map creator-jobs CJ5b, spec §11 CJ-51, CJ-52 (the owner's answer of 2026-11-01: the range is the new project's first state).
- **Last run:**

**JOB-5 — A range that cannot be kept says why in words you can act on**
- **Do:** 1. Set a range with one edge inside a nest clip and choose File ▸ New Project from Range…. 2. Set a range over a stretch where nothing plays, and choose it. 3. Set In and Out on the same frame, and choose it.
- **Expect:** each time Frame Job beeps and no window opens; in steps 1 and 2 the inspector's foot gives the reason as a sentence, naming the clip or the stretch.
- **Answer:** the sentences name clips by number and give times in ticks: could you act on them, or should they give timecode? What, if anything, did step 3 show at the inspector's foot?
- **Source:** road map creator-jobs CJ5b, spec §11 CJ-50, CJ-52; `designs/features/new-project-from-range.md` (nobody was asked about ticks in a person's refusal, and the same-frame range was never checked in the app).
- **Last run:**

**JOB-60 — Remove Background's edges**
- **Do:** On S-TH1, S-TH2 and S-TH5 (`samples/README.md`; until they exist, any recording of yourself in a busy room with hair, glasses and moving hands), turn Remove Background on and wait for Status to read Ready. Step through hair, hands in motion, glasses and the outline against the room at Edge −0.5, 0 and 0.5.
- **Expect:** the outline stays on the person and follows hair without a dark rim round it; it doesn't crawl or sparkle while a still person talks, over a plain wall and over a busy room; Edge moves it in and out.
- **Source:** road map creator-jobs CO4, spec §11 CO-40, CO-44; the verdict decides whether a matting-model candidate is filed (CO-1). Best is not checked: none exists (CO-41).
- **Last run:**

**JOB-61 — Remove Background plays smoothly**
- **Do:** Place a 1080p camera clip of yourself above a 4K screen recording. Set `video.cutout` on it (`set_video {cutout: {}}`) and wait for its person masks to be made. Play 30 s from several points, at Full and at Half Preview Quality; then turn the cutout off (`set_video {cutout: null}`) and play the same stretches.
- **Expect:** no stutter or dropped frames beyond what the same timeline shows with the cutout off; the person's edge stays on the person as they move.
- **Source:** road map creator-jobs CO2a2, spec §11 CO-27.
- **Last run:**

**JOB-62 — A paused picture is cut out without pressing play**
- **Do:** Pause on a 1080p camera clip of yourself, set its cutout over MCP (`set_video {cutout: {}}`) and watch the preview without touching anything.
- **Expect:** the paused picture shows the clip whole first, then cut to the person — without pressing play — within the analysis time (about the clip's own length).
- **Source:** road map creator-jobs CO2b, spec §11 CO-22 (d).
- **Last run:**

**JOB-63 — A title behind the person has no halo at the edge**
- **Do:** Place a camera clip of yourself talking (S-TH1 when it exists) and, with the playhead on it, choose Insert ▸ Text Behind Subject; type a large word into the title and move it so the letters pass behind your head and shoulders. Play it, then set the clip's Remove Background Feather to 25 % and play again.
- **Expect:** the letters disappear behind you where you are and show where you are not, with no bright or dark halo or gap along your outline where the soft edge meets the letters, at Feather 0 and at 25 %; the room behind you stays whole.
- **Source:** road map creator-jobs CO5, spec §11 CO-50, CO-51, CO-56 (`co5_proof.py` scores the cut on bar-code masks, never a real person's edge on screen).
- **Last run:**

**JOB-64 — A layout switch reads as deliberate**
- **Do:** On a screen recording with its camera on the "Camera" track (S-ST1 when it exists), put the playhead mid-sentence and choose Clip ▸ Camera Layout ▸ Circle ▸ Bottom Right, then a few seconds later Side by Side, then Camera Full, then Corner ▸ Bottom Right. Play it through.
- **Expect:** each switch moves the camera and the screen together in half a second, easing out and in, and reads as a deliberate cut in the edit rather than a jump or a slow drift; the circle is round, the corners square or rounded as chosen, and nothing flashes at either end of a switch.
- **Source:** road map creator-jobs CO6, spec §11 CO-60, CO-61, CO-67 (`co6_proof.py` scores the numbers, never how the move feels).
- **Last run:**

**JOB-65 — The camera fades out in pauses and back before speech**
- **Do:** On a screen recording with its camera on one track and the microphone on another (S-ST1 when it exists; any recording of yourself talking with pauses), select the camera and turn on Hide While Silent in the Picture sub-tab, Speech from the microphone at the defaults. Play through several pauses, short and long; then set Fade to 0 and to 1 s and play again.
- **Expect:** the camera stays through short breaths between words, fades out in a real pause and is fully back just before you speak again, never cutting off the first word; the fade reads as smooth at the default and as a cut at 0; the teal line on the clip matches what plays.
- **Source:** road map creator-jobs CO9, spec §11 CO-90, CO-91, CO-95 (`co9_proof.py` scores the gate's numbers on a white camera, never how the fade looks over a real face).
- **Last run:**

**JOB-66 — A portrait photo's cutout stays on the hair**
- **Do:** Add a portrait photo of a person with loose hair as an image clip over a contrasting colour, turn on Remove Background with Subject **Person**, and look at the outline at Edge −0.5, 0 and 0.5; then set Subject to **Foreground** and look again at the three Edges.
- **Expect:** with both subjects the outline stays on the hair and the person — no halo of the old background around the head, no bites out of the hair or shoulders — pulling in at −0.5 and out at 0.5 without jumping; Foreground keeps anything the person holds as well.
- **Source:** road map creator-jobs CO10b, spec §11 CO-105, CO-107, CO-109 (`co10_proof.py` scores the cut's shares of a 256 × 256 photo, never how its edge looks on hair).
- **Last run:**

**JOB-51 — Switch by Speaker on a real episode**
- **Do:** On a real two-person episode of ten minutes or more (S-PC1 when it exists: a camera and a microphone each, and a wide if one was filmed), select every camera and microphone clip, run Clip ▸ Synchronize Audio, then Clip ▸ Switch by Speaker… at the defaults and press Switch. Play the Program track through.
- **Expect:** each cut lands just before the new speaker's first word; a short reply ("right", "sure") does not cut; the wide shows while both talk at once; no shot ever shows a listener who says nothing during it. Your verdict is spec §11 SW-29.
- **Source:** road map creator-jobs SW2b, spec §11 SW-23, SW-26, SW-29 (`switch_speaker_proof.py` scores F-TURNS' synthetic voices, never a real room).
- **Last run:**

**JOB-52 — The Program track plays without a hitch**
- **Do:** Play a Program track that Switch by Speaker cut, thirty cuts or more, over 4K cameras.
- **Expect:** no visible hitch or frozen frame at any cut, and the sound uninterrupted across every cut.
- **Source:** road map creator-jobs SW2b (SW2c's question, SW-28; SW0's SW-S2 measured rebuild times, never what a person sees).
- **Last run:**

**JOB-58 — Switch Angle on a real shot stays in sync and keeps its cuts**
- **Do:** 1. On the Program track JOB-51 made (S-PC1 when it exists; until then any two cameras filmed together and lined up with Clip ▸ Synchronize Audio), select one shot that starts and ends in the middle of a sentence and choose Clip ▸ Switch Angle ▸ and the other camera. 2. Play across both of the shot's cuts. 3. Do the same on a shot with a dissolve at each edge. 4. If one camera stopped and started during the recording, switch to it on a shot that spans the stop. 5. Undo each.
- **Expect:** from the shot's first frame to its last the new camera's lips match the words, as they did on the old shot; both cuts fall where they were; the dissolves are still there and look as they did; a shot that became several pieces plays as one, with no flash, black frame or repeated frame where they meet; one undo ("Switch Angle") brings each old shot back.
- **Source:** the owner, 2026-12-31 (Switch Angle had no manual check); road map creator-jobs SW1, spec §11 SW-13, SW-14, SW-15 (`switch_pieces_proof.py` compares generated files byte for byte, never a real room's lips and words; SW-16 recorded no manual check).
- **Last run:**

**JOB-59 — Picking shots by hand from the submenu is workable**
- **Do:** On the same Program track re-pick ten shots one after another from Clip ▸ Switch Angle ▸: some while Switch by Speaker's camera tracks are hidden, one on a shot you gave a punch-in or a grade first, and one short shot with a dissolve at an edge.
- **Expect:** the submenu names the cameras as their tracks are named, front track first, and is still full while the camera tracks are hidden; after each switch the new piece is selected; the shot with the punch-in or grade comes back as the new camera's clip has it, without yours; where a dissolve could not be kept the cut is plain and the Edit menu's undo item reads "Switch Angle (transition removed)".
- **Answer:** is a trip to the submenu for each shot acceptable for a repair after Switch by Speaker, or should picking by hand be quicker before there is an Angle Viewer? Did you notice the dropped dissolve without reading the Edit menu?
- **Source:** road map creator-jobs SW1, spec §11 SW-13 (no key, the owner, 2026-11-01), SW-14; `designs/features/switch-angle.md` (no record says how much hand-picking the menu is meant to carry, or whether an undo step's name is notice enough of a dropped transition).
- **Last run:**

**JOB-31 — Follow Subject's framing feels like a camera operator's**
- **Do:** On a 1080 × 1920 project, put a landscape talking-head recording on the timeline (S-TH1 (`IMG_0181.MOV`), or T1 when it exists: one person who sways, turns, leans out of frame and comes back), select it, choose Clip ▸ Follow Subject… at Subject, 100 % and Show Whole, and press Follow. Play it through, then try Faces and 125 %.
- **Expect:** the frame stays put while the person sways, moves only when they really move, never fidgets or trails behind them, eases out to the whole picture over the blurred copy when they leave and back once they return, and cuts with the picture at each shot change — the moves a camera operator would make. Follow Subject's shipped setting moves the frame about 8.5 times a minute on a talking head with movement (8.45 on S-TH1): judge whether that feels busy.
- **Source:** road map creator-jobs VR2b2, spec §11 VR-29 (k), VR-22, VR-23 (`vr2b_proof.py` scores the edit against canned faces, never how the framing feels), CJ7b (the owner's ruling on VR-S2).
- **Last run:**

**JOB-32 — Follow Subject's two-shot**
- **Do:** On a 1080 × 1920 project, frame a landscape two-person recording (S-PC3 when it exists: two people side by side who lean together and apart) with Clip ▸ Follow Subject… at Subject, 100 %. Play it through.
- **Expect:** while both fit in the tall frame they are framed together; when they do not, one of them is followed (the owner's answer) and the frame does not ping-pong between them.
- **Source:** road map creator-jobs VR2b2, spec §11 VR-29 (k), VR-24 (g) (no script judges a real two-shot).
- **Last run:**

**JOB-33 — Make Vertical Version holds up on a phone**
- **Do:** Take a 1080p landscape edit and a 4K one, each with a talking head, a title and a picture-in-picture (T1 and T2 when they exist). On each choose File ▸ Make Vertical Version… at 9:16 with the defaults (Subject, 100 %, Show Whole, Make a copy) and press Make, then export the copy and watch it on a phone.
- **Expect:** faces stay framed; titles and pictures-in-picture stay legible and inside the frame; the blurred copies read as deliberate, not as a mistake; the 1080p source's ×1.78 enlargement is acceptable, and the 4K source is visibly sharper.
- **Source:** road map creator-jobs VR3b, spec §11 VR-39 (k), VR-32 (`vr3_proof.py` scores placements, never how the version looks on a phone).
- **Last run:**

**JOB-34 — Re-laid captions and graphics look intended on 9:16 and 1:1**
- **Do:** Take a landscape edit with word captions in two styles (for example Highlight with Fill and Pill with Slide, from File ▸ Generate Captions…), one Subtitles track, and full-frame graphics: a Lower third and a Title card from Insert ▸ Graphic…, plus a Lower third copied from a project made before 2026-11-03 if you have one. Choose File ▸ Make Vertical Version… at 9:16 and press Make; on the landscape project again, change the canvas to 1080 × 1080 on the Document tab and choose File ▸ Re-lay Captions for This Canvas. Play both through and watch the 9:16 export on a phone.
- **Expect:** every word caption page fits the narrow frame on its row, reads as made for it (no orphan word on a page of its own where the landscape page had none), stays on the words it times, keeps any word you corrected by hand, and sits where that style sits; the Subtitles track is named as kept in the summary or the sheet, and its cues are where the canvas change put them; the text presets (Text ▸ Presets ▸ Caption) on the 9:16 copy sit a quarter of the height below centre; in the 9:16 copy the lower third and the title card are laid out for the tall frame (inside it, not 1.78 times too big, the title wrapped to fit), the old Lower third copy draws as the current one does and the summary named it as updated, and the 1:1 canvas draws them as the landscape project did, only smaller.
- **Source:** road map creator-jobs VR4a, VR4b, spec §11 VR-40, VR-41, VR-45, VR-46, VR-42, VR-43, VR-44, VR-47 (`vr4_proof.py` and `vr4b_proof.py` score the pages' timing, measure and placement and the graphics' sizes, positions and texts, never how they look on a phone).
- **Last run:**

**JOB-35 — The vertical trial**
- **Do:** When T1 (the talking head) and T2 (the screen tutorial) exist, make each one's 9:16 version with File ▸ Make Vertical Version… and the defaults, lower thirds and title cards included, export it and watch it through on a phone as a viewer would. Then make an edit to the landscape master and make the vertical version again.
- **Expect:** a verdict, recorded as spec §11 VR-38: whether the framing, the whole-shot treatment, the captions and the graphics are what you would post as they are, and whether re-making the copy after a master edit costs you anything (which may withdraw CJ0a's question 8's yes before VR7a starts).
- **Source:** road map creator-jobs VR4b, spec §11 VR-38, VR-47 (the trial's verdict, which no script can give).
- **Last run:**

**JOB-36 — A screen recording's vertical version is readable on a phone**
- **Do:** When S-ST2 (a real screen recording made with Frame Job, its cursor file beside it, with clicks and typing) exists, make its 9:16 version with File ▸ Make Vertical Version… and the defaults, export it and watch it through on a phone, then run the same with Clip ▸ Auto Zoom… applied first. Skipped by name while S-ST2 does not exist.
- **Expect:** the pointer stays in view and the frame lands on each click before it happens, moves calmly (no hunting after small motions), holds still while you type, and the text the cursor points at is readable at phone size; the auto zoom is replaced, not stacked on the framing.
- **Source:** road map creator-jobs VR5, spec §11 VR-50, VR-52, VR-55 (how it reads on a phone, which no script can give).
- **Last run:**

**JOB-37 — A two-shot's vertical version follows whoever is talking**
- **Do:** When S-PC3 (two people in one wide shot, a microphone each) exists, put the wide and both microphones on a 1920 × 1080 timeline (Clip ▸ Synchronize Audio first), choose File ▸ Make Vertical Version… at 9:16 with Follow Speaker and both microphones ticked, and check each Faces row names that microphone's person. Make, then play the copy and its export through on a phone. Skipped by name while S-PC3 does not exist.
- **Expect:** each change of speaker cuts to the person now talking near their first word, a reply under 2 s does not cut away and back, both are framed together when both talk and fit, silence keeps the last speaker, the sheet's match was right or said it could not tell, and the framing agrees with Switch by Speaker about who is talking.
- **Source:** road map creator-jobs VR6b, spec §11 VR-60, VR-61, VR-64, VR-66 (no script judges a real two-shot; VR-S3's S-PC3 arm owed).
- **Last run:**

**JOB-39 — A screen recording and its camera, stacked, read well on a phone**
- **Do:** When S-ST1 (a real screen recording with its camera beside it, made with Frame Job) exists, switch its camera to Side by Side with Clip ▸ Camera Layout ▸ for part of it (and a Corner elsewhere), make its 9:16 version with File ▸ Make Vertical Version… and the defaults, export it and watch it through on a phone. Skipped by name while S-ST1 does not exist.
- **Expect:** the Side by Side part is Stacked — the screen across the top large enough to read, the camera below it showing the person's face — the Corner part keeps its corner, each switch happens when it did in the landscape edit, and nothing is followed or shown on a blurred copy.
- **Source:** road map creator-jobs VR5b, spec §11 VR-53, VR-54, VR-56 (`vr5b_proof.py` scores the placements and the frames against a direct switch, never how they read on a phone).
- **Last run:**

**JOB-55 — Switch by Speaker with one microphone follows who talks**
- **Do:** On S-PC2 (two people sharing ONE microphone, a camera on each, five to ten minutes), select both cameras and the one microphone, run Clip ▸ Synchronize Audio, then Clip ▸ Switch by Speaker… (let the Analyzing sheet finish) at the defaults and press Switch. Play the Program track through.
- **Expect:** the summary starts "Faces guess who is talking; check the cuts."; the cuts follow who talks as SW-S3 measured — each lands near the new speaker's first word, a laugh or a nod from the listener does not cut, and no shot of three seconds or more shows a listener who says nothing during it.
- **Source:** road map creator-jobs SW8, spec §11 SW-81, SW-82, SW-88 (`switch_faces_proof.py` scores canned mouths over F-TURNS' cards, never a real face).
- **Last run:**

**JOB-73 — Nothing a region hides can be made out beside it**
- **Do:** 1. On real footage with something to hide in it (a face, a screen with text), put a Pixelate region at 100 % over it, Feather 0, and a Blur filter at 100 % on the same clip; look at the strip beside the region, still and playing. 2. Change the filter to Pixelate at 100 %, then at 50 %, and look again. 3. Add a spotlight at Zoom 2× whose edge crosses the region and do both again. 4. Take the filter and the spotlight off, and draw a larger Blur region round the Pixelate one; look at the Blur region close to the blocks.
- **Expect:** nothing of what is hidden can be made out beside the region in any of them: no smear of its colours, no block that shows them, no ghost of its shape in the Blur region. The blocks themselves look as they did, and nothing flickers at the region's edge while it plays.
- **Source:** #917, spec §11 WF-6 (`hide_first_proof.py` holds that no pixel outside depends on what is hidden, on noise; never how a real face's surroundings look).
- **Last run:**

**JOB-74 — A Blur filter is smooth on real footage, still and playing**
- **Do:** 1. On real footage with a face and on a screen recording with text, add a Blur at 100 %, then 50 %; look close, still and playing. 2. Clip ▸ Add Blurred Background on a clip that doesn't fill the canvas, and play. 3. On a screen recording that scrolls slowly, set the Blur to 12 % and play it at 100 % zoom. 4. Drag Amount slowly from 0 to 40 %. 5. Animate a Blur from 0 to 100 % in an action and play it.
- **Expect:** no ghost copies, rings or honeycomb in 1 and 2; the background's large shapes can still be made out; in 3 the text stays evenly soft, with no shimmer as it moves; in 4 and 5 the picture softens steadily, with no jump at about 9 to 12 % and no step at about 33 % (the clip's outermost row of pixels does step there, which is accepted).
- **Answer:** is a Blur at 100 % as soft as you want it, and do you see any shimmer in 3, or any step in 4 or 5?
- **Source:** #704, spec §11 WF-7 (`smooth_blur_proof.py` measures edges and stripes on still pictures, and a shimmer on one sliding picture of a screen; never footage).
- **Last run:**

## Timeline, canvas and keys

**TL-1 — Timeline basics**
- **Do:** 1. Drag the playhead; click clips; zoom in and out; View ▸ Zoom to Fit; play past the right edge.
- **Expect:** the playhead's time matches the timecode display; the view auto-scrolls during play; Fit shows the whole project.
- **Source:** spec §10 step 6.
- **Last run:**

**TL-2 — Drags, trims and their transients feel right**
- **Do:** 1. Drag a clip near another's edge. 2. Trim both edges. 3. ⌥-drag the first of two abutting clips onto free space (a copy lands, the original stays) and ⌥-drag an edge (rate stretch). 4. Drop a clip where it is refused. 5. Drag a clip's fade handles. 6. ⌘Z after each.
- **Expect:** the snap guide shows; the trim cursor appears at an edge; a refused drop springs back; each gesture is one undo step and undo restores the frame.
- **Source:** #48; spec §10 step 7.
- **Last run:**

**TL-3 — Markers and the in/out range**
- **Do:** 1. Add markers (Mark ▸ Add Marker); drag a flag; double-click it and rename. 2. Set In and Set Out.
- **Expect:** the flag moves and takes the name; the range outside in/out is shaded on the ruler.
- **Source:** #48; spec §10 step 9.
- **Last run:**

**TL-4 — The canvas: handles, crop, snapping**
- **Do:** 1. Move, scale and rotate a clip on the canvas. 2. Press C for crop mode and drag a crop edge. 3. Drag a clip near the canvas centre and edges.
- **Expect:** the Video inspector updates live during the drag and one undo step lands; crop shows the cropped-away part as a 30 % ghost; snap guides appear.
- **Source:** #48; spec §10 step 8.
- **Last run:**

**TL-5 — Slip, roll and nudge**
- **Do:** 1. ⌥⇧-drag a clip's body. 2. ⌥⇧-drag the edge between two clips. 3. Select a clip, press `,` and `.`, then the same with ⇧; nudge it into a neighbour. 4. ⌘Z after each. 5. Add a German or a French input source in System Settings, switch to it and press the four nudges again.
- **Expect:** slip scrolls the filmstrip in place; roll moves the neighbour's edge with it and shows a snap line; nudge moves ±1 frame (±10 with ⇧); a refused nudge beeps. On a German layout the same keys do the same; on a French one the key right of `,` moves later, 1 alone and 10 with ⇧.
- **Source:** #48, #777.
- **Last run:**

**TL-6 — Lift a range, close a gap, select a track, drop from Media**
- **Do:** 1. Set a range with nothing selected; press ⌫. Repeat while typing in an inspector field. 2. Double-click an empty span of a lane. 3. ⌥-click a track header. 4. From the Media tab, ⌥-drop a clip onto the timeline, then ⇧⌥-drop one.
- **Expect:** ⌫ lifts the range, but not while a field is being edited; the gap closes; the track's clips are selected; ⌥-drop inserts and ⇧⌥-drop overwrites. Each undoes with ⌘Z.
- **Source:** #48.
- **Last run:**

**TL-7 — Renaming a clip**
- **Do:** 1. Double-click a (non-nest) clip, type, Enter. 2. Double-click again and press Enter unchanged. 3. Edit the Clip tab's header name; leave with Tab, then with a click away; empty it. 4. Select a far-off clip and press ⇧⌘R. 5. Zoom or resize the window with a rename open; delete the clip with a rename open. 6. Double-click a clip, type, press Esc; double-click again, type, then click a track's M; ⌘Z twice.
- **Expect:** "Rename Clip" updates the strip, the Clip tab header and the selection block; the unchanged Enter makes no undo step; an emptied header restores the fallback name (nothing on an unnamed clip); ⇧⌘R scrolls the clip into view first; the field follows zoom and closes with no rename on delete. The header's text sits centred in its box. Esc keeps the old name with no undo step; the first ⌘Z unmutes and keeps the new name, the second undoes the rename.
- **Source:** #48, #69.
- **Last run:**

**TL-8 — Labels, solo and Paste Attributes**
- **Do:** 1. Clip ▸ Label ▸ Blue, then None. 2. Click a track's headphones toggle at S, M and L height; watch Track ▸ Solo. 3. Copy a clip, select another, Edit ▸ Paste Attributes (⌥⌘V); try it between a video and an audio-only clip. 4. Copy a graphic clip; select another clip drawn by the same graphic and a video clip; Edit ▸ Paste Graphic Properties; then ⌥⌘V.
- **Expect:** a blue dot on the strip and header, cleared by None; the headphones match eye, speaker and lock at every height and Solo's checkmark follows; paste restyles, and beeps when the clips share no group; the second graphic shows the first's text and colours at its own size and length, the video clip is unchanged; ⌥⌘V then copies position and opacity and not the text.
- **Source:** #48, #103.
- **Last run:**

**TL-9 — Region mode**
- **Do:** 1. Select a video clip, press Z, drag a band on the canvas; hold ⇧ during a second drag. 2. End the mode with Z, Esc, a selection change, and the chroma eyedropper in turn. 3. Press ⇧Z. 4. Use Place on Canvas until four regions exist. 5. Obscure a face with a region; view at 100 %.
- **Expect:** a crosshair; the band shows its rectangle ghosted; ⇧ switches to fill; each release adds one action; every listed way ends the mode; ⇧Z still fits the timeline; Place on Canvas greys out at four; the face is really hidden.
- **Source:** #48.
- **Last run:**

**TL-10 — Marquee, context menu and Space**
- **Do:** 1. Drag a marquee starting below the last lane with a real mouse. 2. ⌃-click a track header and a lane. 3. Commit an inspector number with Return, then press Space. 4. Turn on Full Keyboard Access, Tab to a button, press Space.
- **Expect:** the band draws and the selection block counts up; ⌃-click pops the menu at the pointer (no drag starts) and its checkmarks read; Space plays with no beep; with Full Keyboard Access, Space presses the button instead.
- **Source:** #48 (#35).
- **Last run:**

**TL-11 — Editing text on the canvas**
- **Do:** 1. Double-click a centred auto-sized text on the canvas and type a long line. 2. Do the same on a fixed-width text. 3. Return, then ⌘Z; ⇧Return for a new line. 4. Change the text and press Esc; answer the sheet with Esc, then Return. 5. Type with a Japanese or Chinese input method. 6. Give a fixed-width text tracking 20, line spacing 1.6 and UPPERCASE case; zoom the canvas to 50 %; double-click it and type.
- **Expect:** the auto-sized field widens about its centre with no wrap, and commit moves only the grey plate; the fixed-width one keeps its width and grows down; Esc on a change asks Cancel / Revert / Apply. Input-method text types correctly (it may not refit; note what it does). In step 6 the editor's letters and lines sit over the rendered ones, UPPERCASE shows as typed (spec §11 K-3), and input-method text still types.
- **Source:** #48 (#36, #37, #117).
- **Last run:**

**TL-12 — Dragging leaves the timeline still**
- **Do:** 1. Drag a clip with the playhead on screen. 2. Scroll the playhead off screen and drag a clip. 3. Press ← / →, and click the ruler.
- **Expect:** the playhead does not flash to 0 and the view does not jump back; the arrows and a ruler click still bring the playhead into view.
- **Source:** #48.
- **Last run:**

**TL-13 — Bare keys after a field, and with Caps Lock**
- **Do:** 1. Change an inspector number, press Return, then press I, O, ←, →, ↑, ↓, Home, End without clicking. 2. Click into another number field, press Esc, then L and K. 3. Turn Caps Lock on and repeat 1 and J / K / L.
- **Expect:** every key acts with no beep and no click first.
- **Source:** #60, #61.
- **Last run:**

**TL-14 — Obscure regions on the canvas**
- **Do:** 1. On a rotated, scaled clip with two obscure regions, select the clip and drag a region's centre, a corner and an edge. 2. ⌥-drag an edge. 3. Press Esc mid-drag of a region, then mid-drag of the clip itself. 4. ⌘Z each drag. 5. Repeat 1 with an action selected. 6. Press Place on Canvas.
- **Expect:** the dashed outlines sit on the hidden areas and turn with the clip; the cursors change over the grips; a drag has no jump or lag; each Esc puts the drag back with no step (Edit ▸ Undo names the step before it); each drag is one "Move Region" or "Resize Region" step; with an action selected the region animates to where it was dragged; the outlines stay drawn under the band.
- **Source:** #85.
- **Last run:**

**TL-15 — Pane sizes remembered from a drag only**
- **Do:** 1. Drag the divider above the timeline to make the timeline clearly taller, and the divider beside the inspector to make it wider. 2. Open a new window (File ▸ New). 3. In that window, make the window itself much smaller and then larger again, and press ⌥⌘I twice. 4. Open a third window.
- **Expect:** the second window opens with the timeline height and inspector width from step 1; the third opens with those same sizes, not the ones the window resize in step 3 left behind.
- **Source:** #327.
- **Last run:**

**TL-16 — Typing gives the keys back**
- **Do:** With a real keyboard and mouse, Full Keyboard Access off, and a clip selected: 1. Click the clip's name in the inspector, type a new name, press Return, then Space. 2. Click the name again, type, then click an empty part of the timeline and press Space. 3. Click an inspector number, type a value, press Tab, then Space. 4. On a text clip, click the Text tab's Content, type, press ⇧Return and type a second line, then press Return and Space. 5. Click into a field and click inside that same field again; click a number field's border. 6. In the Assistant tab, type a message and press Return, then Space. 7. Turn Full Keyboard Access on, click a field and press Tab.
- **Expect:** 1–4 and 6: each value is applied once (one undo step each), no space appears in any field, and Space plays at once with no beep and no extra click. In 4 ⇧Return starts a new line and Return applies both lines. 5: the field keeps its caret. 7: Tab moves to the next control instead.
- **Source:** spec §11 K-4.
- **Last run:**

**TL-17 — A refused Media row slides back**
- **Do:** Drag a row from the Media tab squarely onto a clip on the timeline and let go.
- **Expect:** Frame Job beeps, the reason shows at the foot of the inspector, nothing lands, and the dragged row slides back to its row instead of vanishing at the pointer.
- **Source:** #507.
- **Last run:**

**TL-18 — Canvas keys on a real keyboard**
- **Do:** Click a clip on the canvas, press each arrow and ⇧→, then click the timeline and press →. With Caps Lock on, press C and Esc, tap Space, and Space-drag on a zoomed canvas. Press C from the timeline, then keypad Enter.
- **Expect:** 1 px and 10 px moves, then a frame step with the clip still. Crop mode leaves on each key. Space plays once on release and pans when dragged.
- **Source:** #463, #474.
- **Last run:**

**TL-19 — A recording's camera drags on a real canvas**
- **Do:** Land a screen recording with a camera. With the playhead past the first frame, drag the camera on the canvas, resize it by a corner, press ←, then Undo each. Play from the first frame after a drag. Then ⇧-click the screen so both are selected and drag the camera again. Then click the camera alone, with no action selected, and type a Position X in the Picture tab's Transform rows. Play from the first frame after each. Select the camera's layout at its first frame, set Background to Keep in the Background section, then click the camera with no action selected and untick, then tick, Remove background.
- **Expect:** The camera follows the pointer. Each is one undo step, and playback has no one-frame jump at the start. With the screen selected too, the camera moves on every frame, and so does the screen. The typed Position X moves the camera on every frame, with no one-frame jump. No error sheet; each is one undo step, and the background is off, then on, from the first frame.
- **Source:** #469, #529, #530, spec §11 CI-17, #529, #530, #540.
- **Last run:**

**TL-20 — A nest clip by hand**
- **Do:** Nest a clip in a corner of the picture over a full-size clip. Click the corner picture, drag it, scale it by a corner, rotate it, then press Z and draw a band. Click elsewhere on the picture. Press C and double-click the nest.
- **Expect:** The nest selects with an outline around the whole canvas and takes each gesture. The click elsewhere picks the clip behind. C and the double-click beep.
- **Source:** #476.
- **Last run:**

**TL-21 — The first click takes the inspector**
- **Do:** On the Assistant tab with nothing selected, click a clip on the timeline, then again from the Assistant tab on the canvas. On the Transcript tab, click a second clip once. On the Assistant tab, drag a marquee over a clip.
- **Expect:** The Clip tab shows on the first click each time. The Transcript's top line is that clip's first word. The marquee leaves the Assistant tab showing.
- **Source:** #471.
- **Last run:**

**TL-22 — The inspector's divider**
- **Do:** Drag the inspector's divider hard to the window's right edge and let go. Choose View ▸ Hide Inspector, drag the divider back out, then open a new window.
- **Expect:** The drag stops at the inspector's smallest width and it never hides. The drag out shows the inspector, and the new window shows it too.
- **Source:** #485.
- **Last run:**

**TL-23 — A gesture past a finished zoom is refused**
- **Do:** Add a zoom to a clip and put the playhead past its end. Click the clip on the canvas (no action selected), then drag it, resize it by a corner, and press ←.
- **Expect:** Each beeps, and the inspector's foot reads "Refused: action 1 …" naming the zoom. The Edit menu has no Undo item for any of them, and the picture doesn't change.
- **Source:** #469, spec §11 CI-19.
- **Last run:**

**JOB-2 — Split at Shot Changes on a finished video**
- **Do:** 1. Import a finished video of your own with several hard cuts and at least one dissolve, place it, select it and choose Clip ▸ Split at Shot Changes. 2. Watch the Analyzing sheet until it closes. 3. Play across each new edit. 4. Undo, place a second copy of the video in a new project, choose the command again and press Stop at once. 5. In a third new project, place the video, choose the command, and while the sheet shows a percentage minimize the window, then restore it.
- **Expect:** 1–2: the sheet names the file and its bar moves from "Waiting" through the percentages to "Done", then closes by itself. 3: there is an edit at every hard cut and none inside a shot or the dissolve; ⌘Z takes them all back as one step. 4: the sheet closes at once and nothing is split. 5: after the restore the bar keeps moving, the sheet closes by itself and the split lands.
- **Source:** road map "creator-jobs" CJ2b, spec §11 CJ-28, CJ-29.
- **Last run:**

**JOB-10 — Reading and following a long transcript**
- **Do:** With a long talking-head recording (sample S-TH1 once it exists), place it, choose View ▸ Transcript (⌃⌘T) and wait for the words. Play it for a few minutes from the middle; scroll the text by hand while it plays and wait; click a word, then a paragraph's timecode, while playing. Then pause, drag the scroller's knob to the bottom and back to about the middle, and let playback run to the last words. Last, paused with the text scrolled to about the middle, drag the inspector's left edge slowly to its narrowest and then its widest, and let go.
- **Expect:** the highlighted word keeps time with the voice and the scrolling is calm, never jumping more than it needs to keep the word in sight; after your own scroll the text stays put for about three seconds, then follows again; a click moves the playhead to the word (or the paragraph) and playback goes on; at the bottom the last words show, the knob's place matches how far through the text you are and it does not jump as you drag; at the last lines the text stays still while the highlight moves; while you drag the inspector's edge the words at the top of the text stay at the top (the lines re-wrap, but the text never jumps to another part of the transcript), and nothing moves when you let go.
- **Source:** road map "creator-jobs" TX2a, spec §11 TX-22; #583, #584, #593, spec §11 TX-37 (d).
- **Last run:**

**JOB-11 — Word cuts sound natural**
- **Do:** With S-TH1 placed (a long talking head, once it exists), open View ▸ Transcript (⌃⌘T). Delete a dozen single words and a few runs of words from the middle, some just before a pause and some in fast speech: select, listen to the shaded range with Loop, press ⌫, then play across each cut. Then click a few pause tokens (" [x.x s]") after long pauses, press ⌫ on each, and play across them.
- **Expect:** no kept word's start is clipped; no audible fragment of a deleted word is left; the pause after each cut sounds natural (no gasp, no doubled pause); in fast speech the end of the word before the cut is not eaten (TX-S3 chose the transcript's own edges, E0; since TX1b each on-device start is moved to where its sound begins, so a word after a pause starts on its sound, but in fast speech a start the voice model hears no gap before stays where the recogniser put it — note each cut that eats the word before, or leaves a slice of pause, with its time); each shortened pause sounds like a natural short pause, about 0.2 s of quiet each side, with no breath or word clipped.
- **Source:** road map "creator-jobs" TX3a, TX1b and TX3b, spec §11 TX-30, TX-15, TX-34; #442, spec §11 TX-46 (an on-device word's end is the recogniser's, so a long pause can keep a little more or less than the one-second rule says).
- **Last run:**

**JOB-67 — Find in the Transcript tab with a real ⌘F**
- **Do:** With a spoken clip placed and View ▸ Transcript (⌃⌘T) showing its words, press ⌘F. Type a word that occurs several times, then press Return a few times, ⇧Return once, click the bar's › and ‹, and press Esc. Then press Space, J, K and L. Open the bar again, click a marked word in the text, press Esc twice. Open it again, type a word, press Return once and then ⌘Return, then ⌫; press ⌘Z. Then click the Media tab (a project with a few files), click in the timeline, press ⌘F, type part of a file's name, press Return and then Space. Then open a second project with a spoken clip, open its Transcript find bar and type a word, so the cursor stays in its field; click in the first project's window, double-click a text clip on its canvas and press ⌘Return. Do it once in the light look and once in the dark, with the inspector dragged to its narrowest.
- **Expect:** the bar opens above the text with the cursor in its field; every match is marked in yellow and the current one more strongly, with an outline, the words still easy to read in both looks; the count reads like "3 of 12" and nothing in the bar is cut off or overlaps at the narrowest width; Return, ⇧Return, › and ‹ move the current match and the text scrolls to it, the cursor staying in the field; the range and the playhead never move; Esc closes the bar, and Space, J, K and L work at once; the click selects the word and leaves the bar, the first Esc clears the selection and the second closes the bar; ⌘Return selects the current match's word (shaded on the timeline as the range), the playhead jumps to it, the bar stays open and ⌫ deletes the word as one Delete Words step, which ⌘Z puts back; on the Media tab ⌘F puts the cursor in Search by name with its text selected, typing narrows the list, Return leaves the field and Space plays; ⌘Return in the first project's canvas text starts a new line there, and the second project's transcript selects nothing and its playhead does not move.
- **Source:** #434, spec §11 TX-37; #559, #560, spec §11 TX-43, TX-45; #603, spec §11 TX-48.
- **Last run:**

**JOB-68 — Zoom in on clicks at a smaller Zoom**
- **Do:** Open File ▸ New Recording… (⌥⌘N) with a display as the Source, once in the light look and once in the dark. Look at the "When it lands:" row, untick Zoom in on clicks and tick it again. Then set the pop-up beside it to 150% and make a real recording of a minute or so with several clicks; set it to 125% and make a second one of the same work. Play each landed clip.
- **Expect:** the pop-up sits beside Zoom in on clicks on the same line, reads 200% the first time, is greyed while the box is unticked and keeps its value; it reopens on the level you chose; each recording lands with its Auto Zoom step, and the 150% and 125% zooms are visibly shallower than 200%, the 125% one the shallowest, still following the clicks.
- **Answer:** which level reads best for a tutorial?
- **Source:** spec §11 CU-140, CU-141.
- **Last run:**

## Clip tab and action lane

Run each in both appearances. An action is a keyframed segment (Clip ▸ Add Action, ⌥⌘K).

**CT-1 — The action lane and its bands**
- **Do:** 1. Add two actions to a clip. 2. Look at the lane's header row, the Clip chip and the detail row. 3. Look at the timeline bands at S, M and L. 4. Click a band; press Esc; press Esc again with nothing selected; select a band and press ⌫.
- **Expect:** the header reads ACTIONS, its count, "· editing N", Zoom to Region, Zoom Back, Add Action; the detail row has Start, Length, Curve and a trash button. Bands are pale mint with stronger ends; the selected band is solid with a dark number and its curve, its span washed and shaded on the ruler. A click selects and parks the playhead at the band's end; Esc leaves the mode and passes through when nothing is selected; ⌫ removes the action, not the clip.
- **Answer:** does the light-mode mint read? (It is a placeholder colour.)
- **Source:** #49 phase 1.
- **Last run:**

**CT-2 — Sub-tabs and the pinned block**
- **Do:** 1. Scroll the Clip tab's sections. 2. Click each sub-tab. 3. Pick an action, then another clip. 4. Drag a slider through its range.
- **Expect:** the pinned block stays while sections scroll; a sub-tab switches at once and returns to the top; the choice survives picking an action and resets on another clip; the active cell and the mint `◆N` read in light; the slider's block knob meets its fill cleanly at every value.
- **Source:** #49 phase 2.
- **Last run:**

**CT-3 — Row marks**
- **Do:** 1. With an action selected, change several rows; scrub across the action. 2. Close a section by hand, select another action, then leave.
- **Expect:** ◆ ◇ ○ ⊘ in gutters and headers are visible (⊘ and ◇ may be faint in light); keyed rows have a 1 pt border; a mint segment and coral tick while scrubbing; "now" on a field-only row; "at end" on a keyed popup. Keyed sections open on their own, a hand-closed one stays closed, and leaving restores your layout.
- **Source:** #49 phase 3a.
- **Last run:**

**CT-4 — Reset, Clear, menus and the refusal strip**
- **Do:** 1. Change a section from default and back. 2. Select an action and look at the same header. 3. Hover a keyed gutter (window in front). 4. Right-click a label, a slider, empty space, a field and a popup. 5. Choose "Go to action N". 6. Inside an action press ⌥⌘K; then move the playhead; then edit, undo or click.
- **Expect:** Reset appears off-default and goes on return; Clear takes its place with an action selected; the × and its tooltip show on the gutter; label/slider/empty space open the row menu, fields and popups their own; "Go to action N" lands on it. ⌥⌘K beeps and shows "Refused: …" (at most three lines), kept across the playhead move, gone on the next edit, undo or click.
- **Source:** #49 phase 3b.
- **Last run:**

**CT-5 — Retiming an action by drag**
- **Do:** 1. Hover a band; drag its body and each end, on the timeline and in the lane. 2. Try a very narrow band. 3. ⌘Z. 4. Narrow the inspector to its minimum.
- **Expect:** hover brightens the band and shows grips; open-hand and resize cursors (none on a too-narrow band); the band stops flush at limits; a dashed ghost and a time HUD (above the clip, or in place of ACTIONS in the lane); the drop re-selects and parks the playhead; one ⌘Z undoes it; a lane click selects on release without a jump; lane hatch, fades and wedges match the timeline's; the curve glyph still fits.
- **Source:** #49 phase 4.
- **Last run:**

**CT-6 — Editing inside an action**
- **Do:** 1. With an action selected, move / scale / rotate / crop on the canvas and nudge with the arrows. 2. Drag a text's width, and a shape's box. 3. Uncheck Drop shadow (and outline, backdrop, stroke). 4. Click section headers with System Settings ▸ Accessibility ▸ Display ▸ Reduce motion on, then off.
- **Expect:** the change lands on the action's END state while the box is drawn at the playhead (accepted by design; judge whether it is tolerable); a text width drag starts from the end width; a shape box still resizes; unchecking shows ◆ "at end". Collapse is instant with Reduce motion, animated (about a quarter second) without; auto-open is always instant.
- **Source:** #49 phase 5; spec §11 CI-13.
- **Last run:**

**CT-7 — Section header hover**
- **Do:** 1. Window in front, move slowly onto and off several Clip-tab section headers. 2. Repeat with System Settings ▸ Accessibility ▸ Display ▸ Reduce motion on, then off.
- **Expect:** a header darkens one step with a quick fade, instantly with Reduce motion; its title, marks, summary and Reset/Clear stay legible; rows never darken.
- **Source:** #102 (spec §11 CI-15, amended); the "clip" tag is clip_inspector7_proof.py T1, T2, T4 since #209.
- **Last run:**

**CT-8 — A graphic's props under a selected action**
- **Do:** 1. Insert ▸ Graphic…, choose Titles & Text ▸ Lower third and press Insert, select it, open Clip ▸ Graphic, add an action (⌥⌘K) and keep it selected. 2. Change Size, Align, the "boxed" checkbox, Title and the accent colour; set the timeline to L. 3. Scrub across the action; hover a keyed gutter; look at the Graphic sub-tab. 4. Rewrite the module without one of the props the action keys, then put it back. Use Properties' Clear. 5. With a module that has an image (`asset`) prop, keep the action selected, pick an image in its row, then None; scrub across the action's end; look at Size's Width and Height and Timeline's Follow Clip. 6. On a text clip, select an action and change the Content and Font ▸ Family. 7. Give a module of your own a boolean whose `label` is a long sentence ("Show the long descriptive label for this toggle"), put it on the timeline, select an action and click that checkbox; then deselect the action. Repeat in the other appearance.
- **Expect:** ◆ on each keyed row; the mint border on the Size field and the Align pop-up only; "at end" after "boxed", Align and Title; a mint segment and a coral playhead tick on Size's slider; × on a hovered keyed gutter, Clear empties the action's props, and the Graphic sub-tab's `◆N` counts them; a prop the module no longer declares gets its own faint row with ◆ and ⌫ ("… remove it from action N"); the image row shows ◆ "at end", "None" is its first item, and the picture changes at the action's end; Width, Height and Follow Clip show ⊘ with their sections' "Actions don't animate this" note; the action's band reads its keys sorted, "accent, align, boxed, size, title", cut short with "…" where the band is narrow, at L on both the timeline and the lane; the text clip's Content and Family rows read "at end", and the Title field and the Family pop-up, narrower only while keyed, still read cleanly (their widths are measured by K6b and K18; judge only the look); the long checkbox label stops at the checkbox's edge (cut, no "…") with "at end" whole after it, and reads whole again with the action deselected (K18c measures it). All of it in both appearances.
- **Source:** #239 (issue batch B87 phases 3 and 4, spec §11 G-34 (l)); #249 (spec §11 G-42); `graphics_inspector_proof.py` K1–K18c and screen 07b cover the arithmetic and the capture.
- **Last run:**

## 3D on a clip

**S3D-1 — The flat default looks unchanged**
- **Do:** 1. Open a project with a video clip over another track, and note how the clip looks at a few frames. 2. Select it and choose Clip ▸ Film in 3D. 3. Change the Lens alone to 24 mm, then 135 mm. 4. Play the clip, then export a few seconds.
- **Expect:** at every step the clip looks exactly as it did before 3D was on, in the preview and the export: same size, place, sharpness and colour, no edge or shift.
- **Source:** road map "stage-3d" ST2 (spec §11 ST-4); `stage3d_proof.py` F1 measures the bytes, this is the eye on a real recording.
- **Last run:**

**S3D-3 — A camera move over a real recording reads as filmed**
- **Do:** 1. On a real camera or screen recording over a track with a picture, turn on Film in 3D. 2. Add two actions end to end with the Smooth curve: the first ending at Tilt 25°, Turn −30°, Framing 70 %; the second at Tilt 0°, Turn 0°, Roll 10°, Framing 140 %, Lens 24 mm. 3. Play it in the preview, then export it and play the file. 4. Repeat in an HLG project.
- **Expect:** the picture reads as a flat card seen by a moving camera: straight edges stay straight, the near edge larger than the far one, the picture sharp with no shimmer on fine detail during the close-up and no jaggies on the card's edge, the track behind visible around the card, and the colours of the card the flat picture's in both SDR and HLG.
- **Source:** road map "stage-3d" ST2 (spec §11 ST-2, ST-8, ST-10); `stage3d_proof.py` F2–F9 measure the geometry and the light, this is the look.
- **Last run:**

**S3D-2 — The Smooth curve reads as one motion**
- **Do:** 1. On a text or shape clip, add three actions end to end (⌥⌘K) and set each one's Curve to Smooth in the action lane's detail row. 2. Give them end positions that zigzag up the canvas (for example right, then up, then right again), so the clip moves through four positions. 3. Play the span. 4. Set the three to In Out and play it again. 5. Remove two of the actions so one Smooth action is left, and play it.
- **Expect:** under Smooth the four positions play as one glide: the clip does not slow or stop at the second or third position, does not swing past any of them, and starts and ends at rest. Under In Out it stops at each position. The lone Smooth action eases in and out exactly as In Out does. The Curve pop-up of a Speed action does not offer Smooth.
- **Source:** road map "stage-3d" ST1 (spec §11 ST-9); `stage3d_proof.py` SM1–SM3 measure the values, this is the look of the motion.
- **Last run:**

**S3D-10 — A nest filmed in 3D reads as one card, and transitions with a filmed clip read cleanly**
- **Do:** 1. On a real recording with a title over it on a second track, select both and choose Clip ▸ Nest (⌘G), set the nest clip's Opacity to 60 % and give the title a Multiply blend. 2. Turn on Film in 3D on the nest clip and set Tilt 25°, Turn −20°, Framing 130 %. 3. Play it in the preview, then export it and play the file. 4. Put a second clip after the nest clip on its track with a 1 s Cross Dissolve between them, and play across it; change the transition to Push Left, then to Wipe, and play each. 5. Turn on Film in 3D on the second clip as well, and play across the dissolve again.
- **Expect:** the recording and its title move together as one tilted card; where the title overlaps the recording neither shows through the other, and the 60 % applies to the card as a whole over the track behind; the title's Multiply darkens only the recording under it, not the track behind the card. Across the dissolve each side fades as one picture with no dip or flash; the push moves the filmed card out as the other clip arrives with no gap or seam between them; the wipe's edge is one straight line across the frame meeting the other clip with no gap; with both clips filmed the dissolve stays even. The preview and the export look alike.
- **Source:** road map "stage-3d" ST3 (spec §11 ST-14, ST-8 as amended at ST3); `stage3d_proof.py` N1–N10 measure the isolation, the placement and each transition, this is the look on a real recording.
- **Last run:**

**S3D-4 — Depth of field reads as a lens, and a rack focus pulls cleanly**
- **Do:** 1. On a real recording with fine detail over a track with a picture, turn on Film in 3D and set Tilt 40°, Framing 70 %. 2. In the 3D Camera section set f-number 1.4, then 2.8, then 11, looking at the card's near and far edges each time. 3. Set Focus to Point and move Focus Y toward the card's near edge, then its far edge. 4. Set Depth of Field to Gathered and repeat 2. 5. Return Focus to Follows Target, add an action ending 2 s later, select it and set Focus to Point with Focus Y near the far edge; play the action. 6. Export a few seconds and play the file; repeat 1–2 in an HLG project.
- **Expect:** the part of the card at the focus is sharp and the card blurs smoothly away from it, more at f/1.4 than at f/2.8, almost nothing at f/11; the card's blurred edge fades into the track behind with no dark or bright rim; moving the focus moves the sharp band along the card; Gathered looks like Accumulated, a touch softer where the blur changes fastest; head-on (Tilt and Turn 0) the card is sharp at any setting; the rack focus slides the sharp band from the target to the far edge with no jump at either end; the export matches the preview, and HLG's colours match the flat picture's.
- **Source:** road map "stage-3d" ST4 (spec §11 ST-5, ST-6, ST-7, ST-11 as amended at ST4); `stage3d_proof.py` D1–D8 measure the bytes, the widths and the focus values, this is the look on a real recording.
- **Last run:**

**S3D-8 — Depth of field at each Preview Quality keeps up**
- **Do:** 1. In a 1080p project, film a clip at Tilt 30°, Framing 80 %, f-number 1.4, Depth of Field Accumulated. 2. Play it at Preview Quality Full, Half and Quarter (View ▸ Preview Quality), watching for dropped frames; scrub it. 3. Switch to Gathered and repeat. 4. Repeat Full in a 4K project.
- **Expect:** at Half and Quarter playback keeps up with both methods and the blur looks the same as at Full, only coarser; at Full in 1080p Gathered keeps up and Accumulated may drop frames on a slower Mac; 4K at Full may drop frames (the risk spec §11 ST-10 accepts); nothing flickers or changes look between methods while scrubbing.
- **Source:** road map "stage-3d" ST4 (spec §11 ST-10 as amended at ST4); `stage3d_proof.py` U6 checks the sample rule, this is the speed on the owner's Mac.
- **Last run:**

**S3D-5 — A camera move with Motion Blur reads as a shutter**
- **Do:** 1. On a real recording over a track with a picture, turn on Film in 3D and add an action 1 s long whose end is Tilt 40°, Turn −35°, Framing 70 %. 2. In Transform set Motion Blur to 50 %, play the action, then 100 %. 3. Set Depth of Field to Gathered and look at the 3D Camera section and the picture; set it back to Accumulated. 4. Nest the clip (⌘G), turn off its own camera move, turn on Film in 3D on the nest clip with the same action and Motion Blur 50 %, and play it; then untick Film in 3D on the nest clip. 5. Export a few seconds of step 2 and play the file. 6. Look at View ▸ Preview Quality Full, Half and Quarter while playing.
- **Expect:** the card streaks along its move, more at 100 % than at 50 %, with no doubled or stepped copies of the card and no dark or bright rim on its blurred edge; the blur starts and ends with the move, and the card is sharp where the camera holds still; under Gathered the card is sharp and the section shows "Gathered draws no camera motion blur. Choose Accumulated to blur the camera's move."; the nest's card blurs the same way, and unticking Film in 3D leaves the nest flat with its Motion Blur at 0 % and the row greyed; the export matches the preview; at Half and Quarter the blur looks the same, only coarser, and playback keeps up.
- **Source:** road map "stage-3d" ST5 (spec §11 ST-12 as amended at ST5); `stage3d_proof.py` MB1–MB6 measure the bytes against the mean of sixteen sharp frames, this is the look on a real recording.
- **Last run:**

**S3D-6 — The 3D light and bloom read as glass and glow**
- **Do:** 1. On a real recording over a track with a picture, turn on Film in 3D and set Tilt 30°, Turn −25°, Framing 80 %. 2. Add an action 3 s long whose end is Turn 25° and play it, watching the glass. 3. In the 3D Look section set Light Softness 10 %, then 80 %; set Light Strength 300 %, then 0 %; pick an orange Light Color. 4. Set Tilt and Turn to 0 and look again. 5. Set Brightness 300 %, then Bloom 50 % with Threshold 100 %, then 150 %. 6. Put the filmed card at Framing 150 % over a mid-grey track, set Brightness 400 % and Bloom 100 %, and look around the card's edges. 7. Export a few seconds and play the file.
- **Expect:** a soft sheen slides across the card as the camera orbits, fixed to the stage, not to the camera; it fades in as the camera leaves head-on, with no step as it passes through head-on, and it never dims the picture; softness widens it and strength brightens it, 0 % takes it away, and the colour tints it; head-on there is no sheen at all; Brightness lifts the picture's light, and with Bloom its brightest parts glow, less as the threshold rises; the glow spills a little past the card's edges onto the grey track and stops at no hard line; the export matches the preview.
- **Source:** road map "stage-3d" ST6 (spec §11 ST-13 as amended at ST6); `stage3d_proof.py` L1–L5 measure the head-on bytes, the sheen against its oracle and the spill, this is the look on a real recording.
- **Last run:**

**S3D-7 — Exposure, the shoulder and an HLG project keep their highlights**
- **Do:** 1. In an SDR project film a real recording at Tilt 20° and set Exposure 1.00, then Shoulder 30 %, then Exposure −1.00. 2. In an HLG project, put an SDR recording and an HDR (HLG or PQ) recording on two clips, film each at Tilt 20°, and compare each with Film in 3D off. 3. Set Brightness 300 % and Shoulder 30 % on each, then Bloom 50 %. 4. Export HLG and play the file on an HDR display.
- **Expect:** exposure brightens or darkens the filmed picture evenly; the shoulder rolls bright areas softly toward white rather than clipping them; in the HLG project the filmed SDR clip's whites match the flat clip's at the defaults and the HDR clip keeps its highlights; with Brightness and Shoulder the SDR clip's whites rise into HDR highlights without clipping; bloom looks alike in SDR and HLG; the export matches the preview.
- **Source:** road map "stage-3d" ST6 (spec §11 ST-13 as amended at ST6); `stage3d_proof.py` L6–L7 measure exposure, the shoulder's oracle and HLG's white, this is the look on a real display.
- **Last run:**

**S3D-9 — The aim lands where drawn and the focus where clicked**
- **Do:** 1. On a real recording over a track with a picture, turn on Film in 3D and set Tilt 30°, Turn −20°, Framing 90 %, f-number 1.4. 2. With the playhead on the clip, choose Clip ▸ Aim 3D Camera and drag a rectangle around a face or a detail off the card's centre; play the new action. 3. Choose Aim on Canvas in the 3D Camera section, hold ⇧ and drag a wide rectangle; play it. 4. Arm the mode again and ⌥-click a detail near the card's far edge; play it. 5. Look at the clip's canvas box with the playhead inside the camera move, press on it, try to drag it, press an arrow key, press C and Z. 6. Scale the clip to a quarter and put it in a corner over another clip; click beside it on the card's plane.
- **Expect:** each drag's end frames the rectangle you drew, the whole of it under fit and filling the frame under ⇧, with no jump at the start and a smooth glide (each is a Smooth action, one undo step, "Aim 3D Camera"); the ⌥-click's point is the sharpest part of the card at the end ("Set 3D Focus"); the box is the clip's outline on the tilted card with no handles, a press selects it, a drag beeps and says why at the inspector's foot, the arrow keys still nudge, C does nothing and Z beeps with a sentence naming Clip ▸ Aim 3D Camera; beside the small filmed clip the click selects the clip behind it.
- **Source:** road map "stage-3d" ST7 (spec §11 ST-15 as amended at ST7); `stage3d_proof.py` A1–A7 measure the framing, the focus, the box and the mode, this is the feel on a real recording.
- **Last run:**

## Chrome and looks

**CH-1 — The zoom slider and square controls**
- **Do:** 1. Drag the timeline's zoom knob. 2. Look at the Export button, S/M/L, the Snap box and fields, then open a sheet (Export…).
- **Expect:** a grey track, a white (dark) or black (light) block knob beside the accent fill; the knob drags smoothly. The toolbar's square controls and the sheets' square buttons read as one family.
- **Source:** #50, #100 (spec §11 SH-2, SH-4).
- **Last run:**

**CH-2 — States and hovers no proof renders**
- **Do:** 1. Hover and press ghost (borderless) buttons. 2. Find a disabled slider. 3. Hover every control with a tooltip. 4. Switch Timeline Track Height S / M / L.
- **Expect:** a square hover fill and a press state; the disabled slider looks disabled; every tooltip reads as a sentence and is correct; S/M/L relayouts cleanly.
- **Source:** #50; #48.
- **Last run:**

**CH-3 — The Speed sheet's hint**
- **Do:** Select clips with a gap and an overlap between them; Clip ▸ Speed…; set a speed that one clip refuses. Then set ×0.5 on a clip with a neighbour just after it.
- **Expect:** the hint (gaps, a clip that gains a transition — named below — and a refused clip left unchanged) wraps readably; a line under the lengths names the neighbour and its transition's length, and the sheet grows to show every line unclipped.
- **Source:** #48, #109.
- **Last run:**

**CH-4 — The square buttons**
- **Do:** 1. Close every document so Welcome shows, then open Frame Job ▸ Settings…. 2. In a project: File ▸ Export…, Clip ▸ Speed…, Clip ▸ Remove Silences…, Clip ▸ Remove Filler Words…, File ▸ Generate Captions…, File ▸ Consolidate Media…, File ▸ New Recording…, Window ▸ Export Queue. 3. In each, hover every button, press and hold one, and look at a disabled one (Settings' Remove with no key set).
- **Expect:** square buttons with no shadow. The blue one lightens slightly on hover, and the outlined one takes a faint grey fill. A press shrinks the button a little about its centre, and a disabled one is dimmed. No title is clipped and no row is cramped or off-centre, in both appearances.
- **Source:** #100 (spec §11 SH-4).
- **Last run:**

**CH-5 — Settings' info buttons**
- **Do:** 1. Frame Job ▸ Settings…; hover each ⓘ beside "Assistant" and "Transcription", then move off. 2. Flick the pointer across an ⓘ without stopping. 3. Click one, then click elsewhere. 4. Click one, then click the same ⓘ again. 5. Rest on one until it opens, then click it and move off. 6. With Keyboard navigation on (System Settings ▸ Keyboard), Tab to an ⓘ and press Space. 7. With VoiceOver on, move to each ⓘ. 8. Close Settings with a popover up. 9. Repeat in both appearances, with Reduce motion on and off.
- **Expect:** a popover opens after a short beat, not on a flick across, and closes on leaving the icon; a second click on the ⓘ closes it (no flicker back open); a click on a hover-opened one keeps it open after the pointer leaves; the text is large and high-contrast, in short paragraphs, and wraps without clipping; VoiceOver says "About Assistant" / "About Transcription" and reads the text; the popover goes with the window.
- **Source:** issue batch B71 (spec §11 SH-5).
- **Last run:**

**CH-6 — Settings' MCP section**
- **Do:** 1. On a 13" display, open Frame Job ▸ Settings… in the light appearance and read the MCP section's blurb. 2. Press Copy MCP Command. 3. Scroll down to the Playback section's Background render row, if Settings scrolls. 4. Repeat in the dark appearance.
- **Expect:** the window fits on screen, top and bottom (on a display shorter than its five panes, such as 1440 × 900, the panes scroll and the Background render row is reached by scrolling); the blurb is large and high-contrast; the button is below the blurb; nothing is selected or highlighted when Settings opens (the Assistant key field has focus); the status line appears after a press.
- **Answer:** did the window fit, read clearly, open with nothing selected, and show the status line after the press, in both appearances?
- **Source:** issue batch B74 (#222; `settings_layout_probe.py` L9, L10; spec §11 MC-7); the scrolling, #127 G6 phase 4's fix pass 1 (`settings_layout_probe.py` L13; spec §11 G-38 (a)).
- **Last run:**

**CH-7 — The Contribute button and its dialog**
- **Do:** 1. Open a project and look at the right end of the toolbar, in the light appearance. 2. Hover the green Contribute button, then press it. 3. Read the window; press Not Now. 4. Press the toolbar's Contribute again, then press Contribute in the window. 5. Select a clip that has an action, so the mint action lane and bands are on screen beside the button. 6. Narrow the window to its minimum width. 7. Repeat in the dark appearance.
- **Expect:** a green square "Contribute" button after Export…, white label easy to read, lightening on hover, with the tooltip "Contribute to Frame Job"; it reads as a different green from the action lane's mint in both appearances, and as a sibling of Export… in size. The window is centred, titled Contribute, reads as one of Frame Job's sheets (the bold heading "Frame Job is free and open source", a paragraph that says a contribution helps keep the work going, a grey line naming Settings… ▸ Contributions, Not Now outlined and Contribute blue), and nothing is clipped. Not Now closes it. Contribute opens `https://boppallewyn.com/frame-job/contribute/` in the browser and closes the window. At the minimum width nothing in the toolbar is squeezed or overlaps.
- **Answer:** is this green right beside the action ink, in both appearances, or should the button take another colour? Does the window read as an invitation to work together, and nowhere as begging?
- **Source:** Contribute, in the code Tips (spec §11 TIP-1, TIP-2, TIP-6, TIP-9; `tips_proof.py` C1, C2).
- **Last run:**

**CH-8 — Settings ▸ Contributions**
- **Do:** 1. With two projects open, open Frame Job ▸ Settings… and scroll to Contributions, the last section. 2. Untick "Show the Contribute button and the yearly reminder" and look at both editor windows. 3. Press the section's Contribute… button. 4. Tick the box again. 5. Close every project so Welcome shows, open Settings and press Contribute…. 6. Repeat in the dark appearance.
- **Expect:** the section has a bold heading, one sentence ("Frame Job is free and open source, made by one developer. Contributions are voluntary and help keep the work going."), the box (ticked at first) and an outlined Contribute… button. Unticking removes the green button from both toolbars at once and Export… moves to the right end; ticking brings it back. The section's Contribute… button opens the Contribute window in every state, with or without a project.
- **Source:** Contribute, in the code Tips (spec §11 TIP-6, TIP-9; `tips_proof.py` C3, C4).
- **Last run:**

**CH-9 — The automatic ask**
- **Do:** 1. Quit Frame Job. In Terminal: `defaults write com.kgalligan.FrameJob FrameJobTipsExports -int 4`, `defaults write com.kgalligan.FrameJob FrameJobTipsFirstExport -date "2026-01-01T12:00:00Z"`, `defaults delete com.kgalligan.FrameJob FrameJobTipsLastAsked` (an error from the last one is fine; the keys keep "Tips" in their names, spec §11 TIP-9). 2. Open the Release app from the Finder, open a short project, File ▸ Export…, export it, and while it writes click into the timeline. 3. When it has finished, press Close on the result. 4. Type Return and Space. 5. Close the Contribute window, then export again and press Close. 6. `defaults read com.kgalligan.FrameJob FrameJobTipsLastAsked`. 7. Afterwards, `defaults delete` the three keys if you don't want this Mac's count to start at 6.
- **Expect:** nothing appears while the result sheet is up. After Close the Contribute window appears once, in front, WITHOUT taking the keyboard: Return and Space go to the editor (Space plays) and do not press Contribute. The second export brings no window. Step 6 prints today's date.
- **Source:** Contribute, in the code Tips (spec §11 TIP-3, TIP-4, TIP-5; `tips_proof.py` W1).
- **Last run:**

**CH-10 — The ask after an agent's export**
- **Do:** 1. Quit Frame Job and set the three keys as CH-9's step 1 does (4 exports, an old first export, no last asked). 2. Open the Release app from the Finder and open a short project. 3. From an MCP client connected with Settings' Copy MCP Command (or from the Assistant tab), ask for an export of the project to a file, then switch to another app and keep typing there while it writes. 4. When the client reports the export done, look at the screen without clicking anything. 5. Ask the client for the project again (`get_project`). 6. Switch back to Frame Job. 7. `defaults read com.kgalligan.FrameJob FrameJobTipsExports`. 8. Afterwards, `defaults delete` the three keys if you don't want this Mac's count to start at 5.
- **Expect:** while you type in the other app nothing takes the keyboard and Frame Job does not come forward; the Contribute window is among Frame Job's windows, in front of its editor. The client's next call answers at once. Back in Frame Job the Contribute window is there, once. Step 7 prints 5.
- **Answer:** did the Contribute window wait behind the app you were using without interrupting it, and was it clear on return why it was there?
- **Source:** Contribute, in the code Tips (spec §11 TIP-4, TIP-8; `tips_proof.py` W4, L4, L5).
- **Last run:**

**CH-11 — The Welcome lockup's wordmark**
- **Do:** 1. Close every project so Welcome shows, in the light appearance. 2. Look at the lockup, then switch to the dark appearance and look again. 3. Turn VoiceOver on (⌘F5), move to the lockup with VO-→ and listen; turn it off. 4. Open Frame Job ▸ About Frame Job.
- **Expect:** 1–2. Under the mark, "Frame Job" in a heavy sans with a red playhead standing between the two words, centred under the mark, about as wide and as far below it as the old type; the letters black in light and white in dark, the playhead red in both, no edges or holes where letters touch. 3. VoiceOver says "Frame Job" once, as text, never "image", and the mark is skipped. 4. The About panel shows the mark and, under the version, "Copyright © 2026 Boppa Llewyn."
- **Answer:** does the wordmark sit right under the mark in both appearances, and match the documentation site's header? What did VoiceOver say, word for word? What did the About panel's copyright read?
- **Source:** spec §11 NM-16 (`designs/design_handoff_app_brand/`); `tools/proof/wordmark_proof.py` W2–W6 measure the size, the spacing, the accessibility element and the colours, not how it looks or what VoiceOver says.
- **Last run:**

**CH-12 — Help opens the documentation site**
- **Do:** 1. Close every project so Welcome shows, and choose Help ▸ Frame Job Help. 2. Open a project and choose it again.
- **Expect:** both times the default browser comes forward on `https://framejob.boppallewyn.com/` and the site's home page loads, and no "Help isn't available" alert shows.
- **Source:** spec §11 PUB-14.
- **Last run:**

## Sound and export

**SE-1 — M3's inspector sections and sheets**
- **Do:** 1. ⌘G and ⇧⌘G (Nest / Un-nest). 2. Turn on the Clip tab's Reverse for a long clip; Cancel the progress sheet; reverse again to the end. 3. Try the Filters, Spotlight, Reflection, Noise Reduction and Compressor sections. 4. Open Export… and look at the Quality row.
- **Expect:** each works and reads cleanly; Cancel stops the reverse and leaves the clip as it was.
- **Source:** #51.
- **Last run:**

**SE-2 — The level meter, mono and pan**
- **Do:** 1. Play speech and music; watch the meter. 2. In the Audio inspector's Mix section, turn on Mix to Mono for a stereo clip. 3. Sweep its Pan from left to right while playing.
- **Expect:** the meter holds peaks and decays smoothly, with no stutter; mono sounds mono; the pan sweeps across the speakers.
- **Source:** #51.
- **Last run:**

**SE-3 — Loudness and mixed formats**
- **Do:** 1. Export at −14 LUFS; play it beside commercial streaming material at the same volume. 2. Put an AAC clip and a WAV clip (different sample rates) on one track; play across the join on the built-in speakers. 3. Watch the meter across the join, and past the end of a short clip playing under a longer one.
- **Expect:** the export sits level with the commercial material; the mixed-format track plays clean, at the right pitch, with no gap. (The scripted half is HS-3.) The meter follows what plays: none of the AAC's level stays lit once the WAV plays, and a finished track adds nothing.
- **Source:** #51 (#34, #65).
- **Last run:**

**SE-4 — Blends, gradients and the blurred background**
- **Do:** 1. Try each blend mode on real footage. 2. Add a gradient shape across the canvas. 3. Clip ▸ Add Blurred Background on a portrait clip in a landscape canvas, at the Fill default.
- **Expect:** blends look as their names say; the gradient is smooth, not banded.
- **Answer:** is the blurred background's default look (blur 1.0) right?
- **Source:** #51.
- **Last run:**

**SE-5 — Export remembers, queues, and plays**
- **Do:** 1. Export with a non-default format, size, quality and loudness; quit and relaunch; open Export… again. 2. Save a user preset, change settings, pick the preset. 3. Start two exports; Window ▸ Export Queue. 4. Save Frame… (⌥⌘E) at a paused frame. 5. Open an exported movie in QuickTime Player. 6. Ask the Assistant to export the project, allow it, and open Window ▸ Export Queue; press its row's Cancel.
- **Expect:** the sheet reopens on the last choices and the preset restores them; the queue is listed once, with per-row progress and Cancel; the saved frame matches the preview; the movie plays in QuickTime with sound; the Assistant's export is a row in the queue with its progress, and Cancel stops it.
- **Source:** #51; spec §10 step 10; #326.
- **Last run:**

**SE-6 — A ×120 preview is watchable**
- **Do:** 1. Put an hour-long recording on the timeline. 2. In the Clip tab's Speed section, type 120 into Rate, or Fit to 30 s. 3. Play it from the start to the end.
- **Expect:** the picture moves through the hour with only short stalls. B52a measured 841 of 869 frames shown, with one 3.4 s stall, on the development machine.
- **Answer:** is a ×120 preview good enough to scan a recording by?
- **Source:** #190.
- **Last run:**

**SE-7 — The ×1000 preview and export**
- **Do:** 1. Set the same hour-long recording to ×1000 (Clip ▸ Speed… ▸ 1000, or Fit to 3.6 s). 2. Play it. 3. Export it as H.264 and play the movie in QuickTime Player.
- **Expect:** the preview does NOT keep up (B52a measured 14 of 936 frames and a 30 s stall) and the export takes a long time (about 25 minutes for 32 s in B52a's run), but the export finishes and plays.
- **Answer:** are the ×1000 preview and export acceptable as they are (the owner's later test, spec §11 #190)?
- **Source:** #190.
- **Last run:**

**SE-8 — Audio at and above the ceiling, and Fit to**
- **Do:** 1. On a clip of speech, set ×12 with Keep pitch on and play it; then turn Keep pitch off and play it again. 2. Set ×13 (the question "“N” will be silent at ×13." appears; answer Set Speed), with Keep pitch on and then off; play each and read the Speed section. 3. Type a length into Fit to and press Return.
- **Expect:** at ×12 the audio plays in both pitch modes and sounds like sped-up speech (with Keep pitch off the clip is briefly silent first while its sound renders, spec §11 SR-28); setting ×13 first shows the question, and Set Speed applies it; at ×13 the clip is silent in both modes and the Speed section says "Audio is silent above ×12"; Fit to commits, the clip takes the typed length, and Rate shows the new rate.
- **Answer:** does the speech at the ceiling sound right?
- **Source:** #190, #212.
- **Last run:**

**SE-9 — HEVC with alpha and ProRes 4444 play transparent**
- **Do:** 1. Set the Document tab's Background opacity to 0 on a project with a title; read the note under it at the inspector's narrowest width. 2. Export… ▸ HEVC with Alpha (MOV); read the footnote on its own line above the sheet's buttons, then rest the pointer on it. 3. Export it, and export the same project as ProRes 4444 (MOV). Play the HEVC file in a Safari page with a coloured background; open each file in QuickTime Player, and lay each over a clip in Final Cut.
- **Expect:** the note reads "Transparent — kept by 3 export formats." uncut; the footnote reads "HEVC_ALPHA · MOV · alpha" whole, on a line of its own above the buttons, and resting the pointer on it shows the same line; for both files, the title's edges are clean in every player, with no dark fringe and no line at the frame's edge.
- **Source:** #103, #242, spec §11 G-33, G-35.
- **Last run:**

**SE-10 — Synchronize Audio on real camera and recorder footage**
- **Do:** 1. Record one take on a camera (its own microphone) and a separate recorder at once, starting them a few seconds apart; clap once near the start. 2. Import both, put the camera clip on one track and the recorder on another anywhere, select both and choose Clip ▸ Synchronize Audio. 3. Mute the camera clip's audio and play the start, the middle and the end of the take; then unmute it and listen to the two together. 4. Try it on a take longer than 10 minutes, and on two clips that are not the same take. 5. On the long take, select the recorder and read its speed in the inspector; export the timeline and watch the end of the exported file too. 6. Trim a long recorder clip so its speech sits near the camera's (as on a real project, within a second or two), then Synchronize Audio. 7. Put both clips at 0:00 where the recorder's matching sound comes later in its file than the camera's, and Synchronize Audio. 8. Select two clips that are not the same take — two takes of the same words, if you have them, each trimmed to the same sentence — and Synchronize Audio.
- **Expect:** a press straight after import may beep, nothing moved, with the inspector's foot saying the clip "is still being analysed for Synchronize Audio" — try again once the analysis lands (about 3 s for a phone clip and a recorder file like the owner's); then the recorder moves and the camera stays; the clap and the speech line up with the picture by eye and ear at the start; the two together sound like one recording, not an echo (a frame is 33 ms at 30 fps, so a slight doubling can remain); one ⌘Z puts the recorder back. Two unrelated clips beep and the inspector's foot says "no matching sound found …", nothing moved. On a long take the END lines up as well as the start (the drift is corrected): the recorder's speed reads a hair from ×1 (×0.9998 or ×1.0002, say), "Keep pitch" is off, the corrected recorder is silent in the preview until its sound has rendered in the background (a few seconds for a long take, spec §11 SR-28), and the corrected sound has no audible artefact — no warble, no pitch change you can hear, no clicks. In the exported file the recorder still sits under the picture at the start, middle and end (since #298's phase 2 the proof finds an exported near-×1 clip within 1 ms of the same clip at ×1; the preview is SE-13's). The trimmed recorder lines up with the speech you trimmed it to, even when the files share other sound elsewhere. With both at 0:00, the recorder stays at 0:00 and plays in sync, having lost just the head that would have fallen before 0:00 (its in point moves later); one ⌘Z puts both back. With both at 0:00 a match found only near where the clip sits is a WEAK one, so the Weak match sheet (SE-11) comes first. Two clips from different takes — even two takes of the same words — beep, nothing moved, and no Weak match sheet comes up: the inspector's foot either names the candidates ("… moving clip N by −12.40 s (confidence 4.31) or …") and the rule, or says the sound matches but "their waveforms do not line up there (GCC-PHAT confidence …), so they are not one recording." (since round 3, spec §11 SY-29).
- **Answer:** does the result line up by eye and ear at the start, middle and end of a long take, in playback and in the export, does the corrected recorder sound clean, does a trimmed or head-trimmed recorder line up, and does the refusal's list read sensibly?
- **Source:** road maps "audio-sync" and "audio-sync-2" and round 3 (`designs/adr/audio-sync.md`), spec §11 SY-1..SY-22, SY-28..SY-30.
- **Last run:**

**SE-11 — The Weak match sheet**
- **Do:** 1. Take a camera clip and a recorder from ONE recording, each trimmed to the same few seconds of speech, and place the recorder about a second from where it lines up (as the proof's S29 does with the owner's second pair: `IMG_0019.MOV` from 2 s for 3 s at 6.27 s, `record.aifc` from 150 s for 3 s at 5 s); select both and choose Clip ▸ Synchronize Audio. 2. Read the sheet, then press Cancel. 3. Choose Synchronize Audio again and press Apply. 4. Press ⌘Z.
- **Expect:** the sheet names the recorder and the move in plain words ("Weak match: move “record.aifc” 1.00 s later?", naming a trim too when the move would start it before 0:00) and says the match's confidence fell short of what applies on its own; Cancel changes nothing and leaves no undo step; Apply lines the recorder up as SE-10 says; one ⌘Z puts it back.
- **Answer:** does the sheet read clearly, and would you know from it what Apply will do?
- **Source:** road map "audio-sync-2" and round 3 (`designs/adr/audio-sync.md`), spec §11 SY-19, SY-30.
- **Last run:**

**SE-12 — The Synchronizing Audio sheet**
- **Do:** 1. Put two long clips (a camera take and its recorder, ten minutes or more) on two tracks, select both and choose Clip ▸ Synchronize Audio. 2. While the sheet is up, try to scroll the timeline and open a menu. 3. Choose Synchronize Audio again and press Cancel while the sheet is up. 4. Choose it once more and let it finish.
- **Expect:** a "Synchronizing Audio" sheet with a moving bar and Cancel comes up at once, and the window does not beach-ball while it matches; the Clip menu's Synchronize Audio is greyed while it is up; Cancel takes the sheet down and nothing moves, with no undo step; left alone the sheet goes by itself and the result is SE-10's, and a weak one brings SE-11's sheet once this one has gone.
- **Answer:** does the app stay responsive while it matches, and is it clear that it is working and how to stop it?
- **Source:** road map "audio-sync-2" (`designs/adr/audio-sync.md`), spec §11 SY-22.
- **Last run:**

**SE-13 — Sound in sync in the preview at both output rates**
- **Do:** 1. In Audio MIDI Setup set the output device to 48 kHz. 2. On one timeline, put a 44.1 kHz clip and a 16 kHz clip (a phone voice memo or a recorder file), each with a clap placed at 5:00, and a clip with a clap or a flash at its start set to ×0.5 with Keep pitch off, and a clip with Noise reduction turned up — each against a flash or a visible clap on the picture track. 3. Play each in the preview. 4. Set the output device to 44.1 kHz in Audio MIDI Setup and play each again.
- **Expect:** in both passes each clap lands on its flash by eye and ear in the preview: the 44.1 kHz and 16 kHz claps at 5:00, the ×0.5 varispeed clip and the noise-reduced clip all in sync, with no echo or lag you can see or hear.
- **Record:** the output device's rate for each pass, and any clip that was out of sync in either.
- **Answer:** is every clip in sync in the preview at 48 kHz and at 44.1 kHz?
- **Source:** #298 phase 2, spec §11 SY-23..SY-27 (the export is pinned by `export_offset_proof.py`; the preview's output latency and a 44.1 kHz device are not measured).
- **Last run:**

**SE-14 — Keep pitch sounds clean**
- **Do:** on a clip of speech set ×0.9995, ×0.9 and ×1.5 with Keep pitch on, play each and export each.
- **Expect:** ×0.9995 sounds the same as ×1; ×0.9 and ×1.5 keep the voice's pitch with no warble, phasing or echo.
- **Answer:** does Keep pitch sound clean?
- **Source:** #299, spec §11 SY-39, SY-40.
- **Last run:**

**SE-14b — A slowed clip goes on from where it paused**
- **Do:** on one track put a clip of speech at ×1, and on another a clip of different speech at ×0.5 with Keep pitch on. Play a few seconds in, press Space, press Space again, and do that ten times, some presses quick and some slow. Then do it once more a few seconds after the slowed clip has ended.
- **Expect:** each time both voices go on from the words they stopped at, together, about half a second after the press, with no words skipped and no click.
- **Answer:** does the slowed voice always go on from where it paused?
- **Source:** #835, spec §11 AU-171 (`slow_resume_proof.py` reads where the player asks for its sound, not what is heard).
- **Last run:**

**SE-15 — Importing many long files at once keeps sound playing**
- **Do:** import 20 or more long audio files at once (File ▸ Add Media…, ⇧⌘I), then at once play a clip, and set a speed ramp on another clip and play it.
- **Expect:** playback is heard, the ramp's sound arrives, and the waveforms fill in over time.
- **Answer:** does sound keep playing while the imports' caches are built?
- **Source:** #367 (spec §11 #367).
- **Last run:**

**SE-16 — A constant Keep pitch off speed sounds clean**
- **Do:** set a 60 s clip of speech to ×4 with Keep pitch off; play it at once, then play it again; export it and play the export.
- **Expect:** the first play has a few seconds of silence, then clean ×4 tape-pitch sound with no click; the second play has sound from the start; the export sounds the same.
- **Answer:** after the brief silence, does the ×4 speech sound clean, and does the export match?
- **Source:** #334, spec §11 SR-28.
- **Last run:**

**SE-17 — An AV1 export plays and comes back in**
- **Do:** on a Mac with an M3 or later, export a project with sound and motion as AV1 (MP4) at each Speed; play each file in QuickTime Player; import one into a new Frame Job project and play it.
- **Expect:** each file plays in QuickTime with its picture and sound in sync and no corruption, and Frame Job imports it, previews it and plays its sound in sync.
- **Answer:** does the AV1 export play in QuickTime and come back into Frame Job, picture and sound in sync?
- **Source:** #377, codec-export C1 (spec §11 CX-10, CX-12).
- **Last run:**

**SE-18 — An AV1 (WebM) export plays in the browsers and comes back in**
- **Do:** 1. Export a project with sound, motion and two chapter markers as **AV1 (WebM)** from File ▸ Export…. 2. Open the file in Chrome and in Firefox, play it through and scrub it. 3. On a Mac with an M3 or later, import it into a new Frame Job project, put it on the timeline and play it.
- **Expect:** both browsers play the picture and the Opus sound in sync to the end, with no corruption, no click at the start or the end, and seeking lands where it is asked; on the M3 or later Frame Job imports it, previews it and plays its sound in sync.
- **Answer:** does the WebM play in Chrome and Firefox, and come back into Frame Job on an M3 or later, picture and sound in sync?
- **Source:** #377, codec-export C3 (spec §11 CX-6, CX-7, CX-15); `tools/proof/webm_export_proof.py` reads the file through ffprobe, ffmpeg and an EBML walk on an M2 Max, which cannot decode AV1, not how a browser plays it.
- **Last run:**

**SE-19 — A VP9 (WebM) export plays in the browsers and comes back in on another Mac**
- **Do:** 1. Export a project with sound, motion and two chapter markers as **VP9 (WebM)** from File ▸ Export…. 2. In an HLG project (Document tab ▸ Dynamic Range ▸ HDR (HLG)) with an iPhone HLG clip, export **VP9 (WebM)** at Dynamic Range HDR (HLG). 3. Open both files in Chrome, Firefox and Safari, play each through and scrub it. 4. On another Apple silicon Mac (an M1 or M2 if one is at hand), import both into a new Frame Job project, put each on the timeline and play it.
- **Expect:** every browser plays the 8-bit file's picture and Opus sound in sync to the end, with no corruption, no click at the start or the end, and seeking lands where it is asked; the HLG file (10-bit, VP9 Profile 2) plays in each browser that decodes Profile 2, its highlights not washed out or clipped flat on an HDR display, and a browser that cannot play it says so rather than showing a broken picture; Frame Job on the other Mac imports both, previews them and plays their sound in sync.
- **Answer:** do both VP9 files play in Chrome, Firefox and Safari, and come back into Frame Job on another Apple silicon Mac, picture and sound in sync? Which browser, if any, did not play the HLG file?
- **Source:** #377, codec-export C4 (spec §11 CX-16); `tools/proof/vp9_export_proof.py` reads the files through ffprobe, ffmpeg and an EBML walk and re-imports them on the M2 Max that builds Frame Job, not how a browser or another Mac plays them.
- **Last run:**

**SE-20 — The AV1 and VP9 estimate and the queue's memory wait read clearly**
- **Do:** 1. File ▸ Export… on a 4K project; pick **AV1 (MP4)** at each Speed, then **AV1 (WebM)**, **VP9 (WebM)** and H.264, and read the readout under the format each time. 2. In other 4K projects, start **Export…** sheets as AV1 (MP4) at Speed Smaller (about 8.1 GB each): one on a 32 GB Mac, two on 64 GB, three on 96 GB, four on 128 GB. 3. While they run, in another project press **Add to Queue** for a 4K AV1 (MP4) export, then for an H.264 one, and open Window ▸ Export Queue. 4. Read the held AV1 row at the window's opening width, rest the pointer on it, then widen the window. 5. Let the sheets finish.
- **Expect:** the readout's second line reads "Estimated time: about …" on each AV1 and VP9 choice, whole and uncut, changing with Speed, and is gone on H.264; the held row starts "Waiting for memory: AV1 and VP9 exports running now hold about …" and ends in "…" where it does not fit, never running under the Cancel button; its tooltip ends with the whole sentence, the GB figures included; the H.264 job runs while the AV1 one waits, and the AV1 job starts once enough sheets finish.
- **Answer:** does the estimate's line sit well under the readout, and is the held row readable enough with the whole sentence a hover away?
- **Source:** #377, codec-export C6a (spec §11 CX-18); `tools/proof/encoder_limit_proof.py` reads the sentence, the tooltip and the estimate's text (S1, Q4), not how they look.
- **Last run:**

**SE-21 — A VP9 with Alpha (WebM) export is transparent in the browsers**
- **Do:** 1. Make a project with a transparent background (Document tab ▸ Background), a title with soft edges and a shape that moves across it for a few seconds, and some sound. 2. Export it as **VP9 with Alpha (WebM)** from File ▸ Export…. 3. Make a web page that plays the file in a `<video autoplay loop muted controls>` over a checkerboard or a bright coloured background, and open it in Chrome, Firefox and Safari. 4. In each, watch it through, then drag the playhead to the middle and to near the end.
- **Expect:** in Chrome and Firefox the page's background shows through wherever the canvas was transparent, the title's and the shape's edges are clean — no dark fringe, no halo, no box around them — and the picture's colour is the project's; seeking lands where it is asked with the transparency intact, and no frame flashes opaque or black. Safari is the open question: it may play the picture opaque or not at all.
- **Answer:** is the file transparent, with clean edges, through play and seek in Chrome and in Firefox? What does Safari do with it — transparent, opaque, or not at all?
- **Source:** #377, codec-export C5 (spec §11 CX-17 (8)); `tools/proof/vp9_alpha_export_proof.py` decodes the alpha with ffmpeg's libvpx decoder and walks the file, not how a browser composites it. Safari's answer goes into CX-17 and the site's `export/transparency.mdx` and `export/av1-and-vp9.mdx` pages.
- **Last run:**

**SE-22 — Normalize lifts a quiet microphone past 400 % and it plays clean**
- **Do:** 1. Import a quiet desktop-microphone recording (`samples/Rode-usb-mic.m4a`, or any voice peaking near −18 dBFS) and put it on the timeline. 2. Set the Normalize row's Mode to Peak (Loudness is the default since AP2, spec §11 AU-25), press Normalize in the Clip tab's Volume section and play it in the preview through headphones and the built-in speakers. 3. Type 1200 in the Volume field, then drag the slider.
- **Expect:** Normalize sets the volume past 400 % (about 755 % for the RØDE file) and the Gain row reads about +17.6 dB; the slider's knob sits at its right end while the field shows the true value; the voice plays clearly louder than before with no crackle or distortion; at 1200 % the meter shows the mix past full scale and it may audibly clip, which is expected; a drag writes values within 0–400 %.
- **Source:** the owner's audio pass (spec §11 AU-1); `tools/proof/phase5_proof.py` 5c measures the normalised export at −1 dBFS and `core/tests/audio_gain.rs` holds the ceiling.
- **Last run:**

**SE-23 — The loudness read-out and Normalize's Loudness mode read and sound right**
- **Do:** 1. Import `samples/Rode-usb-mic.m4a` (or any voice recording) and select its clip; open the Clip tab's Volume section. 2. Read the Loudness and At volume rows just after the import, then once they settle. 3. Drag the Volume slider slowly and watch At volume; let go. 4. Check the Normalize row's Mode reads Loudness (the default) and its Target −16, press Normalize, open the Limiter section, and play the clip through headphones. 5. Put a second, louder clip beside it, select both, press Normalize, and play across the two. 6. Set Mode to Peak, quit and relaunch, and look at the Normalize row.
- **Expect:** the Loudness row reads "measuring…" briefly, then about "−41.7 LUFS · −18.5 dBTP" for the RØDE file; At volume follows the drag smoothly with no stutter in the drag, and the Loudness row is unchanged; the Target field is greyed in Peak mode and live in Loudness; the RØDE clip comes up to about −16 LUFS, its Limiter section turned on at "−1.0 dBTP" and At volume reading about "−16.0 LUFS · −1.0 dBTP", and plays clean, with no crackle; the two clips sound about equally loud; Peak and the target are still chosen after the relaunch; the rows fit the inspector's width with nothing cut off.
- **Answer:** does the read-out settle to a believable number, does the drag stay smooth, and do the normalised clips sound matched and clean?
- **Source:** road map "audio" AP1 (spec §11 AU-10..AU-16) and AP2 (AU-24, AU-25); `tools/proof/loudness_normalize_proof.py` measures the exports (N3–N13) and `tools/proof/loudness_cache_probe.py` the read-out's arithmetic and the memo (C1–C11), not how the rows look or the sound.
- **Last run:**

**SE-28 — The clip limiter holds peaks without pumping or distortion**
- **Do:** 1. Import `samples/Rode-usb-mic.m4a` (or any voice recording) and a music track with drums. 2. On the voice, press Normalize (Loudness, −16) and play it through headphones in the preview, then export it as WAV and play the file. 3. On the music, open the Limiter section, tick Limit peaks at the default −1.0 dBTP and 100 ms, set Volume to 400 %, and play it; then try Release at 50 and at 500. 4. Look at the Limiter section at the inspector's narrowest and widest.
- **Expect:** the voice sounds natural at the louder level: no pumping (the background breathing up and down between words), no crackle, no dulled consonants, and the preview sounds like the export; the music at 400 % sounds louder and denser but not distorted, with no audible pumping on the drums at 100 ms (some at 50 ms is expected; 500 ms sounds smoother and quieter between hits); the section's summary reads "−1.0 dBTP", or "off" with the box unticked, and its rows fit with nothing cut off.
- **Answer:** at the default settings, do speech and music sound clean, without pumping or distortion, and does the preview match the export?
- **Source:** road map "audio" AP2 (spec §11 AU-20..AU-26); `tools/proof/limiter_probe.py` and `tools/proof/limiter_proof.py` measure the ceiling, the delay and the block sizes, not how it sounds.
- **Last run:**

**SE-24 — A linked pair looks linked, and a J-cut is heard in the preview**
- **Do:** 1. Put two talking-head clips with sound back to back on one track and Detach Audio (⌥⌘D) on both. 2. Click the second picture, then its sound, at S, M and L track heights, in both appearances. 3. Drag the second sound onto an empty track, then drag its start edge half a second earlier. 4. Play across the cut in the preview, then select either half of the second pair and choose Clip ▸ Attach Audio (⇧⌥⌘D); trim the sound back to the picture's start and attach again.
- **Expect:** each detached clip shows a link symbol after its kind symbol in the name strip, never overlapping the name or the label dot; selecting one half draws the other with a dashed accent ring, clearly different from the coral selection ring; the dragged sound changes track while its picture stays; in the preview the second shot's voice starts half a second before its picture, with no click or gap at the cut; the first Attach Audio beeps with "Refused: clip …'s picture and clip …'s sound do not cover the same time; …" at the inspector's foot; the second leaves one clip with its waveform back.
- **Answer:** do the link symbol and the echo ring read clearly at every height and in both appearances, and does the J-cut sound right?
- **Source:** road map "audio" AP9 (spec §11 AU-90…AU-97); `tools/proof/ap9_split_edits_proof.py` measures the offsets in the export, not how the chrome looks or the preview sounds.
- **Last run:**

**SE-25 — Duck by Speech: the music drops for the words, and the line shows where**
- **Do:** 1. Put a voice-over with pauses (`samples/Rode-usb-mic.m4a`, or your own) on one track and music under it on another. 2. Select the voice; in the Clip tab's Ducking section turn on Duck other audio, then set Duck by to Speech. 3. Play it through headphones; then try Pre-roll 0 and Hold 0, and Pre-roll 1 s and Hold 1 s. 4. Look at the voice clip on the timeline at the S, M and L track heights, and zoom in and out. 5. Undo once.
- **Expect:** the music dips just before each phrase and comes back in each pause long enough for the hold and release, with no click or pumping on short gaps between words; a thin yellow line runs across the voice clip's waveform, high where the music plays at full level and low where it is ducked, following the phrases at every height and zoom; the Speech choice is greyed for a clip whose speech is still being detected; one Undo puts the duck back to Clip Length.
- **Answer:** do the defaults (0.5 s pre-roll and hold) sound natural on real speech, and is the yellow line easy to read over the waveform in both appearances?
- **Source:** road map "audio" AP11 (spec §11 AU-110..AU-113); `tools/proof/audio_ap11_proof.py` D1–D4 measure the bed's level on an export and `core/tests/duck_speech.rs` the ramps, not how it sounds or looks.
- **Last run:**

**SE-26 — Fade and crossfade shapes sound as their names say**
- **Do:** 1. Give a music clip a 2 s fade in and a 2 s fade out; play each with In shape and Out shape on Linear, S-Curve, +3 dB and −3 dB. 2. Overlap two different takes of speech with Crossfade Audio on and play the join with Crossfade Shape on +3 dB, then Linear.
- **Expect:** +3 dB fades are heard straight away and −3 dB fades feel long and slow to start, S-Curve eases in and out, Linear sits between; the +3 dB crossfade holds the level across the join where Linear dips audibly in the middle; no shape clicks at either end.
- **Source:** road map "audio" AP11 (spec §11 AU-114, AU-115); `tools/proof/audio_ap11_proof.py` F1–F4 and X1 measure the shapes on an export, not how they sound.
- **Last run:**

**SE-27 — Voice Isolation sounds clean on a real voice at 100 % and at 50 %**
- **Do:** 1. Put your own voice recorded in an ordinary room (`samples/Rode-usb-mic.m4a`, or a camera's own microphone) on the timeline and select it. 2. In the Clip tab's Voice Isolation section tick Isolate voice and wait for Status to read Ready. 3. Play it through headphones at Amount 100 %, then at 50 %, then with Isolate voice off. 4. Turn on Noise Reduction at 50 % as well and play it again. 5. Export it and play the export.
- **Expect:** Status reads Rendering… for a moment and then Ready, and the preview switches over by itself; at 100 % the room, hiss and echo are gone between words and the voice keeps its own tone, with no warble, metallic edge, swallowed word endings or pumping; at 50 % the room is lower but still there and sounds natural; adding noise reduction doesn't make the voice thinner; the export sounds like the preview.
- **Answer:** at 100 % and at 50 %, does the isolated voice sound clean and natural on your voice, or do you hear artefacts (and where)?
- **Source:** road map "audio" AP5 (spec §11 AU-51, AU-53, AU-56); `tools/proof/audio_ap5_proof.py` I1–I10 measure alignment, the pause floor and the speech bands on exports, not how the voice sounds.
- **Last run:**

**SE-46 — Voice Isolation and a voice effect sound right on a speed-changed clip**
- **Do:** 1. Put your own voice recorded in an ordinary room (`samples/Rode-usb-mic.m4a`) on the timeline four times. 2. Set the first clip to ×1.25 and the second to ×2 with Keep pitch on, the third to ×2 with Keep pitch off, and give the fourth a speed ramp (Clip ▸ Speed Ramp…, Ramp Up to ×2). 3. On each, tick Isolate voice in the Clip tab's Voice Isolation section and wait for Status to read Ready. 4. Play each through headphones at Amount 100 %, then 80 %. 5. On the ×2 Keep pitch on clip change Amount to 50 % and play straight away, then again once Status reads Ready. 6. Add Voice Effect ▸ Space: Hall to the ×2 Keep pitch off clip, wait for Ready and play it. 7. Export and play the export.
- **Expect:** each clip plays its voice at its speed with the room and hiss gone between words, as a clip at normal speed does; at 80 % there is no doubling, flanging or hollow "phasey" sound (the voice and what is left of the room stay in step); after the Amount change the clip plays without isolation for a moment and then switches over by itself; the Hall is heard on the sped-up voice, its tail shorter than at normal speed, with no burst of sound at the clip's first frame; the export sounds like the preview.
- **Answer:** does an isolated voice on a speed-changed clip sound as clean as one at normal speed, and is the moment without isolation after an Amount change acceptable?
- **Source:** spec §11 AU-55 and AU-145 as amended (#387); `tools/proof/audio_ap5_proof.py` I7a–I7e and `tools/proof/voice_proof.py` I11–I13 measure the pause floor, the alignment and the effect's signature on exports, not how the voice sounds.
- **Last run:**

**SE-29 — The EQ presets, the hum notch and a channel pick sound right on a voice**
- **Do:** 1. Import `samples/Rode-usb-mic.m4a` (or any voice recording) and select its clip; open the Clip tab's Sound sub-tab and its EQ section. 2. Press Rumble Cut, play through headphones, then add De-mud, then Presence, playing after each; tick and untick Bypass while it plays. 3. On a voice with mains hum (or the same clip with a 50 or 60 Hz hum mixed under it), tick Remove hum in the Hum section, pick the hum's Mains, and play it at Depth 12, 30 and 48. 4. On a stereo file with the voice on one side only, set Channels to Left Only (or Right Only, whichever holds the voice), then Swap Left and Right. 5. Look at the EQ section's curve at the inspector's narrowest and widest, in both appearances.
- **Expect:** Rumble Cut takes the low rumble out of the pauses with the voice's weight intact; De-mud makes the voice clearer and less boomy without thinning it; Presence makes words easier to follow without hiss or harsh "s" sounds; Bypass switches between the dry and the EQ'd sound with no click; the hum fades away at 30 dB with the voice still sounding natural, and 48 dB takes no more of the voice than 12; the one-sided voice plays from both speakers at its own level with Left Only (or Right Only), and Swap puts it on the other side; the curve shows each preset's shape and the hum's notches, and greys when bypassed; the rows fit with nothing cut off.
- **Answer:** are the presets' ±3 dB moves the right size for this voice, does the notch take the hum without colouring the voice, and does the pick play a one-sided recording at its level?
- **Source:** road map "audio" AP3 (spec §11 AU-31..AU-34, AU-38); `tools/proof/eq_probe.py` and `tools/proof/eq_proof.py` measure the responses, the notches and the picks against their analytic values, not how they sound.
- **Last run:**

**SE-30 — The Loudness Meter moves smoothly and resets only when it should**
- **Do:** 1. Open a project with speech on one track and music on another, with a gap of half a second or more between two clips on one track. 2. Choose View ▸ Loudness Meter (⌃⌘L) and play from the start. 3. Pause and continue; then click the ruler somewhere else while playing. 4. Click the column's Reset. 5. While playing, open the View menu and hold it open for 5 s. 6. Play through the gap. 7. Look at the column in light and dark appearance.
- **Expect:** the M and S bars, the timeline bar's meter and the four figures move smoothly with no stutter; on steady material M and S settle near each other; the accent line sits at the Normalize target (−16 unless changed); a seek and Reset clear Integrated and True peak max and start again, while pause and continue, the held menu and the gap do not; at J or L speeds M and S read "—" and the footer says "Measured only at normal speed."; every label, figure and the footer fit the column in both appearances.
- **Answer:** do the figures move smoothly, and do they reset only on a seek or Reset?
- **Source:** road map "audio" AP7 (spec §11 AU-70…AU-76); `tools/proof/audio_ap7_proof.py` measures the arithmetic (T1–T24) and the player against an export (L1–L3), not how the column looks or moves.
- **Last run:**

**SE-31 — The gate and the de-esser at their defaults sound natural on a voice**
- **Do:** 1. Import `samples/Rode-usb-mic.m4a` (or any voice recording with pauses and "s" sounds) and select its clip; wait for the Volume section's Loudness row to show a figure. 2. In the Gate section tick Gate pauses and play through headphones, then untick and tick it again while it plays; look at its Status and Loudness rows. 3. Set Hold to 0 and play a passage with quick words, then back to 50. 4. In the De-esser section tick Reduce sibilance and play a passage full of "s" and "sh" sounds; untick and tick it again while it plays. 5. Export the clip with both on and play the export. 6. Look at both sections at the inspector's narrowest and widest, in both appearances.
- **Expect:** the pauses get clearly quieter with no chatter (the gate fluttering open and shut on breaths or room noise) and no pumping of the noise as words start and stop; word endings and soft consonants are not clipped at Hold 50 (Hold 0 may clip them); Status reads "Opens above" a level about 10 dB under the Loudness figure; the "s" sounds are softer without the voice sounding lispy, dull or muffled; ticking either box makes no click; the export sounds like the preview; the rows and read-outs fit with nothing cut off.
- **Answer:** are the gate's defaults (10 dB under the clip's loudness, 4:1, 20 dB range, 50 ms hold, 100 ms release) and the de-esser's (6 kHz, at the clip's loudness, 6 dB) right for this voice, and does either stage chatter, pump or lisp?
- **Source:** road map "audio" AP4 (spec §11 AU-40..AU-49); `tools/proof/audio_ap4_probe.py` and `tools/proof/audio_ap4_proof.py` measure the curves, times, the floor and the band reduction against their analytic values, not how they sound.
- **Last run:**

**SE-32 — Each voice effect sounds like its name on a real voice, and stays in sync**
- **Do:** 1. Put your own voice (`samples/Rode-usb-mic.m4a`, or a camera clip of you talking, where you can see your lips) on the timeline and select it. 2. In the Sound sub-tab's Voice Effect section pick each effect in turn, wait for Status to read Ready, and play a few words through headphones: the four Voice ones, the five Tone ones, Lo-Fi and Distorted, then Echo, Room, Hall, Plate and Cathedral. 3. On Pitch, move Pitch to −12, −5, +5 and +12; on Robot, Distorted and Cathedral, set Amount to 25 % and 50 %. 4. On the camera clip with Pitch at +5, watch the lips against the voice. 5. Turn on Voice Isolation as well with Robot, and export one effect and play the export.
- **Expect:** every effect sounds like its name; switching between them keeps about the same loudness; Robot is a clear metallic, buzzing voice that is still understandable; the pitch shifter changes the pitch without changing the speed, with no more than a light warble at ±12; Telephone and Radio sound band-limited, the radio slightly gritty; the reverbs grow from Room to Cathedral and their tails stop at the clip's end; lower amounts sound like less of the same effect; the lips and the voice stay together on a pitch effect; with isolation on the effect works on the clean voice; the export sounds like the preview.
- **Answer:** does each effect sound right on your voice (which do not, and how), does Robot sound like a robot, are the pitch shifter's artefacts acceptable, and do lips and voice stay in sync?
- **Source:** road map "audio" AP14 (spec §11 AU-141, AU-142, AU-146); `tools/proof/voice_proof.py` measures each effect against E0's numbers (pitch, band tilt, sidebands, echo times, reverb tails, loudness and sync), not how it sounds.
- **Last run:**

**SE-33 — A track's Volume and Pan panel reads and feels right**
- **Do:** 1. Put a stereo music or voice clip on a track and play it through headphones. 2. Click the track header's fifth switch (the sliders); drag Volume down to −12 dB and back to 0 while it plays, then drag Pan from −100 to 100 and back. 3. Type 6 in the Volume field and press Return; pick −50 from Pan's quick picks. 4. Press Reset. 5. Open the same panel from the header's right-click menu and from Track ▸ Mix…, and press ⌘Z after a drag. 6. Remove the track (or undo the track's creation) while the panel is open. 7. Look at the panel and the lit switch in light and dark appearance.
- **Expect:** the sound follows the drag smoothly with no clicks or zipper noise; Pan moves the sound from the left speaker to the right with no dip in the middle; the drag is one undo step that puts the level back; Reset returns to 0 dB and centre and greys itself; the switch lights while the volume or pan is not at its default; "Off" shows at the left end of Volume; the panel closes when its track is gone; the labels, fields and read-out fit in both appearances.
- **Answer:** does the panel's level and pan feel right while playing, and is anything cut off or unclear?
- **Source:** road map "audio" AP10 part 1 (spec §11 AU-104, AU-105); `tools/proof/audio_ap10_proof.py` measures the fader and pan arithmetic on exports and the meter against the export (F1–F5, P1–P5, V1), not how the panel feels.
- **Last run:**

**SE-34 — The export's master limiter doesn't pump on music or speech, and the Bit depth row fits**
- **Do:** 1. Put a loud music bed under `samples/Rode-usb-mic.m4a` (or any voice) on a second track, with both clips turned up until the timeline bar's meter touches the top. 2. Export Audio only (WAV) with Loudness Off and play the file; then again at −14 LUFS and play that. Note each export's "peaks limited by …" figure. 3. Export the voice alone at −16 LUFS and play it. 4. Pick Audio only (WAV), then H.264, and look at the Bit depth row (after Quality) in light and dark appearance; pick 24-bit on WAV and export.
- **Expect:** the music's beat and the voice's loud syllables come through without the level audibly ducking and swelling around them (pumping), without crackle or distortion on the peaks, and the quiet passages are not pulled up between beats; a figure of a few dB sounds like the preview turned up, and only a very large one (10 dB or more) may be heard as squashed; the Bit depth row reads 16-bit or 24-bit, is live on WAV and AIFF and greyed out on H.264 showing the last choice, and fits with nothing cut off; the 24-bit file plays and the footnote reads `LPCM · WAV · 24-bit`.
- **Answer:** at what "peaks limited by" figure does the master start to be audible on music, and on speech — and does it ever pump or distort below that?
- **Source:** road map "audio" AP2 part 2 (spec §11 AU-27..AU-29); `tools/proof/export_master_proof.py` measures every peak against the ceiling by two meters, the latency compensation and the 24-bit files' low bits, not how the limiting sounds.
- **Last run:**

**SE-35 — The volume line reads clearly, drags well, and a point added is heard**
- **Do:** 1. Put a voice or music clip on the timeline at the Medium and then the Large track height; give it a 1 s fade in, and put a speech-ducking clip on another track over part of it. 2. Look at the white line over its waveform in light and dark appearance. 3. Drag the line up and down while the clip plays, watching the readout beside the pointer; drag it below where you pressed down to the bottom. 4. ⌥-click the line twice, at two places a second or more apart, then ⌥-drag a third point down by about 10 dB, and play across all three. 5. Press ⌘Z after each step. 6. ⇧-click the line of a second clip, and double-click the line. 7. Mute the track and look at the line.
- **Expect:** the line follows the fade, the duck's dips and the volume actions where you hear them, and reads against the waveform and the clip colour in both appearances; the action squares sit on the line at each point; a drag moves the level smoothly with no clicks or zipper noise, the readout shows the clip's own level in dB with one decimal and "−∞ dB" at the bottom; a ⌥-click adds a band on the action lane and changes nothing you hear until you drag; the dragged point is heard as a ramp from the previous point; each step is one ⌘Z; ⇧-click adds the second clip to the selection and a double-click renames; a muted track's line lies along the bottom.
- **Answer:** is the line easy to see and grab, does dragging and adding points feel right, and does what you hear match the line?
- **Source:** road map "audio" AP8a (spec §11 AU-81…AU-84); `tools/proof/volume_line_proof.py` measures the line against the plan, the drag's arithmetic, the points' ops, the hit order and one undo step (V1–V9), not how it looks, feels or sounds.
- **Last run:**

**SE-36 — Stems and the mix line up in another editor and play as the mix** (provisional)
- **Do:** 1. Put a voice (`samples/Rode-usb-mic.m4a`) on a track named Dialogue and a music bed on a track named Music, overlapping, at moderate levels (the timeline bar's meter well under the top). 2. Export Audio only (WAV), 24-bit, Loudness Off, with Stems ▸ One per Track, and note the finish line and the three files beside each other in the Finder. 3. Import the mix and both stems into another editor (Logic, GarageBand, Audacity, DaVinci Resolve or Reaper) at time zero on three tracks. 4. Play the two stems together with the mix muted, then the mix alone; invert the mix's polarity and play all three. 5. Look at the export sheet's Stems row on Audio only (WAV) and on H.264, in light and dark appearance.
- **Expect:** the finish line reads "Exported “Mix.wav” and 2 stems."; the stems start at zero with the mix, run as long as it, and played together sound like the mix; with the mix inverted the three cancel to silence (or a faint hiss at the last bit); the Stems row reads None, One per Track or One per Track Name, is live on the three audio formats and greyed out on H.264 showing the last choice, and fits with nothing cut off.
- **Answer:** do the stems line up and sum to the mix in your editor, and is the Stems row clear?
- **Source:** road map "audio" AP10 part 2a (spec §11 AU-108); `tools/proof/audio_ap10b_proof.py` measures the stems' sum against the mix sample for sample, the names, the refusals and the cancel, not how another editor reads the files.
- **Last run:**

**SE-37 — Animated pan, EQ, compressor and isolation sound smooth, and a switch at an action's end is clean**
- **Do:** 1. Put `samples/Rode-usb-mic.m4a` (or any voice) on the timeline, play the playhead to 2 s and Add Action (⌥⌘K); drag its band to run 2 s–6 s. 2. With the action selected, set Pan to +100 % in the Sound sub-tab, play across the action on headphones, then export Audio only (WAV) and play the export. 3. Undo, and do the same with the EQ's Band 2 Gain at +12 dB, then the Compressor (turned on on the clip itself at Threshold −40 dB) at Threshold 0 dB at the action's end, then Voice Isolation's Amount from off to 100 %. 4. Undo, tick Limit peaks with the action selected, set its Ceiling to −12 dBTP, and play across the action's end; then tick an EQ High-pass on the clip itself (no action selected), select the action and untick High-pass, and play across its end. 5. Look at the Sound sub-tab's rows with the action selected in light and dark appearance.
- **Expect:** the pan sweeps smoothly from the centre to the right with no steps, zipper noise or clicks; the EQ boost, the compressor's squeeze and the isolated voice each fade in smoothly across the action; the export sounds like the preview; the limiter and the high-pass switch at the action's end with at most a faint tick, as at a cut between two clips, never a pop; the animated rows carry the action marks (◆, "at end" on a switch) and none of them reads ⊘, while Ducking, the fade shapes and the Voice Effect still do.
- **Answer:** does each animated setting move smoothly and sound the same in the export, and is a switch at the action's end clean?
- **Source:** road map "audio" AP8b (spec §11 AU-85…AU-88); `tools/proof/audio_ap8b_proof.py` measures the exports against analytic gains, the preview's meter against the export, a switch's bytes and the EQ slot keyed off (E1–E6, V1, U1), not how the motion sounds or how the rows read.
- **Last run:**

**SE-38 — Enhance Voice on your own voice sounds right**
- **Do:** 1. Import `samples/Rode-usb-mic.m4a` (or a voice recording of your own made in an ordinary room) and let its analysis finish. 2. Select it and choose Clip ▸ Enhance Voice; watch the Measuring Sound sheet come and go. 3. Play it, then export it as Audio only (WAV) and play the file. 4. Undo, and compare with Normalize alone. 5. Look at the Volume section's At volume read-out after the press, then change the EQ and look again.
- **Expect:** the voice is clear and steady at a comfortable level, close to other −16 LUFS material; the pauses are quiet but sound natural, not cut to dead silence between words; no word's first sound is clipped off by the gate; the level does not pump up and down with the speech; "s" sounds are not harsh (and not lisped when the de-esser came on); the export sounds like the preview. At volume reads about −16.0 LUFS with no "≈", and "≈ …" after the EQ change.
- **Answer:** does the enhanced voice sound right: no pumping, no clipped word starts, natural pauses?
- **Source:** road map "audio" AP6 part 1 (spec §11 AU-60…AU-65); `tools/proof/audio_ap6_proof.py` measures the settings, the export's loudness and true peak, the pause floor, idempotence and the sheet (V1–V15), not how it sounds.
- **Last run:**

**SE-39 — Match Audio makes two recordings of a voice sound alike** (provisional)
- **Do:** 1. Import two recordings of the same voice made on different microphones or in different places (or `samples/Rode-usb-mic.m4a` and a phone recording of yourself), place them one after the other and let their analysis finish. 2. Select both, choose Clip ▸ Match Audio…, read the Match to list (each row's name, track, time and clip id), keep Loudness and EQ on, and press Match; watch the Measuring Sound sheet come and go. 3. Play across the cut between them, then export Audio only (WAV) and play the file. 4. Open the matched clip's EQ section and look at the curve. 5. Undo and play the cut again.
- **Expect:** after the match the two sound like the same voice at the same level across the cut, closer in tone than before; the matched voice is not boomy, thin or harsh; the EQ curve is a gentle shape (shelves and broad bands, no narrow spikes); the reference clip is unchanged; the export sounds like the preview; the sheet's rows are readable and the right clip is chosen.
- **Answer:** do the matched recordings sound alike, and does the fitted EQ sound natural?
- **Source:** road map "audio" AP12 (spec §11 AU-120…AU-129); `tools/proof/audio_ap12_proof.py` measures the exports' third-octave bands and loudness against the reference's, idempotence, the refusals and the menu (A1–A8), and `audio_ap12_probe.py` the spectrum and the fit (P1–P9), not how it sounds.
- **Last run:**

**SE-40 — A track's compressor and limiter sound right, and the panel's dynamics read well** (provisional)
- **Do:** 1. Put a voice (`samples/Rode-usb-mic.m4a`) on one track and a music bed on another, both turned up until the timeline bar's meter touches the top. 2. Click the voice track's fifth header switch; tick Compressor and drag Threshold down to −30 dB and Ratio to 4 while it plays on headphones, then tick Limit peaks and set Ceiling to −6. 3. Show View ▸ Loudness Meter and read its footer; play across the voice. 4. Export Audio only (WAV) with Loudness Off and play the file against the preview. 5. Nest both clips (select them, Clip ▸ Nest), give the nest clip's track a compressor, open the nest and look at its tracks' panels. 6. Press Reset; press ⌘Z after a drag. 7. Look at the panel in light and dark appearance, and choose Track ▸ Mix… and the header's right-click Mix….
- **Expect:** the voice evens out as the threshold drops, with no clicks or zipper noise during the drag; the limiter holds its loud syllables down without crackle or audible pumping; the meter's footer says the track compressors and limiters are approximate; the export sounds like the preview (a crossfade or a nest may peak a little louder while editing); inside the nest the Compressor and Limiter rows are greyed out and their tooltip says the nest's mix plays through the track that holds it; Reset turns both off and the switch goes dark when nothing else is set; a drag is one undo step; the rows fit, labels and fields uncut, in both appearances; both menu items read "Mix…".
- **Answer:** do a track's compressor and limiter sound right in the preview and the file, and does the panel read clearly?
- **Source:** road map "audio" AP10 part 2b (spec §11 AU-150…AU-156); `tools/proof/audio_ap10c_proof.py` measures the limiter's ceiling through a crossfade and a nest bus, the compressor's arithmetic, stems, a loudness target, WebM and the preview's overshoot (T1–T6, P1, U1) and `audio_ap10c_probe.swift` the stage, the sub-mixed read and the tap (B1–B5), not how it sounds or reads.
- **Last run:**

**SE-41 — The leveler evens out a speaker moving off the mic** (provisional)
- **Do:** 1. Record (or find) a voice where the speaker turns away from or leans back from the microphone for a few sentences and comes back, with pauses between phrases; or use `tools/proof/work/fixtures/ap6b-offmic.wav`, which `audio_ap6b_proof.py` makes (loud and quiet sentences by turns). 2. Put it on the timeline, open the Sound sub-tab's Leveler section, tick Ride the level and wait for its Status to read "Aims at …". 3. Play it on headphones from the clip's start, then from the middle of a sentence after a seek, then export Audio only (WAV) and play the file. 4. Set Response to 1 s and then 4 s and play again. 5. Look at the Leveler section in light and dark appearance.
- **Expect:** the quiet sentences come up and the loud ones come down, each from its first word, so the voice sits at a steady level; the room noise in the pauses does not swell up while nobody speaks; a phrase after a pause starts at its own level with no audible glide, jump or pumping rise into it; a 1 s response follows changes inside a sentence more closely, a 4 s one is gentler; the preview sounds the same after a seek as from the start, and the export sounds like the preview. The section reads "Ride the level", Target, Max Boost, Max Cut, Response, "Aims at … LUFS" and Loudness, nothing cut off.
- **Answer:** does the leveled voice sound even and natural: pauses not swelling, and a phrase after a pause at its level with no audible glide?
- **Source:** road map "audio" AP6 part 2 (spec §11 AU-66, AU-67); `tools/proof/audio_ap6b_proof.py` measures the speech's loudness range, each segment's start against its settled gain, the pauses' gain, the meter against the export, Enhance's rule and repeatability, and an action's target (P1–P8), not how it sounds.
- **Last run:**

**SE-42 — A detached ducker keeps its voice and ducks the music once**
- **Do:** 1. Put music on the bottom track and a clip with a voice on a track above it, with an empty track between. 2. Select the voice and tick **Duck other audio** in its Sound tab. 3. Press ⌥⌘D. 4. Play across the voice.
- **Expect:** the voice stays at full level, and the music sits at 20 % under it.
- **Source:** #468 (spec §11 AU-157); `docs_bugs_b1_proof.py` D1–D6 read the levels from exports through the op the checkbox sends and the Clip menu, never the real checkbox, the key or the sound.
- **Last run:**

**SE-43 — A Custom size of another shape, typed and clicked past, stops at the click**
- **Do:** 1. Open File ▸ Export… and choose HEVC with Alpha. 2. Set Size to Custom… and type 1000 × 1000. 3. Without leaving the field, click **Export…**.
- **Expect:** a beep, the same-shape sentence in the readout, **Export…** and **Add to Queue** greyed out, and no save panel.
- **Source:** #470 (spec §11 #470); `docs_bugs_b3_proof.py` G4 and B1 read the card once the size is resolved. No script presses the button, because on the base the press opens a save panel.
- **Last run:**

**SE-44 — Quitting while an Exporting sheet writes keeps Frame Job open and brings the sheet back** (provisional)
- **Do:** 1. Start a long File ▸ Export… (choose Export). 2. With the Exporting sheet on screen, press ⌘Q. 3. Minimise the window and press ⌘Q. 4. Press ⌘H, then choose Quit from the Dock menu. 5. Repeat step 3 with an unsaved change in the project.
- **Expect:** each time, Frame Job stays open, the Exporting sheet keeps writing, and the finished file plays. In step 3 the window comes back out of the Dock. In step 4 Frame Job is shown again and comes to the front. Step 5 doesn't hang.
- **Source:** #477 (spec §11 #477); `docs_bugs_b4_proof.py` T1/T2 ask the delegate directly, because no script may minimise a window or hide the app.
- **Last run:**

**SE-45 — Clip ▸ Voice reads well: its headings, the checkmark and the dash** (provisional)
- **Do:** 1. Put two clips with sound and a title on the timeline. 2. Select one sound clip and open Clip ▸ Voice. 3. Choose Radio and open the menu again. 4. Give the other sound clip Space: Echo in the Sound tab, select both sound clips and the title, and open the menu. 5. Select only the title and open the menu. 6. Look at the menu in light and dark appearance.
- **Expect:** the headings Voice, Tone, Character and Space read as headings (dimmed, not selectable) over their effects, with a line and None at the foot; after step 3 Radio has a checkmark; in step 4 Radio and Echo each have a dash and nothing has a checkmark; in step 5 every item is greyed out. No item shows a keyboard shortcut.
- **Answer:** does the Voice menu read clearly, with its headings, checkmark and dash where expected?
- **Source:** #390 (spec §11 AU-158); `tools/proof/voice_proof.py` V12–V14 and M1–M5 read the items, their marks and what a choice writes, never how the open menu draws.
- **Last run:**

**SE-47 — The inspector's foot says where Normalize, Enhance Voice and Match Audio left a clip** (provisional)
- **Do:** 1. Make a quiet copy of `samples/Rode-usb-mic.m4a`: put it on the timeline, set its Volume to −15 dB, export Audio only (WAV) and add the export to the project (Normalize replaces a clip's volume, so a clip only turned down would come straight back). Put the recording on the timeline as well. 2. Select the quiet copy and press Normalize (Loudness, −16) in its Sound tab. 3. Press it again. 4. On the other copy, add an action from 1 s for 2 s whose end turns on Limit peaks at −24 dBTP, select the clip and choose Clip ▸ Enhance Voice. 5. Select both copies and choose Clip ▸ Match Audio…, the plain one as the reference. 6. Hover over each sentence, then click it. 7. Look at the foot in light and dark appearance, at the inspector's narrowest and widest.
- **Expect:** after step 2 the foot reads "Normalize left “Rode-usb-mic.m4a” (0:00) … LU short of −16.0 LUFS, with its volume at the 32× ceiling." with no beep and no "Refused:"; step 3 beeps and reads "Normalize changed nothing. …"; step 4 names a limiter an action's end turns on; step 5 says "the reference's"; each tooltip holds the whole account, a clip on a line; a click, an undo or the next edit clears it. Each sentence reads whole within its three lines, or its tooltip finishes it.
- **Answer:** does each sentence read clearly, say which clip and why, and go when it should?
- **Source:** #609 (spec §11 AU-169); `audio_ap6_probe.py` E19 and `audio_ap12_probe.py` P13 score the sentences and when they are posted, and `audio_ap6_proof.py` part `foot` reads the foot's text after each door, never how it reads to a person.
- **Last run:**

## Speed ramps

**RMP-1 — A ramp sounds right with Keep pitch off and on**
- **Do:** 1. Put a clip of speech (or music with a steady beat) on the timeline, cut to about 6 s. 2. Put the playhead at 1 s, Add Action, and drag its band to run 1 s–4 s; with the playhead inside it, set the Clip tab's Speed ▸ Rate to 2. 3. Untick Keep pitch, play the clip through the ramp, then export it and play the export. 4. Tick Keep pitch and do the same.
- **Expect:** with Keep pitch off the sound speeds up smoothly through the ramp and its pitch rises like tape, then holds at ×2; with it on the voice speeds up at its own pitch. Neither has a click, a dropout, a stutter or a jump at the ramp's start or end, and the export sounds like the preview.
- **Answer:** does the ramp sound right with Keep pitch off and with it on?
- **Source:** #111 (speed ramps SR5, spec §11 SR-3, SR-13, SR-15, SR-21).
- **Last run:**

**RMP-2 — Playback through a ramp looks smooth**
- **Do:** 1. Use RMP-1's clip, or one with steady motion (a pan, a ticking clock). 2. Play through the ramp at View ▸ Preview Quality ▸ Full, then at Quarter. 3. Set the action's curve to Ease In Out and play again; then a ramp down, ×1 to ×0.5.
- **Expect:** the motion speeds up (or slows down) smoothly through the ramp with no stutter, repeated frame or jump, and the picture stays in step with the sound.
- **Answer:** does playback through a ramp look smooth?
- **Source:** #111 (speed ramps SR5, spec §11 SR-10, SR-21).
- **Last run:**

**RMP-3 — A ramped clip's filmstrip and waveform look right**
- **Do:** 1. With RMP-1's ramped clip on the timeline, look at its filmstrip and its waveform at View ▸ Timeline Track Height Large, zoomed in until single frames show. 2. Compare with the same clip, un-ramped, on the track below.
- **Expect:** the filmstrip's frames and the waveform's peaks bunch up through the ramp and after it in step with what plays under the playhead; a loud word in the waveform sits where you hear it.
- **Answer:** do the filmstrip and waveform follow the ramp?
- **Source:** #111 (speed ramps SR4/SR5, spec §11 SR-20 (h)).
- **Last run:**

**RMP-4 — The Speed section inside an action feels right**
- **Do:** 1. On RMP-1's clip, move the playhead into the action and out of it, and press esc inside it. 2. Inside it, type a Rate, pick a preset, hover the Rate row's ◆ and click its ×, then press the Speed header's Clear. 3. Outside it, look at Rate, Keep pitch and Fit to, and hover Rate's ◇. 4. Set a Rate above 12 inside the action on a clip with sound.
- **Expect:** inside the action Rate reads the action's end rate with a mint ◆ and border and a coral "now" figure; the band's label reads "speed" at the Large track height; Keep pitch and Fit to show ⊘ and still change the clip; × and Clear take the rate out of the action; outside it Rate reads the clip's own rate and ◇ names the action; step 4 asks the ×12 question once, and Cancel changes nothing. Nothing is clipped or cramped, in both appearances.
- **Answer:** does editing a ramp from the Speed section feel right?
- **Source:** #111 (speed ramps SR5, spec §11 SR-21); `tools/proof/screens.py --only 10d-clip-speed-action` captures it.
- **Last run:**

**RMP-5 — The Speed Ramp sheet feels right, and its shapes look and sound right**
- **Do:** 1. Select one clip of speech or steady motion, about 6 s long, and choose Clip ▸ Speed Ramp…. 2. Walk the Shape pop-up through Ramp Up, Ramp Down, Speed Dip and Speed Burst, change the rate, the curve and the hold, and read the line under them each time. 3. Apply a Speed Dip at ×0.5, play the clip through it, then undo. 4. Set an in/out range inside the clip, open the sheet again and apply a Speed Burst at ×2; play it. 5. Open it once more on a clip that already plays its whole media and ask for a Ramp Up at ×4.
- **Expect:** the line under the controls follows every change (the shape and its span, then "×1 → ×0.5, held … s, → ×1" or the like); Hold greys out for Ramp Up and Ramp Down; the dip slows smoothly into a held slow stretch and smoothly back, and the burst speeds through the range alone; one undo takes the whole preset away; in step 5 the line names the largest rate that fits and Apply is disabled. A preset that takes a clip with sound above ×12 asks once. Nothing is clipped or cramped, in both appearances.
- **Answer:** does the Speed Ramp sheet feel right, and do its shapes look and sound right?
- **Source:** #340 (spec §11 SR-23, SR-24); `tools/proof/screens.py --only 13b-speed-ramp-sheet` captures it.
- **Last run:**

**RMP-6 — A ramped clip's rate line reads right**
- **Do:** 1. On a media clip about 6 s long, apply Clip ▸ Speed Ramp…'s Speed Dip at ×0.5, then on a second clip a Ramp Up at ×2. 2. Look at both clips' action lanes at View ▸ Timeline Track Height Small, Medium and Large, and at the Clip tab's lane with each selected. 3. Select the Speed bands one at a time. 4. Undo back to a clip with no ramp.
- **Expect:** the dip's line falls into a flat low stretch and rises back; the Up's line climbs and holds at the top; the line is white with a dark edge, readable over the bands and the lane in both appearances; it shows at Medium and Large and in the Clip tab, not at Small; a selected Speed band shows no curve under the line; with no ramp there is no line.
- **Answer:** does the rate line read as the ramp's shape, without crowding the bands?
- **Source:** #339 (spec §11 SR-26).
- **Last run:**

**CRT-1 — Captions stay on the speech after a speed change**
- **Do:** 1. On a talking clip about 10 s long, File ▸ Generate Captions… with a word style, then again on a copy of the clip with Subtitles. 2. On each, apply Clip ▸ Speed Ramp…'s Speed Dip at ×0.5 and play through the dip. 3. Undo, then set the speed to ×2 in Clip ▸ Speed… and play. 4. Undo, then ⌥-drag the clip's end edge to stretch it, and play.
- **Expect:** after each edit the captions land on the words as they are heard, the word highlight keeps time through the dip, and one undo puts the speed and the captions back together; the step is named "… and Re-time Captions". After the ×2, nothing past the end of the old speech is captioned until Generate Captions runs again.
- **Answer:** do the captions still land on the speech after each edit?
- **Source:** #341 (spec §11 SR-27).
- **Last run:**

**JOB-70 — A retimed range of a real screen recording stays in step**
- **Do:** 1. On a real screen tutorial with its camera and its microphone on tracks of their own (S-ST1 when it exists; until then any screen recording with a camera clip and a narration lined up with it), set In and Out around a slow stretch of about 20 s, with speech on camera after Out. 2. Choose Clip ▸ Retime Range…, leave Rate at ×2 and press Apply. 3. Play from before In to well past Out. 4. Undo, and do it again at ×0.5.
- **Expect:** through the range the screen, the camera and the voice speed up (or slow down) together; after Out the lips, the voice and what happens on the screen are in step exactly as they were before the edit; there is no gap, flash or repeated frame at In or at Out; one undo ("Retime Range") puts everything back.
- **Source:** the owner, 2026-12-31 (Retime Range had no manual check); road map creator-jobs CU9a, spec §11 CU-90 (`retime_proof.py` retimes test patterns and tones, never real speech against a real camera).
- **Last run:**

**JOB-71 — A retimed range sounds right with Preserve pitch on and off**
- **Do:** 1. Retime JOB-70's range by ×2 with Preserve pitch ticked and play through it, listening at In and at Out. 2. Undo, and do it with Preserve pitch unticked. 3. Undo, and try ×4 and ×0.5 with it ticked. 4. Export one of them and play the export.
- **Expect:** with Preserve pitch on the voice is faster at its own pitch and can still be followed at ×2; with it off the pitch rises like tape; neither clicks, drops out or jumps at In or at Out, where the retimed pieces meet the sound at ×1; the export sounds like the preview.
- **Answer:** does a retimed range sound right with Preserve pitch on and with it off?
- **Source:** road map creator-jobs CU9a, spec §11 CU-90 (`retime_proof.py` compares pictures, never how the sound is heard).
- **Last run:**

**JOB-72 — The Retime Range sheet reads right**
- **Do:** 1. With a range set, choose Clip ▸ Retime Range… and read the sheet. 2. Walk the Presets, type 2000 into Rate and press Tab. 3. Press Apply at ×1. 4. Open it again on a range whose first clip has Keep pitch off. 5. On a range holding a clip with sound, set ×13 and press Apply; choose Cancel, then Apply again and Set Speed. 6. Lock a track that has a clip after In, and apply ×2.
- **Expect:** Rate opens at ×2 every time, and the hint says that every unlocked track between In and Out plays faster or slower and everything after Out moves to stay in step; the 2000 becomes 1000 when the field is left; ×1 closes the sheet with no beep and no undo step; in step 4 Preserve pitch opens unticked; step 5 asks the ×12 question once, Cancel leaves the sheet open with nothing changed, and Set Speed closes it and makes the edit; in step 6 nothing moves, and the inspector's foot says which track is locked and why that stops the edit. Nothing is clipped or cramped, in both appearances.
- **Answer:** does the sheet feel right, and should it open at the rate you used last, as Speed Up Typing does?
- **Source:** road map creator-jobs CU9a, spec §11 CU-90; #746 (the typed rate); `designs/features/retime-range.md` (Rate opening at ×2 every time was put to nobody).
- **Last run:**

## Captions

**CAP-1 — Text reveals and legibility**
- **Do:** 1. On a text clip, set Animation to Typewriter, Word Fade and Line Rise in turn; play. 2. Add a Caption-preset caption over real footage.
- **Expect:** each reveal plays at 60 fps with no stutter; the caption is legible over busy footage.
- **Source:** #52.
- **Last run:**

**CAP-2 — The on-device model download**
- **Do:** 1. Turn off Wi-Fi; File ▸ Generate Captions… with a language never downloaded (e.g. French (France)). 2. Turn Wi-Fi on; Download. 3. Mid-download, try Language and Engine; close and reopen the sheet. 4. Start another language and press Cancel mid-way.
- **Expect:** offline, the row says why it cannot download. Online: an indeterminate bar, then "Downloading French (France)… 42%" with the percentage moving; Language and Engine stay locked throughout; the row then reads installed and Generate is live. A reopened sheet offers a second request. Cancel stops at once, nothing is half-installed, and "Download" returns with no note.
- **Source:** #52.
- **Last run:**

**CAP-3 — The model stays installed**
- **Do:** Check the downloaded language in the sheet straight after, after a relaunch, and again some days later.
- **Expect:** installed each time; no re-download.
- **Source:** #52.
- **Last run:**

**CAP-4 — The bundled caption fonts**
- **Do:** On a Mac without Montserrat, Anton or Bebas Neue in Font Book, generate captions in each style.
- **Expect:** the styles show those faces, not a fallback.
- **Source:** #52.
- **Last run:**

**CAP-5 — Word captions: sync and styles**
- **Do:** 1. Generate captions on real speech with On Device, then with AssemblyAI. 2. Try Highlight, Pill, Karaoke, Build and One Word at 9:16 and 16:9, hand-written and generated.
- **Expect:** each word lights as it is spoken, with both engines; every style plays at 60 fps with a pop on every word.
- **Answer:** if an engine runs early or late, by roughly how much? (A correction is a one-line constant.)
- **Source:** #52.
- **Last run:**

**CAP-6 — The Generate Captions sheet**
- **Do:** 1. Open it; pick a style; relaunch; reopen. 2. With two caption tracks, generate with Replace; ⌘Z once. 3. Look at the style preview at 9:16 and 16:9. 4. Choose Pill and tick "Slide the pill"; relaunch; reopen. 5. Still with Slide ticked, choose Karaoke, then Subtitles, then Pill again. 6. With Engine on "On this Mac", choose Subtitles, then Highlight; then switch Engine to AssemblyAI. 7. On Karaoke tick "Fill words as spoken"; on Pill tick "Slide the pill"; tick "Dim in pauses". 8. On a 13-inch display, select AssemblyAI and a word style.
- **Expect:** the Style row and card fit; the popup opens on the last style; Replace swaps both tracks and one ⌘Z brings them back; the preview reads as "this style, second word lit". The three boxes sit one per line under Style, and a ticked box is still ticked after the relaunch. A box that does not apply to the style is greyed and keeps its tick: Slide is greyed on Karaoke and Subtitles and is on again, still ticked, back on Pill. Under "Dim in pauses" the note "On-device words rarely carry a pause; this shows mostly with AssemblyAI." shows on two lines with On this Mac and a word style, and goes with Subtitles or AssemblyAI; the card grows by about two lines when it appears and nothing is cut off. With Fill the preview's lit word is half filled; with Slide the pill in the second frame sits half-way between the first word and the second; ticking Dim changes nothing in the preview. With AssemblyAI selected the whole card, buttons included, fits on the 13-inch display.
- **Source:** #52, spec §11 W-15.
- **Last run:**

**CAP-7 — Word caption looks**
- **Do:** 1. On real speech, generate Pill with "Slide the pill" ticked, with On this Mac and then with AssemblyAI; play. 2. Generate Karaoke, then Highlight and Build, with "Fill words as spoken" ticked, with each engine; play. 3. Generate Karaoke — which pages to two lines — with "Dim in pauses" ticked, with each engine, over speech that has real pauses; play. 4. Select one of the Pill pages from step 1 and, in the Clip tab's Text ▸ Box section, narrow its width until the page wraps onto two lines; play across the line break. 5. Play a page with a fill running and read the compositor's timing log (Setup 4).
- **Expect:** the pill slides from word to word instead of jumping, and never covers a word's letters; between two lines it travels diagonally, under the ink, and arrives the right size for the new line. A word fills left to right in time with the voice and is full when the word ends, with both engines. In a pause the page fades to half and comes back as the next word starts; with On this Mac it rarely dims at all (the sheet says so). Playback holds 60 fps with a fill running.
- **Answer:** is 0.6 s the right longest time for one word to fill, and is 50 % the right depth for the dim? Does the glide look right, and does the dim read as a pause rather than a glitch?
- **Source:** spec §11 W-12..W-15 (issue batch B86).
- **Last run:**

## Cloud captions

Needs your own AssemblyAI key (Setup 3).

**CC-1 — Settings and Verify**
- **Do:** 1. Frame Job ▸ Settings… (⌘, from a document window). 2. Paste a good key, Verify; then a bad one, Verify. 3. Save; Remove. 4. If your account has the EU region, choose `eu` and generate captions.
- **Expect:** "Key accepted" for the good key, a clear sentence for the bad one; the button row is balanced and each ⓘ's text reads; ⌘, never types a `,` nudge or into a rename; the key lands in a file in `~/Library/Application Support/Frame Job/`, and Remove feels final (the file goes). The EU region works.
- **Source:** #53.
- **Last run:**

**CC-2 — The sheet and a real recording**
- **Do:** 1. File ▸ Generate Captions…; switch Engine between On Device and AssemblyAI; hover the summary label. 2. Generate on a twenty-minute recording over a home connection.
- **Expect:** the three cloud rows appear and go with Engine; the tooltip gives the reasons. During the upload and wait, "Waiting for AssemblyAI · N s", the four progress bands and the megabytes read as progress, not a hang; cues line up by eye.
- **Source:** #53.
- **Last run:**

**CC-3 — Hard cases**
- **Do:** 1. Generate on a Korean or Polish recording. 2. Generate on a media over ten hours. 3. With an account out of credit, generate.
- **Expect:** the other-language run completes and its report card says which model answered; the ten-hour run completes; the out-of-credit run shows the balance sentence.
- **Source:** #53.
- **Last run:**

**CC-4 — Speaker colours**
- **Do:** 1. Generate Captions with AssemblyAI, Speakers on, Subtitles, over a two-person recording. 2. Generate again with Pill.
- **Expect:** each voice reads in its own colour (white, then yellow), legible over the band; Pill ignores it; the Speakers row reads whole.
- **Source:** #93.
- **Last run:**

**JOB-1 — Commands that need a key, with no key**
- **Do:** 1. In Settings, remove both keys (Assistant and Transcription). 2. In a project with a spoken clip that has never been transcribed, open the Clip menu and rest the pointer on Remove Filler Words…. 3. File ▸ Generate Captions…, choose AssemblyAI, and rest the pointer on Generate; do the same on a Transcribe button in a Remove Filler Words sheet (open it in a project whose file already has a filler transcript, or with a key, then remove the key). 4. With that sheet open, save an AssemblyAI key in Settings. 5. With no Anthropic key, choose View ▸ Assistant.
- **Expect:** Remove Filler Words… is greyed and reads "Remove Filler Words… (needs your AssemblyAI key)", and the suffix reads well beside the menu's other items; record whether macOS shows the tooltip on the greyed menu item (it decides whether the suffix stays, the road map's question 4). On the sheets the greyed button's tooltip reads whole: "No AssemblyAI API key is set. Set one in Frame Job ▸ Settings… ▸ Transcription." Saving the key turns the open sheet's buttons on at once, with no relaunch or reopening, and the menu item's suffix goes. View ▸ Assistant opens the Assistant tab, which says how to add the key.
- **Source:** road map creator-jobs CJ1 (spec §11 CJ-10…CJ-12).
- **Last run:**

## Silence, transitions and motion

**SIL-1 — Remove Silences by voice, listened to**
- **Do:** 1. Record a narrated screencast in Frame Job; note by ear where the real pauses are. 2. Clip ▸ Remove Silences…, Voice mode, default padding (0.1 s). 3. Play every cut.
- **Expect:** no clipped word at any cut.
- **Answer:** is the padding breathing room or a clipped word? Should it be 0.05 s?
- **Source:** #54.
- **Last run:**

**SIL-2 — The Remove Silences sheet**
- **Do:** 1. Open it with one file still being analysed and another judged by level. 2. Look at the shading on the ruler and lanes. 3. Select only silent clips.
- **Expect:** the two notes read sensibly together; shading marks the spans to remove; the "Selected clips" row is disabled with a silent selection.
- **Source:** #54.
- **Last run:**

**FIL-1 — Remove Filler Words on a real recording**
- **Do:** 1. Open a real narrated recording, with an AssemblyAI key set. 2. Clip ▸ Remove Filler Words…; read the estimate beside the file. 3. Press Transcribe and wait for it to finish. 4. Look at the shading on the ruler and lanes. 5. Press Remove. 6. Play every cut. 7. Press ⌘Z once.
- **Expect:** the estimate names the file and its price before anything is uploaded; the shading marks only the ums and uhs; no word is clipped at any cut; one undo puts everything back.
- **Source:** #92 (spec §11 TR-10).
- **Last run:**

**TRN-1 — Transitions**
- **Do:** 1. Add a crossfade across a Remove Silences cut. 2. Compare an eased push with a linear one. 3. At a hard cut, use Clip ▸ Transition. 4. Apply each of the three wipes.
- **Expect:** the crossfade sounds even; the eased push feels better; the submenu does what you expect; each wipe moves in its named direction.
- **Source:** #54.
- **Last run:**

**MOT-1 — Motion presets**
- **Do:** 1. Apply each Clip ▸ Motion preset (In, Out, During) at ordinary clip lengths; use Clip ▸ Motion ▸ Preview. 2. Drag a clip on the canvas mid-motion. 3. Look at the timeline wedges at S, M and L. 4. Apply `spin`, and a slide inside a nest.
- **Expect:** the numbers feel right; `pop` reads as a pop; Preview loops the clip; a mid-motion drag is tolerable; wedges read at every height; `spin` turns the way the preset table says; the slide leaves by the nest's edge.
- **Source:** #54.
- **Last run:**

## Graphics

Uses the four `tools/proof/work/playback-check/` projects (Setup 3).

**GR-1 — Graphics play, watched**
- **Do:** 1. Open `Playback-1080p` at Preview Quality Full; play. 2. In each of `Playback-1080p`, `Playback-4K` and `Error-card`: play, scrub, and loop an in/out range.
- **Expect:** `lower-third` and `kinetic-type` play smoothly; with no video beneath, the preview shows, Play runs, and scrub and loop look right.
- **Source:** #56.
- **Last run:**

**GR-2 — Memory at 4K, and a slower machine**
- **Do:** 1. Play `Playback-4K` with Activity Monitor open on Frame Job's memory. 2. If one is available, play it on a slower Mac, or a heavier graphic.
- **Expect / Answer:** memory stays steady (note the figure); no stutter. A stutter goes on #127 with the project and the machine: playback rasterizes graphics ahead (spec §11 G-36), so a stutter is graphics performance work again.
- **Source:** #56.
- **Last run:**

**GR-3 — The error card**
- **Do:** Open `Error-card` and play past 2 s.
- **Expect:** a dark red card with the message in white in the live preview, never the last good frame.
- **Source:** #56.
- **Last run:**

**GR-4 — The Title and marker name fields**
- **Do:** 1. Insert ▸ Graphic…, choose Titles & Text ▸ Lower third and press Insert, select it, open Clip ▸ Graphic. 2. Press M, then open the Document tab. 3. In the Document tab, click into a marker's name field, select all, delete, then type a letter.
- **Expect:** the Title field is the height of the number fields, and the marker's name field is the height of the Rate row's controls, in both appearances. Both are filled and bordered like the number fields, with their text centred vertically, in both appearances; clicking into either moves no text. With the name deleted, a grey "Marker" sits where the text sat and did not move on the click; the first letter typed replaces it at once.
- **Source:** #106, #171, #199.
- **Last run:**

**GR-5 — The renamed-image notice after the real panel**
- **Do:** 1. Copy a PNG to the Desktop as `#logo&mark.png`. 2. In a project, File ▸ Add Image to Graphics…, choose it, Open. 3. Click OK. Repeat in the other appearance.
- **Expect:** once the open panel has closed, a sheet on the editor window reads `"#logo&mark.png" was added as "logo-mark.png": asset(name) cannot use the name it had.` (the second run says `logo-mark-2.png`); OK dismisses it, in both appearances.
- **Source:** #105.
- **Last run:**

**GR-6 — A graphic's warnings on the export sheet, the queue and the Source section**
- **Do:** 1. In a project, write `graphics/nofont.js` drawing text in `font-family="'Nope Sans'"` and `graphics/late.js` the same in `'Late Sans'`; place a 3 s `nofont` clip, then a 1 s `late` clip after it. 2. File ▸ Export…, export it; hover the sheet's finish line. 3. Export it again with Add to Queue, open Window ▸ Export Queue at its default width and hover the finished row. 4. Add an audio clip under the graphics and Add to Queue once more; look at that row. 5. Put a file named `Bad.js` into the package's `graphics/` folder, select a graphic clip, open Clip ▸ Graphic ▸ Source (reselect the clip if the row is not there yet), and click Reveal. Repeat 2–5 in the other appearance.
- **Expect:** the sheet's line reads `Exported “…”. 2 graphic warnings (hover for details).` and its tooltip lists `"nofont" at frame …` and `"late" at frame …`, each naming its font. Each queue row shows `Exported “…”. 2 graphic warnings.` visibly, straight after the Exported sentence and ahead of the loudness figures on the audio row, and its tooltip lists the two warnings under the path. The Source section shows "In the graphics folder" and a row reading `graphics/Bad.js is not a module name…`; Reveal shows the `graphics` folder selected in Finder. All of it in both appearances.
- **Source:** #105.
- **Last run:**

**GR-7 — The Rename, Delete and Restore Graphic sheets**
- **Do:** 1. In a project with one graphic a clip uses, one no clip uses and one deleted (delete a third with File ▸ Delete Graphic…), open File ▸ Rename Graphic…, File ▸ Delete Graphic… and File ▸ Restore Graphic Version… in turn. 2. In Delete Graphic…, choose the graphic the clip uses and press Delete. 3. In Rename Graphic…, type a name on the keyboard. Repeat 1–3 in the other appearance.
- **Expect:** in each sheet the wording reads whole and nothing looks cramped, loose or misaligned, in both appearances (Delete Graphic… has one row and the most empty space between its pop-up and its buttons); the refused Delete's sentence shows inside the sheet, which stays open and grows to hold it; the name typed lands in New name.
- **Source:** #103.
- **Last run:**

**GR-8 — An animated prop at 4K**
- **Setup:** Low Power Mode off — `pmset -g | grep powermode` reads 0 before and after the run (if it does not, skip this check and note it). View ▸ Preview Quality ▸ Full.
- **Do:** Play `Playback-4K-animated` through both actions (title-card's colours, then kinetic-type's stagger and accent).
- **Expect:** no stutter through the two action spans.
- **Answer:** stutter, yes or no. A stutter goes on #127: playback rasterizes graphics ahead (spec §11 G-36), so a stutter is graphics performance work again.
- **Source:** #239 (issue batch B87 phase 3, spec §11 G-34 (g)); the project is built by `graphics_playback_samples.py`.
- **Last run:**

**GR-9 — A heavy graphics project plays**
- **Setup:** Low Power Mode off — `pmset -g | grep powermode` reads 0 before and after the run (if it does not, skip this check and note it). View ▸ Preview Quality ▸ Full. Activity Monitor open on Frame Job's memory. Background render off in Settings ▸ Playback (spec §11 G-38), so no frame is drawn ahead while the window waits; tick it again after GR-10.
- **Do:** Open a COPY of a parive-like project — many graphic clips drawing images and text, such as `~/temp/testmotiongraphics/parive-promo.framejob` — and play one of its `section` scenes (in parive-promo, clip 8, from 41.87 s) for ten seconds or more.
- **Expect:** the play runs on and stays in sync. Until #127's later phases a `section` scene still stutters (the bench composes about 28 % of its frames at Full), so a stutter goes to #127, not a new issue. Frame Job's memory rises while it plays and stays raised after it: G-37 holds the rasters held ahead and the graphic frames the window keeps to one budget, a quarter of the Mac's physical memory (less under memory pressure), and the kept frames stay held after the play, up to that quarter, until the window closes. Outside the budget are the workers' rasters in flight and the freed memory the system keeps for the app. A rise well past a quarter of physical memory above the start, or one that keeps growing over a longer play, is the failure.
- **Answer:** stutter, yes or no, and the memory figure before, at its highest while playing, and after.
- **Source:** #127 G6 phases 2 and 3 (spec §11 G-36, G-37); `tools/proof/playback_prefetch_proof.py --bench` measures the share of frames composed, not how the play looks.
- **Last run:**

**GR-10 — A replay plays from memory, and the memory is given back**
- **Setup:** as GR-9's, Background render still off in Settings ▸ Playback; tick it on again when this check is done.
- **Do:** Open a COPY of `~/temp/testmotiongraphics/parive-promo.framejob` and play its `section` scene (clip 8, from 41.87 s) for 10 s, then play the same 10 s again, then close the window.
- **Expect:** the replay stutters visibly less than the first play. Frame Job's memory stays raised after the plays, at most a quarter of physical memory above the start, and falls when the window closes.
- **Answer:** smoother, yes or no; the memory figure before, after both plays, and after the close.
- **Source:** #127 G6 phase 3 (spec §11 G-37); `tools/proof/graphic_memory_proof.py --bench` measures the share of frames composed on each play, not how the replay looks.
- **Last run:**

**GR-11 — Background render draws while Frame Job is left alone, and stops when you touch it**
- **Setup:** GR-9's, with Background render on at 5 s in Settings ▸ Playback, and Activity Monitor showing Frame Job's CPU and memory.
- **Do:** Open a COPY of `~/temp/testmotiongraphics/parive-promo.framejob`, park the playhead at 41.87 s, and leave Frame Job alone for 20 s. Press Shift once, wait 20 s, then play 10 s. Park at 41.87 s again, press ⌘H to hide Frame Job and wait 20 s with it hidden. Then show it, untick Background render and leave Frame Job alone for 20 s.
- **Expect:** CPU stays low for about 5 s after you stop, then rises, and falls at the Shift. Hidden, the CPU rises about 5 s after the ⌘H and stays up (a pass opts out of App Nap). Memory stays within a quarter of physical memory above the start. The play is visibly smoother than GR-9's first play. With the box unticked, the CPU stays low while Frame Job is idle.
- **Answer:** CPU low, then up, then down at the Shift, yes or no; smoother than GR-9's first play, yes or no; CPU up while hidden, yes or no; idle CPU low with the box off, yes or no; the memory figure before and at its highest.
- **Source:** #127 G6 phase 4 (spec §11 G-38); `tools/proof/background_render_proof.py` measures this by tool, not the keyboard path or the look.
- **Last run:**

**GR-12 — A dark gradient graphic shows no rings and no visible grain**
- **Setup:** a 1920×1080 project; your usual display brightness; View ▸ Preview Quality ▸ Full.
- **Do:** Insert ▸ Graphic…, then From File…, a module that fills the frame with a dark radial gradient, e.g. `raster_dither_proof.py`'s `band374` (`<radialGradient gradientUnits="userSpaceOnUse" cx="960" cy="540" r="1100">`, `#2A4F3D` at the centre to `#0D1512` at the edge). Look at it in the preview, then save the frame (File ▸ Save Frame… as PNG) and open it in Preview at 100 %. Export it as `prores_422` and as `hevc_10bit`, and once as `h264`, and look at each in QuickTime Player at 100 %.
- **Expect:** in the preview, the saved PNG, the ProRes and the `hevc_10bit` file the gradient shades smoothly, with no rings or steps you can pick out, and no grain you can see at 100 % from your normal distance. The `h264` file may show its steps again: that is PR-13's recorded limit, not a defect.
- **Answer:** rings in the preview, yes or no; rings in the PNG, the ProRes, the `hevc_10bit`, the `h264`, each yes or no; visible grain anywhere, yes or no (and where).
- **Source:** #375 part 1 (spec §11 PR-13); `tools/proof/raster_dither_proof.py` measures the banding (B1–B4b) and the per-pixel noise each export keeps, not how it looks to a person on a display.
- **Last run:**

**GR-13 — The bundled templates look and move right**
- **Setup:** a 1920×1080 project with a video clip on it, a 1080×1920 project and a 1080×1080 project; View ▸ Safe Areas on; View ▸ Preview Quality ▸ Full.
- **Do:** In each project, insert each of the 23 templates (Insert ▸ Graphic…, the template, Insert), over the clip in the 1080p project, then play each from its start to its end.
- **Expect:** smooth entrances and outros, readable text, and nothing drawn past the Safe guide's outer (90 %, title-safe) rectangle at any moment, in every project.
- **Answer:** for each template that fails, its name, the project (1080p, 1080×1920 or 1080×1080) and what is wrong: a jerky move, text you cannot read, or something past the outer rectangle.
- **Source:** owner 2026-10-29 (spec §11 G-44); `graphic/tests/templates.rs` measures that nothing outside title-safe moves at every fifth frame and that no frame warns, and that the last frame is bare, with defaults, every `enum` combination and every text property long, not how the motion looks.
- **Last run:**

**GR-14 — The Graphic dialog looks right and plays**
- **Setup:** a 1920×1080 project with one module of your own in its `graphics/` (e.g. write one with the assistant), and a 1080×1920 project with none.
- **Do:** In each project, Insert ▸ Graphic…. Click each category in turn and each graphic in it, watching the preview loop a few times. Use the arrow keys in the graphics list; press Esc; open it again and press Return; open it again and double-click a graphic; open it again and press From File…, then cancel the panel. Repeat in the other appearance.
- **Expect:** the dialog opens on the first category's first graphic (This Project in the first project, Data & Time in the second); every graphic's preview plays smoothly at the canvas's shape (wide in the first project, tall in the second) and loops back to its start; each description reads whole on one line under the title; Esc closes it with nothing added; Return and the double-click each add the chosen graphic at the playhead and close it; From File… closes it and shows the open panel straight after.
- **Answer:** for each graphic whose preview stutters, does not loop or has the wrong shape, its name and project; any description cut short (its name); Esc, Return, double-click and From File… each as expected, yes or no; anything wrong in the other appearance.
- **Source:** spec §11 G-45; `tools/proof/graphics_menu_proof.py` (M24–M32) and `tools/proof/graphic_browser_proof.py` measure the lists, the acts, the preview's first frame and the thread, not how the loop looks or how the keys feel.
- **Last run:**

**GR-15 — The Graphic dialog's Export… saves a package a person can open**
- **Setup:** a project with a module of your own that uses an imported font and an imported picture (e.g. File ▸ Add Font to Graphics… and Add Image to Graphics…, then ask the assistant for a module drawing text in that font and the picture), and a second module that uses only the app's fonts.
- **Do:** Insert ▸ Graphic…, choose the first module, press Export…, save it to the Desktop; then the second module; then the template Lower third. Repeat once in the other appearance. In Finder, select each file and press ⌘I; unpack each with File ▸ Open With ▸ Archive Utility (a double-click now opens it in Frame Job, GR-16).
- **Expect:** the save panel slides down over the dialog as a sheet (not a separate window), named `<module>.fjgraphic`, in both appearances, and the dialog is still there when it closes; the line under the lists reads whole ("Exported <title> to <file>: …"); Finder's Kind reads "Frame Job Graphic"; each unpacks to a folder holding `manifest.json` and the module's `.js`, with `fonts/` and `assets/` only for the first (holding the font and the picture it uses), and no folder of the app's own fonts.
- **Answer:** the panel as a sheet on the dialog, yes or no (each appearance); the message cut short, yes or no; Finder's Kind as read; for each file, what the unpacked folder holds.
- **Source:** spec §11 G-46; `tools/proof/graphics_menu_proof.py` (M33–M37) and `tools/proof/graphic_browser_proof.py` (E0–E6) measure the button, the panel's attachment, the package's entries and bytes, not how the panel looks, how the message reads at its width, Finder's Kind or Archive Utility.
- **Last run:**

**GR-16 — A `.fjgraphic` opens in Frame Job and asks before it imports**
- **Setup:** GR-15's first package on the Desktop. The installed Frame Job (Release or a published build) in /Applications, and a Debug build made with `make app-debug` in the same session (so both are registered).
- **Do:** 1. Quit Frame Job. Double-click the package in Finder. Press Cancel. 2. With that project open, double-click the package again and press Import. 3. Quit with a saved project open (so it is restored), then double-click the package again with Frame Job not running, and press Import. 4. Serve the package from a local web server as `application/octet-stream` (e.g. `python3 -m http.server` in its folder) and download it in Safari with Settings ▸ General ▸ "Open "safe" files after downloading" on, then in Chrome, opening the download from its bar. 5. In Finder, select the package and look at File ▸ Open With. 6. In a project, Insert ▸ Graphic…, From File…, choose the package, press Import. Repeat step 2 in the other appearance.
- **Expect:** 1. Frame Job starts with one new untitled project and the Import Graphic sheet on it — no Welcome window, no second project; Cancel leaves the project's graphics empty. 2. The sheet comes up on that project's window; it names the module, the fonts and the pictures, says "(already here)" or "(as …)" where a file is taken, and reads whole; Import closes it and the Graphic dialog opens on This Project with the module chosen and "Imported … as …. Added: …" under the lists; the project is not marked edited and Edit ▸ Undo does not remove the files. 3. The restored project comes back and the sheet comes up on it, not on a new project. 4. Neither browser unpacks the file into a folder; opening it from the browser's downloads opens Frame Job's sheet. 5. The installed Frame Job is the default, the Debug build listed below it; a double-click opens the installed one. 6. The same sheet, then the dialog as in 2.
- **Answer:** for each step, as expected, yes or no, and what happened instead; whether any Welcome window or extra project appeared; the browsers' names and what each did with the download.
- **Source:** spec §11 G-47; `tools/proof/graphic_import_proof.py` measures the Info.plist rows, the import's checks, names, clashes and rollback, and a cold launch with the package as its open argument (L1, L2: the sheet on one untitled project, no Welcome window, the import landing once), not Launch Services' choice of app, a restored project at launch, a browser's download handling, or how the sheet reads.
- **Last run:**

**GR-17 — A gradient graphic is smooth in a 10-bit or ProRes file, and unchanged in the preview**
- **Setup:** A 1920 × 1080 project with a graphic that fills the canvas with a dark radial gradient (`#2A4F3D` at the centre to `#0D1512`), on a display you trust for dark tones, in a dim room.
- **Do:** 1. Look at the paused preview at 100 %. 2. Export as ProRes 422 and as HEVC 10-bit; open each in QuickTime Player at full size and pause. 3. File ▸ Save Frame… as PNG; open it in Preview.
- **Expect:** the preview looks as it did before (no rings, no visible grain, GR-12); the ProRes file and the saved frame show no rings and no grain at all; the HEVC 10-bit file shows no more banding than the same export of a camera gradient would.
- **Answer:** for each of the three, rings or none, grain or none; whether the ProRes file looks cleaner than the preview.
- **Source:** spec §11 PR-15, PR-20; `tools/proof/raster_dither_proof.py` measures the levels, the noise and the 8-bit paths' bytes (E1, D1–D7, DG), not how a dark gradient looks on a display.
- **Last run:**

**GR-18 — A `framejob://` link on a web page sends a graphic to Frame Job**
- **Setup:** GR-15's first package uploaded where anyone can download it over `https` (a public repository's raw file link, or any static host), and a page of your own with three links, each `<a href="framejob://graphic?src=…">` with `src` percent-encoded: one to that package, one to the same address written `http://`, one to an address on that host that answers 404. A fourth link written `framejob-debug://graphic?src=…` to the package. The installed Frame Job (Release or a published build) in /Applications, and a Debug build made with `make app-debug` in the same session (so both are registered).
- **Do:** 1. With a project open in Frame Job, click the first link in Safari, then in Chrome. Press Cancel once and Import once. 2. Quit Frame Job and click the first link. Press Import. 3. Quit Frame Job and click the `http://` link. 4. With a project open, click the `http://` link, then the 404 link. 5. Click the fourth link. 6. Click the first link twice quickly.
- **Expect:** 1. Each browser asks whether to open Frame Job (not Frame Job Debug); the Import Graphic sheet comes up on the front project with a line `From: <the host>` under the description, reading whole; Cancel copies nothing; Import lands the graphic as GR-16's step 2 does. 2. Frame Job starts and the sheet comes up on one new untitled project; note whether a Welcome window shows, and whether it closes when the project appears. 3. Frame Job starts and shows one alert, "This link cannot be opened." with "Src must be an https URL." under it; after OK, the Welcome window is up, and no project. 4. Each shows one alert as a sheet on the project's window: the `http://` one as in step 3, the 404 one "The graphic from <host> could not be opened." with "The server answered 404, not 200."; both read whole. 5. Frame Job Debug comes forward, never the installed Frame Job. 6. One sheet; the second click either shows "Frame Job is already fetching a graphic from <host>." or, if the first had finished, a second sheet after the first is closed.
- **Answer:** for each step, as expected, yes or no, and what happened instead; each browser's name and its question's words; in step 2, what the Welcome window did; whether any link opened the wrong build.
- **Source:** spec §11 G-49; `tools/proof/graphic_link_probe.py` measures every rule of the link and the fetch against a local listener, and `tools/proof/graphic_link_proof.py` the claimed scheme in the Info.plist, the sheet's `From:` line, an import landing, and the refusals through the dev tool `open_link`, not Launch Services' choice of app, the Apple Event's delivery, a launch by a link, the browser's question, a real certificate, or how the alert reads.
- **Last run:**

## Mattes

**MAT-1 — A matte plays**
- **Do:** 1. Put a 1080p movie on a track and a large bold text clip on the track above it; give the text a motion preset or an action that moves it across the frame. 2. Track ▸ Matte ▸ Alpha with the text selected. 3. Play it at View ▸ Preview Quality ▸ Full, then at Quarter. 4. Switch the mode to Luma, then Inverted Alpha, and play again. 5. In a 3840×2160 project, put a full-frame shape filled with a slow black-to-white linear gradient (one edge to the other) over the movie, set its track to Matte ▸ Luma, and look at a still frame at Full; then set it to Matte ▸ Off and look at the gradient itself.
- **Expect:** only the movie shows, and only through the letters (outside them, the canvas background; with Inverted Alpha, the reverse); the window follows the text's movement frame for frame with no lag behind it; the letters' edges are clean at Full and at Quarter, with no fringe, flicker or banding; Luma shows the movie through the text's brightness; in step 5 the movie fades in smoothly across the frame, with no step or band you cannot also see in the gradient drawn on its own.
- **Source:** #240 (mattes MT4 and MT5, spec §11 MT-1..MT-7).
- **Last run:**

**MAT-2 — The matte chrome reads right**
- **Do:** 1. In a project with three tracks (a movie, then a shape above it, then a text clip above that), make the shape's track Track ▸ Matte ▸ Alpha and the text's track Matte ▸ Inverted Luma (it has a matte behind it, so it cuts nothing). 2. Look at the timeline at View ▸ Timeline Track Height Small, Medium and Large, and scroll the timeline sideways and back. 3. Select the shape, then the text, and look at each Clip sub-tab. Repeat in the other appearance.
- **Expect:** the shape's header reads "Matte · Alpha" in the ordinary label colour on a faint accent tint and the text's a dimmed "Matte · nothing behind" — under the name on Medium and Large, beside it on Small, where the name is clipped (on a Small text or audio row the text's tag reads "Matte" alone and its name stays readable); the two matte lanes' clips are half-transparent with a dashed outline; an accent bracket just right of the header column joins the shape's lane to the movie's and stays there while scrolling, with no stale copy left behind; the note under the sub-tab strip reads whole on every sub-tab ("Matte for the track below (Alpha). …" for the shape, "Nothing is behind this matte track, so it cuts nothing." for the text). Nothing is cramped, clipped or low-contrast, the dimmed tag included, in both appearances.
- **Source:** #240 (mattes MT4, spec §11 MT-7); `tools/proof/screens.py --only 10c-matte-track` captures the Medium case.
- **Last run:**

**MAT-3 — A dissolve or zoom between nested clips plays smoothly**
- **Do:** 1. In a 3840×2160 project, put two movies on one track, select both and Nest them. 2. Split the nest clip in the middle and add a cross dissolve at the split. 3. Play the dissolve at View ▸ Preview Quality ▸ Full, then at Quarter. 4. Put the same two movies, un-nested, on a second project's track with the same dissolve, and play that too. 5. Change both transitions to Zoom and play both again.
- **Expect:** the nested dissolve plays without a stutter or a dark dip at its middle, and looks like the un-nested one; the nested zoom also plays without a dip, its picture as sharp as the un-nested zoom's to the eye.
- **Source:** #252 (issue batch B90 phase 4, spec §11 MT-8).
- **Last run:**

**MAT-4 — A 10-bit clip used as a Luma matte cuts smoothly in a ProRes file**
- **Setup:** A 1920 × 1080 project, canvas background black: a full-canvas white rectangle shape on the back track and, on a track in front, a 10-bit ProRes or HEVC clip of a slow dark gradient (a sky at dusk; `precision_proof.py`'s `tools/proof/work/precision/media/ramp10_prores422hq.mov` is a full black-to-white ramp), its track set to Track ▸ Matte ▸ Luma. On a display you trust for dark tones, in a dim room.
- **Do:** 1. Look at the paused preview at 100 %. 2. Export as ProRes 422 and as H.264; open each in QuickTime Player at full size and pause on the same frame. 3. File ▸ Save Frame… as PNG; open it in Preview.
- **Expect:** the ProRes file and the saved frame show the gradient as smoothly as the clip itself on the canvas, with no steps; the preview and the H.264 file look as they did before this change (steps at most as fine as an 8-bit file shows).
- **Answer:** for each of the four, steps or none; whether the ProRes file looks smoother than the H.264 one.
- **Source:** spec §11 PR-19; `tools/proof/raster_dither_proof.py` measures the banding, the levels and the 8-bit row's bytes (GMc, GMs, GMe, GMf), not how a dark gradient looks on a display.
- **Last run:**

## Precision

**PRC-1 — The preview looks as before**
- **Do:** 1. In a 1920×1080 project, put a screen recording (or a movie of one) on a track, a title over it, and a shape filled with a slow black-to-white linear gradient at 50 % opacity with its blend set to Multiply over both. 2. Look at the preview, paused and playing, at View ▸ Preview Quality ▸ Full, then at Quarter. 3. If a build from before the precision road map is at hand, open the same project in it beside this one and compare. 4. In a new 1920×1080 project, import a 10-bit ProRes ramp — `tools/proof/work/precision/media/ramp10_prores422hq.mov` once `precision_proof.py` has run, or made by the one-line ffmpeg recipe in `tools/proof/README.md`'s precision section — and play it at Full. 5. If real camera footage is at hand (10-bit if possible, a sky or a wall with a soft gradient), play it the same way.
- **Expect:** the colours, the sharpness of the recording's text and the title's edges are as they were (no tint, no lighter or darker cast, no softening); the gradient is smooth; nothing flickers or shimmers, paused or playing, at either quality. The ramp plays with no new banding: no visible steps across it, and no worse than an 8-bit view of the same file; the camera footage shows no new banding, tint or edge fringes.
- **Source:** the precision road map's PR1 (spec §11 PR-1: the preview shows the compositor's 16-bit-float frames, with no EDR and no HDR flag; `preview_display_probe.py`'s spike found no script can see how the layer reads them, so this row is the check), and PR2 (spec §11 PR-2: every video source decodes to 16-bit float; `precision_proof.py` R1 measures the ramp's levels in a render, not on screen).
- **Last run:**

**PRC-2 — Deep exports play and look right**
- **Do:** 1. In a project with a full-frame shape filled with a slow black-to-white linear gradient (one edge to the other) and a title over it, export `prores_422` and then `prores_4444` (File ▸ Export…). 2. Open each file in QuickTime Player and look at it beside Frame Job's preview of the same frame. 3. In a 1920×1080 project holding the 10-bit ProRes ramp (PRC-1's step 4), export "HEVC 10-bit (MP4)" (`hevc_10bit`) and then "HEVC (MP4)" (`hevc`), and play both in QuickTime Player side by side.
- **Expect:** both ProRes files play; the gradient is smooth in each, with no band or step you cannot also see in the preview; the colours and the title are the ones the preview shows. The HEVC 10-bit file plays, smooth across the ramp, the same colours as the preview; beside it the `hevc` file may show faint bands, and the 10-bit one shows fewer or none.
- **Source:** the precision road map's PR1 (spec §11 PR-3: the ProRes rows take the compositor's 16-bit frames) and PR3 (spec §11 PR-3: the `hevc_10bit` row writes Main 10; `precision_proof.py` T2 measures the ramp, not what the player shows).
- **Last run:**

**PRC-3 — A reversed clip looks like its forward twin**
- **Do:** 1. In a project, put an iPhone HDR (HLG) clip on a track twice, end to end, and turn on the Clip tab's Reverse for the second copy; let the reverse render. 2. Play across the join and pause on a frame of each half, at View ▸ Preview Quality ▸ Full. 3. If log footage and a `.cube` LUT for it are at hand, do the same with a log clip, the LUT on both copies (File ▸ Add Media…, then its tile in the Color sub-tab's Look section). 4. Export `prores_422` (File ▸ Export…) and look at the join in QuickTime Player.
- **Expect:** the reversed half looks the same as the forward half — the same brightness, contrast and colour, not flatter, greyer or tinted — and shows no new banding in a sky or a soft gradient, in the preview and in the export.
- **Source:** precision-2 P2-2 (spec §11 PR-7: the reversed intermediate is 10-bit and carries the source's colour labels); `precision_proof.py` V2 and V3 measure an HLG ramp's labels and render on synthetic fixtures, not how real footage looks.
- **Last run:**

**PRC-4 — A 16-bit still grades without bands**
- **Do:** 1. Make a 16-bit gradient still — the `ramp16.png` recipe in `tools/proof/README.md`'s "precision-2 P2-1" paragraph (or `tools/proof/work/precision/media/ramp16.png` once `precision_proof.py` has run), or a 16-bit sky exported from Lightroom or Photoshop. 2. Put it alone in a 1920×1080 project and select its clip. 3. On the Clip tab's Color sub-tab, give it a strong Master curve (an S-curve). 4. Look at the preview at View ▸ Preview Quality ▸ Full. 5. Export `prores_422` (File ▸ Export…) and open the file in QuickTime Player.
- **Expect:** no contour bands across the gradient, in the preview or in the export.
- **Source:** precision-2 P2-1 (spec §11 PR-6: a still deeper than 8 bits a component is drawn at 16-bit float); `precision_proof.py` S1 measures the levels through `prores_422`, not the look.
- **Last run:**

**PRC-5 — A saved frame of a 16-bit still is 16-bit and looks like its export**
- **Do:** 1. Put PRC-4's 16-bit gradient still alone in a 1920×1080 project, and in a second project put it at half size (the Clip tab's Scale at 50 %) over an ordinary 8-bit movie. 2. In each, park the playhead on the still and choose File ▸ Save Frame…, once as PNG and once as JPEG. 3. In Finder, Get Info on each file (or `sips -g bitsPerSample <file>` in Terminal), and open each in Preview beside Frame Job's preview of the same frame.
- **Expect:** each PNG is 16 bits a sample and each JPEG 8; both look like the same frame in a `prores_422` export of it opened in QuickTime Player — the same brightness and colour, no tint, nothing shifted — and the PNG's gradient shows no bands.
- **Source:** issue batch B97 (spec §11 PR-9: a frame showing a deep still is read through export's reader); `precision_proof.py` S4, S5 and S14 measure the depth and the pixels against the generator's render, not how a viewer shows the file. Issue batch B102 (spec §11 PR-11) labels every saved frame BT.709, as every movie export is tagged, so the comparison is with an export rather than the preview.
- **Last run:**

**PRC-6 — A saved frame of an untagged H.264 clip looks like its export in the darks**
- **Do:** 1. Import an ordinary untagged H.264 movie (a phone or screen-capture clip whose `ffprobe` colour tags read `unknown`) into a project of its own size and park the playhead on a frame with dark areas. 2. Choose File ▸ Save Frame… three times, as PNG, JPEG and HEIC. 3. Export the project with the `h264` preset. 4. Open the three stills in Preview, each beside the export paused on the same frame in QuickTime Player.
- **Expect:** every still looks the same as the export in the darks and shadows: no lifted or crushed blacks, no tint, the same brightness overall.
- **Source:** issue batch B102 (spec §11 PR-11: every rendered frame's file is labelled BT.709, the tag every movie export carries); `frame_label_proof.py` F1 and F11 measure the label and the pixels, not how a viewer shows the file.
- **Last run:**

**PRC-7 — A gradient shape is smooth in a ProRes file, and unchanged in the preview**
- **Setup:** A 1920 × 1080 project with a background plate: a rectangle shape filling the canvas with a dark linear gradient (`#0D1512` to `#2A4F3D`), on a display you trust for dark tones, in a dim room.
- **Do:** 1. Look at the paused preview at 100 %. 2. Export as ProRes 422 and as HEVC 10-bit; open each in QuickTime Player at full size and pause. 3. File ▸ Save Frame… as PNG with the shape alone on the frame (a gradient shape saves a 16-bit PNG by itself); open it in Preview.
- **Expect:** the preview looks as it did before (no rings; a fine grain at most); the ProRes file and the saved frame show no rings and no grain at all; the HEVC 10-bit file shows no more banding than the same export of a camera gradient would.
- **Answer:** for each of the three, rings or none, grain or none; whether the ProRes file looks cleaner than the preview.
- **Source:** spec §11 PR-16, PR-21; `tools/proof/raster_dither_proof.py` measures the levels, the noise and the 8-bit paths' bytes (G0–G7, GV, GEa–GEc), not how a dark gradient looks on a display.
- **Last run:**

## Grading

These rows are run on a Release build (`make app`), with real camera footage of your own (1080p or 4K; a face, some sky or a wall with a soft gradient, and some foliage help), in a project you can spare or a copy of one. GRD-5 and GRD-6 need a `.cube` 3D LUT you own; GRD-8 spends from your own Assistant key and budget.

**GRD-1 — Light looks right on real footage**
- **Do:** 1. Open real camera footage (1080p or 4K, a face and a sky or a wall with a soft gradient if possible) and select the clip. 2. On the Clip tab's Color sub-tab, open Light and drag Exposure to +1.00 EV, then −1.00 EV, then back to 0. 3. Set Temperature to +0.5, then −0.5; then Tint to +0.5 and −0.5. 4. Try Highlights −0.5, Shadows +0.5, Whites +0.5, Blacks −0.5, Vibrance +0.5 and Fade 0.5, one at a time, each back to 0 after. 5. Play the clip with a few of them set, at View ▸ Preview Quality ▸ Full and Quarter. Repeat in the other appearance.
- **Expect:** +1 EV looks like one stop brighter (twice the light, highlights rolling into white rather than turning flat grey) and −1 EV one stop darker; positive temperature reads warmer and negative cooler, with no green or magenta cast creeping in, and tint moves only along green–magenta; highlights and whites move the bright end, shadows and blacks the dark end; vibrance lifts dull colours more than strong ones (skin does not go orange); fade lifts the blacks to a matte look; no new banding in the sky or wall at any setting; playback is smooth; every slider, field and the section's "neutral"/"adjusted" summary read clearly in both appearances, and Reset puts the clip back exactly as it was.
- **Source:** the grading road map's GR2 (spec §11 GR-2); `tools/proof/tone_proof.py` measures each strength on synthetic cards, not how it looks on footage.
- **Last run:**

**GRD-2 — Show Ungraded and the waveform read right on real footage**
- **Do:** 1. Open real camera footage and grade a clip with Light (say Exposure +1.00 EV and Temperature +0.5). 2. View ▸ Show Ungraded (⌃⌘U) on and off a few times, paused and while playing; open View ▸ Preview Window (⇧⌘P) and toggle it again there. 3. View ▸ Scopes (⌃⌘W), its top slot on Waveform: scrub, play, and drag the Exposure slider up until the sky or a window clips, then down until the shadows clip. 4. Park the playhead at the very end of the timeline (play through it) and drag Exposure again. 5. Export a short range with Show Ungraded on and look at the file. 6. Close the window and reopen the project. Repeat 2–3 in the other appearance and at Preview Quality ▸ Quarter.
- **Expect:** the switch flips the picture between graded and ungraded at once in both the editor and the Preview Window, with the "Ungraded" tag at the pane's top-left only while it is on and never in the way of a click; the waveform's shape follows the picture (a bright sky high, shadows low, left to right as in the frame), its red marks appear on the top edge over exactly the clipping columns and on the bottom edge for crushed blacks, and the two readouts move with the slider; after a drag the paused waveform ends on the last value, also when parked at the end; playback stays smooth with the panel shown; the export is graded whatever the switch says; both are off after reopening, and the panel, the well, the trace and the labels read clearly in both appearances.
- **Source:** the grading road map's GR3 (spec §11 GR-4, GR-5); `tools/proof/seeing_proof.py` measures the option's bytes and the readouts on synthetic fixtures, not how the panel reads on footage.
- **Last run:**

**GRD-3 — An adjustment clip grades the footage under it**
- **Do:** 1. Open real camera footage with a title over it, set an In/Out range over part of the clip (I, O), and choose Insert ▸ Adjustment Clip. 2. On the Color sub-tab, set Light ▸ Exposure to +1.00 EV and Color ▸ Saturation to −1, then drag Adjustment ▸ Strength from 100% down to 0% and back to 75%. 3. Play across the clip's edges, at View ▸ Preview Quality ▸ Full and Quarter. 4. Clear the range, select nothing and insert another one; then select a clip with the playhead elsewhere and insert again. 5. Undo each insert once. 6. Make the adjustment clip's track a matte (Track ▸ Matte) and look at the Clip tab. Repeat 2 in the other appearance.
- **Expect:** the first clip covers exactly the range and appears selected, with the inspector on Clip ▸ Color showing Adjustment, Light and Color, and no Picture tab; the footage AND the title under it go brighter and grey, by less as Strength drops and not at all at 0%; the grade starts and stops on the clip's edges with no flash; the second clip covers the whole timeline and the third the selected clip's span, on the front track when it is free there and on a new front "Adjustment" track when not; one undo removes each insert (with its track when one was added); on a matte track the Clip tab says "An adjustment clip on a matte track has no effect." and the picture shows no grade; every row reads clearly in both appearances.
- **Source:** the grading road map's GR4b (spec §11 GR-6); `tools/proof/adjustment_proof.py` measures the grade on synthetic shapes and the menu, tabs and note over MCP, not how it looks on footage.
- **Last run:**

**GRD-4 — The Look gallery and Clip ▸ Look ▸ on real footage**
- **Do:** 1. Open real camera footage (a face and some sky or foliage if possible), select the clip, and on the Clip tab's Color sub-tab open Look. 2. Wait a moment, then look at the nine tiles; move the playhead to another moment of the clip and wait again; play the clip and stop it. 3. Click Warm, then Teal & Orange, then drag Amount from 100% down to 0% and back to 60%; click Cool and check the amount stays. 4. Select two clips with different looks and open Clip ▸ Look; pick Vivid; undo (⌘Z) once. 5. Click None; Reset; undo. 6. With View ▸ Show Ungraded on, look at the tiles and the preview. 7. Close the Look section, move the playhead, reopen it. Repeat 1–3 in the other appearance.
- **Expect:** each tile shows the frame at the playhead as that look would make it, None the clip without a look, and the eight read as their names say (warm golden, cool crisp, teal shadows with warm skin, punchy, soft matte, an old print, moody, monochrome); the tiles follow the playhead shortly after it stops and never flicker or stall the window during playback; a click changes the preview at once, outlines that tile in the accent and adds the Amount row, and a new kind keeps the amount; with two clips of different looks the menu shows dashes on both kinds and the gallery outlines none; one undo puts back exactly what was there; with Show Ungraded on the preview is ungraded but the tiles still show each look; a closed section renders nothing and catches up when reopened; every tile, name, outline and the summary read clearly in both appearances.
- **Source:** the grading road map's GR5b (spec §11 GR-7); `tools/proof/look_proof.py` holds the thumbnails to `render_frame`'s bytes, the menu, the section and the gallery's timing over MCP and a probe, not how the looks or the gallery read on footage.
- **Last run:**

**GRD-5 — A `.cube` LUT through the Media tab and the paused preview**
- **Do:** 1. Open a project with footage on the timeline, pause, and choose File ▸ Add Media… — check `.cube` files are offered — and add a `.cube` LUT you own. 2. Drag a second `.cube` file from the Finder onto the Media tab. 3. Look at the two LUT rows; try to drag one to the timeline; right-click it and look at Insert/Overwrite at Playhead. 4. Apply one to the paused clip (its tile in the Look section's Imported group) and look at the preview without moving the playhead. 5. Rename or move the LUT file away in the Finder, reopen the project, and use Relink… on its row; look at the paused preview again. 6. Right-click the LUT row ▸ Remove; read the alert; choose Remove and Clear Looks; undo (⌘Z). Repeat 3 in the other appearance.
- **Expect:** the open panel lists `.cube`; both ways import a row with a cube glyph, the meta "LUT", no thumbnail; it cannot be dragged and Insert/Overwrite are dimmed; applying it changes the PAUSED preview at once (no play or scrub needed), and so does the relink (a missing LUT row shows the missing badge and the clip draws ungraded, with no slate); Remove asks "It is the look of 1 clip, which keeps its place and loses the look." with Remove and Clear Looks, the clip stays and loses the look, and undo brings both back; the row reads clearly in both appearances.
- **Source:** the grading road map's GR6a (spec §11 GR-8); `tools/proof/lut_proof.py` holds the import, the refusals, the picture (`render_frame`), relink, consolidate, remove and paste over MCP and the probe holds where a look finds its file, not the open panel, the Finder drop, the row's look or the live preview.
- **Last run:**

**GRD-6 — Imported LUTs in the Look gallery, Import LUT… and Clip ▸ Look ▸**
- **Do:** 1. Open real camera footage, select the clip, and on the Clip tab's Color sub-tab open Look. 2. Click Import LUT… — check only `.cube` files can be chosen — and pick a `.cube` LUT you own. 3. Look at the Imported group and the preview; undo (⌘Z) once; redo. 4. Import a second LUT through File ▸ Add Media…; click its tile, then open Clip ▸ Look and pick the first LUT's item. 5. Select two clips, one with each LUT, and open Clip ▸ Look. 6. Click Import LUT… again and pick the first file a second time. 7. Choose a file that is not a LUT (rename a text file to `.cube`). 8. Move one LUT file away in the Finder and look at its tile and item. Repeat 1–4 in the other appearance.
- **Expect:** the panel is a sheet on the window; the imported LUT appears in the Media tab, as a tile under "Imported" named after its file without `.cube`, outlined, with a thumbnail of the frame as that LUT draws it, and the preview changes at once; one undo removes both the look and the row, and redo brings both back; the menu lists the LUTs after the eight looks under a separator, before None, with a checkmark on the clip's LUT and dashes on both when two clips differ; choosing the same file again adds no second row and applies it; a non-LUT file shows an alert naming the file and the reason, and nothing changes; a missing LUT keeps its tile (its thumbnail ungraded, as the clip draws) and its item; the tiles, names, outline, the button and the summary ("<name> 80%") read clearly in both appearances.
- **Source:** the grading road map's GR6b (spec §11 GR-8 [b]); `tools/proof/lut_proof.py` holds the LUT thumbnails to `render_frame`'s bytes, the gallery's layout, the menu and the undo steps over MCP and the probe, not the open panel, the alert, or how the group reads on footage.
- **Last run:**

**GRD-7 — One adjustment clip grades a whole video**
- **Do:** 1. Open a real project with several camera clips on the timeline, select nothing, and choose Insert ▸ Adjustment Clip. 2. On the Color sub-tab, grade it (say Light ▸ Temperature +0.3 and Exposure +0.5 EV). 3. Trim one camera clip under it, move another, and reorder two; play across every edit. 4. Export a short range and look at the file.
- **Expect:** the adjustment clip covers the whole timeline in one undo step; every camera clip under it takes the grade, and a clip trimmed, moved or reordered under it keeps the grade with no re-grade; there is no flash at the edits; the export shows the same grade as the preview.
- **Source:** the grading road map's trial task T2 (spec §11 GR-6); the owner did not run it in the trial (GR7b), and `tools/proof/adjustment_proof.py` measures the grade on synthetic shapes, not a real project.
- **Last run:**

**GRD-8 — The Assistant warms and brightens the camera clips**
- **Do:** 1. With your own key in Settings ▸ Assistant (it spends from your own budget), open a real project with camera clips and open View ▸ Assistant. 2. Ask "make the camera clips warmer and a bit brighter". 3. Look at the camera clips' Light sections, then open Edit and press ⌘Z once per op the Assistant made.
- **Expect:** the Assistant does it through its tools (no instructions to you to do it by hand); the camera clips' Temperature and Exposure (or Brightness) moved and nothing else did; each op it made is one undo step, named in Edit ▸ Undo, and undoing all of them puts the project back exactly as it was.
- **Source:** the grading road map's trial task T5 (spec §11 GR-2); the owner did not run it in the trial (GR7b), and no script spends a key on it.
- **Last run:**

**GRD-9 — A power window: brighten a face inside an ellipse**
- **Do:** 1. Open real camera footage with a face in it. 2. Without looking anything up, brighten only the face, inside an ellipse, leaving the rest of the frame as it was. 3. Play the clip.
- **Expect:** it can be done without being shown how; the face inside the ellipse is brighter and nothing outside it changes; the ellipse's edge has no fringe. If it needs showing, that is the answer: the shape mask (cut from grading's tier 1, spec §11 GR-1) comes back as an issue.
- **Source:** the grading road map's trial task T6 (spec §11 GR-1, GR-6); the owner did not run it in the trial (GR7b). Read only after trying: it is built as an adjustment clip over the footage, graded brighter, with an ellipse shape on a matte track over it.
- **Last run:**

**GRD-10 — Someone other than the owner tries the grading tasks**
- **Do:** 1. Give someone who has not used Frame Job's grading a Release build, real camera footage and the six tasks: fix a clip that is too warm and too dark with Light alone (T1); grade a whole video with one adjustment clip (T2); give it a built-in look and set its amount (T3); import and apply a `.cube` LUT they have (T4); ask the Assistant to make the camera clips warmer and a bit brighter (T5); brighten a face inside an ellipse without being shown how (T6). 2. Watch without helping, and note where they stop, ask or guess.
- **Expect:** each task is done without help; the owner records what they found hard and what to adjust, and files each adjustment as an issue.
- **Source:** the owner's verdict, 2026-10-10 (GR7b): "I'll get feedback later from others and we can adjust."
- **Last run:**

**GRD-11 — The scopes read right on real footage**
- **Do:** 1. Open real camera footage with a face in it and choose View ▸ Scopes (⌃⌘W); the panel opens with Waveform over Vectorscope. 2. Set the top slot's picker to Parade and give the clip a warm cast (Light ▸ Temperature +0.5). 3. Look at the vectorscope with the face filling much of the frame. 4. Set the bottom slot to Histogram and drag Light ▸ Exposure from −1.00 EV to +1.00 EV. 5. Play the clip with both slots shown; pick each scope in each slot once, and the same scope in both. 6. Hide and show the panel; close the window and reopen the project. 7. Make the window laptop height (or drag the timeline divider up until the preview pane is short), then shorter still. 8. With the face filling the frame, click the vectorscope's 2× cell, then 4×; then frame a grey card or a grey wall and do the same; set the bottom slot to Parade and back to Vectorscope, and hide and show the panel. 9. Put a solid-colour slide or title (a strong red, say) on the timeline and play across it with the vectorscope shown. Repeat 2–5 in the other appearance and at View ▸ Preview Quality ▸ Quarter.
- **Expect:** the parade shows the warm cast as red high and blue low; the vectorscope's skin tones sit near the skin line (up and to the left of centre) and a grey wall at the centre; the histogram moves right with Exposure and its "Highlights clipped" readout rises when the sky clips; both slots follow the picture while playing and playback stays smooth; the picks survive hiding and showing, and a reopened project starts at Waveform over Vectorscope; on a laptop-height window both slots shrink together and stay readable, the vectorscope square and centred, and only when the pane is very short (under 360 pt) does the bottom slot go away; the pickers, captions, wells, graticules, targets and labels read clearly in both appearances; at 2× and 4× the face's and the grey card's blobs grow and their shape and lean show (a slight cast reads as an off-centre blob), the six targets become short ticks on the square's edge pointing toward their colours, each still labelled and legible, the skin line stays, and the cell clicked is the filled one; the zoom stays across the pick away and back and across hiding and showing, and a reopened project's vectorscope is at 1×; playing across the solid-colour slide stays as smooth as across footage.
- **Source:** grading-2's G2-1 (spec §11 GR-10) and grading-4's T4-1 (GR-26, GR-31); `tools/proof/scopes_proof.py` measures the bins, counts, timings and layout on synthetic fixtures (T1 the GPU time on a flat saturated colour), not how the scopes read on footage or whether the slide plays smoothly.
- **Last run:**

**GRD-12 — The wheels grade real footage**
- **Do:** 1. Open real camera footage with a colour cast (or give a clip one: Light ▸ Temperature +0.5) and show View ▸ Scopes with Parade on top. 2. On the Color tab, open Wheels and drag the Gain puck away from the cast until the parade's red, green and blue tops line up. 3. Drag the Lift puck toward orange to warm the shadows; watch the vectorscope's trace move toward the puck. 4. Drag a puck and a master strip with ⌥ held, then without. 5. Double-click a puck, then a strip; then the section's Reset. 6. Undo after each drag, and hover a disc. 7. Repeat 2–5 in the other appearance, at the 280 pt and the 440 pt inspector widths.
- **Expect:** Gain alone removes the cast in the highlights and the parade's tops meet; Lift warms the shadows and leaves white white; a puck's drag moves the vectorscope's trace the same way the puck moves; ⌥ moves the puck and the knob a tenth as far, with no jump when the press lands; a double-click centres the puck (or the knob) and nothing else, and Reset centres all three; a strip double-click, on or off the knob, undoes in one step to the value before it (#272); each drag undoes in one step named Lift, Gamma or Gain; the hover reads "Hue …° · …" or "Neutral"; the discs, pucks, strips and fields read clearly in both appearances at every width, and the picture never stutters while dragging.
- **Source:** grading-2's G2-2 (spec §11 GR-11); `tools/proof/wheels_proof.py` measures the formulas on a grey card and ramp, export parity and the gesture's arithmetic, not how a grade looks on footage.
- **Last run:**

**GRD-13 — Curves on real footage**
- **Do:** 1. Open real camera footage and show View ▸ Scopes with Histogram on top. 2. On the Color tab, open Curves and, on Master, click the curve near a quarter and three quarters and drag them into a gentle S. 3. Choose Blue and lift the shadows: click low on the curve and drag up. 4. On Master, drag the bottom-left end point right and the top-right end point left (black and white points). 5. Select a point and press ⌫, double-click another, nudge one with the arrows (and ⇧-arrows), type an In and an Out. 6. Drag with ⌥ held, then without; press Esc, then Space. 7. Undo after each step; right-click the Blue cell and Reset Blue; then the section's Reset. 8. Repeat 2–7 in the other appearance, at the 280 pt and the 440 pt inspector widths. 9. (T4-2) Choose Hue: on a shot with grass or foliage, click the curve over the green of the spectrum strip and drag up, then choose Sat and drag the red region down; on a face, nudge the orange with the arrows. 10. Hover the plot on Master, Hue and Sat and read the label; drag a point with ⇧ held, first mostly sideways then mostly up, then with ⇧ and ⌥ together. 11. Repeat 9–10 on an adjustment clip over the shot. 12. (T4-3) On Master make a 3-point curve, add a one-second action, select it and add two points to make a 5-point curve at the action's end (each click, with the action selected, keys the curve); play across the action and scrub its ends.
- **Expect:** the S-curve deepens the shadows and brightens the highlights with no banding or sudden kink; the Blue curve tints only the shadows blue and the Blue cell gains a dot; moving the end points clips black and white as the histogram shows; a new point lands on the curve where clicked and never jumps; ⌫ deletes only while a point is selected (with none, ⌫ still deletes the selected clip) and a curve never drops below two points; ⌥ moves a tenth as far; Esc deselects and Space plays; each edit undoes in one step named Curves; the plot, the cells, the points and the fields read clearly in both appearances at every width, and the picture never stutters while dragging. (T4-2) Dragging the green up turns the foliage toward teal and blue with its brightness kept and no banding or tearing at the edges of the green; Sat down mutes the reds only; greys and whites stay grey; the six cell labels fit without clipping at 280 pt; the readout follows the pointer, reads the curve's value under it ("Hue 120° → +30°"), flips inward at the plot's top and right edges and never covers the point being dragged out of view; with ⇧ the point stays on the first axis it moved along; on the adjustment clip the hue curves grade everything behind it the same way. (T4-3) Adding a point with the action selected keys the curve (the action's mark appears on the Curves row), and the action between the 3-point and the 5-point curve eases smoothly from one to the other with no jump at either end.
- **Source:** grading-2's G2-3 (spec §11 GR-12) and grading-4's T4-2 (GR-32) and T4-3 (GR-34); `tools/proof/curves_proof.py` measures the curve on a grey card and ramp, the hue curves on a synthetic hue sweep (HSV-hue change and luma), export parity and the editor's gestures, not how a curve looks on footage.
- **Last run:**

**GRD-14 — Pick and grade skin on real footage**
- **Do:** 1. Open real camera footage with a face in it and add an adjustment clip over it (Insert ▸ Adjustment Clip). 2. On its Color tab, open Qualifier, press Pick from Canvas and click the cheek. 3. Turn on Show Selection (the switch, or View ▸ Show Selection) and play. 4. Widen the hue softness and the saturation band (drag the squares and knobs, then type in the fields) until the face is white with a clean edge and the background black; try ⌥ on a drag and a double-click on a strip. 5. Turn Show Selection off, warm the face (Light ▸ Temperature +0.3) and play. 6. Select a media clip, then the adjustment clip again; press Esc during a pick. 7. Repeat 2–4 on a darker shot with shadow noise, and in the other appearance, at the 280 pt and 440 pt inspector widths. 8. Export a few seconds with Show Selection on. 9. (T4-4) On noisy footage with the skin pick of step 2, Show Selection on, raise the Qualifier's Blur from 0 % until the speckled edge is clean, type a value, then Reset; turn Show Selection off and play the graded shot at 4K with Blur at about 25 %, at Full and at Half preview quality.
- **Expect:** the pick turns hue and saturation on around the skin; Show Selection shows the face white and greys and dark noise black (the chroma and near-black guards), the "Selection" tag beside the preview; the softness widens the edge smoothly with no hard ring; only the face warms, and the background and greys stay as they were; selecting a media clip turns Show Selection off and Esc leaves a pick; each strip drag and each pick undoes in one step (Hue, Saturation, Luma, Qualifier); the export is the graded picture, never the selection; the strips, knobs, squares and fields read clearly in both appearances at every width, and playback stays smooth. If the guards pick dark noise or drop real skin, the first numbers in spec §11 GR-13 are what to retune. (T4-4) Blur melts the speckle into a smooth grey edge without growing the selection onto the background, the same at Full and Half; the blur undoes in one step named Qualifier Blur and Reset sets it to 0 %; with the blur on, 4K playback stays smooth (no dropped frames you can see); if 100 % is too little or too much on real footage, the 24 px of spec §11 GR-35 is the number to retune.
- **Source:** grading-2's G2-4 (spec §11 GR-13) and grading-4's T4-4 (GR-35); `tools/proof/qualifier_proof.py` measures the ranges on synthetic hue, saturation and ramp cards and the blur on a synthetic noise card against a scripted Gaussian, not how a selection holds up on skin.
- **Last run:**

**GRD-15 — A sky inside a shape**
- **Do:** 1. Open footage with a sky and add an adjustment clip over it with a qualifier on the blue of the sky (Pick from Canvas on it) and Light ▸ Exposure −0.5. 2. Add a track in front of the adjustment clip's, draw a rectangle shape over the top half and make that track an alpha matte. 3. Turn Show Selection on and off; move the rectangle down over something else blue. 4. Animate the qualifier's hue centre with an action from blue to cyan and play it.
- **Expect:** only the sky inside the rectangle darkens — blue outside it and the rest of the frame are untouched; Show Selection shows white only where the sky meets the rectangle; moving the rectangle moves the darkened area; the animated centre sweeps the short way between the two hues, never through red.
- **Source:** grading-2's G2-4 (spec §11 GR-13, matte × qualifier); `qualifier_proof.py`'s M1 measures the product on a card.
- **Last run:**

**GRD-20 — A qualifier range switches off at an action's end**
- **Do:** 1. Add an adjustment clip with Saturation at −100 and a Hue range on, and Clip ▸ Add Action with the clip selected. 2. With the action selected, click the Hue box in the Qualifier section to untick it. 3. Play across the action's end. 4. Click the box to tick it again.
- **Expect:** after the click the box reads unticked and the Qualifier rows show their marks; the picture keeps the range up to the action's end and drops it there; ticking the box puts the range back on at the clip's numbers, and Undo walks both clicks back.
- **Source:** spec §11 GR-36 (#480); `docs_bugs_c3_proof.py`'s Q rows measure the pictures and its P rows press the box with a synthesised event, not a real click or a played preview.
- **Last run:**

**GRD-16 — iPhone HDR footage**
- **Do:** 1. Import an ordinary iPhone HDR clip (default Camera settings, HEVC) into a project of its own. 2. Look at it in the preview — with the playhead parked, paused, on the clip's first frame, and again just after Play from there; then play the composition through to its end — save a frame (File ▸ Save Frame…) and export a short GIF, and compare each side by side with the clip in QuickTime Player. 3. Export `prores_422` and step through the first frames where the clip starts in QuickTime Player. 4. Select the clip, open the Chroma Key section, press Pick from Canvas and click something green (or any distinct colour) in the frame; play. 5. Re-run PRC-3's HLG half (steps 1, 2 and 4) on this clip. 6. In another project, put a short Frame Job screen recording (File ▸ New Recording…) beside the iPhone HDR clip, and look at the recording there, in a project of its own, and in QuickTime Player. 7. (hdr H-2) In the first project set the Document tab's Dynamic Range to HDR (HLG) and repeat step 4's key on the same colour; export `hevc_10bit` and open it in QuickTime Player.
- **Expect:** the preview, the saved frame and the GIF all look like QuickTime Player's picture — not flat and grey, highlights rolling off rather than clipping, saturated colours not clipped; the preview's first frame, paused and on Play, is not washed out, and playback to the end stays smooth and never turns washed out; no washed-out flash on the clip's first exported frame; the key removes the colour that was picked, in the preview and in an export; PRC-3's expectations hold; the screen recording looks the same in all three places; the clip's timeline filmstrip and its Media-tab thumbnail look like the preview (spec §11 GR-21); (step 7) in the HLG project the clip's highlights are brighter than in the SDR one on an XDR display and nothing washes out, the key still removes the colour with no re-pick (in an HLG project a key on an HDR clip compares the colour an SDR project shows, spec §11 HD-19 (c)), a fresh pick in the HLG project keys the same colour, and the HEVC file looks the same in QuickTime Player as in the preview.
- **Source:** grading-3 T3-1 (spec §11 GR-15 as amended: Frame Job's own HDR→SDR at step 0, chosen per composition, and the sRGB arm), and step 7's key clean-up batch 2's phase 2 (HD-19 (c), #312); `tools/proof/hdr_proof.py` measures synthetic ramps and greens (HKh), not real footage, and its R0 read only a recording's labels.
- **Last run:**

**GRD-17 — Apple Log footage**
- **Do:** 1. Import an iPhone Apple Log clip (iPhone 15 Pro or later, ProRes with Log, or Blackmagic Camera in Apple Log; or Apple Log 2 from a newer iPhone) into a project of its own. 2. Select its row in the Media tab and read the Camera Log section. 3. Set Camera Log to None, then back to the detected setting. 4. On the clip, Color: raise Brightness a little; then Look: apply Warm. 5. If you have Apple's Apple Log LUT, import it with Use LUT… and compare with the built-in conversion. 6. Note the 18 % grey patch or a face's level in the preview with the waveform open.
- **Expect:** the clip looks like normal video on import (not flat and grey); the section reads "Apple Log — from the file" (or "Apple Log 2 — from the file"); None shows the flat log picture and the detected setting brings it back, one undo step each; the grade and the look act on the converted picture; Apple's LUT and the built-in agree closely in mid-tones (the built-in's mid-grey is Frame Job's 0.42, so they may differ in contrast); mid-grey sits near 42 % on the waveform; the clip's timeline filmstrip and its Media-tab thumbnail look like the preview — like normal video while Camera Log is set, the flat log picture with None — and follow each change of the setting (spec §11 GR-21); whether the file is flagged full range or video range does not change the picture (spec §11 GR-22: Apple Log reads the normalized signal in both). (hdr H-2) Set the Document tab's Dynamic Range to HDR (HLG) and look again on an XDR display: the clip becomes real HDR — the brightest parts glow above the interface's white while 18 % grey (or a face) sits about where it did, near 38 % on the waveform's HLG scale; Color and the look still act on it; a `.cube` LUT applied as a look shows the Look section's warning "This project is HDR (HLG): a .cube LUT reads its values as Rec. 709."
- **Source:** grading-3 T3-2 (spec §11 GR-16: Apple Log detected from its label, converted at step 0 with Apple's published curve); `tools/proof/log_proof.py` measures synthetic ramps only, so whether a real iPhone file carries the label, and whether its code range is what GR-16 assumes, is this check's. Issue batch B95's L11 measures a synthetic full-range Apple Log file.
- **Last run:**

**GRD-18 — Sony or Panasonic log footage**
- **Do:** 1. If you have an S-Log3 (S-Gamut3.Cine or S-Gamut3) or V-Log (V-Gamut) clip, import it, and note the file's range (QuickTime Player's Window ▸ Show Movie Inspector, or `ffprobe -show_streams`: `color_range` `pc` is full, `tv` video). 2. In the Media tab, set Camera Log to the camera's curve and gamut. 3. Compare with the camera maker's own Rec. 709 LUT applied through Use LUT…, if you have it. 4. Key a green screen in it, if it has one.
- **Expect:** the file imports with Camera Log None (no label is read for these); once set it looks like normal video; it is close to the maker's LUT in mid-tones; the key removes the green as on any other clip; the clip's timeline filmstrip and its Media-tab thumbnail look like the preview — like normal video once Camera Log is set, the flat log picture with None (spec §11 GR-21); black and the 0 % patch sit at black and are not lifted, whichever range the file is flagged (spec §11 GR-22).
- **Source:** grading-3 T3-2 (spec §11 GR-16: S-Log3 and V-Log chosen by hand); `tools/proof/log_proof.py` measures synthetic ramps, so how real Sony and Panasonic files are tagged and coded is this check's. Issue batch B95's L10 and L12 measure synthetic files flagged full and video range (spec §11 GR-22).
- **Last run:**

**GRD-19 — Canon log footage**
- **Do:** 1. Import a Canon Log 2 or Canon Log 3 clip (Cinema Gamut, or BT.2020 if the camera recorded so) into a project of its own, and note the file's range (QuickTime Player's Window ▸ Show Movie Inspector, or `ffprobe -show_streams`: `color_range` `pc` is full, `tv` video). 2. In the Media tab, set Camera Log to the clip's curve and gamut (C-Log2 or C-Log3, / Cinema Gamut or / BT.2020). 3. Compare with Canon's own Rec. 709 LUT applied through Use LUT…, if you have it. 4. Key a green screen in it, if it has one. 5. Set the Document tab's Dynamic Range to HDR (HLG) and look at it again.
- **Expect:** the file imports with Camera Log None (no label is read for Canon); once set it looks like normal video; it is close to Canon's LUT in mid-tones; 18 % grey (or a face) sits near 42 % on the waveform, and about 38 % on the HLG scale in the HLG project; black is neither lifted nor crushed, whichever range the file is flagged (Canon records full range, spec §11 HD-17 (e): a non-ProRes file flagged video range but storing full-range codes reads too contrasty, an accepted limit this check is for); the key removes the green as on any other clip; the clip's timeline filmstrip and its Media-tab thumbnail follow the setting.
- **Source:** hdr H-5 (spec §11 HD-17: Canon Log 2 and 3 from Canon's *Canon Log Gamma Curves* white paper, Cinema Gamut from the ACES project's Canon CSC, chosen by hand); `tools/proof/log_proof.py` L19–L21 measure synthetic ramps and cards, so how real Canon files are tagged, ranged and coded is this check's.
- **Last run:**

**GRD-21 — VoiceOver in the Curves channel picker and on a marker's name field**
- **Do:** 1. Turn VoiceOver on (⌘F5). 2. Select a clip, open the Clip tab's Color sub-tab and its Curves section, and move the VoiceOver cursor into the channel picker; step through its six cells and press each with VoiceOver's activate (⌃⌥Space). 3. Add a marker (M), open the Document tab's Markers section and move the VoiceOver cursor to the marker's name field; type a new name and press Return. 4. Turn VoiceOver off.
- **Expect:** the picker is announced as a radio group, "Curve channel"; its cells as radio buttons, "Master", "Red", "Green", "Blue", "Hue vs Hue" and "Hue vs Saturation", the edited one selected and the rest not; the VoiceOver cursor's outline sits on each cell as drawn; activating a cell edits that channel, as a click does, and the plot follows; the name field is announced as "Marker name" with the marker's name as its value, and the typed name lands on the marker (one undo step, Rename Marker).
- **Source:** road map "feature-videos" FV3h (spec §11 FV-49, FV-50, #687); `tools/proof/demo_names_proof.py`'s probe reads the picker's accessibility cells and its NF3 types into the field by its identifier, not what VoiceOver speaks.
- **Last run:**

## HDR

These rows are run on a Release build (`make app`), with real HDR footage of your own, in a project you can spare or a copy of one. Each row was added by the HDR road map's phase that created it, as `designs/adr/hdr.md` records.

**HDR-1 — An HLG project on an XDR display and on an SDR display**
- **Do:** 1. In a new project, put an iPhone HLG clip (default Camera settings), a white text title over it, and a short Frame Job screen recording (File ▸ New Recording…) after it. 2. In the Document tab read the Colour row, then set Dynamic Range to HDR (HLG); read the Colour row again; undo and redo the switch once. 3. Look at all three on the built-in XDR display, paused and playing, beside the interface's own white (a Finder window). 4. Drag the window to an SDR display (or turn the XDR display's HDR off in System Settings ▸ Displays) and look again. 5. Export `hevc_10bit` and `prores_422` and open each in QuickTime Player on both displays. 6. Try Save Frame… as PNG, HEIC and JPEG. 7. (hdr H-3) Turn View ▸ Show SDR Version on, on both displays, paused and playing; turn it off again. 8. (clean-up batch 2) Import the HEIC saved in step 6 into the same project, place it after the recording, and look at it on the XDR display beside the clip, and at its timeline filmstrip and its Media-tab thumbnail; then in a new SDR project of its own.
- **Expect:** the Colour row reads "SDR — Rec. 709", then "HDR — Rec. 2100 HLG"; the switch is one undo step named Dynamic Range; on the XDR display the iPhone clip's highlights glow above the interface's white while the title and the screen recording sit at reference white — as bright as the interface's white, never dimmer or washed out, and the recording looks as it does in an SDR project; on the SDR display the picture is tone-mapped by macOS (highlights compressed, nothing clipped flat, no washed-out grey); each export looks the same in QuickTime Player as the preview on each display; PNG and HEIC save, and JPEG saves the project's SDR version (it looks like step 7's picture, not dim or washed out; hdr H-3); with Show SDR Version on, an "SDR Version" tag sits in the preview's corner and the picture is the SDR version on both displays — no highlight above the interface's white, the title white or very nearly, faces natural — and turning it off brings the HDR picture back at once, with no rebuild flash; (step 8) the HEIC still's highlights glow as the clip's do on the XDR display, not flat at reference white, and in the SDR project it looks like the clip there (spec §11 HD-19 (a)); the HEIC still's timeline filmstrip and Media-tab thumbnail look like its SDR-project preview, in either project (spec §11 HD-21). If the preview on the XDR display looks tone-mapped (no highlight above the interface's white) where QuickTime Player's does not, that is spec §11 HD-2's named risk: report it (the first fallback is the preview layer's `preferredDynamicRange`, the owner's call).
- **Source:** the HDR road map's H-2 (spec §11 HD-2, HD-3, HD-13: the HLG working space, the lift, the frames and the 10-bit exports, #277) and H-3 (HD-7, HD-14: Show SDR Version, JPEG the SDR version), and clean-up batch 2's phase 2 (HD-19 (a): an HDR still by its own label, #311), and clean-up 3 batch B's phase 2 (HD-21: an HDR still's thumbnail drawn through step 0, #323); `tools/proof/hdr_proof.py`'s HS–HX and HI rows and `tools/proof/log_thumbs_proof.py`'s TS measure synthetic ramps' code values against oracles, not how a panel shows them.
- **Last run:**

**HDR-2 — An HLG project's exports in QuickTime Player and on an iPhone**
- **Do:** 1. In an HLG project (Document tab ▸ Dynamic Range ▸ HDR (HLG)) with an iPhone HLG clip of a face, a white text title over it and a short Frame Job screen recording after it, open File ▸ Export… and read the Dynamic Range row on `hevc_10bit`, then on `h264`. 2. Export `hevc_10bit` and `prores_422` (Dynamic Range: HDR (HLG)) and `h264` (the SDR version). 3. Open the three side by side in QuickTime Player on the XDR display, then AirDrop the `hevc_10bit` and `h264` files to an iPhone and open them in Photos. 4. Turn View ▸ Show SDR Version on and compare the preview with the `h264` file.
- **Expect:** the Dynamic Range row offers HDR (HLG), HDR10 (PQ) and SDR version on `hevc_10bit`; on `h264`, and on every other row that does not carry HDR (all but `hevc_10bit`, `av1`, `av1_webm`, `vp9_webm`, `prores_422` and `prores_4444`), it shows "SDR version", greyed and disabled (a click on it opens no menu); the two HLG files show the highlights above the interface's white on the XDR display and on the iPhone, with no Dolby Vision badge or shift (Dolby Vision is off, spec §11 HD-5); in the `h264` SDR version the title is white (not grey), faces look natural (not dark or flat), and only the brightest highlights are compressed; the `h264` file matches Show SDR Version's picture.
- **Source:** the HDR road map's H-3 (spec §11 HD-4, HD-5, HD-14: the SDR version as the inverse of the lift, the deliverables, #277); `tools/proof/hdr_proof.py`'s DT, DV, DI and DE rows measure synthetic ramps' tags and code values against oracles, not how a panel or a phone shows them.
- **Last run:**

**HDR-3 — An HDR10 (PQ) export**
- **Do:** 1. In the same HLG project, export `hevc_10bit` with Dynamic Range: HDR10 (PQ). 2. Open it in QuickTime Player on the XDR display beside the HLG `hevc_10bit` export. 3. Open it in a player that shows HDR10 metadata (for example IINA's or VLC's media information, or MediaInfo).
- **Expect:** the PQ file looks like the HLG one on the XDR display (the same highlights, the title at reference white); the metadata reads a mastering display of P3 D65 primaries at 0.005–1,000 cd/m², MaxCLL 1,000 and MaxFALL 0 (unknown), and no Dolby Vision.
- **Source:** the HDR road map's H-3 (spec §11 HD-5, HD-14 (d): PQ at 1,000 cd/m² with fixed HDR10 metadata); `tools/proof/hdr_proof.py`'s DP row reads the side data ffprobe names and a synthetic ramp's PQ codes, not how a player shows them.
- **Last run:**

**HDR-4 — A real HDR10 file mastered above 1,000 cd/m²**
- **Do:** 1. Import an HDR10 PQ file whose mastering peak is above 1,000 cd/m² and whose stated peak you know (a Resolve export, a camera's HDR10 recording or a downloaded HDR10 sample; ideally one at 4,000 cd/m²) into an ordinary (SDR) project of its own. 2. Select its row in the Media tab and read the HDR10 section. 3. Look at its brightest part — a sky, a lamp, a specular highlight — in the preview, paused and playing, and in a saved frame (File ▸ Save Frame…), side by side with the same file in QuickTime Player. 4. Set Peak to 1,000 cd/m², look at the same highlights again, then press Use File's. 5. Undo and redo each step once. 6. If you have one, import an HDR10 file mastered at 1,000 cd/m² or below and repeat 2–3. 7. On an M3 or later Mac, import an HDR10 AV1 file (MP4 or WebM) whose stated peak you know, and an HDR10 VP9 WebM if you have one, and repeat 2. Repeat 2 in the other appearance.
- **Expect:** the section reads "Mastered at <its peak> cd/m² (MaxCLL, from the file)" (or "(mastering display, from the file)"), the number the file's maker states, and Peak shows it; the highlights roll off smoothly toward white with their gradation kept — the clouds in a bright sky, the shape of a lamp — rather than flattening into a clipped white patch; at 1,000 cd/m² the brightest parts clip to white sooner, and Use File's brings the gradation back; each change is one undo step named PQ Peak and the clip's timeline filmstrip and Media-tab thumbnail follow it; a 1,000 cd/m² (or lower) file looks as it did before this change; the AV1 and VP9 files' sections read their stated peaks too; the section, the field and its line read clearly in both appearances. Frame Job's picture need not match QuickTime Player's (Apple's own conversion ignores the file's peak, spec §11 HD-6), but it should not look clipped or grey where QuickTime's does not.
- **Source:** the HDR road map's H-1 (spec §11 HD-6, HD-12: the peak read at import, the override, step 0's shoulder at the file's peak, #281) and clean-up batch 2 (spec §11 HD-18: the WebM/Matroska Colour element and AV1's metadata OBUs, #316; step 7); `tools/proof/hdr_proof.py`'s H7 family, H7w and P10 measure synthetic x265, AVAssetWriter, libvpx-vp9 and libsvtav1 ramps against an oracle (P10 without a decode: an M1 or M2 Mac refuses AV1 imports), not how a real mastered file's highlights look.
- **Last run:**

**HDR-6 — The scopes on real HDR footage**
- **Do:** 1. In an HLG project (Document tab ▸ Dynamic Range ▸ HDR (HLG)), put a real iPhone HLG clip of a face against a bright sky, a white text title over it, and a short Frame Job screen recording after it. 2. Turn View ▸ Scopes on and pick each scope in turn in both slots — Waveform, Parade, Vectorscope, Histogram — paused on the face with the title, then on the recording; look in both appearances. 3. Turn View ▸ Show SDR Version on and look at every scope again; turn it off. 4. Turn View ▸ Show Ungraded on and off with a grade on the clip. 5. Open an ordinary (SDR) project with its own footage and look at its scopes.
- **Expect:** the waveform's and parade's labels read 0, 10, 51, 203 and 1000, each legible beside its line in both appearances, "1000" not clipped by the slot's edge; the title's trace sits on the dashed 75 % line (203 cd/m²), the sky's highlights above it, and only truly clipped highlights get red marks at the top; the captions read "HLG · cd/m²" over the waveform and parade and "Rec. 2100 HLG" over the vectorscope and histogram; on the vectorscope the face sits near the skin line and the six target boxes lie on the hues they name; with Show SDR Version on every scope turns to its Rec. 709 reading ("Rec. 709 · encoded", labels 0/50/100, no dashed line) and the title sits near the top; Show Ungraded keeps the HLG scale and shows the clip without its grade; the SDR project's scopes look exactly as they did before.
- **Source:** the HDR road map's H-4 (spec §11 HD-8, HD-15: the HLG project's scopes, #277); `tools/proof/hdr_proof.py`'s SW–SP rows and P8 measure synthetic ramps, bars and offscreen bitmaps, not how the panel reads on real footage.
- **Last run:**

**HDR-7 — An iPhone HDR photo**
- **Do:** 1. Copy a photo from the iPhone 18 Pro (an HDR HEIC, default Camera settings) into a new project, and look at it on the XDR display beside the same photo in Photos. 2. Set the Document tab's Dynamic Range to HDR (HLG) and look again. 3. Export `hevc_10bit` and open it in QuickTime Player beside the preview. 4. Turn View ▸ Show SDR Version on, then off. 5. Undo back to SDR and look at the photo, its timeline filmstrip and its Media-tab thumbnail. 6. Repeat 1–5 with a photo from iOS 17 or older if one is at hand.
- **Expect:** in the HLG project the photo's highlights glow above the interface's white as they do in Photos; mid-tones look natural, though they may sit a little darker than in the SDR project (spec §11 HD-22 (c), the owner's choice); with Show SDR Version on the photo is the HDR picture toned down, not the photo's own SDR picture (HD-22 (h)); the export matches the preview; the SDR project, the filmstrip and the thumbnail look as they did before (HD-22 (d)).
- **Source:** clean-up 3 batch B's phase 3 (spec §11 HD-22: a gain-map still drawn as HDR in an HLG project, #322); `tools/proof/hdr_proof.py`'s HG, HGu, HGk and P15 measure a synthetic ISO gain-map HEIC from Apple's own encoder, so Apple's pre-ISO gain map, a real photo's headroom and look, and JPEG or AVIF gain maps are this check's.
- **Last run:**

**HDR-8 — AV1 and VP9 HDR exports**
- **Do:** 1. On a Mac with an M3 or later chip and an XDR display, in an HLG project (Document tab ▸ Dynamic Range ▸ HDR (HLG)) with an iPhone HLG clip of a face and a white text title over it, export **AV1 (MP4)** twice from File ▸ Export…: Dynamic Range HDR (HLG), then HDR10 (PQ); then **AV1 (WebM)** and **VP9 (WebM)** the same two ways. 2. Export the same project as **HEVC 10-bit (MP4)** at HDR (HLG). 3. Open the three MP4 files side by side in QuickTime Player, and the four WebM files in Chrome. 4. Open the AV1 and VP9 HDR10 files in a player that shows HDR10 metadata (for example MediaInfo).
- **Expect:** every AV1 and VP9 file plays, and their highlights glow above the interface's white as the `hevc_10bit` file's do, with the title at reference white and no shift in colour (a VP9 file's transfer is named only by its WebM colour information, so a player that ignores it shows the HLG or PQ file wrongly: report which); each AV1 and VP9 HDR10 file's metadata reads a mastering display of P3 D65 primaries at 0.005–1,000 cd/m², MaxCLL 1,000 and MaxFALL 0, HD-5's fixed values.
- **Source:** codec-export C2, C3 and C4 (spec §11 CX-14, CX-15, CX-16: the `av1` and `av1_webm` rows 10-bit with HLG, PQ and HDR10, and `vp9_webm` 10-bit Profile 2 with the same, #377); `tools/proof/av1_export_proof.py`'s H1–H5, `webm_export_proof.py`'s W8 and `vp9_export_proof.py`'s V8 and V9 read the tags, the metadata and the decoded code values through ffprobe and libdav1d on an M2 Max, which has no AV1 decoder, not how a player renders them.
- **Last run:**

**LIN-1 — Linear-light blending, on and off**
- **Do:** 1. In an SDR project put a cross dissolve between two saturated clips (a red-dominated one and a green-dominated one), a white text title fading in over video, a black shape at 50 % opacity dimming video, and a soft white shape with blend mode `add` (a glow) over video. 2. With the Document tab's Blending popup on Encoded, play each and pause on its middle; then set Blending to Linear light and look again; undo and redo the switch once. 3. Put a grade (Color and Light), a chroma key and a qualified adjustment clip on the video, and switch Blending again. 4. Set Dynamic Range to HDR (HLG) and repeat 2 and 3 on an XDR display. 5. Export `prores_422` with Blending on Linear light and open it in QuickTime Player beside the preview.
- **Expect:** with Linear light the dissolve has no dark dip at its middle (on Encoded it does), the title's and the shapes' soft edges are brighter, the 50 % black dim is far lighter, and the glow adds light; grades, the key and the adjustment clip's selection look the same in both settings; each switch is one undo step named Blending; the HLG project behaves the same way, its titles still at reference white; the export matches the preview.
- **Source:** the HDR road map's H-6 (spec §11 GR-18, HD-9, HD-16: `canvas.blending`, #276); `tools/proof/hdr_proof.py`'s LT–LU rows measure flat cards, ramps and a synthetic dissolve against GR-18's formulas, not how real footage looks blended.
- **Last run:**

## Screen recording

Launch Frame Job from the Finder or Dock unless the check says otherwise.
To take a permission away again: System Settings ▸ Privacy & Security, or
`tccutil reset ScreenCapture com.kgalligan.FrameJob` (and `Microphone`, and `Camera`).

**REC-1 — Record without Screen Recording permission opens Settings**
- **Do:** 1. With Frame Job's Screen Recording permission off, File ▸ New Recording…, press Record. 2. Answer or dismiss the system prompt. 3. Press Record again.
- **Expect:** if Frame Job has never asked on this Mac, the first press shows the system prompt, IN FRONT of the New Recording panel (not hidden behind it). Every later press opens System Settings ▸ Privacy & Security ▸ Screen & System Audio Recording, also in front of the panel, with Frame Job's row visible, and the panel's note says Settings is open at that pane. (Once Frame Job has asked, a `tccutil reset` does not bring the prompt back: the first press opens the pane, whose + adds Frame Job. That is accepted.)
- **Source:** spec §11 recording.md (Record asks once, then opens Settings).
- **Last run:**

**REC-2 — Microphone permission**
- **Do:** 1. Reset Frame Job's Microphone permission; choose a microphone in the panel; Record. 2. Deny it in Settings; Record again.
- **Expect:** first, the system microphone prompt naming Frame Job, in front of the panel, reading "Frame Job records the microphone you choose, into a file of its own. Nothing is sent anywhere."; once denied, Record opens System Settings ▸ Privacy & Security ▸ Microphone, in front of the panel.
- **Source:** spec §11 recording.md; #55 R1.
- **Last run:**

**REC-3 — Launched from a terminal**
- **Do:** Run Frame Job from Terminal (as in CLAUDE.md's "Verifying a build") with the terminal lacking Screen Recording; press Record twice.
- **Expect:** each press shows the system prompt (for the terminal); System Settings never opens.
- **Source:** spec §11 recording.md.
- **Last run:**

**REC-4 — Picking and recording a window or display**
- **Do:** 1. Launch Frame Job and open New Recording… straight away. 2. Choose window mode; pick a window in the system picker. 3. Record a display with Frame Job playing a timeline. 4. While another app is frontmost, change the panel's popups and switches.
- **Expect:** no freeze on first opening; the picker presents from the panel and the choice arrives; the countdown looks right; the panel is absent from the file from the start and Frame Job's playback does not appear in it; the panel's controls work with another app in front.
- **Source:** #55 R1.
- **Last run:**

**REC-5 — The menu bar indicator, pause and stop**
- **Do:** 1. During a recording, check the macOS recording indicator and Frame Job's own menu bar item. 2. From the item's menu: Pause, then Resume, then Stop. 3. Record again, Pause, press ⌘Q. 4. Stop from the system indicator. 5. Play the recording across the pause.
- **Expect:** the system indicator names Frame Job and stays up through a pause; paused shows a coral dot, a pause glyph and a frozen time; ⌘Q while paused opens the item's menu instead of quitting; Stop from either place lands the file; the panel returns only with a note; the recording has no visible cut, only the paused span missing.
- **Source:** #55 R1, R2.
- **Last run:**

**REC-6 — Show Clicks**
- **Do:** Record the main display with Show Clicks on and click a few times; again with it off.
- **Expect:** rings at each click in the first file; none in the second.
- **Source:** #55.
- **Last run:**

**REC-7 — The panel shown from the background leaves your typing alone**
- **Do:** 1. Launch Frame Job from Terminal as in CLAUDE.md's "Verifying a build" (a scratch socket; the block prints its folder, `<dir>`) and open a project. 2. In a second Terminal tab, in the repository, run `sleep 5 && python3 -c 'import sys; sys.path.insert(0, "tools/proof"); from mcp import MCP; MCP("<dir>/agent.sock").call("perform_menu_item", path=["File", "New Recording…"])'`, then within the five seconds click into a TextEdit document. 3. When the panel appears, type a few words and press Return without clicking anything. 4. Click the panel's Close. 5. Click Frame Job's project window and press ⌥⌘N.
- **Expect:** in step 3 the New Recording panel is in front of TextEdit, TextEdit keeps the focus, the words and the Return land in TextEdit, and no countdown starts. In step 4 the panel closes without bringing Frame Job's windows forward. In step 5 the panel comes up key, with Record as its default button.
- **Source:** #137; spec §11 recording.md (the recorder panel takes key only from an active Frame Job).
- **Last run:**

**REC-8 — File ▸ Pause Recording, and the item's one width**
- **Do:** 1. Start a recording from the panel. 2. Open the File menu: Pause Recording, then open it again: Resume Recording. 3. Watch Frame Job's menu bar item through the pause and resume, and past the first minute. 4. Repeat 2–3 with the menu bar in the light look and in the dark. 5. Stop. 6. Launch Frame Job from Terminal as in REC-7 (a scratch socket in `<dir>`, the terminal holding Screen Recording); in a second Terminal tab, in the repository, run `python3 -c 'import sys; sys.path.insert(0, "tools/proof"); from mcp import MCP; MCP("<dir>/agent.sock").call("record_screen", seconds=20)'`; while it records, choose File ▸ Pause Recording, then File ▸ Resume Recording, watching the menu bar item. 7. Run the `record_screen` line again; choose File ▸ Pause Recording, then File ▸ Stop Recording, and watch the item until it goes away.
- **Expect:** the File item reads Pause Recording while recording and Resume Recording while paused, and is greyed out with no recording; each choice pauses or resumes as the item's own menu does (coral dot and running time, then the pause glyph and a frozen time). The item keeps one width throughout — the neighbouring menu bar items do not shift as the time ticks or the mark changes — and the title is never clipped, in either look. In step 6 the `record_screen` recording's item flips at each click, not up to a second later. In step 7 the item keeps the pause glyph and its frozen time until it disappears; the coral dot never returns.
- **Source:** #98 (a, b); #181 (item 4, step 6); #193 (item 1, step 7); spec §11 recording.md (File ▸ Pause Recording).
- **Last run:**

**REC-9 — The microphone meter during the countdown**
- **Do:** 1. File ▸ New Recording…, choose a real microphone (not a virtual device), press Record, and speak through the 3-2-1; stop the recording that follows from the menu bar item. 2. Press Record again for a second countdown and press Cancel during it. 3. Set the microphone to Off and press Record; Cancel.
- **Expect:** in step 1 the panel's bar moves with your voice from the first second of the countdown, and rests at the room's floor when you are quiet. In step 2 the bar is empty the moment you cancel and stays empty. In step 3 the bar stays empty through the countdown. Both looks.
- **Source:** #98 (c).
- **Last run:**

**REC-10 — A voice-over: your voice, the panel up, pause and resume across files**
- **Do:** 1. With no project open (the welcome window up), File ▸ New Recording…, choose Source ▸ Microphone Only and a real microphone (not a virtual device), Record Into New Project, and press Record. 2. Through the countdown and the recording, speak and watch the panel. 3. Press the panel's Pause, wait, then Resume and speak again. 4. Press Close; press the welcome window's New Recording… button. Press Close again, then ⌘Q. 5. Choose File ▸ Stop Recording (⌥⌘N). 6. In the project that opened, put the playhead a few seconds in; New Recording…, Microphone Only, Record Into that project, Record, speak, and stop from the menu bar item's Stop Recording. Then Edit ▸ Undo. 7. Choose Microphone Only with the microphone set to Off and press Record.
- **Expect:** with Microphone Only chosen, System Audio, Show Clicks and Size grey out and keep their values; Rate stays live; no Screen Recording prompt or System Settings pane appears. In step 2 the panel stays up the whole time: its rows are locked, the meter moves with your voice, the footnote shows the coral dot and the running time, and Record reads Stop with Pause beside it. In step 3 the button reads Resume while paused (the pause glyph and a frozen time in the footnote) and Pause again after. In step 4 Close takes the panel away and the recording carries on under the menu bar item; the welcome button shows the panel again, and ⌘Q shows it again instead of quitting. In step 5 the recording stops and opens as a new project: two `Voice-over <date> at <time>.m4a` files in `~/Movies/Frame Job Recordings/`, touching from 0 on its one track — your voice in both, the paused stretch missing. In step 6 the voice-over lands on a new back track named Microphone, starting at the playhead; Undo removes the clip and the track in one step and leaves the file. In step 7 nothing starts and the note asks you to choose a microphone. Both looks.
- **Source:** #99; spec §11 recording.md ("A voice-over is a recording with no picture").
- **Last run:**

**REC-11 — Include Frame Job windows**
- **Do:** 1. Open a project, File ▸ New Recording…, leave Include Frame Job windows off, and record the display showing the editor for 5 s. 2. Tick Include Frame Job windows and record again. 3. Choose Window… in Source with the box off, then with it on. 4. Quit, relaunch, and reopen the panel.
- **Expect:** the first file holds no Frame Job window. The second shows the editor from its first frame. The New Recording panel is in neither. The picker offers no Frame Job window with the box off; with it on, it offers the editor but not the panel. The box keeps its setting.
- **Source:** spec §11 recording.md (Include Frame Job windows).
- **Last run:**

**REC-12 — A camera recording's voice lined up with its picture (a clap)**
- **Do:** 1. Launch Frame Job from Terminal as in REC-7 (a scratch socket in `<dir>`, the terminal holding Camera and Microphone), with the camera facing you. 2. In a second Terminal tab, in the repository, run `python3 -c 'import sys; sys.path.insert(0, "tools/proof"); from mcp import MCP; MCP("<dir>/agent.sock").call("record_screen", seconds=6, source="camera", microphone=True)'` and, about two seconds in, clap once in front of the camera. 3. In the project that opens, play the clap and step through it a frame at a time (← / →).
- **Expect:** the movie is `Camera Recording <date> at <time>.mov` with its ` (Microphone).m4a` beside it, landed as a picture clip with the voice on a back track named Microphone. The frame where your hands meet and the clap's sound line up: the sound is no more than a frame or two early or late, and the playback sounds in sync.
- **Source:** spec §11 CAM-3 (the microphone's offset), CAM-4.
- **Last run:**

**REC-13 — The Camera prompt from the app itself**
- **Do:** 1. Run `tccutil reset Camera com.kgalligan.FrameJob`, then open the Release app with `open -a "Frame Job"` (not from a terminal). 2. File ▸ New Recording…, choose Source ▸ Camera, and press Record. 3. Deny the prompt. 4. Press Record again. 5. Turn the camera on for Frame Job in System Settings, relaunch with `open -a`, and press Record with Source ▸ Camera.
- **Expect:** in step 2 the system's camera prompt names Frame Job and comes up IN FRONT of the New Recording panel, not behind it. In step 3 the panel stays idle with the camera refusal in its note: no Microphone prompt and no countdown follow. In step 4 System Settings opens at Privacy & Security ▸ Camera, in front of the panel, and the note says it is open at that pane. In step 5 (allowing) the countdown starts. No Screen Recording prompt or pane appears at any step.
- **Source:** spec §11 CAM-5 (the press, the prompt's answer re-read), moved here from CR1b: the tool never asks.
- **Last run:**

**REC-14 — A camera recording from the panel**
- **Do:** 1. With a project open, File ▸ New Recording…, choose Source ▸ Camera, the camera facing you, and a real microphone (not a virtual device). 2. Watch the camera's light while the panel shows Camera; press Record and watch it through the 3-2-1; press Cancel. 3. Press Record again and let it start. 4. Speak and hold a page of text up to the camera; press the panel's Pause, wait, then Resume. 5. Press Stop. 6. Play the recording in the project.
- **Expect:** in step 1 System Audio, Show Clicks, Size, Include Frame Job windows and Rate grey out with their values kept, the Camera popup is live, and the note under Size names the camera's format (for example `1760×1328 at 30 fps — the camera's best format`). In step 2 the camera's light is on while the panel shows Camera, stays on through the countdown, and is on again after Cancel, a brief blink allowed (the panel still shows Camera). In step 3 the recording starts at the countdown's end with no pause or stall. Through step 4 the panel stays up: its rows locked, the meter moving with your voice, the footnote showing the coral dot and the time (the pause glyph and a frozen time while paused), Record reading Stop with Pause / Resume beside it. In step 6 the held-up text reads as it did to the camera (not mirrored), your voice is in it, and it lands as REC-12's does: the picture at the playhead, the voice on a back track named Microphone, in sync, two stretches end to end with the paused span missing.
- **Source:** spec §11 CAM-5 (the row, the warm-up in the countdown, the panel kept up), CAM-7 (5) (the camera running while the panel shows Camera).
- **Last run:**

**REC-15 — The camera's preview in the panel**
- **Do:** 1. File ▸ New Recording…, choose Source ▸ Camera with the camera facing you; hold up a page of text and raise your right hand. 2. Choose another Format, then Best again. 3. Choose a display in Source, then Camera again. 4. Close the panel, then File ▸ New Recording… again. 5. With Camera chosen, press Record and let it record a few seconds; press Stop.
- **Expect:** in step 1 a live picture appears under Format, upright, NOT mirrored (the text reads as written; your raised right hand is on the picture's left, as a camera facing you sees it), fitted inside the well with no part cropped, and the camera's light is on. In step 2 the picture changes to the chosen format's shape and back. In step 3 the preview row goes away and the light goes off with a display chosen, and both come back with Camera. In step 4 the light goes off when the panel closes and comes back when it shows Camera again. In step 5 the picture carries on live through the countdown and the recording without a blink, and after the landing it is live again.
- **Source:** spec §11 CAM-7 (1)–(5).
- **Last run:**

**REC-16 — An iPhone as a Continuity Camera**
- **Do:** 1. With an iPhone set up for Continuity Camera nearby (locked, on a stand, facing you), File ▸ New Recording…, choose Source ▸ Camera, and open the Camera popup. 2. Choose the iPhone's row. 3. Press Record, record a few seconds, press Stop.
- **Expect:** in step 1 the iPhone is listed as "<its name> (Continuity Camera)". In step 2 the preview shows the iPhone's picture, live, not mirrored. In step 3 it records and lands as REC-14's does, the movie at the iPhone's format.
- **Source:** spec §11 CAM-6 (5), CAM-7.
- **Last run:**

**REC-17 — A camera plugged in and taken away while the panel is up**
- **Do:** 1. With the panel up on Source ▸ Camera, plug in a USB camera or wake an iPhone for Continuity Camera. 2. Choose it and one of its non-Best formats, then unplug it or move the iPhone away. 3. Plug it in again.
- **Expect:** in step 1 the camera appears in the Camera popup within a few seconds, and its microphone, if it has one, appears in the Microphone popup. When it is unplugged, its row goes and the popup falls back to the default camera, with the preview following; the fallback camera shows the step-2 format if it lists it, else Best. When it is plugged in again, it is selected again with the format chosen in step 2.
- **Source:** spec §11 CAM-8.
- **Last run:**

**REC-18 — A camera beside the screen from the panel (a talking head lined up)**
- **Do:** 1. With a project open, File ▸ New Recording…, choose a display in Source, tick Record the camera too, the camera facing you, and a real microphone (not a virtual device). 2. Watch the panel and the camera's light; untick the box, then tick it again. 3. Press Record; through the 3-2-1 grant Screen Recording, Camera and Microphone if asked. 4. With a clock showing seconds (or a video playing) on the recorded display, clap once in front of the camera and say "now" as you clap. 5. Stop from the menu bar item; play the recording in the project, stepping through the clap a frame at a time (← / →). 6. Quit, relaunch, and reopen the panel.
- **Expect:** in step 1 the box sits under Include Frame Job windows; ticked, the Camera and Format popups go live, the preview appears under Format with the camera's live picture (not mirrored), System Audio, Show Clicks, Size, Include Frame Job windows and Rate stay live, and the note under Size still describes the display. In step 2 the preview row and the camera's light go away with the box unticked and come back with it ticked. In step 3 any prompt comes in the order Screen Recording, Camera, Microphone, in front of the panel; the panel leaves the screen when the recording starts and the menu bar item is its chrome. In step 5 the screen lands on its track, the camera on a new front track named Camera in the bottom-right corner, inside the safe-area guide, and the voice on a back track named Microphone; the frame where your hands meet, the clap's sound, and the clock on the screen line up to within a frame or two. In step 6 the box is still ticked.
- **Source:** spec §11 CAM-11 (the box, its key, the press), CAM-9 and CAM-10 (the camera's placement and offset).
- **Last run:**

**REC-19 — A voice-over on the RØDE lands enhanced and sounds right**
- **Do:** 1. With a project open, File ▸ New Recording…, choose Source ▸ Microphone Only and the RØDE USB microphone, and tick Enhance the microphone when it lands (it sits under Microphone). 2. Press Record and speak for about 30 seconds as you would for a video, with a few pauses; press Stop. 3. Watch the project; then play the clip. 4. Choose Edit ▸ Undo once, play it again, then Edit ▸ Redo. 5. Choose Microphone Off in the panel, then a microphone again; close the panel, quit, relaunch and reopen it.
- **Expect:** in step 3 the recording lands at once, as without the box, and a few seconds later the Measuring Sound sheet comes up on the project's window and goes; the clip's Sound tab then shows Rumble Cut, isolation or noise reduction, a gate, a compressor and the limiter set, and Edit ▸ Undo reads Undo Enhance Voice. The voice is clear, steady and at a comfortable level, with quiet but natural pauses and no clipped word starts (SE-38's ear test). In step 4 the undo leaves the recording on the timeline as it was recorded, and the next undo would read Undo Add Recording. In step 5 the box greys with Off, keeping its tick, and comes back live with a microphone; after the relaunch it is still ticked.
- **Answer:** does a real voice-over land enhanced and sound right, with the processing one undo away from the recording?
- **Source:** road map "audio" AP6 part 3 (spec §11 AU-68, AU-69); `tools/proof/audio_ap6c_proof.py` drives both doors with `land_recording` over fixture files and `audio_ap6c_probe.py` the box, not a live recording or how it sounds.
- **Last run:**

**REC-20 — ⌥⌘N while the panel reads Starting… stops the recording**
- **Do:** 1. File ▸ New Recording…, choose a display in Source, and press Record. 2. As the countdown ends and the Record button reads **Starting…**, open the File menu and look at the item under New Project (a slow first start, such as the first recording after a launch, gives the most time); then press ⌥⌘N. 3. Do it again, pressing ⌥⌘N a moment later, just as the panel leaves the screen.
- **Expect:** in step 2 the item reads **Stop Recording**, never New Recording…. If the press came before the recording began, the panel stays up, back at Record, with the note "Stopped before the recording began; nothing was recorded." and nothing lands. In step 3 the recording ends as soon as it has begun and what it captured lands as usual.
- **Source:** spec §11 #478; `tools/proof/docs_bugs_a4_proof.py` N1–N5 reach the title and the stop through `docs_bugs_a4_probe.swift` with the phase written by hand, not a real start or a real key.
- **Last run:**

**JOB-20 — A real recording's clicks are all in its cursor file**
- **Do:** 1. File ▸ New Recording…, choose a display, and press Record. 2. Click exactly ten times, counting them, in another app's window (a TextEdit document, say), with a pause in the middle: press Pause from the menu-bar item after the fifth click, wait, Resume, and click five more times; scroll a little in each stretch. 3. Stop. 4. In Terminal, for each `.fjcursor` file beside the two movies in `~/Movies/Frame Job Recordings/`, run `python3 -c "import json,sys; c=json.load(open(sys.argv[1]))['clicks']; print(sum(c['down']), len(c['t']))" <file>`.
- **Expect:** two `.fjcursor` files, each named after its movie. The first number for the two files adds up to 10 (five each), and each file's second number is twice its first (a down and an up per click). Neither the recording's note nor the panel says anything about the cursor.
- **Source:** road map "creator-jobs" CU1b1 (spec §11 CU-11, CU-18); `tools/proof/cursor_proof.py` K5 posts clicks only where the terminal may post input, which an agent's terminal cannot.
- **Last run:**

**JOB-21 — The drawn cursor on a real Separate recording looks like the system's own**
- **When:** once, and again when the cursor's drawing changes. It needs a 1× display (an external non-Retina one) and a Retina display; with only one kind, do that one and say so.
- **Do:** 1. File ▸ New Recording…, choose the Retina display, leave **Cursor** at **Separate**, and press Record. 2. Move the pointer over a few apps, hover a link and a text field, click a few times; Stop. 3. Do the same on the 1× display. 4. Play each landed clip at full Preview Quality, and step frame by frame through a few moves. 5. Export one (any video row) and play the file.
- **Expect:** the movie itself never shows a pointer (check with the clip's Cursor section's **Show cursor** off); with Show cursor on, the drawn pointer sits where the real one was, at the size and crispness of macOS's own pointer at each scale, over every frame, with no lag behind the picture; the export looks like the preview.
- **Answer:** does the drawn pointer pass for the system's own at 1× and on Retina? Name anything that looked wrong: its size, its edges, a lag, a frame where it jumped.
- **Source:** road map "creator-jobs" CU3c (spec §11 CU-31, CU-36); `tools/proof/cursor_proof.py` B1 and B4 measure a grey window and a red square under the terminal's grant, not how a real pointer looks.
- **Last run:**

**JOB-22 — Smoothing and idle hide look natural on a real recording**
- **When:** once CU3c lands; it needs a recording made with the cursor Separate (not In the picture).
- **Do:** 1. File ▸ New Recording…, choose a display with the cursor Separate, and press Record. 2. Move the pointer about, pause still for a few seconds, move again, and click a few times; Stop. 3. Select the screen clip, open the Clip tab's Picture sub-tab and the Cursor section. 4. Pick Smoothing Off, Light, Medium and Strong in turn, playing the stretch around a click and a quick move after each. 5. Pick Hide when idle 2 s and play across the pause. 6. Press Polish and play again. 7. Pick Style Arrow, then Size 100 % and 300 %, and play.
- **Expect:** at every smoothing the pointer lands exactly on each click as the click happens, with no lag behind the hand and no overshoot past a click; Strong looks calm, not floaty. With Hide when idle 2 s the pointer fades out about 2 s into the pause and is back just before it moves again, never popping in late. Polish sets Smoothing Medium and Hide when idle 3 s. The arrow is crisp, with clean black and white edges, at 100 % and at 300 %.
- **Source:** road map "creator-jobs" CU4 (spec §11 CU-40…CU-42); `tools/proof/cursor_layer_proof.py` S2–S4 measure a fixture's bounds, hiding and click positions, not how a real recording looks in motion.
- **Last run:**

**JOB-23 — Input Monitoring is asked from the Finder, then its pane opens**
- **When:** once, and again after each macOS major update. It needs Frame Job NOT yet in System Settings ▸ Privacy & Security ▸ Input Monitoring (`tccutil reset ListenEvent com.kgalligan.FrameJob` in Terminal removes it).
- **Do:** 1. Quit every Frame Job, then open Frame Job from the Finder or the Dock (not from a terminal). 2. File ▸ New Recording…, choose a display, tick Record shortcuts and press Record. 3. Read the panel's note and look at what System Settings shows. 4. Press Record again without changing anything. 5. In System Settings, turn Frame Job on in Input Monitoring (add it with + from /Applications if it is not listed). 6. Without relaunching, press Record again and let the countdown run; stop after a few seconds.
- **Expect:** in step 3 no system prompt may appear; System Settings opens at Input Monitoring, and the note reads "Input Monitoring is not granted to Frame Job. Turn it on in System Settings ▸ Privacy & Security ▸ Input Monitoring. If Frame Job is not in its list, add it with +. System Settings is open at that pane." In step 4 the pane opens again with the same note. In step 6 the countdown runs and the recording starts with the keyboard mark ⌨︎ in the menu-bar item.
- **Answer:** did any prompt appear in step 2; was Frame Job listed in the pane before you added it; and did step 6 record without a relaunch?
- **Source:** road map "creator-jobs" CU6 (spec §11 CU-3, CU-62); `tools/proof/cursor_keys_probe.py` Y8 drives the press under a spy and never asks; an agent's process cannot be launched from the Finder or see a prompt.
- **Last run:**

**JOB-24 — A real session records shortcuts and never what is typed**
- **When:** once JOB-23 has granted Input Monitoring to Frame Job.
- **Do:** 1. Open Frame Job from the Finder, File ▸ New Recording…, choose a display, tick Record shortcuts and press Record. 2. Look at the menu-bar item and open its menu, then close it. 3. In a TextEdit document press ⌘B, ⌘Z, ⌥← and ⌘⇧4 (press Esc to cancel the screenshot), and type a short sentence. 4. In Safari, sign in to any site's login form with a made-up password typed into its password field. 5. In Terminal (Terminal ▸ Secure Keyboard Entry OFF) run `sudo -k; sudo true` and type a made-up password at the prompt, then press Ctrl-C. 6. Stop. 7. In Terminal, run `python3 -c "import json,sys; k=json.load(open(sys.argv[1]))['keys']; print(k['shortcut']['keys']); print(len(k['typed']['t']), sorted(k['typed']))" <the recording's .fjcursor>`.
- **Expect:** in step 2 the item shows ● ⌨︎ and the time, and its menu's first row is a greyed "Recording keyboard shortcuts" above a separator. Step 7 prints the shortcuts of step 3 spelled, in order (`cmd+b`, `cmd+z`, `opt+left`, `cmd+shift+4`, and any other you pressed), then a number and `['t']`: the typed marks hold times only. The number covers step 3's sentence and step 5's password, and nothing of step 4's password (the field holds secure input). Nothing in the file or the project names a typed character.
- **Answer:** was the keyboard mark noticeable, were the shortcuts right, and did the password field leave no marks?
- **Source:** road map "creator-jobs" CU6 (spec §11 CU-60, CU-61); `tools/proof/cursor_keys_proof.py` Y3 and Y4 post keys in-process only where the terminal holds Screen Recording, Input Monitoring and post access, which an agent's terminal does not, and cannot see the menu bar.
- **Last run:**

**JOB-25 — Auto Zoom on a real tutorial puts the zooms where a person would**
- **When:** once a real narrated screen tutorial with its cursor file exists (sample S-ST2), and again when Auto Zoom's figures change. The verdict is carried into CU12's trial.
- **Do:** 1. Import the tutorial into a project (its `.fjcursor` beside it attaches), put it on the timeline and select it. 2. Clip ▸ Auto Zoom…, leave every control at its default and press Zoom. 3. Play the whole clip. 4. Undo, then try once more with Zoom 1.5× and once with Stay 4 s.
- **Expect:** the picture zooms in just before each click, holds while you keep working in one place, pans when you move to another part of the screen, and zooms back out after you stop; nothing zooms past the edge of the recording; every zoom is an ordinary action on the clip's action lane.
- **Answer:** at the defaults, were the zooms where you would have put them? Name any that came too early, too late, too tight, too often or not at all, and say which of 1.5× and Stay 4 s read better.
- **Source:** road map "creator-jobs" CU7 (spec §11 CU-70, CU-77); `tools/proof/cu7_proof.py` measures the plan against hand-worked fixtures, but whether a zoom is where a person would put it is a viewer's judgement.
- **Last run:**

**JOB-26 — Motion blur reads as motion, not as smear**
- **When:** once, and again when the blur's drawing changes.
- **Do:** 1. On a screen recording with its cursor file (S-ST2 when it exists; any recording made by Frame Job), select the clip and choose **Clip ▸ Auto Zoom…**, leave **Motion blur** on and press **Zoom**. 2. Play the clip through several zooms and pans at full Preview Quality, then step frame by frame (← →) through one zoom-in and one fast pointer move. 3. Set the Transform section's **Motion Blur** to 100 %, then to 0 %, and play the same stretch each time. 4. Export the clip (any video row) and play the file.
- **Expect:** at 50 % the zooms and the pointer's fast moves look smooth, like a camera's motion blur, and a still frame of one shows a soft streak along the move rather than a doubled or ghosted picture; the picture is sharp wherever nothing moves, and the click ripples stay crisp; 100 % is visibly longer streaks, 0 % none; the export looks like the preview.
- **Answer:** does 50 % read as motion and not as smear, would you keep it on by default, and did any frame show steps or ghosts instead of a streak?
- **Source:** road map creator-jobs CU11b, spec §11 CU-117…CU-119 (`cu11_proof.py` MB1–MB6 score the drawing against the mean of sharp renders, never how the blur looks).
- **Last run:**

**JOB-27 — A real window recording keeps its cursor on the pointer while the window moves**
- **When:** once; settled at CU0d, so once is enough. This is where the real recorder's picker path is checked, since CU-S2's picked rows were waived on 2026-11-03.
- **Do:** 1. Open a real app window (a Safari or TextEdit window). 2. File ▸ New Recording…, Source ▸ **Window…**, and pick that window in the picker; leave **Cursor** at **Separate**, its default. 3. Press Record. Work in the window for a while: click, type, then drag the window to another place and resize it from a corner, and work in it again; Stop. 4. Play the landed clip and step through the drag and the resize.
- **Expect:** the picker offers the window and its Share button; the movie has no pointer of its own; the drawn pointer stays on the real pointer's spot in the window throughout, including during and after the drag and the resize, and lands on each click as it happens.
- **Answer:** did the picker offer the window; did the drawn pointer stay on the pointer through the drag and the resize, and how far off or how late was it anywhere?
- **Source:** road map "creator-jobs" CU3c (S-ST4, spec §11 CU-36 (b)); CU-S2's window rows passed under E1 on 2026-11-04 (CU0d) and its picked rows were waived as not performable, so no script reaches a real picked window.
- **Last run:**

**JOB-28 — With two displays, a recording of one shows no cursor while the pointer is on the other**
- **When:** once; skipped with one display.
- **Do:** 1. With a second display connected, File ▸ New Recording…, choose the first display with **Cursor** **Separate**, and press Record. 2. Move the pointer around on the first display, then over to the second for a few seconds, clicking there, then back; Stop. 3. Play the landed clip.
- **Expect:** while the pointer is on the second display, the clip shows no pointer and no click ripple anywhere; it reappears at the edge where the pointer comes back.
- **Answer:** did the pointer disappear cleanly while it was on the other display, and come back at the right place?
- **Source:** road map "creator-jobs" CU3c (S-ST5); no proof drives two displays.
- **Last run:**

**JOB-29 — The cursor spikes at the machine (CU-S1…CU-S3)**
- **When:** once at CU0b, before CU1b and CU6, and again after each macOS major update, since `NSCursor.currentSystem` may start answering nil; and, after CU0c, `--only s2 --person` for the picked rows.
- **Do:** 1. Unlock the Mac, close or hide other windows, and leave the terminal holding Screen Recording. Then run `python3 tools/proof/cursor_spike/cursor_spike.py --only s1,s2,s3`. It takes a few minutes: it warps the pointer, shows full-screen grey windows, and opens a small text window. Keep your hands off the mouse and keyboard. 2. Run `python3 tools/proof/cursor_spike/cursor_spike.py --only s1,s2 --person` and follow each prompt on the terminal:
  - move the mouse in circles;
  - hold the pointer over TextEdit's text, a Safari link and a window's resize edge;
  - type in TextEdit and move the mouse as TYPE and MOVE are printed;
  - click, drag, scroll and type into the two small windows. Do this three times: with no grant, then with Input Monitoring only, then with Accessibility only. Each time, give the grant to "Cursor Spike" in System Settings ▸ Privacy & Security.
  - For each of the two grant calls, say whether a prompt appeared and whether Cursor Spike is listed in Input Monitoring, turn it on, and type until told to stop;
  - when the window picker appears, pick the window "Cursor Spike S2" of the app "Cursor Spike", once per configuration (In the picture, then Separate). The grey window is drawn by the scratch bundle "Cursor Spike", not by the terminal's probe that presents the picker (CU0c), so the picker offers its Share button. **Waived 2026-11-03** by the owner as not performable (the picker never offered its Share button for the instrument's window): press Cancel in the picker; window mapping is settled from the automatic window rows (CU-6), and JOB-27 checks the real picker path.
- **Expect:** both commands exit 0 and print one `VERDICT` line per spike, and the `host:` line reads `console locked False`. Step 2 runs `tccutil reset ListenEvent com.kgalligan.FrameJob.cursorspike` before each grant pair, and on no other id. Any field still `owed` names a row that was skipped, with its reason, in `tools/proof/work/cursor_spike/cu-sN/results.json`.
- **Answer:** the VERDICT lines and each `rule_sha256`, copied into the road map's CU0b record (a STOP verdict is put to you with its rule's recommendation before CU1a); and whether A11 answered `grant_api`, `relaunch` and `listed`, which settles CU-3's pair.
- **Source:** road map "creator-jobs" CU0b and CU0c (spec §11 CU-6); `tools/proof/cursor_spike/README.md`. An agent's run cannot post input, hold Input Monitoring or Accessibility, use a person's hand, or see the screen while the console is locked.
- **Last run:**

## Assistant

Needs your own Anthropic API key (Setup 3).

**AS-1 — A real conversation**
- **When:** with the Assistant section before a release, and again whenever the assistant helper or its pin of Slaude changes. Owed now: the Swift helper replaced the Bun helper on 2026-11-12 (road map "swift-helper", spec §11 SA-1), and this check has not yet been run on it.
- **Do:** Open a project with a few clips; View ▸ Assistant (⌃⌘A); ask for a marker, a split at the playhead, a caption's text change and a move inside a nest.
- **Expect:** the reply streams; each tool call shows one line; each edit is its own step in Edit ▸ Undo.
- **Source:** #159; road map "swift-helper" SA5 (spec §11 SA-1).
- **Last run:**

**AS-2 — Allow, Deny and Stop**
- **Do:** 1. Ask it to export; press Return; Deny. 2. Ask again; Allow. 3. Ask over an existing file. 4. Send something long and press Stop; ask for an export and press Stop while the question is up. 5. Ask for an export of a long project, Allow, and press Stop while it writes.
- **Expect:** the row names the file ("export writes …", or "export REPLACES …"); Return does not answer, only a click does; Deny writes nothing and the model carries on; Allow writes the file; Send reads Stop while working, and Stop with a question pending writes nothing; Stop during the allowed export leaves no file at the path and the transcript's tool line reads `failed: The export was cancelled.`.
- **Source:** #159; step 5 issue batch B15 (#149), spec §11 AI-16.
- **Last run:**

**AS-3 — How the tab reads**
- **Do:** Before saving a key, open the tab; then with a key, after a conversation, in light and dark.
- **Expect:** the no-key pointer to Settings; the context meter, Clear, the transcript's wrapping and the composer all read at a glance.
- **Source:** #159.
- **Last run:**

**AS-4 — What a turn cost**
- **When:** with the Assistant section before a release, and again whenever the assistant helper or its pin of Slaude changes. Owed now: the Swift helper replaced the Bun helper on 2026-11-12 (road map "swift-helper", spec §11 SA-1), and this check has not yet been run on it.
- **Do:** 1. Quit Frame Job and delete `~/Library/Application Support/Frame Job/anthropic-prices.json`. 2. Relaunch; send two messages. 3. Clear; send one more. 4. Open `~/Library/Application Support/Frame Job/spend.jsonl`.
- **Expect:** each turn ends with `Cost: $… · Frame Job's estimate at LiteLLM prices (…)`, the three reading `(bundled table of …)`, then `(fetched <today>)`, then `(cached <today>)`; the ledger has one line per response, with no key and no message text; the month's total is near the Anthropic Console's for the same calls.
- **Source:** road map 13 P2; spec §11 P-4, P-5; road map "swift-helper" SA5 (spec §11 SA-1).
- **Last run:**

**AS-5 — What a conversation and the month cost**
- **When:** with the Assistant section before a release, and again whenever the assistant helper or its pin of Slaude changes. Owed now: the Swift helper replaced the Bun helper on 2026-11-12 (road map "swift-helper", spec §11 SA-1), and this check has not yet been run on it.
- **Do:** With your real key, open Frame Job ▸ Settings… and keep it beside the window; View ▸ Assistant (⌃⌘A). 1. Read the tab's Spend row. 2. Send two messages. 3. Clear; send one more.
- **Expect:** the Spend row starts at "Nothing yet"; after the messages it equals the sum of those turns' `Cost:` lines ("$… · Frame Job's estimate"); Clear puts it back to "Nothing yet" and the next turn starts a new sum. Settings' month line ("<Month> <year> (UTC): $… over N responses.") grows with each response while it is open, without flickering to "Reading the spend ledger…", and is near the Anthropic Console's total for the same UTC days.
- **Source:** road map 13 P4; spec §11 P-4, P-7; road map "swift-helper" SA5 (spec §11 SA-1).
- **Last run:**

**AS-6 — A reply cut short**
- **When:** with the Assistant section before a release, and again whenever the assistant helper or its pin of Slaude changes. Owed now: the Swift helper replaced the Bun helper on 2026-11-12 (road map "swift-helper", spec §11 SA-1), and this check has not yet been run on it.
- **Do:** With your real key, ask for something long (a paragraph about each clip) and press Stop while the reply streams. Open `~/Library/Application Support/Frame Job/spend.jsonl`, then the Anthropic Console's usage for the same minutes. Then, with Compact off in Settings, keep a conversation going until the Context meter reads full.
- **Expect:** the turn ends with `Cost: at least $… (a response was cut short) · Frame Job's estimate at LiteLLM prices (…)`; the ledger's last line carries `"partial": true`; the Console's charge for that request is at least that figure, and expect it above: the streamed output is not counted (spec §11 P-8). A reply that reaches the end of the window stops where it got to, and the red line "The reply was cut off because the conversation filled the model's context window." follows it.
- **Source:** issue batch B15 (#162); spec §11 P-8; #484; road map "swift-helper" SA5 (spec §11 SA-1).
- **Last run:**

**AS-7 — Selecting the conversation, and a message of several lines**
- **Do:** In light, then dark, after a turn with a tool call: 1. Drag from inside a reply down into the next person line and a tool line; ⌘C; paste into TextEdit. 2. In the composer type a line, ⇧Return, another, ⌥Return, a third, and keep adding lines past five. 3. Press Return. 4. With an input method that composes (Japanese, say), start a word so it is underlined and press Return. 5. Send something long and, while it is working, type in the composer and press Return.
- **Expect:** 1. the drag selects across entries, and the paste is plain text (no fonts or colours), each entry starting on its own line. 2. each modified Return starts a new line; the field grows a line at a time up to five, then holds its height and scrolls. 3. the whole message is sent, lines intact, and the field is one line again. 4. Return commits the word and sends nothing. 5. Return beeps and the text stays.
- **Source:** issue batch B18 (#153, #154); spec §11 AI-17 and K-2.
- **Last run:**

**AS-8 — The tab at its narrowest**
- **Do:** With a real key, after a turn: 1. Drag the inspector to its narrowest and back, watching the Context figures, and hover them. 2. In a short conversation, click below the last entry, then drag from there up into it. 3. Type a message that wraps to two lines at the narrowest width, and drag the inspector slowly wider and narrower. 4. Empty the composer at the narrowest width.
- **Expect:** 1. The figures are full when there is room, and shorter ("N / L · P%", then "P%") as the inspector narrows. They are never cut off with "…", and the tooltip reads the full figure. 2. The click clears the selection, and the drag selects up from the end. 3. The field follows the width, two lines while the message wraps and one line when it does not, with no jump or flicker. 4. The placeholder sits on one line.
- **Source:** #182 (items 1, 2 and 4; step 3 watches item 3, an accepted limit since B47, where a refit from `AssistantView.layout()` lagged a pass as B37's had), issue batches B37 and B47.
- **Last run:**

**AS-9 — A question while another tab shows**
- **Do:** With a real key, light then dark: View ▸ Assistant; ask for an export; while the question is up click Clip, Media, Document, then Assistant and Deny; repeat and press Stop; repeat and Allow; with a question up drag the inspector to its narrowest.
- **Expect:** a small accent dot right of "Assistant" in the strip while the question waits, or raised at its top-right corner when the tab is too narrow, never touching the word, on every tab; a click on the tab only shows it; the dot goes at Deny, Stop and Allow; Return in the composer answers nothing.
- **Source:** issue batch B47 (#152); spec §11 AI-19 (amended by TX-20).
- **Last run:**

**AS-10 — False starts with a real key**
- **Do:** With a real recording that holds a false start, ask the assistant to take out the false starts.
- **Expect:** it names the words before cutting, cuts only those, and one ⌘Z undoes the cuts it made together (it sends them as one `ripple_delete_ranges`, one undo step).
- **Source:** #92 (spec §11 TR-5, TR-11).
- **Last run:**

**AS-11 — The assistant looks at a deep frame**
- **Do:** With a real key, in a 1920 × 1080 project of camera footage (a 10-bit iPhone clip, or an 8-bit one with a title over it), ask the assistant to look at the frame at the playhead without making it smaller and say what it shows.
- **Expect:** its tool line shows `render_frame` done, and it describes the picture, with no error from the API about the image's size.
- **Source:** #604 (spec §11 PR-22); `raster_dither_proof.py` BK1 measures the image's size against the API's limit, not what the API does with it.
- **Last run:**

**AS-12 — The assistant looks at a 4K frame**
- **Do:** With a real key, in a 3840 × 2160 project of camera footage (or 8-bit footage with a title over it), ask the assistant to look at the frame at the playhead without making it smaller (no `max_width`) and say what it shows. Then send it one more message, without pressing Clear.
- **Expect:** its tool line shows `render_frame`; the tool's text has no sentence about scaling the image, and the file it names is 3840 × 2160. Then either it describes the picture from that image, or the tab shows `failed: The image is too large to send: …` (the image's base64 over 10 MB, so the assistant was given that sentence in place of the image), and the assistant calls `render_frame` again with a smaller `max_width` and then describes the picture. Note which, and the frame's footage, since no real 4K camera frame has been measured. Either way the next message is answered, with no API error about the image's size and no Clear needed.
- **Source:** #618 (spec §11 PR-25, superseding #610's PR-23); #619 (spec §11 SA-14); `raster_dither_proof.py` BKk, BKp and BKj measure the unscaled image against the API's limits, not what the API does with it; `agent_helper_drive.py`'s `image-too-large` case holds the helper's sentence in place of an image past the limit on the stand-in, not what a model does with it.
- **Last run:**

## Agent connections

Whether an MCP client refetches its tool list when a stdio server says it
changed (road map 14's MC1, question 3). The fixture is the spike's stub
server, which has two tools only after it sends
`notifications/tools/list_changed`. Run
`python3 tools/proof/mc1_spike/mc1_spike.py --only q3` once first: it writes
`tools/proof/work/mc1_spike/q3/ac-mcp.json`, a scratch configuration naming
the stub with `--mode during-call`, whose log is
`tools/proof/work/mc1_spike/q3/ac-stub.jsonl`. Each run is your own spend
on your own account, never the spike's.

**AC-1 — Claude Code refetches after `list_changed`**
- **Do:** 1. Delete `ac-stub.jsonl` if it is there. 2. In a terminal, `claude --mcp-config tools/proof/work/mc1_spike/q3/ac-mcp.json --strict-mcp-config`. 3. Ask it to call the `probe_wait` tool of the `mc1-stub` server, and when that answers, to call `probe_new`. 4. Quit, and read `ac-stub.jsonl`.
- **Expect:** among the log's lines (it also holds `notifications/initialized` and any other calls the client makes), in this order: `initialize`, `tools/list`, the `tools/call` of `probe_wait`, the `"dir": "out"` notification, then a second `tools/list`; then a `tools/call` of `probe_new`. The log holds only what the stub received and the notifications it sent, never its answers, so that `probe_new` answered `probe_new answered` is seen in the client.
- **Answer:** did a second `tools/list` follow the notification, and was `probe_new` callable in the same session?
- **Source:** road map 14 MC1 (q3, rows T1–T3 and D1).
- **Last run:**

**AC-2 — Claude Desktop refetches after `list_changed`**
- **Do:** 1. Delete `ac-stub.jsonl` if it is there. 2. Copy the `mc1-stub` entry of `ac-mcp.json` into the `mcpServers` of Claude Desktop's `~/Library/Application Support/Claude/claude_desktop_config.json` and restart Claude Desktop. 3. In a new chat, ask it to call `probe_wait`, then `probe_new`. 4. Read `ac-stub.jsonl`. 5. Remove the `mc1-stub` entry and restart Claude Desktop.
- **Expect:** as AC-1: a second `tools/list` after the notification, and `probe_new` called and answered.
- **Answer:** did a second `tools/list` follow the notification, and was `probe_new` callable in the same chat?
- **Source:** road map 14 MC1 (q3, rows T1–T3 and D1).
- **Last run:**

**AC-3 — Claude Code reaches Frame Job through `framejob-mcp`**
- **Do:** 1. `make app`, then `RC_PROOF_APP=release python3 tools/proof/mcp_proxy_proof.py` once: it writes `tools/proof/work/mcp-proxy/ac-mcp.json`, a scratch configuration whose `framejob` server is the tree's Release `Contents/Helpers/framejob-mcp`, with no env. 2. Quit Frame Job (every copy). 3. In a terminal, `claude --mcp-config tools/proof/work/mcp-proxy/ac-mcp.json --strict-mcp-config`. 4. Ask it to list the `framejob` server's tools (`/mcp`). 5. Ask it to call `get_project`. 6. Quit Claude Code, and quit the Frame Job it opened.
- **Expect:** step 4 lists Frame Job's tools with no Frame Job launched (the Dock shows none). Step 5 opens Frame Job in the background — the terminal keeps focus — and the call answers in Frame Job's own words (with no project open, "No project is open…"). Per MC1's q3, a running Frame Job newer than the bundle the proxy came from shows its own tools after the first call; whether Claude Code refetches on `list_changed` is AC-1's question.
- **Answer:** were the tools listed before Frame Job ran, and did the first call open Frame Job without taking focus from the terminal and answer?
- **Source:** road map 14 MC3 (`mcp_proxy_proof.py` X1, X2; spec §11 MC-3, MC-4).
- **Last run:**

**AC-4 — Copy MCP Command's line registers Frame Job with Claude Code**
- **Do:** 1. Open the Frame Job you use (an installed copy, or the tree's Release build), choose Frame Job ▸ Settings…, and under MCP press Copy MCP Command. 2. Paste the line into Terminal and run it. 3. Run `claude mcp list`.
- **Expect:** step 2 answers that `framejob` was added; step 3 lists `framejob` with the pasted helper path and shows it connected.
- **Answer:** did the pasted line run as it stood, and does `claude mcp list` show `framejob` connected?
- **Source:** `agent_socket_proof.py` K13; `settings_layout_probe.py` L10; spec §11 MC-7.
- **Last run:**

**AC-5 — A person's own import still asks while an agent's call runs**
- **Do:** 1. Launch Frame Job from Terminal as in CLAUDE.md's "Verifying a build", adding `-RCFFmpegImport ask` to its arguments (ffmpeg installed), and open a project with a few seconds of media on the timeline. 2. In a second Terminal tab, in the repository, start an export over MCP: `python3 -c 'import sys; sys.path.insert(0, "tools/proof"); from mcp import MCP; print(MCP("<dir>/agent.sock").call("export", preset="h264", path="/tmp/ac5.mp4"))'`. 3. While it runs, drag onto the timeline from the Finder an `.mkv` whose video the built-in copy cannot carry, so it goes on to the ffmpeg question (since #216-R an H.264, VP9 or AV1 Matroska opens with no question; make one with `ffmpeg -f lavfi -i testsrc=duration=2 -c:v mpeg4 /tmp/ac5.mkv`). 4. Cancel the question.
- **Expect:** the conversion question ("Frame Job cannot open …", Repackage or Convert) appears for the dragged file while the export is still being written; the export finishes either way.
- **Answer:** did the question appear during the agent's export?
- **Source:** road map 14 MC4 (spec §11 MC-5: a click still asks; `agent_socket_proof.py` K12 holds the tool call's half).
- **Last run:**

## The name

**NAME-1 — Finder opens a `.framejob` with Frame Job; the Debug app stays the Alternate**
- **Do:** 1. `make app` and `make app-debug`. 2. Rename a saved project's package to end in `.framejob`. 3. Double-click it in the Finder. 4. Right-click it and open the Open With submenu.
- **Expect:** step 3 opens it in Frame Job (the Release build), not Frame Job Debug; step 4 lists Frame Job as the default and Frame Job Debug as another choice.
- **Answer:** did the double-click open Frame Job, and does Open With list Frame Job Debug as an alternate?
- **Source:** spec §11 NM-3, V-5.
- **Last run:**

**NAME-2 — The Dock icon, the About panel and the document icon carry the Frame Job mark**
- **Do:** 1. `make app`. 2. Open the Release app from the Finder and look at the Dock icon. 3. Choose Frame Job ▸ About Frame Job, in Light and then in Dark. 4. Look at a saved `.framejob` package in the Finder's icon view at a large size, and in Get Info.
- **Expect:** the Dock shows the cream rounded tile with four green corner brackets, a yellow frame and a coral playhead; About shows the same mark with no tile, sharp-edged, in both appearances; the package's document icon carries the new icon. An old two-block icon after a rebuild is the icon cache: log out and back in, then look again before answering.
- **Answer:** do the Dock, the About panel (Light and Dark) and the package's document icon all show the new viewfinder mark?
- **Source:** spec §11 NM-11, rename R2.
- **Last run:**

## The documentation site

What `docs/site/` states that the code leaves to macOS. Each one is a sentence on a page that a
person can settle in a moment; correct the page if it reads otherwise.

**DOC-1 — The File menu's Duplicate and Save As… keys**
- **Do:** 1. Open a saved project. 2. Open the File menu. 3. Hold ⌥ with the menu open.
- **Expect:** the menu shows Duplicate on ⇧⌘S, and holding ⌥ turns it into Save As… on ⌥⇧⌘S, as `/projects/save-and-revert/` says. The code builds Save As… on ⇧⌘S and macOS supplies the swap.
- **Answer:** do the two items and their keys match the page?
- **Source:** `docs/site/src/content/docs/projects/save-and-revert.mdx`.
- **Last run:**

**DOC-2 — Return in the export sheet's custom size field**
- **Do:** 1. Open the export sheet and set Size to Custom. 2. Type a width and press Return.
- **Expect:** you can tell whether Return only applies the size or also starts the export. `/export/size/` names only Tab, a click in the other field and Export…; add Return there if it only applies the size, and warn of it if it starts the export.
- **Answer:** which of the two does Return do?
- **Source:** `docs/site/src/content/docs/export/size.mdx`.
- **Last run:**

**DOC-3 — One drag in the Colors panel on the canvas background**
- **Do:** 1. In the Document tab, click the background colour. 2. Drag in the Colors panel for a second or two. 3. Choose Edit ▸ Undo.
- **Expect:** you can tell how many undo steps the drag made. `/projects/background-and-timecode/` doesn't say; add it if it isn't one.
- **Answer:** did one Undo put the colour back?
- **Source:** `docs/site/src/content/docs/projects/background-and-timecode.mdx`.
- **Last run:**

## The feature book

What `docs/feature-book/` shows that its built-site check cannot see: how the pages look and
whether the filter buttons hide what they say.

**FB-1 — The feature book opens, filters and searches**
- **Do:** 1. In Terminal, in the repository, run `make feature-book` and wait for the browser to open `http://localhost:4331`. 2. On the home page, press Headline, then All. 3. Open Speed ramps from the map. 4. Open Agent defaults, pick Audio, and press each kind button in turn. 5. Type "varispeed" in the search box. 6. Switch the look between light and dark. 7. Press Ctrl-C in Terminal.
- **Expect:** the home page lists nineteen areas, and Headline leaves only headline features. The Speed ramps page shows each line with a coloured badge saying who decided it, and its issue and decision links open GitHub. On the Audio page each kind button leaves only lines of that kind. Search answers with feature pages. Both looks are readable, with no overlapping or cut-off text.
- **Source:** `designs/features/README.md`, "The feature book".
- **Last run:**

## Published build

After a push to `publish` has made a release (`docs/developing.md`,
"Publishing a release"). These use the DOWNLOADED app, not the tree's build, and one
appearance is enough.

**REL-1 — The DMG installs and opens on another Mac**
- **Do:** On a Mac that has never run Frame Job (or in a fresh user account), on macOS 26 and Apple silicon: 1. Download `FrameJob.dmg` from the release with a browser, so the file is quarantined. 2. Open it and drag Frame Job to Applications. 3. Double-click Frame Job in Applications. 4. Choose Frame Job ▸ About Frame Job.
- **Expect:** the one "downloaded from the Internet" question, naming the developer, and no "cannot be opened", "damaged" or "unidentified developer" alert; the Welcome window; About shows the release's version with the run number in parentheses (e.g. 0.2.7 (7)).
- **Source:** spec §11 PUB-1, PUB-5.
- **Last run:**

**REL-2 — The downloaded build's microphone, recorder, assistant and MCP helper work**
- **Do:** In the downloaded app: 1. File ▸ New Recording… with a microphone chosen; answer the Microphone and Screen Recording prompts; record a few seconds while speaking; stop. 2. Open the Assistant tab with your own Anthropic key set and send one short message. 3. Frame Job ▸ Settings… ▸ MCP ▸ Copy MCP Command; paste the line into Terminal, run it, then `claude mcp list`.
- **Expect:** both prompts name Frame Job; your voice is in the recording's microphone file; the assistant answers (the helper did not die at launch); `claude mcp list` shows `framejob` connected, with its path inside `/Applications/Frame Job.app`.
- **Source:** spec §11 PUB-4, SA-8 (`published_check.py` holds that the entitlements are there and that the Swift assistant helper holds none; this is whether they do their job under a Developer ID signature).
- **Last run:**

**REL-3 — Permissions survive an update**
- **Do:** With REL-2's grants given, download the NEXT release's DMG, replace the app in Applications, open it, and start a recording with the same microphone.
- **Expect:** no Microphone or Screen Recording prompt, and the recording starts.
- **Source:** spec §11 PUB-1 (a Developer ID signature is stable across builds; an ad-hoc one is not).
- **Last run:**

**REL-4 — The downloaded build updates itself**
- **Do:** Install release N from its DMG, with REL-2's grants given, and publish N+1. Launch N, choose Frame Job ▸ Check for Updates…, then Install Update. Answer the second-launch question (whether to check automatically).
- **Expect:** N+1 is offered with its version. It installs and relaunches, and About shows N+1. REL-3's grants hold: no Microphone or Screen Recording prompt on the next recording.
- **Source:** spec §11 PUB-6..PUB-9.
- **Last run:**

## Host-state proof runs

Scripts that need a state no agent session has. Run from a terminal on an
unlocked Mac; paste each score into the issue in the Source.

**HS-1 — The chrome dispatch rows need an unlocked console**
- **Do:** `python3 tools/proof/phase8_chrome.py` with the screen unlocked.
- **Expect:** no skipped rows; section 4's six dispatch rows scored (the run is 151/151 unlocked).
- **Source:** #57.
- **Last run:**

**HS-2 — The recorder's microphone rows with a wired or built-in microphone**
- **Do:** 1. Set the default input to the built-in or a wired microphone (not Bluetooth), in System Settings ▸ Sound. 2. Give Terminal Screen Recording and Microphone permission. 3. `make app`, then `python3 tools/proof/proof_app.py launch --app release` (it prints its folder, `<dir>`); run `python3 tools/proof/recording_proof.py <dir>/agent.sock`.
- **Expect:** every microphone row passes (only the named Bluetooth-output skips).
- **Answer:** should the proof skip its microphone rows by name on a Bluetooth input?
- **Source:** #57.
- **Last run:**

**HS-3 — Mixed audio formats on the built-in speakers**
- **Do:** Set the output to the built-in speakers; `python3 tools/proof/mixed_audio_probe.py`.
- **Expect:** section 4 passes (so far only measured on Bluetooth).
- **Source:** #51 (#34).
- **Last run:**

**HS-4 — The screen catalog on a Mac whose system look is Light**
- **Do:** 1. Set System Settings ▸ Appearance to Light. 2. `python3 tools/proof/screens.py`. 3. Compare its light PNGs with the latest catalog run from a Dark host (under `tools/proof/work/screens/`, captured with `-RCDevAppearance light`), e.g. with `python3 -c` over two PNGs or any image-diff tool.
- **Expect:** the run passes. On the Dark host, `-RCDevAppearance light` and `-NSRequiresAquaSystemAppearance YES` differed only in the timeline's alternate lanes (grey 140 against 139) and its vertical scroller track (233 against 255). Record which of the two a real Light host matches. Explain any other difference in the screen's prose, or file it.
- **Source:** #139 (road map 11's V3).
- **Last run:**

**HS-5 — The screen catalog on a second display**
- **Do:** 1. On a Mac whose editor window opens on a 1× display, run `python3 tools/proof/screens.py --out A` (every screen). 2. Change the display arrangement so the window opens on the built-in Retina screen, and run `python3 tools/proof/screens.py --out B`. 3. Compare each capture in A with its pair in B: its pixel size, its layout dump, and by eye.
- **Expect:** both runs pass. Every capture in A has the same pixel size as its pair in B (`screens.py` pins `-RCDevCaptureScale 2`). Each pair's layout dumps agree in every frame and string, `window_facts` aside. By eye nothing looks softer in A except the colour wheels' discs and the curves' hue strips, which are drawn at the window's scale and scaled up. The two windows' colour spaces differ (`window_facts.color_space`), so a pair's pixels differ across the whole image and are not compared. Screens and prose that depend on the host are noted in the screen's prose, or filed.
- **Source:** #139 (road map 11's V3), #539.
- **Last run:**

**HS-6 — AV1 on an M3 or later Mac**
- **Do:** On an M3 or later Mac: 1. `python3 tools/proof/formats_probe.py`. 2. `python3 tools/proof/codec_import_proof.py` (it launches its own instance on a scratch socket). 3. Drop an AV1 MP4 into a project and play it.
- **Expect:** the formats probe prints `hw_av1 True` and the AV1 rows `opens` (`mp4_av1.mp4`; `mkv_av1.mkv` stays refused); the codec proof's R5 takes its M3 branch and passes; the AV1 clip plays and scrubs like any other. On an M1/M2 the same file is refused with "… is AV1 video, which needs an M3 or later Mac."
- **Source:** #216 (issue batch B72; measured only on an M2 so far).
- **Last run:**

**HS-7 — `make test` in Low Power Mode**
- **Do:** Next time the Mac is in Low Power Mode anyway (`pmset -g | grep powermode` reads 1), run `cd mcp-proxy && cargo test --release --test stdio`, then `make test`.
- **Expect:** both pass. If a test fails with `no answer within …`, the line ends with the host's power state and load; paste it into a new issue. Issue batch B93 changed the proxy tests to wait up to 60 s for the proxy to start, then time each request alone. The failure did not reproduce on AC power, so the fix is untested on a throttled host.
- **Source:** #244.
- **Last run:**

## Feature videos

The feature-video pipeline (`tools/demo-video/`, road map "feature-videos"). What a script
measures is in each build's `report.json`: the history, the owner's domain, the loudness, and
that a listen beat's tone is THERE (`listens[].tone`). What only a person can judge is below.

**VID-1 — The prototype looks and sounds right**
- **Do:** 1. Build it once: `python3 tools/demo-video/build.py prototype` (see
  `tools/demo-video/STYLE.md`; it takes the screen for about a minute). 2. Play
  `~/devel/framejob-videos/out/prototype/prototype.mp4` from start to end with sound on.
- **Expect:** the drawn pointer meets the controls it clicks and drags (the ruler, Clip ▸ Split,
  the second piece's end edge, the export sheet's Export…, Close) as each happens; the narration
  sits clearly over the music bed; the listen beat's tone sits at a comfortable level beside the
  narration, neither drowned out nor much louder.
- **Answer:** did the pointer meet the UI, and did the narration and the listen beat sit well
  over the bed?
- **Source:** road map "feature-videos" FV0 (spec §11 FV-29, FV-30).
- **Last run:**
