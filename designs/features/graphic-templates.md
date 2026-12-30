# Bundled graphic templates

Covers: Bundled graphic templates
Decision records: `designs/spec/11-decisions/graphics-6.md` (G-44; G-45 (b), (c), (e)),
`graphics.md` (G-16), `creator-jobs-11b.md` (VR-43, VR-44, VR-47), `creator-jobs-7.md`
(CU-80..CU-82), `deepening-8.md` (#732, #761); `docs/manual-checks.md` (GR-13);
`designs/adr/roadmap-10-graphics.md` (the first six, which are also the engine's test fixtures)

## Intent
Ready-made motion graphics a person inserts, fills in with their own text and colours, and may
change as far as the code that draws them (`graphics/templates`). The owner's ask was "I want to
create some more default graphics" (2026-10-29, G-44). The engine, inserting, the Graphic tab and
writing modules belong to "Motion graphics" and "Graphic modules"; this brief is only what the
shipped set promises. Who the templates are for and how finished they must look are not recorded;
see Open.

## Promises
- P1 [owner asked 2026-10-29, G-44] Frame Job ships 23 templates: road map 10's six (Bar chart,
  Callout, Counter, Kinetic type, Lower third, Title card) and the seventeen added on that ask.
- P2 [owner 2026-10-29, session note graphics-templates-2026-10-29] The seventeen cover the four
  kinds the owner picked: data and time, screencast helpers, titles and text, social and YouTube.
- P3 [owner asked 2026-10-29, G-45] Every template declares a title, one of four categories (Data
  & Time, Screencast, Social & YouTube, Titles & Text) and a one-line description of at most 120
  characters. G-45 (c)'s table says which template sits in which category.
- P4 [agent, G-16] Inserting a template writes a copy into the project under a name not in use
  (`lower-third`, then `lower-third-2`), never over a module a clip draws, and places one clip at
  the template's own default length.
- P5 [inferred] The default lengths are 90 to 330 frames at the project's frame rate: five at 90,
  seven at 120, eight at 150, End screen and News ticker at 300, Countdown at 330.
- P6 [inferred] The project's copy is the person's (X4): it stays as it was when inserted, so a
  later version of Frame Job, or a fix to a template, reaches only inserts made after it.
- P7 [agent, #732] The one exception: Make Vertical Version, in a copy, rewrites an unedited older
  copy of one of the six (VR-44), or of End screen or Donut chart, with the current template,
  matched by its text and never its name, and keeps the old text as the module's previous
  version. In place it only lists the module.
- P8 [agent, VR-43] Every template sizes itself by the shorter side of the size it draws at, over
  1080, so a tall canvas does not draw it 1.78 times too large (G-44 (a) for the seventeen). A
  square canvas takes the landscape layout.
- P9 [owner asked 2026-10-29, G-44] The seventeen keep everything they draw, at every frame,
  inside the 90 % title-safe rectangle at 1920 × 1080, 1080 × 1920 and 1080 × 1080: with their
  defaults, with every combination of their pop-up choices, and with long text (about 40
  characters for a title or label, about 120 for a quote, ticker or subtitle). Arrow highlight
  is the one exception (P20).
- P10 [owner asked 2026-10-29, G-44] Their entrances are a spring, a wipe or a fade, never a move
  in from outside the frame. Long text is fitted or wrapped to stay inside.
- P11 [owner asked 2026-10-29, G-44] Each of the seventeen has an `accent` colour property and
  leaves in about its last 15 frames, following the clip's length, so its last frame is bare:
  clear for an overlay, the background alone for a card. A card's background never animates.
- P12 [owner asked 2026-10-29, G-44] The seventeen draw only with faces that ship with Frame Job:
  Montserrat 800 or 900 for text, IBM Plex Mono for ticking digits, and Source Sans 3 only for
  Window frame's title and address.
- P13 [owner asked 2026-10-29, G-44] With degenerate data (one point, a series of zeros, a
  maximum at or below the minimum) a template still draws, with no warning.
- P14 [agent, VR-43] The six keep their own look and are outside P9 to P11: they do not keep to
  the title-safe rectangle, and a left-aligned Lower third enters from beyond the frame's left
  edge.
- P15 [measured, VR-47] With their default text at 1080 × 1920, and at 1080 × 1350 since #732, the
  six's visible words sit at least 24 pixels inside the frame, at the first, middle and last
  frame. Moving them to the shorter side left every landscape and square frame byte-identical;
  Bar chart's have changed since (P26).
- P16 [inferred] The six end their own way: Lower third fades over its last 15 frames, Title
  card's text over its last 18 leaving the gradient, and Bar chart, Callout, Counter and Kinetic
  type hold to the last frame. Title card also draws in Anton and Bebas Neue, Bar chart's labels
  in Bebas Neue, Callout's label in Darker Grotesque.
- P17 [inferred] Each template's properties, their ranges and their defaults are the tables on
  `graphics/templates`; an agent sends the same names to `set_graphic`. A row in the Graphic tab
  is labelled by the property's own key (`subtitle`, `boxWidth`); only Lower third's Title has a
  label of its own.
- P18 [inferred] These properties keep one value for the whole clip and no action animates them:
  `number` in Chapter card and Step badge, `values` and `labels` in Donut chart and Line chart,
  `keys` in Keyboard keys, `items` in News ticker and `count` in Social popup.
- P19 [inferred] Counter reaches its number about 70 % of the way through the clip, Progress bar
  its value about 60 %, and Subscribe button's first click lands at 40 %. Countdown and News
  ticker run in real seconds whatever the clip's length or the frame rate.
- P20 [owner 2026-12-30, #670] Arrow highlight may leave the title-safe rectangle: its box follows
  `x` and `y` to the frame's edge, since pointing at a toolbar or an inspector at the edge of a
  screen recording is its job. (Not yet built: today the box is held inside title-safe, a spot
  near the edge is moved in, and the slider keeps moving after the box has stopped.)
- P21 [agent, CU-80] Keyboard keys presses its keys in turn, the last at frame 10n + 9 for n keys,
  and exits over the clip's last 15 frames, so n keys need 10n + 25 frames. Add Shortcut Overlays
  sizes its clips by that number and sets `keys`, `label`, `position` and `theme`.
- P22 [agent, CU-82] In Keyboard keys' `keys`, the name `plus`, in any case, draws the + key.
- P23 [agent, CU-81] Add Shortcut Overlays reuses a project module whose text equals the bundled
  Keyboard keys exactly, and otherwise writes a new copy under a free name.
- P24 [agent, GR-13] In all three canvas shapes a template's entrance and outro are smooth and
  its text is readable; that is what the person who plays all 23 is asked to confirm.
- P25 [agent, #732] The seventeen keep to the title-safe rectangle at 1080 × 1350 (4:5) as well as
  P9's three shapes, a pixel counting as outside only when it is wholly outside. End screen's
  column and Donut chart's ring and legend shrink to the safe height in portrait, and at the
  three older shapes every frame is byte for byte what it was.
- P26 [agent, #761] Bar chart and Line chart scale to their data however small. Bar chart's
  figures show as many decimals as the value with the most, up to three, share one size and hold
  at their value once the bar first reaches its height; Line chart's callout shows up to three.
- P27 [owner 2026-12-30, #657] A template's property rows show capitalised labels ("Subtitle", "Box
  Width"), not the module's keys. (Accepted as recommended; not yet built.)

## Accepted limits
- L1 [inferred] Fitting stops at a smallest size for each text, so text far longer than P9's can
  still run past the title-safe rectangle. Social popup's comment shows three lines and drops the
  rest.
- L2 [inferred] Among the six only Title card fits its title and only Kinetic type wraps. A long
  name in Lower third, a long number in Counter and Bar chart's title can run off the frame, a
  long Kinetic type sentence off its top and bottom, and Callout's arrow and label off the left
  or bottom edge.
- L3 [inferred] The font is not a property of any template, and the card's colour is not one in
  Bar chart, Donut chart, Line chart or Kinetic type; both are changed in the module's code.
- L4 [inferred] In the three charts an entry that is not a number is dropped, so later values
  pair with earlier labels, and Donut chart's whole-number shares may not add up to 100.
- L5 [agent, #761] Bar chart's figures shrink together no further than a smallest size (8 units),
  so a crowded chart's can still run into each other.

## Not wanted
- N1 [owner asked 2026-10-29, G-44] A brand's artwork or a platform's own logo in a template:
  every keycap symbol, heart, bell, play triangle and platform glyph is a generic drawn shape.
- N2 [owner asked 2026-10-29, G-44] Keeping long text out by narrowing what a property accepts:
  it is fitted or wrapped instead.
- N3 [agent, VR-44] Rewriting a project's template copy in place, or matching it by its name: a
  module write is not part of the step's undo, and an edited copy is the person's own module.

## Open
- Intent: no record says who the templates are for or how finished they must look. Best reading:
  a creator who wants a title, a pointer on a screencast or a chart without writing code, and who
  must never see one spill off a vertical or square frame. Is that right?
- Not in a repo document: the owner's pick of the four kinds (session note of 2026-10-29, the
  source of P2). The same note records two calls the orchestrator made and nobody was asked
  about: the square canvas in P9, and Quote card's default attribution "The Editor" in place of a
  real person's name.
- What may change between versions is in no record. An agent, a storyboard and Add Shortcut
  Overlays name a template by its stem and its properties by their keys. Existing copies are safe
  (P6), but may an update rename a template or a property, or change a default or a look, for new
  inserts?
- `docs/manual-checks.md` GR-13 expects nothing past the title-safe rectangle for all 23, but the
  six do not keep to it by design (VR-43, `graphics/templates`), so the check as written fails
  six templates. No record says a person has run it.
- G-44 (b) says everything lies inside title-safe and long text stays inside, without a bound;
  its test and the page bound it (the long text of P9, and L1's smallest size).
- Should the six be brought under the seventeen's rules (title-safe, an accent, a bare last
  frame)? VR-43 changed only their unit and left the rest as it was.
- #731 changed the size `fitText` answers for letter-spaced text, which Countdown, Gauge, News
  ticker and Subscribe button fit. A project's existing copy can so draw a long label at another
  size after an update, though its text stays as inserted (P6); no record names the templates.
- Whether a template's own parts may cover each other is decided nowhere beyond GR-13's "readable
  text": Gauge's needle crosses its label (#668) and Arrow highlight's label meets its box near
  an edge (#669).
