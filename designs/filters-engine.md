# Filters a person can write: the engine (#903)

**Status, 2026-12-31: the owner has answered the design's six questions ("A for all") and approved
building FE1 and FE2, which are built (§10.1, §10.2). They approved FE2's before-and-after
pictures, and had slight Blurs drawn at full size instead of half. On 2027-01-01 they approved building
FE3a, which is built (§10.3): it checks a file and draws nothing. The same day they approved building FE3b, in three
parts: saving, drawing, controls; how a filter is saved in a project is built, and so are drawing's first phase, in
which the recipe carries a clip's filters, its second: a filter's program, the stage that draws it on a clip, and every door that
shows or writes a picture; and its third: what is said of a filter that cannot be drawn, and where an export stops (§10.4). The app still
refuses to put a filter on a clip until drawing's last phase (2d).
Every later phase waits for the owner's word.**
Revised twice against an independent review (§14). The decisions are recorded in spec §11, WF-5 to
WF-15 (§12).

**What the owner decided**, each marked **(Q1)** to **(Q6)** where it applies below:

| | The owner's answer, 2026-12-31 |
|---|---|
| **Q1** | Hide regions first, then filter: Blur, Sharpen, Pixelate and every new filter. A strip beside the region changes in old projects (#917) |
| **Q2** | At 100 % the smooth Blur is about as soft as today's, everywhere, new blurred backgrounds included (#704) |
| **Q3** | Grain and lines belong to the clip and shrink with it. This changes #119's shared plan |
| **Q4** | Four filters on a clip in all, old and new together |
| **Q5** | An adjustment clip takes every filter, old and new, and gets a Filters section, in the last phase. This reverses the choices of 2026-10-09 (Blur, Sharpen and Pixelate refused there) and 2026-10-10 (no Filters section). Until that phase today's behaviour stands |
| **Q6** | An export stops, and says why, when a filter cannot be drawn |

**Everything else is still an agent's default**, listed in §11. Two of them were shown to the owner,
who did not object and did not choose them: today's seven filters cannot be opened and edited, and a
graphics-card error turns off every filter that was drawing (§11, 8 and 15).

Settled before this design, and not reopened: a person can write filters (`designs/features/filters.md`
D4); the language is WGSL (WF-3); the one compositor draws them (N1); they are shared as a graphic is
and an agent can write one (D6); the thirteen kinds (#904 to #916) are the first bundled ones; the
speed lines are 2 ms for one filter and 8 ms for four on a clip at 4K, and over a line is discussed,
not failed.

"Measured" below means a figure on #903. **"Estimate" means worked out on paper and never run.**
Shader lines are `app/Resources/Shaders/Compositor.metal`'s.

## 1. The idea

Three pieces, built one at a time. Each is used only by a clip that needs it.

| Piece | What it makes | Who uses it | Phase |
|---|---|---|---|
| **HIDE** | A copy of the clip's source with its hidden regions already hidden | A clip with a region and a Blur, Sharpen or Pixelate | FE1 |
| **BLUR** | A blurred copy of the clip's picture: full size for a slight Blur, half size above 33 % | A clip with a Blur | FE2 |
| **PREPARE** | The clip's own finished picture, flat, which written filters then work on | A clip with a written filter | FE3b |

```
today's clips:     source → HIDE? → BLUR? → today's layer pass
a written filter:  source → HIDE? → BLUR? → PREPARE → filter → filter → PLACE
```

HIDE and BLUR are extra textures beside the clip's source. They have its layout, and the layer pass reads them
at the coordinates it uses today. So the crop, the lens, Pixelate's blocks and Remove Background work as they
do now, and old projects change as little as they can (§3, §4).

PREPARE is for written filters only, so no old project meets it. It is today's layer pass drawn flat at the
clip's own size. PLACE is today's layer pass again, putting the filtered result on the canvas. Step 0 already
works like this (`Compositor+Input.swift:20-41`).

The trial drew a filter after the clip was placed, on the whole canvas. This is better:

- **Hiding comes first by construction.** No filter, old or new, reads what a region hides.
- **Placing a clip keeps working**, because it happens afterwards, in today's code.
- **Linear-light projects need nothing special.** The decode to linear is in the placing pass (line 2045), so a
  filter always gets the encoded values its contract promises.

What it gives up: a filter works at the size of the clip's file, not the size it is shown. A 4K clip in a small
corner costs as much as a full-screen one.

## 2. The stage

**When it runs.** Only for the clips in the table above. Any other clip draws the same bytes as today (P4).

**Where it is encoded.** In `MetalRenderer.render`, after the cut-out masks (line 370) and before the mattes
(377), so no render pass is open. A new `Compositor+Filters.swift` walks the recipe's layers and records each
result for `prepare` (`CompositorEffects.swift:368`). The recipe gives each such layer an id, because one clip
can be two layers (a subject copy, a nest used twice).

**As built:** there is no id (WF-25 (d)). HIDE, BLUR and the written filters' stage (WF-28 (a)) are each encoded where the layer is
drawn, not in a walk before the frame, so nothing looks a layer up.

**What the layer pass reads.** Today its samples all come from one texture. It gets these places to read (as FE1 and FE2 built them):

| Slot | Holds | Read by |
|---|---|---|
| `texture(0)` | The source, or HIDE's copy | The plain sample, Pixelate, today's blur samples, Sharpen |
| `texture(6)` | Always the original source | A Pixelate region's own hiding (4b) and the cut-out's guide (1749-1753) |
| `texture(7)` | HIDE's cover, or a placeholder | The recorded cursor, to leave it out of a hidden sample |
| `texture(8)` | The original, or HIDE's copy with only what Pixelate regions hide hidden | A Blur region's own hiding (4b) |
| `texture(9)` | BLUR's picture, or a placeholder | A Blur's sample above about 9 %, in the gathering pipelines only |

With no HIDE, slots 0, 6 and 8 hold the same texture, so nothing changes. Every draw that binds the layer's
textures binds the new ones too: the layer, its shadow, its reflection and Motion Blur.

**If a texture cannot be made, the frame fails**, as Motion Blur's does (`Compositor+MotionBlur.swift:106`). It
never falls back to drawing without HIDE, which would bring the leak back.

### PREPARE, the filters, PLACE

**PREPARE** runs the layer pass at scale 1: steps 1 to 5 and the cut-out (7b) on, the rest off. It reads the
three slots at today's coordinates, so Remove Background is right on a cropped clip too.

**PLACE** runs it again with those steps off. It keeps the spotlight's dim (1992), the nest clip, the linear
decode, corners, mattes, transitions, opacity and blend. One flag in the layer's block, read by both stages,
says the texture is a prepared one. In the vertex stage the coordinate becomes the prepared corner's, not line
564's. In the fragment stage the sample is held half a pixel inside that corner. The gathering samples, the key,
Color, the regions, the grade, the lens, the cursor and the cut-out are all off, so nothing in PLACE divides a
reach by the uncropped size.

**As built (WF-28 (b), (c)):** the flag is 3 in `hideBound`, a value HIDE never writes and PLACE has no other use for, so the block did not grow. Only
the vertex stage reads it: the texture is the cropped picture alone, with no corner, so the coordinate runs from 0 to 1 and the sampler
holds the edge. PREPARE's target is the cropped picture's size, not the uncropped one's with a corner.

**Order.** Today's rule stays (P17): Pixelate, Color, Blur and Sharpen, the grade. After that the list's order
holds: Sepia, Noir, Vignette, Invert and every written filter. So VHS then Noir is a black and white tape. Point
filters before the first written one join PREPARE. Those after the last join PLACE. One caught between two
written filters costs a small pass of its own.

**As built (WF-28 (d)):** that pass is the layer's own under both blocks' changes at once, so nothing PLACE applies is applied there.

**Size.** The texture is made at the **uncropped** picture's size, which does not change while a clip plays. The
crop is drawn into its corner. An action that moves the crop therefore makes no new textures, and
`frame.origin` (§5) keeps grain and lines still while the crop moves. What lies outside the corner is left over from
earlier use, so **every** read, by a filter's pass, a blur step or PLACE, stops at the corner. A text clip whose font
size is animated does change size each frame, so sizes are rounded up to steps of 64 pixels. The longer side is held to 6,144 pixels:
a 5K or 6K screen recording keeps every pixel, and a larger photo or graphic is softened a little by a written
filter. At Preview Quality Half or Quarter the texture is a half or a quarter of that. HIDE and BLUR ignore
Preview Quality. Exports and `render_frame` never see it (`EditorViewController+PreviewQuality.swift:37-39`).

**As built (WF-27 (e)):** the texture is exactly the cropped picture's size, with no corner and no steps of 64. A pass reads the
whole of its input as the picture, because the postlude's `picture(uv)` samples from 0 to 1; a corner needs arithmetic there that
FE3a did not write, and it would move every file's work count. So a crop that only moves makes no new textures, and a picture whose
size changes (an action on the crop's size, an animated font size) needs textures of a new size every frame. The pool therefore keeps,
from one frame to the next, no texture of a size the frame just drawn did not use. Each side is rounded to the nearest pixel after the
6,144 limit and Preview Quality, which is the frame's width over the canvas's (WF-28 (e)). The pool is built (WF-28 (g)). `render_frame
{max_width}` filters the full-size picture and is made small after it (§10.4, 2b-3).

**As built, at the doors (WF-29):** the preview never waits for a filter's compile, which it leaves out, and composes a paused frame again
when it ends. Every other door waits, up to 10 s.

**Format.** PREPARE and the filters use `rgba16Float`, premultiplied. The pool follows `InputStage`'s rule
(`Compositor+Input.swift:200-206`). §8 has the memory.

**As built (WF-27 (f)):** a filter's last pass draws into `rgba16Unorm`, every other into `rgba16Float`. Storing the result is what
cuts it, and makes a value that is not a number 0 (Values, below), with no pass of its own. The pool's rule is WF-27 (e)'s.

**Values.** A filter is handed 0 to 1. Between its own passes values may go over or under. Its result is cut to
0 to 1, and a value that is not a number becomes 0, before the next filter or PLACE reads it. The layer stage
cuts there anyway (1006, 2172). In an HDR project 1 is the brightest value the project can hold, so nothing of
the picture itself is lost (WF-2).

**A light filter does not join the clip's own pass.** That would compile the whole layer stage again for each
filter, in each of its forms, to save about a quarter of a millisecond (one bench pass: 0.25 to 0.35 ms,
measured). Looked at again only if FE3b's figures ask.

### What each feature does with a written filter

| On the clip | What happens |
|---|---|
| Crop | The filter sees only what the crop leaves. Past the edge it reads the edge's colour |
| Chroma key, Remove Background | Cut first; the filter bends or softens the cut-out with the picture |
| Corners, opacity, blend, nest clip edge | Applied after; corners stay crisp |
| Shadow, reflection | Follow the filtered picture: both draw from the layer's texture |
| Spotlight | The lens is before the filter, the dim after, as for today's filters |
| Motion Blur | The filter runs once; its picture is drawn at each sub-frame place (`Compositor+MotionBlur.swift:121`) |
| Recorded cursor | Part of the picture, so filtered with it. Under Motion Blur it is averaged along its path in PREPARE |
| Dissolve and other transitions | Each clip is filtered, then mixed |
| Matte track | The filtered clip makes the cut (P25) |
| Film in 3D | The filtered picture is what is on the card |
| Clip inside a nest | Works |
| Nest clip itself | Refused: `clip 12 shows a nest and cannot take a filter; put it on the clips inside`. The same answer as #877 |
| Adjustment clip | Refused until FE7 **(Q5)**, by the saved name (WF-19): `clip 12 is an adjustment clip and cannot take the grain filter` |
| Missing media (the slate) | The filter is skipped |
| HDR (HLG) project | Works on the HLG signal. `frame.white` says where ordinary white sits |
| Linear-light project | Works, on encoded values |

A filter cannot draw outside the clip's own frame, so a glow stops at the clip's edge (#119's limit).

## 3. FE1: hide first (#917)

**Three filters leak today**, not one:

- **Blur.** Its samples read the raw source with no test for a region (1100-1115, called at 1865).
- **Sharpen.** The same, 1.5 pixels out (1895-1902).
- **Pixelate.** It moves the sample to the centre of a block (1847-1853), and the region is tested only where
  the pixel is and where the lens reads (1918). So a block that lies across a region's edge with its centre
  inside shows one raw hidden colour outside the region. #917 does not mention this one.

**The fix (Q1).** HIDE copies the source exactly, in its own pixel format, then redraws only the regions' boxes
with their hidden content. Blur, Sharpen and Pixelate read that copy. A region's own inside is still drawn by
step 4b from the original, as today. The recorded cursor is added to each sample as today, and left out of a
sample that is hidden.

**With a spotlight's Zoom.** A region hides by where things are drawn, and the lens draws part of the source
somewhere else. Today a pixel is hidden when its own place or the place the lens reads is in a region (1302-1307,
#724 (a)). HIDE uses that same test, run backwards: for each source pixel it finds where the lens draws it, and
hides it when either place is in a region. The answer is always one place. The lens moves a point along the line to
its centre, by a factor that only grows outward (1816-1841, 1173-1190), and by at most the Zoom, which is 2. So a
fixed search of about 18 halvings finds it to a fraction of a pixel. HIDE then calls step 4b's own `obscurePlan`
with the two places, so the two always agree, Pixelate against Blur included (1957-1976). With a Zoom, HIDE redraws
the area from each region to the spotlight's centre. Blur, Pixelate, Sharpen and written filters all read the result.

**What is left.** Nothing in these three filters, with or without a Zoom. Two limits stand as they are today: inside
its feather a region hides only in part, and a region set to Blur softens and does not fully hide.

**Every way an old picture changes.** Only a clip with a region **and** one of the three filters, or with regions of
both kinds, and only here (worked out from the shader; FE1's proof holds each, §10.1):

| Filter on the clip | What changes | How far from the region, in the file's pixels |
|---|---|---|
| Blur | The fringe is mixed from hidden content, not from what it hides | Up to 24 for one at 100 %, 48 for four |
| Sharpen | The same | 2 |
| Pixelate | Blocks across the edge take the hidden colour | Up to half a block, 32 at 100 %, measured across or down |
| Any of them | A region's own soft edge (Feather) hides a little more | Inside the feather |
| None needed: a Blur region and a Pixelate region on one clip (found in FE1) | The Blur region no longer shows what the Pixelate region hides, where the Pixelate is the one that hides more | Inside the Blur region: up to 24 from what the Pixelate region hides, 34 with a Blur at 100 %, 54 with four |
| Any of them, with a spotlight's Zoom | The same strip, wider, beside everything the region hides through the lens | These distances times the Zoom, so at most double |

Two filters' distances add up. The clip's shadow, reflection and matte cut follow in the same places. Nothing else
moves: not the rest of the clip, a region's inside, Pixelate's blocks elsewhere, cropped edges, the lens, a cut-out's outline or any large
photo. A pixelated region is still not softened by a Blur (`spotlight-and-obscure.md` L3 stays), and Sharpen
still cannot bring back what a region hides (P22 stays).

**A limit to state on the page.** A filter can only work with what hiding left, but a region set to Blur leaves
some. A written filter that sharpens could make soft text clearer. Pixelate is the kind that hides.

## 4. FE2: a smooth Blur (#704)

**Why today's Blur shows ghosts.** It reads 13 places. Worked out on paper: while they are about 2 pixels from the
middle, one-pixel stripes keep a quarter of their contrast at most. Further apart they come back: 40 % at 3.4 pixels and
80 % at 4, where a true soft blur keeps none.

**The answer.** BLUR makes the picture, at its own size for a slight Blur and at half size above, with the key, Color
and the cursor applied to every pixel it reads, blurs it across and down, and the layer pass reads it once where it
used to read 13 times.

- **Up to 2.25 pixels of reach (a Blur of about 9 % or less): today's 13 samples, unchanged.**
- From 2.25 to 2.75 pixels (about 9 to 11 %) the two are mixed, before the copies come back. Both are equally soft,
  so no sharp picture shows through. That was the trial's fault at low strength.
- From 2.75 to 8 pixels (33 %), the full-size blur alone. Half size can only just be this slight: its own softness is
  about 1 pixel, and small text came out uneven and shimmered as it moved, so on 2026-12-31 the owner had slight
  Blurs, "from about 9 % to about 25 %", drawn at full size. Measured, the two sizes meet at 33 %, which the owner
  accepted on 2027-01-01 (§10.2).
- From there up, the half-size blur alone. It allows for the softness that halving itself adds.

**How strong (Q2).** Today's 13 samples at 100 % have a spread of about 10.9 pixels (worked out from their
weights). The trial's Smooth Blur had 24, more than twice as soft. The owner chose today's, for every Blur and for new
blurred backgrounds. They see it on real footage before it is final (FE2), and may change their mind until then. Blur
still grows with the clip, and two Blurs still combine (P15, P18). If they then pick the trial's strength, 9 % and below
cannot stay as they are, or the slider would jump: every Blur would change.

**Every way an old picture changes:**

| Clip | What changes |
|---|---|
| A Blur above about 9 %, or several that add up to it | The whole blurred picture: as soft as today, with the ghosts and streaks gone. Its shadow and reflection too, where its edge is soft |
| The same, on a matte track | The cut it makes, where its edge is soft; and anywhere, for a matte read by brightness |
| The same, with a region | Also the region's feathered edge |
| The same, with a recorded cursor and Motion Blur | The moving pointer is averaged along its path, then blurred |
| An action that ramps a Blur | The same, from the frame where it passes 9 % |
| Every blurred background | The first row. It is one Blur at 100 % (`core/src/edit_background.rs:123-127`) |

What does not change, because BLUR has the source's layout and is read at today's coordinate: Pixelate with Blur
keeps its flat, hard-edged blocks; a cropped clip still blurs in what lies past the crop; the spotlight's lens
still magnifies the blur; a cut-out's outline stays crisp; Sharpen still takes its detail from the unblurred
picture; a region's own Blur stays as the owner chose. A slightly blurred large photo is not resized.

**For written filters** the same blur is a **blur step** (§5). It can also run along a line, which is Directional
Blur: always at half size, in one or two passes, with neighbouring reads no more than two pixels apart, so fine
patterns do not turn inside out as they did in the trial.

## 5. The file

One text file, `<name>.fjfilter`: the trial's format (`tools/proof/filter_spike/CONTRACT.md`) with these
changes.

```wgsl
/*filter
{"format": 1, "name": "Soft Glow", "author": "…", "description": "Bright parts bleed light.",
 "settings": [{"name": "amount", "label": "Amount", "min": 0, "max": 1, "default": 0.5},
              {"name": "level",  "label": "From",   "min": 0, "max": 1, "default": 0.6}],
 "passes": [{"fn": "bright", "scale": 0.5},
            {"blur": {"reach": 24, "by": "amount"}},
            {"fn": "combine"}]}
*/
```

**Settings**, at most 12. Each has a `label` and optional `help`. Types: `number` (the default type),
`angle` (degrees), `switch`, `choice` (a list of names) and `color`. In WGSL a switch is 0 or 1, a choice
is its place in the list, and a colour is a `vec4f` already in the project's own colour space.

**`amount`.** A filter that lists a setting called `amount` is skipped when it is 0. So 0 always means
"unchanged" and costs nothing.

**Passes**, 1 to 4, each a function or a blur step. A blur step blurs what came before. `reach` is its
size in `frame.unit`s, at most 120, when the `by` setting is at its maximum; `angle` names an angle setting and
makes it a streak. The last pass is a function at full size, or a blur step.

**What a pass can read.** `picture`, `previous`, `settings`, and `frame`:

| Field | Meaning |
|---|---|
| `frame.size` | The cropped picture's size in the file's own pixels, the same at every Preview Quality |
| `frame.origin` | The crop's corner in the whole picture, in the same pixels. `pixel(uv)` is `uv * frame.size + frame.origin` |
| `frame.unit` | One 1080th of the picture's shorter side, uncropped. For text, shapes and graphics, of the canvas's **(Q3)** |
| `frame.frame`, `frame.time` | Frames and seconds since the clip's first frame |
| `frame.seed` | A whole number below 2^24 that differs from clip to clip |
| `frame.white` | Where ordinary white sits: 1, or HLG's lifted white in an HDR project |

`frame.unit` is how grain looks the same on a 4K clip and an HD one; today's Blur does not (P15). Because
`frame.size` is the clip's, a filter's marks ride with the clip when it is scaled or zoomed. Grain and lines are
placed by `pixel(uv)`, so they stay put while an action moves the crop. A fisheye follows the crop's centre, as
today's Vignette does (P16).

**Time** is a pure function of the clip and the frame (#119). The core computes the count, the seconds
and the seed (a hash of the clip's id, and the nest clip's for one inside a nest) and writes them in the
recipe. Nothing reads a clock. A split starts the right half's count again and gives it a new seed, so a
rolling line can jump at a cut. That is an accepted limit.

## 6. Safety

**The rule.** No WGSL reaches the graphics card except through one check, and only the check's own output
is ever compiled. The translated Metal is never saved in a project and never read from one.

Why it must be strict: the stall run showed that one runaway filter can disturb other apps' drawing, and
macOS named the wrong program. An error afterwards cannot be trusted to say which filter did it.

**What the check adds to the trial's:**

| Gap | Answer |
|---|---|
| Arithmetic and call depth | Count the **work** of one pixel: every expression and statement, times its loops, added up through every call. It saturates, so a 2^60 file is refused at once. Each counts by its kind and by how many numbers it works on, from one short table of measured weights: a read of the picture 20, `pow` 8, a sine 20, and an index into an array the whole array (WF-9 (x)) |
| Local arrays | At most 4,096 bytes of a file's own variables alive at once along any chain of calls, and no type larger than that |
| `override` | Refused by name, before translation |
| `discard`, `dpdx` and its family, workgroup and storage memory, atomics | Refused by name: each leaves a pixel undefined or differs between Macs |

The trial's other limits stay: 65,536 bytes, 64 reads and 1,024 loop steps for a pixel of a pass.

**A blur step is limited and counted.** Its reach is at most 120 units. It makes at most two passes of 35 reads
each, whatever the file says: a wider soft blur is drawn smaller (a quarter, an eighth and so on), never with more
reads, and a longer streak uses its second pass. It is counted in the filter's work at that full price. The Blur
filter itself never needs less than half size.

**The work limit's number is set in FE3a, by rule.** It covers a whole filter, all passes, by area.

- **It is 18,000**, which is 25 ms at 4K on the test Mac, an M6. One unit of work is one operation on one number, and
  takes 1,350 ns for a whole 4K frame there.
- The 25 ms comes from a limit of 100 ms for one filter at 4K on the slowest Mac Frame Job runs on, an M1 (macOS 26,
  Apple silicon: `project.yml:4-5,65`). Until someone runs it on an M1, the limit assumes an M1 is four times slower.
  That factor is a guess.
- The first rule also asked for four times the heaviest of the trial's twenty files. No number did both, so it went to
  the owner, who kept the 25 ms and accepts about 3.8 times the heaviest (2027-01-01). That is by time: `blur` takes
  6.58 ms. By count it fits about 2.9 times (6,270 of 18,000), which was reported to the owner and is not their choice.
- The count is a guard against runaways and not a model of the card. A filter at the limit takes from about half of
  25 ms to about twice; one that reads the picture far apart as often as it may, about 57 to 65 ms.
- Limits may later be raised, never lowered, so a filter that works keeps working. So it starts low.

**A limit for the whole frame. Moved to FE4a (WF-31)**, whose files can be heavy enough to meet it; until then nothing is skipped. Many filtered clips can meet in one frame. The work of each is known before
drawing. In the preview, when the total passes four filters at the limit, the filters nearest the back are
skipped, and the Filters section says `Too many filters at this moment to preview. The export draws them all.` An
export and `render_frame` skip nothing. Their passes are handed to the card in pieces, one filter at most in each,
so no single piece is long.

**naga's hidden loop counter stays on.** It is a second guard behind the check. With the blurs moved out
of the format it costs little (VHS 0.997 against 0.910 ms, measured). Turning it off later would change
pictures by up to half a 10-bit step (measured), so it is fixed from the first day.

**When, and what a person sees:**

| Door | What happens |
|---|---|
| Open a project | Every file in `filters/` is checked. The project always opens |
| A file changes on disk | Checked again. A bad one stops drawing at once; the last good picture is never kept, as it would hide the mistake |
| Import (Finder, From File…, a link) | Checked before anything is copied. Bad: `x.fjfilter cannot be imported: line 13: …`, and nothing is copied |
| Paste from another project | The filter's text travels with the clip and is checked. Bad: the clip lands, the filter does not draw, and its row says why |
| An agent's `write_filter` | Checked before writing. Bad: refused in the sentence, and the file keeps its old text |

**A project holding a filter that cannot draw**, because it is bad or missing: the clip shows without it, as
a clip does without a missing LUT (`looks-and-luts.md` P44). Its row says `This filter does not draw: line
13: this loop has no fixed count…`, or `This project has no filter named "warm-fade".` `render_frame` says
so beside the picture. An export stops and says why **(Q6)**, as for a broken graphic (G-8): `Clip 12's filter
"warm-fade" cannot be drawn: … Fix it, or take it off the clip.`

**New sentences** (the trial's stay as they are):

- `pass 1 does up to 1,048,576 steps of work for one pixel; at most N`
- `fn mix_all keeps 65,536 bytes of its own; at most 4,096`
- `a filter declares no override: strength; list it as a setting`
- `a filter does not use discard` · `a filter does not use dpdx`
- `pass 2 blurs by 1,000,000 units; at most 120`
- `pass 2 blurs by "glow", which is not one of its number settings`

**If the card still fails.** Today nothing reads a finished frame's status (`MetalRenderer.swift:405-410`).
With a written filter in the frame it will be read. On an error, every filter that was in that frame stops
drawing, in every window, until someone turns them on or Frame Job is opened again. An export in progress stops.
The cost is a false alarm when another app caused the error; the other choice is to hand the same filter to the
card again. The Filters section says: `The graphics card reported an error while filters were drawing, so these
filters are off. Another app may have caused it. Turn On`. This is a state of the app, not an edit: nothing is
saved and there is no undo step. But while they are off those filters cannot be drawn, so an export that
needs one is refused and says why (the design's reading of Q6, which did not name this case). So an agent gets the same switch, `turn_on_filters`, and `list_filters` says
when they are off.

## 7. naga, Metal and the crate

- **Crate.** A new `filter/` at the repo root, beside `graphic/` and under the same rule (G-2): bytes in,
  text out, no files, no clock. `core/src/ffi_filter.rs` is the only file that names it. It starts from the
  trial's `src/`, tidied.
- **Exports.** `rc_filter_compile(text, len, diag_out)` answers a handle; `rc_filter_describe` its JSON (the
  block, each pass's entry name, each setting's offset, reads, work); `rc_filter_metal` the Metal text;
  `rc_filter_free`. Rust, header and `ReelCore+Filters.swift` in lockstep. Work runs off the main thread.
- **naga 31.0.1**, pinned exactly. Licence: MIT or Apache-2.0. Its crates in the trial's build are MIT,
  Apache-2.0, Zlib, Unlicense or MIT, BSD, and Unicode-3.0 (one, for building); none is copyleft.
  `tools/licenses/acknowledgements.py` lists the core's crates by itself. It needs `filter` added to
  `FIRST_PARTY`, and a licence text for any crate that ships none (not checked).
- **Size.** The trial's whole command-line tool is 2.7 MB. The app grew by 3.2 MB (§10.3).
- **Deep nesting.** naga does not stop it: what stops parsing at 200 levels misses most ways to nest, and a stack
  overflow ends the app. The crate bounds nesting itself before naga reads the text (§10.3; WF-9 (h)).
- **Metal is compiled in the app**, on a background queue, when a file is first seen: at open, on a change,
  on an import. About 95 to 110 ms the first time and under 1 ms after (measured); macOS keeps that cache.
  Frame Job keeps the pipelines in memory by the SHA-256 of the text.
- **Waiting.** The preview draws the clip without the filter until it is ready, then repaints. An export and
  `render_frame` wait for it, up to 10 s, then refuse.
- **One text for an export.** An export pins the filters as they stood when it was asked for (G-13).
- **Upgrades.** A new naga may move pictures slightly, so a few pinned pictures guard it, as
  `graphic/tests/pins.json` does.

## 8. Speed and memory

At 4K, graphics-card time:

| | Measured in the trial | Here |
|---|---|---|
| One light filter's own pass, bench | 0.26 to 0.35 ms | The same |
| PREPARE, a full-size pass of the layer stage | The like step: 0.274 ms bench, 2.370 ms in the app (steps overlap, so these do not add up) | One, for a written filter. None for HIDE or BLUR |
| The route's three extra steps together | 0.448 ms bench, 2.968 ms in the app | Two extra. The trial's share for the export's buffer (0.976 ms) should go; its share for slow frames (1.214 ms) stays (estimate) |
| The full-size blur, 9 to 33 % | Not tried | Two passes over every pixel, at most 11 texels a side. Adds 1.23 to 1.91 ms on the bench (§10.2) |
| The half-size blur | 1.203 ms bench, 51 half-size reads | About 0.9 ms at 100 %, with 38; about 1.6 at the widest, with 70 (estimates). Adds 1.03 ms at 100 %, 1.43 at the widest (§10.2). It replaces 13 full-size samples |
| Today's Blur | Adds 2.210 ms in the app | Timed beside the new one (§10.2): 1.94 ms on the bench; in the app alike, but for full size near 33 % |
| HIDE | Not tried | A straight copy and the regions' boxes. Not timed |
| VHS, Glow, bench | 1.0, 1.2 ms | VHS as is; Glow less, with the blur step |

So a light filter **may be over 2 ms as the app reports it** while its own work is a third of a millisecond. Each
phase reports both, bench and app, and the owner reads them against the lines.

**Memory** (worked out). A full 4K texture at 16-bit float is 66 MB.

| | At 4K |
|---|---|
| A clip with HIDE | 66 MB, kept until 30 frames pass without it |
| A clip with a Blur | 33 MB, for two half-size textures; 133 MB below 33 %, for two full-size ones; 166 MB while an action crosses 33 % |
| A clip with written filters | 133 MB for one filter of one pass, 199 MB for two to four (as built, WF-28 (g); worked out). A filter's own earlier passes add theirs |
| Four clips with written filters in one frame | 199 MB when their pictures are one size: a clip's result is given back when the next clip's stage begins |
| A 48-megapixel photo | 384 MB for HIDE and 192 MB for a Blur, 768 below 33 %, on top of its own 384 |

The written filters' rows hold for a picture of fixed size (WF-27 (e)).

The pool keeps what the last 30 frames needed, except a written filter's targets (WF-27 (e)). A 6K clip needs about two and a half times as much. FE1 and FE2
measure the photo, and FE3b the filters, on an 8 GB Mac if there is one to hand.

## 9. The model and the product

**The list.** Written filters join `video.filters`, with the seven, as one stack:

```json
{"kind": "custom", "filter": "warm-fade", "settings": {"amount": 0.5}}
```

A choice is saved by its option's name, a colour as four numbers from 0 to 1, and **every number in `settings`
as a float** (WF-16): a pair of whole numbers ramps in whole numbers (`actions.rs`), and Swift writes `1.0` as `1`.

The seven stay built in and keep `{kind, amount}`, so their part of a project file does not change. Only
Blur's drawing changes (§4). The limit stays **four in all (Q4)**. It is now about speed: only the seven
still need the four slots `MAX_FILTERS` is about (`model_props.rs:432-439`).

**Files.** In the package, `filters/<name>.fjfilter`, named and kept as graphics are: not an undo step, watched
for changes, the last 10 texts kept (G-3, G-14, G-29). Watching and keeping come with FE4a; until then the app only
adds files and never replaces one (WF-21). A bundled filter is **copied into the project** when it
is added, so a later Frame Job never changes an old project's picture. If the project already has a file of that
name, the same text is used as it is; a different one is left alone and the copy is named `posterize-2` (G-16 (b)).
The folder is carried by every save, Save
As and Duplicate, by an untitled project's first save and its autosave (G-14), and by New Project from Range and
Make Vertical's copy; §10.4 has the table. A save that cannot read it fails (WF-21). All of that is in FE3b, because the next save deletes a folder missing from the save's list
(`ProjectDocument.swift:638-643`).

**Format.** The next version with FE3b (49 if it landed today; it is 48, `format.rs:19`), and another with FE7,
which saves a filter where FE3b refuses one. FE1 and FE2 need none. Older files load unchanged. An older Frame Job
refuses a newer file, as it does now. Loading checks shape only: the name, at most 12 settings, sane values.

**Ops.** `set_video` and `set_action_end` carry the filters' declared settings, filled in by the app and never
by a caller, as a graphic's `schema` is (G-4). The core checks name, type and range in its own words, and stores the
entry with every declared setting, one left out at its default. An entry whose filter was not declared passes only when
it is already there unchanged, so a clip whose filter's file is gone keeps its other edits (WF-17); one already there
unchanged passes even when its filter is declared (WF-23). When
`set_video` names a bundled filter the project lacks, the app copies it in first; a name the project has always means
the project's own. A new `rename_filter` op changes
the name in every clip **and every action's end**, in nests too, as one step. Deleting a filter is refused while a
clip or an action's end names it, and the sentence names them (G-27).

**Actions.** A list already ramps entry by entry, and an entry that names a different thing switches at the end
(`actions.rs:182-240`). `filter` joins `ENTRY_DISCRIMINANTS` (195). Numbers and angles then ramp; switches and
choices change at the end; colours blend as every colour does (G-43). That alone was not enough: an object whose `kind` or
`media` changes is held whole, and both are legal names for a setting, so inside `settings` that rule is not asked
(WF-18). An end's fifth filter and out-of-range
strength are refused (P27), which is **part of #886**. Its adjustment clip, ducking and zoom parts stay with that
issue. One of them meets Q5: #886 has an action's end refuse Blur, Sharpen and Pixelate on an adjustment clip, which
after FE7 takes them. That refusal stands until FE7 and goes there (the owner, 2026-12-31, WF-15 (c)). A project already saved with such an end still opens, and draws as it does now.

**Drawing is lenient.** A setting the file no longer has is ignored; a missing one takes its default. The row
says so.

**Inspector.** In Clip ▸ Picture ▸ Filters, Add Filter becomes a menu: the seven, the bundled ones, This
Project, From File…. Each filter's rows are made from its settings, as a graphic's are
(`GraphicSchemaRows.swift:191`), with Reset and mixed values. A written filter's row also has Open in Editor,
Duplicate as New Filter… and Show in Finder, and a line for its error.

**Agent tools**, each mirroring a control: `list_filters`, `write_filter`, `get_filter`, `filter_reference`,
`render_filter` (a clip's frame at several settings, with reads, work and milliseconds), `restore_filter`,
`turn_on_filters`, `delete_filter`, `rename_filter`, `export_filter`, `import_filter`. `set_video` puts one on a
clip. Each tool lands with its heading on the site's agent pages, or `make test` fails
(`tools/proof/docs_site_proof.py`, D4). In the Assistant, `export_filter` asks first, as `export_graphic` does. The
Assistant's paid test stays on hold; no phase needs it.

**Sharing.** The `.fjfilter` is the whole filter, so there is no package to build: Export… writes the file. The
Finder, From File… and a `framejob://filter?src=…` link open an import sheet like a graphic's, with the same
rules for links and for names already taken (G-47, G-49). The sheet shows the filter on the clip's own frame.

**Documents.** `docs/filters-api.md`, one reference in three places, with every example run by a test
(as `docs/graphics-api.md`); the site's Filters page and a new "Write a filter" page; `features.json`; spec
§4.3b, §5.2, §5.4, §5.6, §6, §7.1, §7.3, §7.5b, §7.9; the crate's own `CLAUDE.md`; the features book.

## 10. Phases

**Only FE1, FE2, FE3a and FE3b are approved for building (the owner, 2026-12-31 and 2027-01-01). The first three are
built (§10.1, §10.2, §10.3); FE3b is being built in three parts, saving, drawing and controls, each checked alone; the
owner approved FE2's before-and-after pictures on 2026-12-31 and 2027-01-01.** Each lands alone, with `make gate`, its own proof, its pages and
its record here. The first two need no new format and fix things the owner has already asked about.

| Phase | What the owner sees | Lands | Risk |
|---|---|---|---|
| **FE1 Hide first** | Nothing leaks past an Obscure region | HIDE, for Blur, Sharpen and Pixelate. #917 | Low. Few clips meet it, and only a strip beside what the region hides changes |
| **FE2 Smooth Blur** | Blurred backgrounds are smooth, with no ghosts | BLUR, for the Blur filter, full size while slight and half size above. #704 | Medium. Nearly every project with a Blur changes. Needs the owner's eye on real footage |
| **FE3a The checker** | Nothing | `filter/`, every limit, the exports. The format is whole, blur step included | Low. Nothing is drawn |
| **FE3b The engine, with bundled filters only** | Posterize, Threshold and Solarize in Add Filter, with settings that animate | The model and its format version, ops, recipe, the folder and everything that carries it, PREPARE and PLACE, inspector rows, the export's refusal; `list_filters`; the Filters page. #904 to #906, part of #886 | **Highest.** The saved format is fixed here. The only programs drawn are Frame Job's own |
| **FE4a Write your own** | Open a filter in an editor, save, and see it change. Errors on the row | Files anyone wrote are drawn. Kept texts and restore, live reload, the card-error switch, the whole frame's limit (WF-31); `write_filter`, `get_filter`, `filter_reference`, `render_filter`, `restore_filter`, `turn_on_filters`; the reference and the "Write a filter" page | **High.** The first programs Frame Job did not ship reach the card |
| **FE4b Look after them** | Rename, delete, duplicate; a pasted clip brings its filter | `rename_filter`, `delete_filter`, paste between projects | Low. The graphics' ways again |
| **FE5a Seven more** | Emboss, Edges, Fisheye, Mirror, Chromatic Aberration, Grain, Scanlines | #907, #908, #911 to #915 | Low, one by one |
| **FE5b The blurred three** | Glow, Directional Blur, VHS | The blur step is drawn. #909, #910, #916 | Medium. The speed risk |
| **FE6 Share** | Export…, the Finder, a link; a sheet of filters drawn on your own clip | The file type, the import sheet, `export_filter`, `import_filter` | Medium. Files from strangers; the check is proven by then |
| **FE7 The whole video (Q5)** | One grain or VHS over everything | Filters on an adjustment clip: what is behind it is copied, filtered, and mixed back by its strength and matte. A Filters section there, and a format version | Medium. It interrupts the frame's main pass |

**What holds between phases:**

- From FE3b to FE4a only a text that is byte for byte one of Frame Job's own is drawn. Any other file says `This
  version of Frame Job draws only its own filters.` So no one can lose a text before kept texts exist.
- Until FE4b, a clip pasted into a project without its written filter shows `This project has no filter named …`,
  as a pasted graphic does today (`copy-paste-and-paste-attributes.md` P19). A bundled filter is simply copied in.
- Until FE5b a file with a blur step says `This version of Frame Job does not draw a blur step yet.`

**Proofs** (in `tools/proof/`, over MCP, byte or pixel comparisons). "Every door" means the preview, a rendered
frame and an export. "The base" is the build before the phase.

- **FE1.** Two pictures that differ right up to a region's inside edge, Feather 0: 0 pixels differ outside it, for
  Blur at 100 %, four Blurs, Sharpen, and Pixelate at 10 and 100 %, at every door. With Feather, 0 differ where the
  pictures differ only under full cover. A recorded pointer under a region does not show outside it. Against the
  base: no pixel differs beyond §3's distances, on a cropped clip, one with a lens, one with Pixelate and Blur, one
  over 4,096 pixels wide, and a video and a still with Remove Background, each cropped and not. Every clip without
  both is the base's bytes. A texture that cannot be made drops the frame. **The leak test again with a spotlight at
  Zoom 2×**, the region half on the lens's slope, rectangle and ellipse, for all three filters: the pictures differ
  only in what the region hides on screen, and 0 pixels differ outside it. And again on turned and mirrored video,
  since regions are placed as shown and HIDE is laid out as stored. A Pixelate region over a Blur region: HIDE picks
  the winner step 4b picks. A 48-megapixel photo draws, and its memory is recorded.
- **FE2.** At 9 % the base's bytes. From there up, one-pixel and three-pixel stripes lose contrast steadily, with no
  rise between 9 and 17 %. Below where full size gives way to half, small text is evenly soft and a picture sliding a
  pixel a frame does not shimmer; the two sizes meet with no visible step. A picture of odd width and height does not shift, as half size could move it half a pixel.
  FE1's leak tests again, Zoom included. A blurred clip on a matte track makes the softened cut. Pixelate with Blur keeps one colour a block. The outline of a cut-out, cropped and not, is the base's.
  Today's Blur and the new one timed in turn, bench and app, at 4K. Before-and-after sheets on `samples/` footage for
  the owner. A `docs/manual-checks.md` row.
- **FE3a.** The trial's eighteen bad files, and one for each new limit, refused in their exact sentences: the 2^60
  file, the huge array and a blur step with a reach of 1,000,000 among them, none ever given to Metal. The twenty
  good files pass.
- **FE3b.** A project with no filter is the base's bytes. A do-nothing test filter, with no `amount`, is the
  unfiltered clip at scale 1, cropped and not. One picture at every door, SDR and HDR. Every row of §2's table. The
  region tests again, Zoom included. Old pixels left outside the crop's corner never show, in a filter's pass, a blur
  step or PLACE. Animated text makes few texture sizes. A one-second crop action makes one texture size, and a test grain stays put under it. A filter
  whose values are not numbers draws finite ones. Every save and copy keeps the folder. An end with five filters,
  saved by an older build, opens.
- **FE4a, FE4b.** Each door's sentences. An overwritten text comes back. A forced card error turns the filters off,
  and both switches turn them on. Rename and delete find a filter named only at an action's end, and one in a nest.
- **FE5 to FE7.** Speed against both lines with the four-filter stacks. A link's refusals. An adjustment clip against
  the same filter on a flattened clip.

Mutants: hide after the filter, test the region only where the pixel is, leave the lens out of HIDE, fall back when a texture fails, skip the
work count, count a blur step as nothing, size the texture by the crop, miss an action's end, read the wall clock.

**The thirteen** start from the trial's files and settings. Changes: Mirror gains its `amount` and which way
(#912); lengths move to `frame.unit` and places to `pixel(uv)`; brightness levels are read against `frame.white`; rolling and noise use
`frame.time`. Each filter's settings go to the owner as pictures in its phase. #119's refusal of Blur beside
Directional Blur is dropped: each now has passes of its own.

### 10.1 FE1's record (2026-12-31)

**What landed.** `Compositor+Hide.swift` and two fragment functions. A clip with a region and a Blur, Sharpen or
Pixelate filter draws those filters from a copy of its source in which the regions are already hidden, a
spotlight's Zoom and the recorded pointer included. Every other clip draws the bytes it drew and binds three more
textures. No saved format, core, recipe, op or agent tool changed.

**Where it differs from §2 and §3**, each the building agent's (WF-6 (e) to (i)):

- **HIDE is encoded where the layer is drawn**, with the pass suspended as a shadow suspends it, and not in a walk
  before the frame. `prepare` has one caller and the recipe has no id for a layer, so nothing in the core changed.
- **The pointer needed the cover in the layer pass.** HIDE writes it to a second attachment, bound at `texture(7)`.
- **HIDE is two passes, and a Blur region reads the first one's picture.** §3 had a region's own inside still drawn
  from the original. A Blur region's gather, widened by a Blur filter, then reads what a Pixelate region beside or
  inside it hides: 34 pixels away at 100 %, 54 with four, and 24 with no filter at all. HIDE's own Blur would have
  done the same. So HIDE draws Pixelate first, then Blur from that picture, and step 4b's Blur reads it at
  `texture(8)`; FE2's BLUR takes `texture(9)`. The rule holds for a clip with both kinds of region and no filter,
  the one old picture outside §3's first table that changes.
- **HIDE draws the whole texture** and discards what no region hides, in place of §3's boxes. A feathered ellipse
  much longer than it is wide reaches far past its box and its feather, so a box is not a safe bound.
- **"A region's inside does not move" holds to rounding only**: at most one level in 255 (B2 below).

**Measured** (`tools/proof/hide_first_proof.py`, on the base 0bbc82af; the run is in `tools/proof/README.md`):

- Two pictures that differ only in what a region hides whole are the same bytes outside it and in it, in a rendered
  frame, the preview and a ProRes 4444 export: one Blur and four, Sharpen, Pixelate at 10 and 50 %, a Feather of 40,
  a spotlight at Zoom 2 in both shapes, a video stored turned and one stored mirrored, a Pixelate region inside a
  Blur region with and without a filter, that clip moving with Motion Blur, its shadow, its reflection, filmed in
  3D, as a matte and in a nest, and a picture of 48 megapixels.
- A recorded pointer 6 pixels inside a region changes nothing outside it (0 of 255; unhidden, 72).
- 56 frames of clips HIDE does not touch, or must not move, are the base's bytes.
- 31 frames it changes differ from the base only within §3's distances, and under a region's full cover by 0 levels.
  One distance was short: under a Zoom of 2 Sharpen reaches 5 canvas pixels and not 4, because a sample there falls
  between texels. Pixelate at 100 % on a region at 100 % moves by one level at most: both blocks are 64 pixels, so
  the block that leaked already showed the region's own colour. At 50 % they show more.
- Memory, worked out: one copy of the source and a cover of two bytes a pixel, and a second copy when a Blur region
  meets a filter. At 4K in 8 bits that is 50 MB, or 83.
- Time, a whole frame of a 4K project in the preview (Apple M6, Release, three rounds by turns with the base): a
  clip HIDE does not touch pays nothing that shows. A plain clip 4.48 ms, 4.41 to 4.55 by round (base 4.60, 4.49 to
  4.72), a region alone 5.90 (5.95), a Blur alone 7.14 (7.23). Two macOS services were busy on the processor. A region and a Blur together 9.55 ms, and a Pixelate region inside a Blur region 8.38;
  the base was not timed on those two.

**Owed.**

- A Pixelate region with finer blocks beside one with coarser blocks: step 4b still reads a block's centre from the
  original, so a finer block within half a block of the other can show one colour from under it. Read from the
  code, not measured; no filter is part of it and #917 does not raise it (`spotlight-and-obscure.md` L10).
- How it looks on real footage: `docs/manual-checks.md` JOB-73.

### 10.2 FE2's record (2026-12-31)

**What landed.** `Compositor+Blur.swift` and three fragment functions. A clip whose Blur filters reach more than 2.25
source pixels together is drawn from BLUR, its picture blurred across and then down, and is as soft as it
was with no ghost copies. At or below that it draws today's bytes, and a clip with no Blur binds one more texture. No
saved format, core, recipe, op or agent tool changed. The owner approved the sheets before it was committed.

**It was first built at half size throughout.** On 2026-12-31 the owner approved the 50 % and 100 % pictures and
agreed to slight Blurs, "from about 9 % to about 25 %", at full size. So below 8 pixels of reach, a Blur of 33 %, the
third function draws BLUR at the picture's own size, and from there up every byte is what it was. The owner accepted
33 %, and the edge step below, on 2027-01-01.

**Where it differs from §2, §4 and §8**, each the building agent's (WF-7 (e) to (q)):

- **BLUR is encoded where the layer is drawn**, straight after HIDE, as HIDE is, and not in a walk before the frame.
- **Halving and the one read add 1.0 pixel² of their own**, as §4 reckoned, and the two passes are given that much less.
- **A texture is not always the picture's size.** A video's is its coded frame: on its side when the video is turned,
  and narrower or wider than the picture when its pixels are not square. Each pass's width is worked out along its own
  side of the texture, or such a video would be a third softer one way than the other.
- **Half size has a cost §4 did not name**: an edge's softness depends on whether it falls on an even or an odd column,
  by less the stronger the Blur. That is why slight Blurs are drawn at full size, where it does not.
- **The two sizes meet with no mix**, at the lowest of 25, 29 and 33 % where half size's shimmer is at most 3 of 255.
- **The clip's outermost pixel steps there by up to 11 of 255**, a limit the owner accepted: half size draws that row
  half a pixel from its place, at every strength.
- **§10's "one-pixel and three-pixel stripes lose contrast steadily, with no rise between 9 and 17 %" does not hold
  between 9 and 9.5 %, and no band would make it.** The thirteen samples alone rise there, 57 to 67 of 255
  across and 11 to 21 down (B4). At 9.5 % the mix has begun and this build draws 57 to 63 and 11 to 19. A mix that
  began just past 9 % would bring that 8 down to 6 (worked out). So the proof asks for no rise from 11.5 % up, where BLUR draws alone, and
  for at most 10 of 255 below. Without BLUR they come back by 180 of 255.

**Measured** (`tools/proof/smooth_blur_proof.py`, against the base 2e7a58a5; the run is in `tools/proof/README.md`):

| Blur | Wanted spread | After an even line | After an odd line | The two together | The base |
|---|---|---|---|---|---|
| 12 % | 1.30 | 1.31 | 1.31 | 1.31 | 1.35 |
| 15 % | 1.63 | 1.64 | 1.64 | 1.64 | 1.66 |
| 20 % | 2.17 | 2.17 | 2.17 | 2.17 | 2.20 |
| 32.8 % | 3.56 | 3.57 | 3.57 | 3.57 | 3.56 |
| 33.8 % | 3.67 | 3.59 | 3.74 | 3.66 | 3.68 |
| 50 % | 5.43 | 5.38 | 5.49 | 5.44 | 5.42 |
| 100 % | 10.85 | 10.82 | 10.87 | 10.85 | 10.83 |
| four at 100 % | 21.71 | 21.73 | 21.74 | 21.74 | 21.65 |

- Each is the root of an edge's variance, in the clip's own pixels, across; down is within 0.04 in this build. At full size, the
  first four rows, the two places are alike. At half size they are a fiftieth apart by 50 %.
- One-pixel strokes every 7 pixels have the same lightest level between each pair at 12 and at 20 % (E1). At half size it
  went 244, 252, 244, which is how "00:00:00" came to look like "00:08:00".
- **Shimmer** (W1): a picture of the editor slides one of its own pixels a frame, and each frame is compared with the one
  before moved one pixel. The largest difference, of 255:

  | | 12 % | 20 % | 25.5 % | 29.7 % | 33.8 % | 50 % |
  |---|---|---|---|---|---|---|
  | This build | 0 | 0 | 0 | 0 | 3 | 1 |
  | Half size throughout, as first built | 47 | 12 | 6 | 4 | 3 | 1 |
  | The base's thirteen samples | 1 | 0 | 0 | 0 | 0 | 0 |

- **Where the sizes meet** (J1), 33.1 against 33.5 %: from one pixel in, at most 3 of 255 on the picture of the editor
  and on three-pixel stripes, and 5 on the strokes. On the clip's outermost pixel, 11, 10 and 5. One more 1 % step of
  Amount changes the picture of the editor by 5.
- **The approved pictures did not change** (H1): 71 frames are the bytes of the app kept before this change, 52 of them
  blurred at 34 %, 50 %, 100 % and four at 100 % and drawn every way, a blurred background among them.
- A video stored 960 × 720 with 4:3 pixels is as soft across as down at 50 %, and 2.5 % softer across at 20 % (its
  stretch to the picture's width adds that). A 1279 × 719 picture's centre line moves 0.03
  pixels, and a video stored turned or mirrored is within one level of its upright twin.
- What a Pixelate region hides is in no byte of a frame, the preview or a ProRes 4444 export under one Blur, four, or one
  of 20 %, and a recorded pointer inside one changes nothing outside it at either size. A Blur region with a feather changes nothing past it.
- Moving with Motion Blur, in a shadow, a reflection, 3D, a nest and a nest's dissolve, the clip is the blurred
  picture. On an alpha matte track the cut is the blurred clip's own coverage. Pixelate with a Blur keeps one colour a block.
- 51 frames of clips with no Blur, and with one of 9 % or two of 6 % drawn every way, are the base's bytes. A cut-out's
  outline under a Blur at 50 %, and what a Blur region covers whole, are within one level of the base's.
- Memory, worked out: two textures, for a 4K clip 33 MB at half size and 133 MB at full, 166 while an action crosses
  33 %. They are kept for 30 frames after the last that used them, for each blurred clip drawn in a frame.

**The times** (2027-01-01, Apple M6, 3840 × 2160, `--timing`, three rounds by turns with 2e7a58a5; the other session
paused; macOS's `duetexpertd` held about one processor core throughout). Milliseconds added over a plain clip:

| | Bench, new | Bench, old | App, new | App, old |
|---|---|---|---|---|
| A plain clip, in all | 0.42 | 0.42 | 4.58 | 4.63 |
| 9 % (today's drawing) | 1.98 | 1.94 | 3.35 | 3.14 |
| 12 %, full size | 1.23 | 1.94 | 3.00 | 3.19 |
| 20 %, full size | 1.54 | 1.94 | 3.87 | 3.44 |
| 32.3 %, full size's widest | 1.91 | 1.94 | 4.73 | 3.58 |
| 50 %, half size | 0.83 | 1.94 | 3.48 | 3.27 |
| 100 %, half size | 1.03 | 1.95 | 3.33 | 3.40 |
| Four at 100 %, half size | 1.43 | 1.95 | 3.83 | 3.48 |

On the bench every Blur is inside the owner's 2 ms and four are inside 8 ms; the rounds agree within 0.003 ms. In the
app one Blur is over 2 ms, as the old one is, and four are inside 8. The app's rounds differ by up to 1.1 ms, so its
only difference that stands out is just under 33 %: about 1.1 ms more than the old Blur, larger in every round.

**Owed.**

- **Put to the owner 2027-01-01, no answer recorded:** a 48-megapixel photo with a slight Blur takes 768 MB (worked
  out), against 192 at half size. Nothing caps it.
- How it looks on real footage: `docs/manual-checks.md` JOB-74.

### 10.3 FE3a's record (2027-01-01)

**What landed.** The crate `filter/`: a file's text in, and out either its description and its Metal or one refusal in
a sentence, with every limit of §6 but the one for the whole frame. Then its way into the app: `core/src/ffi_filter.rs`
(`rc_filter_compile`, `rc_filter_describe`, `rc_filter_metal`, `rc_filter_free`) and `ReelFilter` in
`ReelCore+Filters.swift`. Nothing calls it: no file is looked for, no Metal is compiled by the app and nothing is drawn.
No saved format, op, recipe, tool or menu changed.

**Where it differs from §6 and §7**, each the building agent's but where it says the owner:

- **Nesting could crash the parser**, which §7 said it could not. The crate reads the text itself first, bounds it, and
  checks on a 16 MiB thread of its own (WF-9 (h), (i)).
- **naga does heavy work before any limit can see the file**: a few hundred bytes took more than 1 GB. An array's
  length, a type's numbers, the constants' values and the file's operators are held first (WF-9 (q) to (t)). The owner
  asked not to be overly cautious, so ordinary WGSL is let through where a rule can allow it.
- **The check runs in the app's own process.** One of its own, which would cap its memory from outside, was dropped for
  now by the owner (2027-01-01), to be looked at again at FE6 (WF-9 (u), WF-11 (g)).
- **The Metal text has a length limit**, and the work of a pass is counted by its area, by measured weights, and by
  every 16 bytes of a value that is copied (WF-9 (j), (k), (m), (x)).
- **The work limit keeps the owner's 25 ms** and gives up "four times the heaviest" (WF-9 (c)).

**Measured** (`tools/proof/filter_check_proof.py`; the run is in `tools/proof/README.md`):

- The crate has 64 tests, and the core 7 for the four exports: the 27 good files and the 48 bad ones answer through
  them what the crate answers, byte for byte.
- The proof has 12 rows, through the app's wrapper, all ok. Its ten mutants each fail exactly their own rows.
- `libframejob_core.a` went from 49,506,536 bytes to 55,683,256, and the Release app's executable from 49,887,376 to
  53,118,448, 3.2 MB more.
- `make rust` takes 26 s from nothing and 0.1 s with nothing changed.
- 17 packages are new to the core's lock, `filter` and naga among them, each at the version in `filter/Cargo.lock`; none
  that was there moved. The acknowledgements name them.
- **The work limit, settled the same day** from the card's times at 3840 × 2160 on a quiet Mac. Counting every
  expression once for each 16 bytes, as first built, made heavy arithmetic 12 times dearer a unit than `blur` and a
  large indexed array about 90 times. What each of the twenty counts now: `blur` 6,270, `blur_paired` 2,988,
  `directional_blur` 1,810, `vhs` 882, `glow` 852, `blur_half` 838, `directional_blur_paired` 819, `edges` 492,
  `directional_blur_half` 277, `blur_quarter` 178, `emboss` 169, `grain` 155, `posterize` 110, `fisheye` 107,
  `chromatic_aberration` 101, `threshold` 78, `solarize` 77, `scanlines` 71, `mirror` 35, `copy` 29. The blur step's
  reference counts 3,478. Those that were timed:

  | File | Work | ms | ms per 1,000 |
  |---|---|---|---|
  | `copy` | 29 | 0.93 | 32.07 |
  | `posterize` | 110 | 0.80 | 7.27 |
  | `blur_half` | 838 | 2.03 | 2.42 |
  | `vhs` | 882 | 1.60 | 1.81 |
  | `blur_step_reference` | 3,478 | 4.71 | 1.35 |
  | `blur` | 6,270 | 6.58 | 1.05 |

  A light file's price is mostly its pass's fixed cost, which the work does not count. `blur` fits the limit about 3.8
  times by time (25 ÷ 6.58) and about 2.9 by count (18,000 ÷ 6,270).
- **Small files of each kind, timed before the table was made and recounted by it**, with what each would take were it
  as long as the limit lets it be:

  | File | Work | ms | At the limit, ms |
  |---|---|---|---|
  | `arithmetic-1` | 6,280 | 11.6 | 33 |
  | `arithmetic-4` | 17,800 | 25.6 | 26 |
  | `arithmetic-10` | 40,840 | 59.3 | 26 |
  | `math-1` | 20,680 | 28.7 | 25 |
  | `math-2` | 38,920 | 51.5 | 24 |
  | `memory-1` | 63,050 | 36.3 | 10 |

  Scattered reads are not projected. `reads-4` (876, 6.5 ms), `reads-16` (3,084, 16.5) and `reads-32` (6,028, 28.3) are
  lighter than `blur`, too light to price. `reads-64`, four passes of 64, is the most a filter may read: it counts 11,916
  and took 57.3 ms, and about 65 with the rest of the limit spent on arithmetic.

**The confirming run** is `tools/proof/filter_timing.py --measure`, run once on a quiet Mac. It draws the heaviest file of
each kind the check accepts, and confirms the limit when the arithmetic, the maths and the memory each take at most
50 ms and the reads, 4 passes of 64, at most 65 (WF-9 (o), (w)). It prints `CONFIRMED` or `NOT CONFIRMED: <names>`.
The confirming run, 2027-01-01: CONFIRMED. At 4K, arithmetic 24.8 ms, maths 21.9, memory 4.7, scattered reads 55.5, each within its bound; `blur` 6.50.
`duetexpertd` held one processor core; the other session was paused.

**Owed.**

- A few pinned pictures against an upgrade of naga (WF-11 (b)). They come with drawing, FE3b.
- The check in a process of its own, at FE6.
- `clean.rs`, `scan.rs`, `types.rs` and `values.rs` have tests and no mutant: with one of their rules out, a test ends
  the process or takes 1 GB, so it names no row.

### 10.4 FE3b's record

**FE3b is built in three parts: saving, drawing, controls.** Saving did not fit one phase: 1a is how a filter is saved on a
clip and the core's rules, 1b the `filters/` folder, the three bundled files and everything that carries them. The
decisions are WF-16 to WF-20 for 1a and WF-21 to WF-24 for 1b. Drawing is four phases, 2a to 2d (WF-26); WF-25 and WF-26 are 2a's.
2b is three: 2b-1 the programs (WF-27), 2b-2 the stage that draws them on a clip (WF-28), and 2b-3 every door and who waits (WF-29).
All three are built, and so is 2c, what cannot be drawn (WF-30, WF-31). 2d, the gate, is left.

#### Part 1, phase 1a: how a filter is saved (2027-01-01)

**What landed.** Format 49: a `video.filters` entry may be `{"kind": "custom", "filter", "settings"}`. The core reads, writes,
checks and animates it. `set_video` and `set_action_end` have an argument, `filters`, for what each filter declares; no tool
publishes it and the app does not fill it yet. #886's two refusals: an action's end takes at most four filters, and a
strength from 0 to 1. The app reads the entry and writes it back whole, and its row in the inspector shows the saved name,
no Amount, and Remove. `FilterKind` and `FilterProps` moved to a file of their own first, as a pure move gated alone.

**Nothing a person or an agent can do puts one on a clip** (WF-20). `WrittenFilterGate` refuses any op that carries one, and
the recipe leaves one out of a layer. Drawing, part 2, removes both. A file made by hand with one opens, keeps it and draws
without it; an edit that sends that clip's whole filter list is refused.

**What is now permanent**, once committed. A project saved by this build has to be read by every later one:

- the word `custom`, the keys `kind`, `filter` and `settings`, and their order;
- a filter's name: lowercase letters, digits and `-`, starting with a letter or a digit, at most 63 characters, the name of its
  file;
- a setting's name: a letter, then letters, digits and `_`, at most 32 characters; at most 12 settings (the number can be
  raised later, never lowered);
- how a value is saved: a number or an angle as a number with a decimal point, a switch as true or false, a choice as its
  option's name, a colour as red, green, blue and opacity from 0 to 1;
- that a clip holds every setting its filter had when it was set, so a later version's defaults do not reach it. An option or
  a setting a filter renames is a different one to the clips that have it.

Not fixed by this phase: what the three bundled filters and their settings are called. Phase 1b, below, fixes that.

**Where it differs from §9**, each now said there: numbers saved as floats; the entry stored complete; what passes with no
declaration; `settings` walked with no discriminants; the saved name in the adjustment clip's refusal.

**Measured.** Three test files, 25 tests, in `core/tests/`: `written_filters.rs`, `written_filter_actions.rs`, `schema_v49.rs`.
`filter_saving_proof.py`: seven rows, four mutants (the run is in `tools/proof/README.md`).

**Accepted.** An end that no op wrote is evaluated as it is spelled, so two whole numbers there step in whole numbers.

**Owed.**

- `hide_first_proof.py`, `smooth_blur_proof.py` and `filter_check_proof.py` again at the end of FE3b.

#### Part 1, phase 1b: the files, and every save and copy that carries them (2027-01-01)

**What landed.** A project's `filters/` folder; the three bundled files, in the app's `Resources/Filters/`; and the two
ops' `filters` argument filled by the app. When `set_video` or `set_action_end` names a filter the project has no file of and
Frame Job has, the file is copied in first. The core keeps an entry equal to a stored one even when its filter is declared, so
a list sent back unchanged is never refused over a setting its file has since lost. The decisions are WF-21 to WF-24.

**Still nothing a person or an agent can do puts a filter on a clip.** All of it is reached only past
`-RCDevWrittenFilters YES`, which no Distribution build has (WF-24). With the switch off no file is written and no folder made.
Nothing is drawn, and the card is given nothing.

**What is now permanent**, once committed, in plain words. A saved project will name these, so every later Frame Job has to
know them:

- the three filters' file names: `posterize`, `threshold`, `solarize`;
- Posterize's two settings, called `amount` and `steps`;
- Threshold's three, called `amount`, `level` and `softness`;
- Solarize's two, called `amount` and `level`;
- that each of the seven is a number.

A range may widen later but not narrow. **Not permanent:** the words shown (Amount, Steps, Level, Softness), the
descriptions, how each filter looks, and the starting values, which may move until the owner has approved the looks in part 3.
Today: Amount 50 % in all three, Steps 5 (from 2 to 32), Threshold's Level 50 % and Softness 2 % (from 0 to 50 %), Solarize's
Level 60 %.

**The doors**, from the code. The rows are `filter_files_proof.py`'s.

| Door | What carries `filters/` | Row |
|---|---|---|
| Save, `save_project`, autosave of a saved project | `fileWrapper(ofType:)` → `filtersWrapper()`; `ownGraphics(in:)` | S1, S2 |
| The same save when `filters/` cannot be read | `filtersWrapper()` throws; the save fails and the package is as it was | S10 |
| The first save after the app made `filters/` in a saved package | `landFilter`'s date rule | A6 |
| Save As | the same wrapper, read from the old package | S3 |
| Duplicate | `duplicate()` writes through the wrapper; the copy's `filtersFolder` is filled from that package | S4 |
| An unsaved project's autosave, and one restored from it | the wrapper of its own folder, filled the same way | U1, S4 |
| The same when the autosaved package's `filters/` cannot be read | `filtersFolder` throws; the save fails and that package is as it was | S11 |
| An unsaved project's first save | the same wrapper; `filtersFolder` then follows `fileURL` | S5 |
| Move and Rename | nothing to copy: `filtersFolder` is worked out from `fileURL` | S6 |
| New Project from Range, saved and unsaved | `ProjectDocument.derived` → `carryFilters` | S7 |
| Make Vertical's copy, saved and unsaved | `verticalCopy` → `derived`; the saved one's save needs the date rule too | S8 |
| Those two when the source's `filters/` cannot be read | `carryFilters` throws; an error, and the copy is closed and its package removed | S12 |
| Consolidate Media | none needed: it writes `media/` only | S9 |
| Close of an unsaved project | `removeUntitledFilters()` | C1 |
| Open | reads `project.json` alone; the folder is not touched | S1 |
| Revert To a version | none of the app's: macOS puts the version it kept, a whole package with its `filters/` as it was then, in place of the live one, as it does `graphics/`. A file added since that version is not in the live package afterwards, and whether the newer state survives as a version is AppKit's and is not claimed here | none: a named limit |

An unsaved project's own folder is filled at its first use, with every file of the autosaved package or none (WF-21 (d)).

**Where it differs from §9**, each now said there or in WF-21 to WF-23: the folder is not watched and no old text is kept yet
(FE4a), and nothing is lost meanwhile, because the app only ever adds a file under a name nothing holds; the app declares a
filter only when the project's file is byte for byte one of its own; and a save that cannot read the folder fails, where a
`graphics/` that cannot be read is left out.

**Measured.** `core/tests/bundled_filters.rs` holds the three files to the check and to the names above, and two tests more hold
the kept entry, at a clip and at an action's end. `filter_files_proof.py`: 25 rows, ten mutants (the run is in
`tools/proof/README.md`). `make dist`: 49 of 49, the switch in Release's binary and not in Distribution's.

**Owed.**

- Parts 2 and 3. Part 2 removes the gate, the switch, D48 and D49 together. Part 3's Add Filter is the one door that can reach
  a numbered name (`posterize-2`), through `adoptBundledFilter`, which nothing calls yet; the probe holds its rule.
- Whether Revert To needs a row in `docs/manual-checks.md`, once a person can add a filter.
- A folder a person makes by hand in an open, saved project is answered by the next save with "changed by another
  application", until FE4a watches it.

#### Part 2, phase 2a: the recipe carries a clip's written filters (2027-01-01)

**What landed.** The frame recipe's layer holds its clip's written filters, in their place in the list and with each setting at that
instant, and a new key, `filter_frame`: the frame since the clip began, the time in seconds, the seed and the unit that §5's `frame`
promises a filter. The app reads both (`RecipeLayer.filterFrame`, `writtenFilters`). The decisions are WF-25 and WF-26.

**Nothing is compiled or drawn**, and every frame is the bytes it was. The gate and `-RCDevWrittenFilters` stay, so still nothing a
person or an agent can do puts one on a clip. A recipe with no written filter changed by exactly `"filter_frame":null` on each layer.

**Where it differs from §2 and §5**, each now said there or in WF-25:

- A layer has no id.
- The frame is counted between two positions on the canvas's grid, in project time. Counted from the clip's own time in ticks, which is
  what a graphic does, it repeats one number and skips the next at a rate such as 7 or 90 frames a second.
- A text, shape or graphic clip takes its `unit` from the canvas it is placed in, a nest's inside one, since it has no file to measure.
- An adjustment clip's layer has no written filter: the evaluator already drops one there (WF-19 (a)).

**Measured.** `core/tests/written_filter_recipe.rs`, six tests. `filter_recipe_proof.py`: two rows, six mutants.
`filter_saving_proof.py`'s O2 now holds that the recipe has the entry and the frames do not change; its `recipe-keeps` mutant went
with the rule it broke (the runs are in `tools/proof/README.md`).

**Owed.**

- 2b, the programs and the draw (2b-1, below, is the programs): our own texts, checked and compiled away from the main thread; PREPARE, the filters' passes and PLACE;
  §2's table; every door, which is one, `MetalRenderer.render`. `amount` 0 skipped, a missing setting's default, a choice's place,
  `frame.size`, `frame.origin` and `frame.white` are the app's there (WF-25 (e)).
- 2c, what cannot be drawn (WF-10 (a) to (c)) and the limit for a whole frame (§6).
- 2d, the gate, the switch, D48 and D49 gone; `set_video`'s description; the pinned pictures (WF-11 (b)); the timing command;
  `hide_first_proof.py`, `smooth_blur_proof.py` and `filter_check_proof.py` again.
- A graphic clip's own `frame` is counted the other way, and so can repeat a number at such a rate. It is shipped behaviour and was not
  changed here.

#### Part 2, phase 2b-1: a written filter's program (2027-01-02)

**What landed.** Frame Job's own filter texts become programs for the graphics card: each checked once, compiled on a queue of its
own, never on the main thread, and kept until Frame Job quits. A program lays a clip's settings out as the filter reads them, says
when `amount` 0 skips it, and draws its passes from one texture to another. `WrittenFilterPrograms.swift` and
`WrittenFilterProgram.swift`; the decision is WF-27.

**Nothing in the app asks for one yet**, and every frame is the bytes it was. The gate and `-RCDevWrittenFilters` stay.

**Where it differs from §2, §7 and §10**, each now said there or in WF-27:

- No corner and no steps of 64 pixels: a filter is handed a texture of exactly the cropped picture's size (§2, Size). In §10's FE3b
  proof, "Animated text makes few texture sizes" and "A one-second crop action makes one texture size", and the mutant "size the
  texture by the crop", hold only for a crop that moves. Nothing is left over outside a corner, so the row on old pixels has nothing
  to test.
- A filter's last pass draws into `rgba16Unorm` (§2, Format).
- A file with a blur step is refused with a sentence until FE5b; none of the three bundled files has one.

**Measured.** `filter_programs_proof.py`: fifteen rows, ten mutants (the run is in `tools/proof/README.md`), under Metal's own
validation. A do-nothing filter returns its input within half a 16-bit level at every texel of an 8 × 6 picture. A value that is not a
number, 2 and −1 come out 0, 1 and 0.

**Owed.**

- 2b-2, the draw: PREPARE, the filters in the list's order, PLACE, §2's table, every door, Preview Quality, the 6,144 cap; who waits for
  a program and what the preview draws meanwhile; the pool under WF-27 (e)'s rule, and the time a picture that changes size every frame
  costs; the timing command; `hide_first_proof.py`, `smooth_blur_proof.py` and `filter_check_proof.py` again, on Release.
- 2c and 2d as 2a's record has them.

#### Part 2, phase 2b-2: the stage (2027-01-02)

**What landed.** A clip's written filters are drawn where the clip is drawn: its picture upright, cropped and alone (PREPARE), each
filter over that in the list's order, and the result placed as the clip's own picture would be (PLACE). `Compositor+Filters.swift` and
`FilterPool.swift`, one call in `encodeLayers`, one line of the shader's vertex stage; spec §7.5d; the decision is WF-28. The draw did
not fit one phase, so the doors are 2b-3's.

**The app still draws none.** A filter is found by name in the project's `filters/`, and nothing hands the compositor that folder yet, so
every frame is the bytes it was, a hand-made file's included. The gate and `-RCDevWrittenFilters` stay.

**Where it differs from §2**, each now said there:

- The flag is 3 in `hideBound`, a value HIDE never writes, and only the vertex stage reads it. The layer's block is still 656 bytes.
- Every target is the cropped picture's size, each side rounded to the nearest pixel. There is no corner to stop at.
- The pool keeps what the last frame used, not the last thirty's.

**Measured.** `filter_draw_proof.py`: eleven rows and its frames, eight mutants, under Metal's own validation, every difference in 255ths.

- A do-nothing filter at rest, uncropped, cropped and with round corners, is within 0.13 of the clip with none, and within 0.25 on a
  linear-light canvas.
- Turned 30° at half size, with and without a reflection, within 0.94 everywhere but two places. At a cropped edge the one-pixel rim
  differs by up to 125 on one-pixel lines: the unfiltered clip's samples there reach past the crop, the filtered one's stop at it
  (WF-28 (i)). In a clip of straight alpha, along the line where opaque meets clear, color differs by up to 64, over 60 to 203 pixels of a
  small frame, and alpha by 0.13 (WF-28 (j)).
- A filter between two others, at half opacity with round corners on a linear-light canvas, is within 0.04 of the picture worked out.
- **Time** (`--timing`, 2027-01-02, Apple M6, 3840 × 2160, two runs; the other session paused, two macOS services held about three
  processor cores). Milliseconds on the card over a plain clip, which takes 0.43 to 0.54: one filter 0.69 to 0.88; four 1.81 to 1.93;
  four in a fixed crop 1.67 to 1.78; four in a crop whose size changes every frame 4.78 to 4.85. All are inside the owner's 2 ms and
  8 ms. Encoding takes 0.3 ms or less.

On Release, `hide_first_proof.py` and `smooth_blur_proof.py` pass 28 of 28 each and `filter_check_proof.py` 12 of 12. Against the base's app,
754f7afd, no pixel moved: 56 and 51 frames are its bytes (`--base`, B1 of each), and so are HIDE's B2 clips. HIDE's B2 and BLUR's B4 fail
against that base and cannot pass against any since FE2: each asks that the picture HIDE or BLUR changed differ from the base's.
`filter_check_proof.py` had not built since 2b-1, whose `Described` was also the name of its probe's own type, and a comment in
`BundledFilters.swift` had failed its S1; both are mended.

**Owed.**

- 2b-3, every door and who waits: the folder handed to the compositor and its programs made ready off the main thread; what
  `render_frame`, Save Frame and an export wait for, and the preview's refresh when a program is ready; whether a failed compile is tried
  again; a row for a wait that runs out; the app proof at every door with §2's table, HLG, linear light and Preview Quality, which also
  shows that `encodeLayers` calls the stage, since this phase's probe calls it directly.
- The same timing inside the app (2b-3).
- 2c and 2d as 2a's record has them.

#### Part 2, phase 2b-3: every door and who waits (2027-01-02)

**What landed.** A project's `filters/` folder reaches every composition, so a written filter on a clip is drawn everywhere Frame Job
makes a picture. The decision is WF-29. `Exporter+Filters.swift` and `EditorViewController+Filters.swift` are new; the folder is published in
`publishReverseResolution`. The gate and `-RCDevWrittenFilters` stay, so without that switch only a hand-made file's filter is drawn.

**What each door does.**

| Door | A filter still compiling | A filter whose compile failed |
|---|---|---|
| The preview, playing or paused | Left out; a paused frame is composed again when it ends | Left out |
| `render_frame`, Save Frame | Waits for the frame's filters, 10 s in all | Compiles it once more |
| An export, GIF and APNG included | Waits for every file in the folder, 10 s in all, and hears Cancel | Compiles it once more |
| Each GIF and APNG frame, `snapshot_ui`, look thumbnails, the two canvas picks | Waits for the frame's filters, 10 s in all | Left out |
| A sound file's export | Does not wait | Does not ask |
| New Project from Range | Carries the filters before its window, whose one publish then has them | As any project |

Frame Job's own three texts are compiled, off the main thread, when the first project with a `filters/` folder opens, so a wait is rare.
Past a wait the picture goes on without the filter, and one line in the log says so.

**Two holes closed.** A queued export of a package that is moved, and of an unsaved project that is closed, each keep their filters. One
being written when its package moves starts again.

**The design's two open points, settled.**

- An export waits for every file in the folder, not only for what its range draws: the simpler one. FE4a revisits it.
- **`render_frame {max_width}` filters the full-size picture, then makes it small.** Two pictures whose 2 × 2 blocks have one mean came out up
  to 134 of 255 apart at half width; had the filter worked on the small picture they would be one. So a small frame is the full frame
  scaled down, and nothing was changed.

**Measured.** `filter_doors_proof.py`, in the app, at `render_frame`, the preview and an export: §2's table, crops, corners, opacity, the
order, four filters, HLG, linear light, Preview Quality Half, the waits, the retry, a texture that cannot be made, a move, a close, a
save and a copy. Ten mutants, and three more in `filter_programs_proof.py`. A project with no written filter, and one whose `filters/` holds a file no
clip uses, are a38762dc's bytes at all three doors (B1). `hide_first_proof.py --base` and `smooth_blur_proof.py --base` cannot say that:
their B2 and B4 fail by design against any base since FE2.

**A fault found in the three bundled filters, and fixed** (WF-29 (i)). Under Remove Background, A and B were one picture at `render_frame`
and two in the preview and the export. The doors agreed: `render_frame`'s PNG has 8 bits, which hid it. 8 pixels of 640 × 360, all on
the cut-out's outline where alpha is under 0.0001, differed by up to 0.02 of a 255th, and ProRes spread that to 93 pixels and up to 0.6. Each
filter divided by an alpha of at least 0.0001, so there a color read darker than it is and fell on the other side of Posterize's step. With
0.000001 D12 is one picture at all three doors. It was not the mask, which for a still does not follow the picture (CO-44 is for video), and with no
filter a38762dc's app draws the same bytes at each door.

Two rows are measured another way than planned. A spotlight's Zoom mixes neighboring pixels, so D9's pictures are alike there. A dissolve is two draws
whose weights add up to 1 only to a rounding, which at pure white is a half float's last step: 0.12 of a 255th in the preview, up to 29 in the export
once ProRes has compressed full-contrast noise, nothing at `render_frame`. It needs no filter: a still already stepped, dissolved to itself, has the same two
pictures in a38762dc's app. The noise pair holds no pure white and shows it only once Posterize has made some. So D7 holds every frame of A to B, filtered, to
that unfiltered dissolve's bytes.

`filter_files_proof.py`'s S11 changed: an unsaved copy's folder is now filled when its window opens, so a package that cannot be read after
that no longer stops its first save, which has every filter: the row asks for that, then removes the filled folder and still finds the save
refused. S13 is new: an unsaved New Project from Range that fails after its filters were carried leaves no folder of them.

**Limits** (WF-29 (g)): a document with no window publishes its folder at its first edit; after a first save the temporary folder, which
holds the same files, is read until the next edit; a folder made by hand is seen at the next edit; `snapshot_ui` pins none.

**Not driven:** Save Frame, which shares `renderFrameReported` with `render_frame` and passes the same arguments.

**Owed.**

- **Over the owner's lines in the app in two cases, which they accepted on 2027-01-02** (`filter_doors_proof.py --timing`, two runs of three rounds,
  Release, Apple M6, 3840 × 2160; the other session paused, macOS's own services busy). The mean time of a whole frame in the
  preview over a plain clip, which takes 4.74 and 4.88 ms: one filter +2.82 and +3.03 (the line is 2; the old Blur adds 3.1 to
  3.6, §10.2); four +4.49 and +4.31, and in a fixed crop +4.23 and +4.25 (the line is 8); four in a crop whose size moves every
  frame +9.34 and +8.33 (the line is 8), its rounds from 9.75 to 17.42 ms (#922). At least 98.7 % of frames were composed in every case.
- 2c: what the app says of a filter it cannot draw, and the export's refusal. Both waits already answer the list (`UndrawnFilter`).
- 2d: the gate, the switch, D48 and D49 gone.
- A Distribution build compiling a filter's Metal text at run time (§13).

#### Part 2, phase 2c: what cannot be drawn (2027-01-02)

**What landed.** Each reason a written filter is not drawn has one plain sentence, at every place that shows or writes it. The decision is
WF-30; the words are in `WrittenFilterTrouble.swift`, and the filters an export's range can show in `filterUses` (`Exporter+Filters.swift`).
Still reached only past `-RCDevWrittenFilters YES` or by a hand-made file, and nothing is added to the drawing of any frame.

| Door | A filter that cannot be drawn |
|---|---|
| The preview | The clip without it; its row in Clip ▸ Picture ▸ Filters says why, and nothing while it compiles |
| `render_frame` | The picture without it, and `Clip 12's filter "N" is not drawn: …` beside it |
| Save Frame | The picture is saved without it, then a sheet says the same sentence |
| An export, GIF and APNG included | Refused before anything is written: `Clip 12's filter "N" cannot be drawn: … Fix it, or take it off the clip.`, or, when only the wait ran out, `… Export again in a moment.` |
| A sound file, or a range that shows none of it | Goes on |
| Each GIF and APNG frame, `snapshot_ui`, look thumbnails, the two canvas picks | Without it, saying nothing |

The reasons: no file of that name, or no folder; a text that is not Frame Job's own; a compile that failed; a wait of 10 s that ran out. A
blur step's sentence is ready for FE5b.

**For the owner: Save Frame saves the picture and then says why; it does not refuse.** That is what it does for a cut-out whose masks were
not ready, and a broken graphic or a missing LUT does not stop it either. It is the agent's choice.

**What counts as shown.** A clip with its picture on and its track not hidden, the core's own rule; an action's end when the action starts
before the range ends; and a nest whole, whatever its clips' times. So an export can be refused for a filter in a part of a nest the range
does not reach, as it can for a graphic (G-8), for an action that ends past the range, and for a clip's own list that an earlier action has replaced.

**The whole frame's limit is not built** (WF-31; §6). The three bundled filters count 128 (Posterize), 95 (Solarize) and 86 (Threshold) of the
18,000 one filter may, so the limit is over 500 filter draws in one frame away. FE4a builds it.

**Measured.** `filter_undrawn_proof.py`, in the app: every reason at the row, `render_frame` and an export; a GIF; a range that does not show
the filter; a sound file; a folder that cannot be read and one that is gone; a filter named only at an action's end inside a nest; and the
sentences gone once the file is back, the filter is taken off or the compile works. Six mutants. `filter_programs_proof.py`'s U1 to U3
hold the words, `filterUses` over eighteen projects and the counted work, with four mutants.

**Not driven:** the Export… sheet, which runs the queue's `Exporter.export`; and Save Frame's sheet, whose sentences are `render_frame`'s.

**Owed.**

- A `docs/manual-checks.md` row for the inspector's row and Save Frame's sheet, once 2d lets a person reach them.
- 2d: the gate, the switch, D48 and D49 gone.
- A Distribution build compiling a filter's Metal text at run time (§13).

## 11. The agent's defaults

None of these is the owner's decision. They were settled here so the owner need not; say if any is wrong. 8 and
15 were shown to the owner on 2026-12-31 with no objection, and stay defaults.

1. A written filter runs on the clip's own picture before it is placed, after the grade (§1, §2).
2. Hidden regions, the crop and the cut-out come before every written filter.
3. A filter cannot draw outside its clip or read anything but the clip.
4. Results are cut to 0 to 1 between filters. Nothing brighter is carried to the canvas.
5. A light filter keeps its own pass. The hidden loop counter stays on.
6. A written filter works on at most 6,144 pixels a side. A 5K or 6K screen recording is untouched; a larger photo or
   graphic softens a little. Today's seven never do that to a picture they leave sharp.
7. Preview Quality makes written filters cheaper and only approximate. At Half or Quarter a zoomed-in clip with one
   looks softer than the same clip without. Exports are exact.
8. The seven stay built in. A person cannot open and change them.
9. A bundled filter is copied into the project, so it never changes underneath it.
10. Twelve settings, five types; the file ending `.fjfilter`; a blur step reaches at most 120 units.
11. Blur is a step Frame Job supplies, drawn at half size. The owner looked at the trial's pictures and preferred half
    to quarter (#903); that was not one of the six answers. The Blur filter is at full size below 33 % (the owner,
    2026-12-31 and 2027-01-01, WF-7).
12. A Blur of about 9 % or less keeps today's drawing, so those pictures do not change.
13. Files are not undo steps; the last 10 texts are kept.
14. No code editor in Frame Job: a filter opens in the person's own, as a graphic does.
15. A graphics-card error turns off the filters that were drawing, in every window, even if another app caused it (§6).
16. A preview with too much filter work at once skips some and says so. An export never does.
17. A light filter's speed is reported both ways (§8).

**Not in this road map:** filters that see earlier frames (trails, echo), more than one picture, sound, a
person's own pictures inside a filter, a gallery, and filters on transitions.

## 12. The decisions recorded (spec §11, `written-filters.md`, 2026-12-31, before any code)

Each entry marks what the owner chose and what is a default. A phase that measures or changes something amends its entry.
FE3b's are WF-16 to WF-28 so far, in `written-filters-2.md` (§10.4).

- **WF-5** the three pieces, and where a filter draws (amends R5-1 for filters)
- **WF-6** hide first (Q1), for Blur, Sharpen and Pixelate; closes #917 (amends #724 (a)'s last sentence, which left
  Pixelate's snap alone, and (d)'s, on Blur; `spotlight-and-obscure.md` L2)
- **WF-7** the Blur, its width (Q2), its two sizes and where they meet, and what stays at 9 %; closes #704 (`filters.md`
  L1, retired, and P29)
- **WF-8** the file format, version 1, and what `frame` holds (takes #119's clock and seed; Q3 replaces its screen grain)
- **WF-9** the check, its limits, the blur step's price, the work count's rule, the frame's limit, raise-only
- **WF-10** what a filter that cannot draw does in the preview, a rendered frame and an export (Q6); the card-error switch
- **WF-11** the `filter/` crate, naga's pin and upgrades (extends G-2)
- **WF-12** the model, the format version, the four (Q4), and the actions
- **WF-13** the files, their names, history and copies (G-3, G-14, G-27 to G-29 for filters)
- **WF-14** sharing: the file, the sheet, the link (G-47, G-49 for filters)
- **WF-15** filters on an adjustment clip (Q5; amends GR-6's filter rule and its inspector, choice 4b)

Pixelate's leak (§3) is already on #917.

## 13. Not verified

- Every estimate in §8. They are worked out from the shader, not run. (§3's distances were held against the base in
  FE1, §10.1, and §4's changes in FE2, §10.2, with its times. The app's growth in size was measured in FE3a, §10.3,
  which also bounded and tested deeply nested text, WF-9 (h).)
- How much slower an M1 is: the work limit (§10.3) takes it as four times.
- Whether a value that is not a number is always caught, given how Metal may optimise the test.
- Any Mac but the trial's. That storing into `rgba16Unorm` makes a value that is not a number 0 (WF-27 (f)) was seen on this one.
- A Distribution build compiling a filter's Metal text at run time. It is signed with the hardened runtime; no build of it has tried.
- The stage's time at 4K inside the app (§10.4, 2b-3's "Owed"). That the layer pass with everything off returns its
  input was shown by a probe: within 0.25 of a 255th at rest.
- How a filter's clock reads across a transition's overlap.

## 14. Objections answered

The independent review's 22 findings, each checked against the code. None is declined whole. Where the answer is not
the one the review proposed, the table says so.

| Finding | Answer | Where |
|---|---|---|
| S1 Remove Background beside a Blur | Accepted. The cut-out reads the original source at today's coordinate, from FE1. No second coordinate is needed, because HIDE and BLUR keep the source's layout | §1, §2, §10 |
| S2 Pixelate leaks too | Accepted; confirmed at 1847-1853 and 1918. HIDE covers it | §3, §10 |
| S3 Old pictures change more than was said | Accepted. The design changed so that the three cases no longer change, and what does is listed | §3, §4, Q1, Q2 |
| S4 The 4,096 cap softens photos and recordings | Accepted. FE1 and FE2 resize nothing. Written filters: 6,144, in place of the review's 4,096 | §2, §11 |
| S5 A blur step with no limit | Accepted. Most reach, most reads, and counted. One part differs: a long streak uses a second pass and not a smaller size, which would soften it sideways | §5, §6, §10 |
| S6 A moving crop makes new textures | Accepted, with the review's fix | §2, §5, §10 |
| S7 Q5 reverses a choice of the owner's | Accepted | Q5, §10, §12 |
| S8 FE3b cannot land alone | Accepted. It ships bundled filters only, and the folder everywhere; writing is FE4a, with kept texts | §10 |
| M1 One flag in the vertex stage is not enough | Accepted. FE1 no longer needs the flag; for PLACE both stages read it | §2 |
| M2 The work limit fits one fast Mac | Accepted. An M1 target and a limit for the frame. The M1's speed is a guess | §6, §13 |
| M3 Q1 lacks two options | Accepted | Q1 |
| M4 Q6 gives one precedent | Accepted. Both are named and the line is gone | Q6 |
| M5 Costs understated | Accepted. BLUR no longer needs PREPARE; totals given; both Blurs timed | §8, §10 |
| M6 Only part of #886 | Accepted | §9, §10 |
| M7 Add Blurred Background's strength | Accepted | Q2 |
| M8 Names at an action's end | Accepted | §9, §10 |
| M9 The card-error switch is a silent choice | Accepted. Narrowed to the filters in that frame, listed, and given a tool | §6, §11 |
| N1 A failed texture | Accepted. The frame fails | §2, §10 |
| N2 FE7's own format version | Accepted | §9, §10 |
| N3 Q3 reverses #119 | Accepted | Q3, §12 |
| N4 Preview Quality and zooms | Accepted | §11 |
| N5 Q2's answer and its deadline | Accepted | Q2 |

**The second review** (R1 to R3, a missing entry, and notes for the phases). All accepted. I worked
both calculations out again: the lens example agrees, and so do the stripes, except that upright ones keep 25 % at 9 %
where the review's level ones keep 7 %.

| Finding | Answer | Where |
|---|---|---|
| R1 A spotlight's Zoom lets hidden picture out | HIDE runs the lens backwards and uses step 4b's own test. No case is left over | §3, §10, Q1 |
| R2 Q2 is untrue for the trial's strength | Said of A and B only; C changes every Blur | §4, Q2 |
| R3 The switch-over is too high | Moved from 12 to 17 % down to 9 to 11 % | §4, §10, §11, Q2 |
| The matte track was missing from FE2's list | Added | §4 |
| Notes for FE1: #724 (a), large photos, turned video, the same winner | Added | §3, §8, §10, §12 |
| Note for FE2: odd sizes | Added | §10 |
| Notes for FE3b: old pixels, animated text, a name already taken | Added | §2, §9, §10 |
