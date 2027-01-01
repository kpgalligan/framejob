# Spec §11 — decisions: Filters a person can write, 2: how one is saved (#903, from 2027-01-01)

Part of spec §11, *Decisions made — do not re-litigate*. The index of every decision is
[`README.md`](README.md). Continues [`written-filters.md`](written-filters.md), whose WF-12, WF-13
and WF-15 these entries amend.

FE3b of `designs/filters-engine.md` is built in three parts, saving, drawing and controls. These
entries are its first part's, recorded before its code. Each is the building agent's but where it
names the owner.

- **WF-16 — A written filter on a clip is a `custom` entry of `video.filters`, format 49.** Settles
  WF-12 (a) and (c).
  - (a) The entry is `{"kind": "custom", "filter": "<name>", "settings": {"<setting>": <value>}}`,
    its keys written in that order. It has no `amount`: a filter with a strength declares a setting
    called `amount` (WF-8 (a)). The seven keep `{"kind", "amount"}`, byte for byte.
  - (b) `<name>` is the file's, `filters/<name>.fjfilter`, by a graphic's name rule (G-3): lowercase
    letters, digits and `-`, starting with a letter or a digit, at most 63 characters. `<setting>` is
    a letter, then letters, digits and `_`, at most 32, and an entry holds at most 12. Both are the
    `filter/` crate's limits (WF-8 (d)), restated by the core and held equal by a test.
  - (c) A value is saved by its setting's type: a number and an angle (in degrees) a number; a
    switch `true` or `false`; a choice its option's NAME, 1 to 64 characters, never its place, so an
    option added to a file moves no saved choice; a colour `[r, g, b, a]`, each 0 to 1. A colour is
    the only list, so a value says what it is with no file at hand.
  - (d) **Every number in `settings` is written as a float** (`1.0`, never `1`), a colour's channels
    included, and read in either spelling. The evaluator ramps a pair of whole numbers in whole
    numbers (`actions.rs`), and Swift's JSON writer spells `1.0` as `1`, so without this a 0 to 1
    ramp sent by the app would jump once, and an unchanged entry sent back would not equal the
    stored one. One function spells them, `model_filter.rs`'s `float_spelled`.
  - (e) A setting's name is the file's own word and names nothing of Frame Job's: `kind` and `media`
    are legal settings (the crate accepts them).
  - (f) On read a `custom` entry needs a string `filter`; `settings` absent is `{}`; any other key is
    ignored. Loading checks the shape of a clip's own entries, (b) and (c), and nothing else: an
    action's end is kept as found, as every end is. An older file loads unchanged, with no migration;
    an older Frame Job refuses a file at 49.

  **Permanent once committed:** the word `custom`, the three keys and their order, the name rule, a
  setting's name rule, how each of the five types is saved, and the float spelling. What a filter is
  called and what its settings are called are the files', fixed when the bundled ones land.

- **WF-17 — `set_video` and `set_action_end` carry what each filter declares, filled in by the app;
  the core checks an entry against it and stores it whole.** Amends WF-12 (d).
  - (a) The argument is `filters`, optional on both: `{"<name>": [<setting>, …]}`, each setting an
    entry of `rc_filter_describe`'s `settings` as it stands. The core reads `name`, `type`, `min`,
    `max`, `default` and `options` and ignores the rest. No tool publishes it and a caller's own is
    refused as a stranger, as a graphic's `schema` is (G-4). A declaration the core cannot read is an
    error by its path, `filters.<name>[i]`.
  - (b) A declared entry is checked setting by setting: a name the filter lacks is an unknown key; a
    value of the wrong kind, a number, angle or colour channel out of range and a choice not among
    the options are each refused in the sentence the rest of the patch uses. It is then stored
    COMPLETE: every declared setting in the declared order, one the caller left out at its default.
    So a later version of the file never changes what an old clip looks like through a default.
  - (c) An entry whose filter came with no declaration passes only when the clip's stored list
    already holds an equal one, and what is stored is that one, in its own key order. So a list sent
    back unchanged is an identity, and a clip whose filter's file is missing keeps its other edits.
    Any other is refused: `video.filters[0] names the filter "posterize", whose settings did not come
    with the op`.
  - (d) A `custom` entry that names `amount`, and one of the seven that names `filter` or `settings`,
    is an unknown key. The seven must still name both `kind` and `amount`.
  - (e) `paste` and `paste_attributes` carry no declaration: what they copy passes the shape check
    (WF-16 (b), (c)) and WF-19, as a graphic pasted without its module does.

- **WF-18 — In an action a filter's settings ramp one by one; an end's fifth filter and a strength out
  of range are refused.** Amends WF-12 (e).
  - (a) `filter` joins the keys that say which thing a list's entry is, so an entry that names another
    filter switches at the end. Between two entries of one filter numbers and angles ramp, and
    switches and choices change at the end. An angle ramps as the number it is, not the short way
    round.
  - (b) **Inside `settings` no name is a discriminant.** Everywhere else an object whose `kind` or
    `media` changes is held whole until the end, so a filter with a choice called `kind` would have
    stopped its numbers ramping. Both walks (`actions.rs`'s and `actions_smooth.rs`'s) go through an
    object under the key `settings` key by key without that test, the smooth curve's neighbours
    included. No other object in the model has that key.
  - (c) A colour blends as every colour does (G-43): when the two lists are of one length, at each
    place where both hold one filter, a setting that is four numbers at both ends is the OKLab blend
    of the two, strictly inside the action.
  - (d) `set_action_end` checks and completes an end's entries as WF-17 has it; "already holds" looks
    at the action's stored end and at the clip's own list.
  - (e) **The owner, 2026-12-31, #886:** an end's fifth filter and a strength out of range are refused
    in a sentence, `set_video`'s own. A project saved with such an end still opens and plays as it
    did: the evaluator's cut to four and its bound stay. Nothing else of #886 is built here.

  **Risk accepted:** an end no op wrote, a hand-made file's or payload's, is evaluated as it is spelled,
  as every end is, so two whole numbers there step in whole numbers.

- **WF-19 — A written filter is refused on an adjustment clip and on a nest clip, at the clip and at an
  action's end.** Amends WF-15 (a)'s sentence.
  - (a) `clip 12 is an adjustment clip and cannot take the posterize filter`: the SAVED name, since
    the core never reads the file and its title. It stands until WF-15's phase. An end that holds one
    anyway, from a file, draws without it.
  - (b) `clip 12 shows a nest and cannot take a filter; put it on the clips inside`, for a written
    filter only. The seven on a nest clip stay with #877.

- **WF-20 — Saving lands before drawing, and until drawing lands no door of the app puts a written
  filter on a clip.** FE3b's three parts are saving, drawing and controls, each checked and committed
  alone; saving itself is two phases, the format with the core's rules, and then the package's
  `filters/` folder with the bundled files and everything that carries them (WF-13).
  - (a) The rule this keeps is CLAUDE.md's, that a field lands with what renders it: nobody may be told
    a filter is on a clip that then draws nothing.
  - (b) `WrittenFilterGate` refuses any op whose arguments hold a `custom` entry in a list called
    `filters`, at any depth, a pasted clip's and an action's end included: `This version of Frame Job
    does not draw written filters yet, so one cannot be put on a clip.` It is one line, first in
    `ReelProject.applying(_:)`, the only caller of `rc_project_apply`, so it covers the inspector,
    every tool and any door nobody listed.
  - (c) The recipe's layer leaves `custom` entries out of its `filters`.
  - (d) Drawing removes (b) and (c).

  **Risk accepted, for the interval:** a hand-made file at format 49 with such an entry opens, keeps it
  and draws without it, and an edit that sends that clip's filter list again is refused by (b).
