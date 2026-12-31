# Grading tier 1: the lists of choices as they were put to the owner (2026-10-10)

Spec §11 GR-6, GR-7 and GR-8 (`designs/spec/11-decisions/grading.md`) each say they hold the
owner's choices of 2026-10-10, "each as recommended", and mark their bullets with a choice's number
without listing the choices. The lists were never in the repository: each was the "Owner choices"
section of its phase's spec in the pipeline's working folder outside it. They are copied here
word for word on 2026-12-31, at the owner's word (#879), so that which sentence was a choice put to
the owner can be checked from the repository. `designs/features/adjustment-clips.md`,
`looks-and-luts.md` and `filters.md` tag a line `[owner 2026-10-10, GR-n]` only where its content
is one of the choices below.

What each block is: the list as the phase's designer wrote it for the orchestrator to relay,
copied byte for byte inside its fence (the old product name included), from the file named
above it. What the orchestrator typed to the owner is not on file. The owner's answer is the line
the orchestrator added to the phase's `request.md`, quoted whole under each block. Paths inside a
block are those of the worktree of the time. The road map these phases belong to is
`archive/grading.md`; its condensed record is `designs/adr/grading.md`.

## GR4, adjustment clips: twelve choices (spec §11 GR-6)

From `~/.claude/litecode/reelcut/grading-gr4/01-spec.md`, lines 8–28. File time of the list 2026-10-10 00:50; the answer was added at 00:51. The phase's final spec (`03-spec-final.md`, 00:58) holds the same list; only choice 9 gained `set_transition_style`. The second half's request (`grading-gr4b/request.md`) repeats: "The owner accepted all twelve choices as recommended on 2026-10-10 — they are decided, not to be re-asked."

````markdown
## Owner choices (relay before implementation; each recommended; [b] = built in GR4b)
1. **[b] Menu.** Insert ▸ **Adjustment Clip** is the first item, above Graphic ▸. No toolbar button and no context-menu item. **No shortcut**, as with Insert ▸ Graphic, because bare letters belong to `keyDown` (spec §9). The alternative is a ⌥⌘ chord the owner names.
2. **[b] Span.** The In/Out range if one is set; otherwise the span of the selected clips; otherwise the whole timeline. The item is disabled while a nest is open, and when the timeline is empty with no range. Over MCP, an absent `duration` means 5 s, as in `add_text_clip`.
3. **[b] Track.** The front-most track, if it is not a matte track and is free over the span. Otherwise a new front track named "Adjustment". It is one undo step; the new clip is selected and the inspector opens on Color.
4. **Timeline.** A rose ink, `DS.clipAdjustment` (#8C3A5E), in both appearances. Symbol `camera.filters` (fallback "◐"). Kind word "adjustment"; fallback name "Adjustment". The body is flat: a name strip and the action lane, with no filmstrip or waveform. The lane is sized as picture.
5. **Preview when selected.** No frame and no handles, because the clip has no box. A click on the picture selects what is behind it, so the clip is selected on the timeline.
6. **[b] Inspector (choice 4b).** Only Color and Clip. Color holds an **Adjustment** section with one row, "Strength" (0–100 %, which is `video.opacity`), then Light, then Color. Clip holds Timing and Motion; Motion's fades fade the grade, and slide, zoom and spin do nothing. The point filters (sepia, noir, vignette, invert) are reachable through MCP and Paste Attributes only. A selection that mixes in video clips gets no Picture tab, and its Color tab has no Strength row.
7. **Reach.** It grades everything drawn behind it at that instant in its container: every lower track and the canvas background. It never grades a track in front. The pass covers the whole frame. Its stored transform, crop, corner, shadow, reflection, chroma, spotlight, obscure and motion placement are kept but do nothing. Refusing them would make Paste Attributes fail from any moved clip.
8. **Mattes (a correction to the road map).** On a track cut by a matte, it grades only inside the matte: the power window. The road map says that ON a matte track it "grades the matte group's earlier members", but that cannot happen. A group is one matte track (`recipe_matte.rs`), and two clips on one track share an instant only in a transition, which GR-6 refuses. Drawn as things stand, the clip would be the group's only member, over a cleared target, so it would act as an EMPTY matte and hide the track behind. **Recommended: inert.** It draws nothing and cuts nothing, and [b] the Clip tab's note says "An adjustment clip on a matte track has no effect." The alternative is to refuse it on a matte track, both in the overlap rule and in `set_track {matte}`.
9. **Commands.** These work: split (two adjustment clips, actions divided), trim to any length, move, ripple, insert time, close gap, and copy, paste and duplicate at the top level. These are refused: nest, paste into an open nest, and every transition. Transitions here means `add_transition`, `set_transition`, and any overlap on its track, including a neighbour trimmed or moved over it. Speed, reverse, freeze and detach audio keep their media-only answers. Paste Attributes onto it lands, unless the copied video group has blur, sharpen, pixelate or a blend; then the whole paste is refused (`check_blend`'s precedent).
10. **Wording** (exact; channel in brackets):
    - nest [refused]: `clip 12 is an adjustment clip, and an adjustment clip cannot go inside a nest`
    - validate, for a file or a paste into a scope [error]: `clip 12 in nest 4 is an adjustment clip, and an adjustment clip cannot be inside a nest`
    - the op inside a scope [error, the existing pattern]: `add_adjustment_clip has no meaning inside nest 4`
    - transition [refused]: `clip 12 is an adjustment clip and cannot take a transition; fade it with opacity instead`
    - overlap [refused, the overlap rule's]: `clips 7 and 12 would overlap, and clip 12 is an adjustment clip, which cannot take a transition; fade it with opacity instead`
    - filter [error]: `clip 12 is an adjustment clip and cannot take the blur filter` (or sharpen, pixelate)
    - blend [error]: `clip 12 is an adjustment clip and cannot take a blend mode`
11. **Show Ungraded (GR-4).** It neutralises the clip's colour as it does any clip's. A neutral adjustment clip with no point filter then draws nothing, so the frame is byte-identical to one without the clip. Point filters stay (GR-4 keeps filters).
12. **The format stays 1015** (GR-6 amends GR-9). A build that does not know the kind refuses the file with serde's "unknown variant `adjustment`" (`format::read`), so nothing is lost silently.
````

The owner's answer, from `~/.claude/litecode/reelcut/grading-gr4/request.md`:

> Owner, 2026-10-10: GR4's Owner choices 1–12 (both halves, a and b) "All as recommended" — including 8, inert on a matte track.

## GR5, looks: thirteen choices (spec §11 GR-7)

From `~/.claude/litecode/reelcut/grading-gr5/01-spec.md`, lines 8–44. File time of the list 2026-10-10 02:54; the answer was added at 09:30. The final spec (`03-spec-final.md`, 09:31) holds the same list with its heading reading "accepted 2026-10-10: 1–13 "All as recommended"; the eighth look is Black & White" and the `night` alternative replaced by "(The owner chose `black_white` over the offered `night` alternative.)".

````markdown
## Owner choices (relay before implementation; both halves; each "Recommend")
1. **The eight looks** (core data, generic names, Reelcut's own numbers, tuned by the owner at GR7). Blocks are Color's four
   (`brightness`, `contrast`, `saturation`, `hue`), Light's nine (GR-2 strengths) and **split tone** (`shadow_hue`/`highlight_hue`
   in degrees, `shadow_amount`/`highlight_amount` 0…1). Unlisted values are 0. Recommend this list in this order:
   | kind (name) | in plain words | blocks |
   |---|---|---|
   | `warm` (Warm) | golden, sunny | temperature 0.35, tint 0.05, vibrance 0.10; highlights split 40° 0.25 |
   | `cool` (Cool) | crisp, cold | temperature −0.35, contrast 0.05; shadows split 215° 0.30 |
   | `teal_orange` (Teal & Orange) | blockbuster: teal shadows, warm skin | contrast 0.15, vibrance 0.20; shadows 190° 0.60, highlights 35° 0.45 |
   | `vivid` (Vivid) | punchy, richer colour, deeper blacks | contrast 0.15, saturation 0.10, vibrance 0.40, whites 0.20, blacks −0.20 |
   | `faded` (Faded) | soft matte, muted | contrast −0.15, saturation −0.25, highlights −0.15, fade 0.60 |
   | `vintage` (Vintage) | old print: warm, faded, green shadows, cream highlights | contrast −0.05, saturation −0.30, temperature 0.25, fade 0.40; shadows 160° 0.30, highlights 50° 0.35 |
   | `dramatic` (Dramatic) | moody: darker, harder, drained, cold shadows | exposure −0.25, contrast 0.25, saturation −0.35, highlights −0.20, shadows −0.20; shadows 220° 0.20 |
   | `black_white` (Black & White) | monochrome with a little punch | saturation −1, contrast 0.20, whites 0.10, blacks −0.10 |
   (Alternative to `black_white`, since the Noir filter exists: `night`, day-for-night — exposure −1, temperature −0.5, saturation −0.4.)
2. **Default amount 100 %**, range 0–100 % (`amount` 0…1, refused outside, never clamped by a patch).
3. **Stacking and order:** in a layer, Color's four → Light → **Look** → point filters → opacity; a look stacks with Light and
   Color (correct first, then the look). On an adjustment clip the same, over what is behind it.
4. **Split tone lives only inside looks** — no new Light row (keeps the inspector cap).
5. **[GR5b] Look section** in the Color sub-tab after Color (Adjustment · Light · Color · Look), closed by default.
6. **[GR5b] Gallery:** a 3×3 grid — None, then the eight in the table's order; each tile a thumbnail with its name beneath; the
   shared kind outlined in the accent (none outlined when mixed); under the grid an Amount row (0–100 %, quick 0/25/50/75/100)
   shown only when every selected clip has a look; summary "Warm 80%" / "none" / "mixed"; Reset removes the look.
7. **[GR5b] Thumbnail source:** the composited frame at the playhead (inside the first selected clip, else its first frame) with
   that tile's look on every selected clip at the first clip's amount (100 % if it has none) — exactly what a click gives — through
   `render_frame`'s renderer at 256 px wide; refreshed 0.3 s after the selection, project or playhead stop changing (so never
   mid-playback), only while the section is open.
8. **[GR5b] A tile click** sets the kind and keeps each clip's amount (a clip with none gets 100 %); None removes; undo "Look".
9. **[GR5b] Clip ▸ Look ▸**, after Motion ▸: the eight, a separator, None (the Transition/Motion idiom); a checkmark on the shared
   kind, a dash when mixed; applies to the selected clips that take a grade (video, image, still, adjustment), off when none do;
   no shortcut; undo "Look". Through MCP `set_video` reaches any clip, as Color's keys do (GR-2 parity).
10. **Show Ungraded and `render_frame {ungraded}` remove looks** (GR-4 extended); an export never; the chroma-key eyedropper
    removes the look while it picks (as it does Light and Color).
11. **Animation:** `amount` animates; a change of `kind` switches at the action's end; fade a look in by animating amount from 0.
12. **Format stays 1015** (an optional key, GR-9's rule); a branch build from before GR5 would drop a look on save.
13. **No new tool or op:** `set_video {patch: {look: {kind, amount?}}}`, `look: null` removes it.
````

The owner's answer, from `~/.claude/litecode/reelcut/grading-gr5/request.md`:

> Owner, 2026-10-10: GR5's Owner choices 1–13 "All as recommended"; the eighth look is Black & White (not Night).

## GR5b, looks in the chrome: the four points GR-7 (b) left open

From `~/.claude/litecode/reelcut/grading-gr5b/01-spec.md`, lines 10–21. File time of the list 2026-10-10 10:30; the answer was added at 10:34.

````markdown
## Owner choices
None of GR-7's thirteen reopened. GR-7 [b] leaves four user-visible points open; this spec builds these answers and writes them into
GR-7 [b] before the code (the orchestrator may put them to the owner):
1. **With an action selected**, a tile, None, Reset and Clip ▸ Look ▸ change the clip's OWN look (base props), as Motion's section and menu
   do; only the Amount row writes the action's end. Reason: in an end `look: null` only stops animating the look (`core/src/patch.rs:357-375`).
2. **A thumbnail renders the click's own op** (`{look: {kind}}`: each clip keeps its amount, 1 if it has none) — "exactly what a click gives";
   for one clip, or clips sharing an amount, that is GR-7's "the first clip's amount".
3. **Mixed:** the menu dashes (`.mixed`) each item some but not all targets carry (None = a look-less target); the gallery outlines the shared
   kind, None when no target has a look, nothing when mixed; the summary is "mixed" when kinds OR amounts differ.
4. **Thumbnails ignore Show Ungraded** (`RecipeOptions.none`, as an export does).
Decided inside GR-7: undo "Look" for tiles, None, Reset and every menu item; "Amount" for the Amount row.
````

The owner's answer, from `~/.claude/litecode/reelcut/grading-gr5b/request.md`:

> Owner, 2026-10-10: the four open points in 01-spec.md (action-selected edits, thumbnails per clip amount, mixed display, thumbnails ignore Show Ungraded) accepted "As described".

## GR6, LUT import: eleven choices (spec §11 GR-8)

From `~/.claude/litecode/reelcut/grading-gr6/01-spec.md`, lines 6–18. File time of the list 2026-10-10 11:37; the answer was added at 11:38. The final spec (`03-spec-final.md`, 11:46) holds the same list with its heading reading "Owner, 2026-10-10: all eleven as recommended; no log clip." and choice 10's question replaced by the answer.

````markdown
## Owner choices (relay before implementation; [b] = built in GR6b, decided now)
1. **Importing:** File ▸ Add Media… lists `.cube` and a Finder drop on the Media tab imports it — both, through the one probe (`import_media` mirrors them). Not a drop on the Dock/window (those open documents). [b] Also an "Import LUT…" button under the Look gallery that imports and applies to the selected clips as one undo step "Import LUT". *Rec: all three.*
2. **Media tab row:** a cube glyph, meta "LUT", the existing missing badge; no thumbnail; it cannot be dragged to the timeline or placed by Insert/Overwrite at Playhead (both off); Reveal in Timeline selects the clips whose look it is; Relink… and Consolidate as footage. *Rec: as written.*
3. [b] **Applying:** the Look gallery gains an "Imported" group under the 3×3 grid, one tile per LUT in Media-tab order, named by file name without `.cube`, thumbnails by GR-7's rule; Clip ▸ Look ▸ lists them after the eight, under a separator, before None. *Rec: gallery + menu, no separate picker.*
4. **Amount:** the look's own Amount (0–100 %, 100 % by default), animatable; changing which LUT switches at an action's end; a built-in kind on a LUT clip replaces the LUT. *Rec.*
5. **Missing LUT:** the clip draws ungraded (no slate over footage); the Media tab badges it and the open-time missing-media sheet lists it; relinking brings the look back. A LUT changed on disk is re-read at the next frame drawn. *Rec.*
6. **Removing a used LUT:** Remove asks "It is the look of N clips, which keep their place and lose the look." with "Remove and Clear Looks"; the clips stay, undoable; `remove_media {with_clips: true}` does the same. *Rec.*
7. **Accepted:** 3D only; `LUT_3D_SIZE` 2–65; `TITLE`; `#` comments; blank lines; CRLF; a UTF-8 BOM; `DOMAIN_MIN 0 0 0` / `DOMAIN_MAX 1 1 1` and `LUT_3D_INPUT_RANGE 0 1` (the defaults); table values any finite number, clamped to 0–1 when drawn. **Refused by name:** 1D (`LUT_1D_SIZE`, `LUT_1D_INPUT_RANGE`), a size outside 2–65, a non-default domain or input range, any other keyword, a keyword after the table, a short or long table, a non-number, a file over 32 MB or not text. Wording: `“Film.cube” is not a LUT Reelcut reads: line 2: LUT_3D_SIZE 200 is outside 2–65.` *Rec: refuse rather than guess.*
8. **Where it applies:** to the layer's ENCODED values (what camera and creative LUTs expect), at step 4d like a built-in look — after Color and Light, before the filters — trilinear. *Rec.*
9. **Show Ungraded / `render_frame {ungraded}`** remove LUT looks like every look; an export never. *Rec.*
10. **Log/HDR footage:** step 1 measures whether AVFoundation converts HLG/PQ/BT.2020-tagged files before the compositor; nothing is converted by Reelcut in GR6, the record says what a camera LUT will meet. Apple Log cannot be made by ffmpeg — *ask: does the owner have an Apple Log or other log clip to check with?*
11. **Copy/Paste and Paste Attributes into another project** bring the LUT's media row (matched by path) with the look. *Rec.*
````

The owner's answer, from `~/.claude/litecode/reelcut/grading-gr6/request.md`:

> Owner, 2026-10-10: GR6's Owner choices 1–11 (both halves) "All as recommended". No log clip: check HLG/PQ/BT.2020 only; the record says log footage is unchecked.
