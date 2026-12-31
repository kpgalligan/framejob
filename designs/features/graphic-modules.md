# Graphic modules

Covers: Graphic modules
Decision records: `designs/spec/11-decisions/`: `graphics.md` (G-2, G-3, G-5, G-6, G-11..G-15,
G-19 (c)), `graphics-2.md` (G-20..G-25, G-29), `graphics-3.md` (G-31), `graphics-6.md` (G-45),
`assistant.md` (AI-21), `precision-3.md` (PR-15), `deepening-7.md` (#831), `deepening-8.md` (#731,
#759); `designs/adr/roadmap-10-graphics.md`, `designs/adr/svg-motion-plan.md` (the owner's proposal);
issue #39 (the owner's answer of 2026-12-30); issue #562 (the owner's answer of 2026-12-31)

## Intent
The person Frame Job is for publishes video, is not an editor, and has AI do the parts an editor
does by hand, "motion graphics among them" (MAP.md, the owner, 2026-12-29). A graphic module is how
that happens: the Assistant, or an agent the person connects, writes one small JavaScript file that
draws the graphic, looks at its frames and places it; MAP.md calls this "critical to motion
graphics". A person can also write or change the file by hand, in any editor. The owner's proposal
wanted a module that is deterministic, sandboxed, "easy for an LLM to write", permissively licensed
and free of external services (`svg-motion-plan`, 2026-09-24). Inserting a graphic, its properties
and its files' management are "Motion graphics"; the shipped set is "Bundled graphic templates".
How good a first result must be, and what the person sees while it is written, are not recorded;
see Open.

## Promises

*The module*
- P1 [owner asked 2026-09-24, svg-motion-plan] A graphic is drawn by code: a module's
  `render(frame, props, ctx)` returns one SVG picture for each frame, and the module may declare
  `meta` and `schema`. Whoever wrote it, it is an ordinary file in the project that a person, the
  Assistant or an agent can open and change (X4).
- P2 [agent, G-11] A module is one file of plain JavaScript with no build step: not TypeScript or
  JSX, and with nothing to import, the standard library being global. `API.d.ts` gives an editor
  its types.
- P3 [agent, G-3] A module's name is lowercase letters, digits and `-`, starting with a letter or a
  digit, at most 63 characters. A `.js` file in the folder with any other name is skipped, and
  said so under "In the graphics folder" (Motion graphics P22).
- P4 [agent, G-45] Every `meta` key is optional: `name` titles the graphic, `durationInFrames`,
  `width` and `height` give a new clip its length and size (Motion graphics P13, P14), and
  `category` and `description` file it in the Insert Graphic sheet, under Other with no category.
- P5 [inferred] `ctx` gives every frame its `fps`, `time`, `durationInFrames`, `progress` (0 to 1,
  held at 1 past the graphic's length), `width`, `height` and the project's `canvas`. `frame` is a
  whole number counted from the graphic's first frame (Motion graphics P25, P26).

*The schema*
- P6 [agent, roadmap-10-graphics] A schema declares at most 64 properties, each a `string` (at
  most 4,096 characters), `number`, `boolean`, `color`, `enum` (1 to 32 options) or `asset` (a
  picture in the project), with a `default` of its type. Each is a row in Properties and a value
  in `props` (Motion graphics P19 to P21).
- P7 [inferred] A property's key is letters, digits and `_`, starting with a letter or `_`, at most
  32 characters; `label`, `help` and `animate: false` are optional (Motion graphics P33). A schema
  that breaks a rule does not compile, and the error names the rule.
- P8 [agent, G-12] A colour is `#rgb`, `#rgba`, `#rrggbb` or `#rrggbbaa`, `rgb()`, `rgba()`,
  `hsl()`, `hsla()`, one of 147 CSS names or `transparent`. A value out of range is refused, never
  clamped, in a property and in `interpolateColors` alike; a stored colour is lowercase hex.
- P9 [agent, G-25] A `color` default that is not a colour does not compile:
  `schema.<key>.default "<text>" is not a color`. `props` receives a default as the module wrote it.

*The sandbox and its limits*
- P10 [owner asked 2026-09-24, svg-motion-plan] `render` is pure: `Math.random()` throws and names
  `random(seed)`, `Date` is frozen at 1 January 2000, and a module has no network, no files and no
  imports. Motion graphics P2 (the same frame is the same pixels) rests on this.
- P11 [agent, G-5] Because a module can reach nothing, one that came from someone else is safe to
  open. `eval`, `new Function` and `performance` are gone too.
- P12 [inferred] A module is not in a browser or Node: no `document`, `window`, `<canvas>`, timers
  or `console` (`console.log` stops the frame with "ReferenceError: console is not defined"), and
  `render` cannot be `async`. To see a value, the module draws it or throws it.
- P13 [agent, G-5] Each module has 64 MB of memory and a 1 MB stack. Over either, or over a
  frame's time (250 ms in the preview, 2 s in an export and `render_frame`), that frame is an
  error and never a hang (Motion graphics P6).
- P14 [inferred] A module's top level has 250 ms when it compiles. `render_graphic` gives each
  frame an export's 2 s, so a frame that draws on a contact sheet can still run over in the
  preview.
- P15 [agent, G-20] `render` may return at most 8 MiB of SVG; a longer string is that frame's
  error, naming its length.
- P16 [inferred] `render` must return a string that starts with `<svg`. Anything else is the
  frame's error in a sentence that says what came back, such as "render returned undefined at
  frame 12 — did you forget `return`?".

*What draws*
- P17 [inferred] Most of SVG draws: shapes, paths, text, gradients, patterns, clip paths, masks,
  markers, `<use>`, text on a path, filters, opacity and blend modes inside the graphic, style
  sheets, and pictures in PNG, JPEG, GIF, WebP, SVG and SVGZ.
- P18 [inferred] A problem with one part of a picture is a warning, and the frame draws without
  that part (X1's twist: not refused, but said): an `<image>` that names no project picture or
  holds a `data:` URL, a file that is not a picture, a font family the project lacks, an SVG
  whose size is not the graphic's. SVG that cannot be read at all is an error.

*Fonts*
- P19 [agent, G-6] A graphic draws only with the seven families bundled with Frame Job (Anton,
  Bebas Neue, Darker Grotesque, IBM Plex Mono, Montserrat, Source Sans 3, Source Serif 4) and the
  `.ttf` and `.otf` files in the project's `graphics/fonts/`, never the Mac's own fonts, so it
  draws the same on any Mac.
- P20 [agent, G-6] A family the project lacks draws nothing, with a warning naming the families it
  has; in a list, the first family it has draws. A family with a word that starts with a digit
  must be quoted. Unquoted `serif`, `sans-serif` and `monospace` draw in Source Serif 4, Source
  Sans 3 and IBM Plex Mono.
- P21 [inferred] File ▸ Add Font to Graphics… and `import_graphic_font` copy a `.ttf` or `.otf`
  into `graphics/fonts/`, replacing a file of the same name. A file that loads no typeface is
  refused (an alert; the tool gives the engine's reason) and nothing is added. The tool answers
  the exact family names a `font-family` must say.

*Pictures*
- P22 [inferred] File ▸ Add Image to Graphics… and `import_graphic_asset` copy a PNG, JPEG, GIF,
  WebP, SVG or SVGZ into `graphics/assets/`, where a picture property's pop-up lists it and
  `asset(name)` draws it. A file of the same name is replaced; an empty file, or another kind of
  file, is refused.
- P23 [agent, G-23] A picture whose name `asset(name)` cannot use (a leading `.` or `#`; any of
  `/ : " ' < > &`; a control character; over 247 bytes) is not refused: it is added under a legal
  name, and the notice or the tool's answer says which (X1's twist: changed, and said). A renamed
  copy never replaces a file; it takes `-2`, `-3` and so on.
- P24 [agent, G-23] The same name dropped straight into the folder is not renamed: the file is
  skipped, with a warning under "In the graphics folder".
- P25 [inferred] Neither import is an undo step or marks the project edited (Motion graphics P3),
  and both work before the project is first saved. Fonts and pictures are not versioned; one is
  taken out by deleting its file from the folder.

*The standard library*
- P26 [owner asked 2026-09-24, svg-motion-plan] The standard library is Frame Job's own, written
  from scratch in Remotion's shapes (`interpolate`, `Easing`, `spring`, `interpolateColors`, which
  blends in OKLab, `random`, `noise2D`, `noise3D`, `wrapText`, `fitText`, `textLines`,
  `escapeXml`), so an agent already knows the names (G-31). No Remotion code is in it.
- P27 [measured, roadmap-10-graphics] `measureText` measures with the fonts and the renderer that
  draw the graphic, and its ink box agrees with the drawn pixels within 2 px.
- P28 [agent, G-22] The text helpers take `xmlSpace`: `"default"` collapses runs of spaces as SVG
  draws them, `"preserve"` counts them. Text that is only whitespace measures zero.
- P29 [agent, #731] `fitText` answers the largest whole size whose measured width fits, `max`
  itself when that fits and `min` when nothing does, with letter spacing and Source Serif 4
  measured at the size answered.
- P30 [agent, #759] In `textLines` a line with nothing to draw keeps its height.
- P31 [agent, G-31] `getLength`, `getPointAtLength` and `evolvePath` read every SVG path command.
  A path that cannot be read throws, naming the character where reading stopped; it is never a
  silent zero.

*Editing, reload and what went wrong*
- P32 [owner asked 2026-09-24, svg-motion-plan] Source ▸ Open in Editor opens the module in the
  app the Mac uses for `.js` files.
- P33 [agent, G-13] Frame Job watches the graphics folder, so nothing is reimported, whoever wrote
  the file (an agent's own file tools and a person's editor included, G-3). When a module, a font
  or a picture changes, the paused preview redraws, a playing one takes it on its next frame and
  the inspector follows. Changes within about 100 ms land as one.
- P34 [owner asked 2026-12-25, #831] After a save, every file in `graphics/` can still be written:
  an agent can change its own graphic and an editor can save one.
- P35 [owner asked 2026-09-24, svg-motion-plan] An error carries its line and column when they are
  known and shows on the clip, never as a crash (the error card, Motion graphics P6).
- P36 [agent, G-15] Source reports the selected clip's first frame only; a problem that starts
  later shows as the error card when the playhead reaches it. An error means nothing drew, a
  warning that the graphic drew anyway.
- P37 [agent, G-21] Warnings from a module's top level, such as `asset("x")` naming a file the
  folder lacks, come with its compile and belong to no frame; the module still compiles.
- P38 [agent, G-20] A file or folder Frame Job cannot watch is said, "<subject> is not watched:
  open failed (<reason>)", in Source and in `get_graphic` (G-24).
- P39 [agent, G-14] An untitled project's graphics folder is a temporary one that moves into the
  package at the first save, so its path changes then: a file already open in an editor is left
  at the old one (Motion graphics P4).

*The reference*
- P40 [agent, roadmap-10-graphics] The reference is one document in three places: Help ▸ Graphics
  Reference, `graphic_reference`, and `API.md` with `API.d.ts` in a project's graphics folder.
  Every example in it is run by Frame Job's tests, and every library function is documented and
  typed.
- P41 [inferred] Help ▸ Graphics Reference opens it in the Mac's Markdown app, with or without a
  project. `API.md` and `API.d.ts` never create the folder, and Frame Job puts its own text back
  whenever one differs, so an edit to them is lost.
- P42 [agent, G-20] `graphic_reference` needs no open project. A project it is given must be open,
  or the call is refused ("No open project is at …").

*An agent and the Assistant*
- P43 [agent, roadmap-10-graphics] An agent's loop is `graphic_reference`, `write_graphic`,
  `render_graphic`, `add_graphic_clip`, `set_graphic`. `write_graphic` answers the compile of the
  exact text in the same call: whether it compiled, its `meta` and `schema`, each problem with
  its line and column, the clips it draws and its kept versions.
- P44 [inferred] A module that does not compile is still written, and the call is an ordinary
  answer with `ok` false, not a refusal (X1's twist: the agent reads where it went wrong and
  writes again). The call fails only for a name that is not a module name or a file that cannot
  be written.
- P45 [agent, G-29] A write cannot be undone, and its answer says so and that the text it
  replaced is kept (Motion graphics P3, P44).
- P46 [inferred] `get_graphic` with a name answers the module's source, revision, path, compile,
  problems, clips and kept versions. With no name it answers the folder: its path even before it
  exists, every module, the font families and pictures, what the scan skipped or could not watch
  (G-24) and every name with kept versions, deleted modules included (G-29).
- P47 [inferred] An agent has two things a person lacks (X3): the exact family names from
  `get_graphic`, where a person reads them from a missing font's warning, and a `name` to file a
  picture under. A module saved a moment ago from outside can answer as not compiled yet; asking
  again answers it.
- P48 [agent, AI-21] The Assistant writes a module and adds a font or a picture without asking
  first, because those calls write only inside the project's `graphics/`. `render_graphic` with a
  `path` asks, since that file is where the model chose.
- P49 [inferred] The Assistant uses the same tools a connected agent does and needs the person's
  Anthropic key (X6); it is said to know already that a graphic is a module and where the
  reference is, so plain words are enough.

## Accepted limits
- L1 [agent, G-5] State kept at a module's top level cannot be stopped, and breaks P10: frames
  are not drawn in order and a module may be loaded more than once (G-21).
- L2 [agent, roadmap-10-graphics] A module has no `Intl` and no `structuredClone`; `formatNumber`
  groups a number's thousands in their place (#39).
- L3 [agent, G-20] Only the first 16 files (modules, then fonts, then pictures, each by name) are
  watched one by one. A later file rewritten in place shows at the folder's next change; an
  editor that saves by swapping the file in is always seen.
- L4 [agent, G-23] A font file rewritten with the same size, date and file number is not read
  again until one of the three changes.
- L5 [agent, PR-15] In an export or a saved frame that keeps more than 8 bits, a group with a
  `filter` and the coverage of a luminance `mask` stay 8-bit (#562; Motion graphics P55).
- L10 [owner 2026-12-31, #562] Those two parts of a graphic at 8 bits in a deep export (L5) are
  left as a known limit. (Accepted as recommended.)
- L6 [inferred] `<animate>`, `<animateTransform>`, CSS animation, `<foreignObject>` and `<script>`
  in a module's SVG do nothing, and none gives a warning.
- L7 [agent, roadmap-10-graphics] A timeout's line and column are where the function begins, not
  the statement that ran long.
- L8 [measured, G-31] A curve is measured as 64 straight pieces: within 0.01 % on the reference
  shapes, so a length can be a little short.
- L9 [agent, G-6] `cursive` and `fantasy` have no bundled face and warn like any family the
  project lacks. A `<text>` with no `font-family` draws nothing and warns too.

## Not wanted
- N1 [owner 2026-10-04, roadmap-10-graphics] The Mac's fonts as an opt-in: Add Font to Graphics…
  and `import_graphic_font` already put a face in the project, and keep the project portable.
- N2 [owner date not recorded, roadmap-10-graphics] Dropping a drawing feature (text, raster
  pictures, SVGZ) to make the app smaller or its build faster: the owner ruled those are not
  reasons.
- N3 [owner asked 2026-09-24, svg-motion-plan] A browser inside a graphic: HTML and CSS layout,
  `<foreignObject>`, SMIL or CSS animation, a Canvas2D API and sound from a script were non-goals
  of the owner's plan, and still hold.
- N4 [agent, G-11] TypeScript, or any build step: agents write plain JavaScript as reliably, and a
  transpiler would be a second large dependency whose only output is the same JavaScript.
- N5 [agent, G-2] The Mac's own JavaScript engine with a platform rasterizer: text must be
  measured by the renderer that draws it, and that engine's time limit is not public. The owner
  kept the bundled engine (N10).
- N6 [agent, G-3] A module's text in the undo history: the file is edited by things that are not
  Frame Job, so kept versions answer for it instead (G-29).
- N7 [agent, G-2] Code carried in from Remotion or from any copyleft library.
- N8 [agent, G-6] A fallback face for a family the project lacks: every miss would then draw in
  it with no warning.
- N9 [agent, svg-motion-plan] The plan's "Copy component context for LLM" as a clipboard action:
  it became `graphic_reference`, `get_graphic`, `render_graphic` and `API.md` in the folder.
- N10 [owner 2026-12-30, #39] Switching to the Mac's own JavaScript engine: the bundled engine is
  kept, and #39 stays iced (accepted as recommended).

## Open
- Intent: MAP.md says the person has AI write the graphic, and no record says what that must be
  like. Best reading: someone who describes a graphic in plain words, gets one that compiles and
  looks designed within a few rounds the agent runs by itself, and never has to read code or a
  diagnostic to get there. Is that right, and should the person ever see the code unasked?
- Frame Job has no code view of its own: a person's side of `write_graphic` is their own editor
  (P32), which opens whatever the Mac uses for `.js` files. X3 allows it. Is that enough for a
  person who is not a programmer, or is reading a module inside Frame Job wanted?
- No record says what may change in the module API between versions. A project's module is a file
  that must keep drawing, yet #731 changed the size `fitText` answers (P29), and a renderer
  upgrade can move pixels (the engine's pinned frames exist to catch one). May a helper's answer
  change for existing projects, and must a helper's name and arguments stay?
- The lines tagged `owner asked … svg-motion-plan` (P1, P10, P26, P32, P35 and N3) come from the
  proposal the owner drafted, which the record calls "adopted as written". The record does not
  say the owner decided each one; should they read as the owner's decisions?
- Three choices in #105 are noted as waiting on the owner (what `serif` draws in, refuse or rename
  at Add Image, where warnings show). G-24 cites "owner decision 3" without the answer, and G-6
  and G-23 record none, so P20 and P23 are tagged `agent`. The ruling behind N2 has no date.
- Principle X1 says nothing is dropped silently, but L6's elements are ignored with no warning
  (the renderer ignores them). Should a module that uses one be warned?
- A person removes a font or a picture in the Finder (P25); no tool removes one, so an agent has
  only its own file tools. Nothing records that as chosen.
- Not in a repo document: nothing. No session note holds an owner statement about writing
  modules that the repo lacks.
- Records that are stale against later ones: the ADR's "Known limits" says the "is not watched"
  warning shows nowhere, which G-24 (b) ended (P38); G-12's last sentence says a colour default is
  not checked, which G-25 ended (P9); G-6's first paragraph lists six bundled families, its
  amendment and the page seven.
- Pages against records: `graphics/write-a-module` gives the heap as 64 MiB where G-5 says 64 MB,
  and gives the top level's 250 ms, which no §11 entry states. `graphics/fonts-and-pictures` does
  not say that a `<text>` with no `font-family` draws nothing (G-6, L9).
- The ADR says the reference was held to 400 lines "so it fit a prompt", is 600 since G-40..G-42,
  and that nothing checks its length. Is there a size it must stay under for the Assistant?
- No record was found for sixteen lines the pages state: `ctx`'s keys (P5), a key's spelling
  (P7), what is absent from the sandbox beyond G-5's list (P12), the top level's time (P14), what
  `render` must return (P16), what SVG draws and what only warns (P17, P18), the two imports'
  rules (P21, P22, P25), the reference's files (P41), `write_graphic`'s answer for a module that
  does not compile (P44), `get_graphic`'s answers (P46, P47), the Assistant's knowledge (P49) and
  the silent elements (L6).
- GR-3 (the error card), GR-5 (the renamed-image notice) and GR-6 (warnings in Source) are a
  person's checks in `docs/manual-checks.md`, and no record says they have been run. No check
  covers the Assistant writing a graphic from a plain request.
