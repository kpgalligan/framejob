# Feature briefs

What Frame Job's features are, what each one promises, who decided it, and what was turned down.
Spec §11 and the ADRs stay the record of HOW each decision was reached; this folder indexes them by
feature and adds the one thing they lack: whether a line is the owner's decision, a measurement, or
a default an agent chose. It exists so that fixing issues in bulk does not move a feature away from
what was decided.

- `MAP.md` is the feature set: every entry with its tier, its docs pages, agent tools and menu
  items, and the principles that cut across features. Every page in
  `docs/site/src/data/features.json`, every product tool and every menu item belongs to exactly one
  entry, and `make test` fails when one does not (`tools/proof/feature_map_proof.py`).
- One brief per entry, or per tight family of entries, in `<name>.md`.

## Who reads a brief, and when

- **Triage, before an issue enters a batch.** Find the issue's entry in `MAP.md`, read its brief
  and the principles, and sort the issue:
  - **Conforms**: the fix makes Frame Job do what the brief says. It may be batched.
  - **Changes a promise**: it contradicts a promise, an accepted limit, a "Not wanted" or a
    "Deferred" line, or a principle; or it changes a default, a number a person sees, a refusal into
    an acceptance or the reverse, what is saved or exported, or adds or removes a capability. It is
    NOT batched. It gets the `product-decision` label and one paragraph for the owner: what the
    brief says, what the issue wants, the options, a recommendation.
  - **The brief is silent, and only one answer fits**: the principles, the feature's other lines
    and Frame Job's own conventions leave one sensible answer (a label cut off, a hyphen where
    every other field writes a minus sign, a control offered where it can do nothing). It may be
    batched. The fix adds the line to the brief, tagged `agent`, in the same change, and its
    commit message names the line.
  - **The brief is silent, and there is a real choice**: two answers a reasonable person could
    want, a default or a number a person sees, what is remembered, how something looks by design,
    or a new capability. It is NOT batched; it is treated as a change, and the owner's answer
    becomes a new line. When in doubt between these two, it is a real choice.
- **A batch's report lists every line it added or changed in a brief**, so the owner sees
  afterwards what was settled without them.
- **The entry has no brief yet**: write it first, by the rules below, then triage. No brief, no
  bulk fix.
- **The implementer**, to know which behaviours a fix must leave alone.
- **The owner**, to read what Frame Job has promised and to supply the intent.

## The format

```
# <Name>

Covers: <one or more MAP.md entry names, separated by "; ">
Decision records: <the §11 files or series, and the ADRs>

## Intent
## Promises
## Accepted limits
## Not wanted
## Deferred
## Open
```

- **Intent**: one short paragraph. Who uses it, for what job, what it must feel like. Only what a
  source supports; what is missing is a question under Open, for the owner.
- **Promises** (`P1`, `P2`, …): what a person or an agent driving the app can observe. What moves,
  what is refused and what the refusal says, defaults, what is saved or exported. No
  implementation.
- **Accepted limits** (`L1`, …): an imperfection that was seen and accepted, with its size.
- **Not wanted** (`N1`, …): an option considered and turned down, with the reason in a clause.
- **Deferred** (`D1`, …): wanted, not now, with what it waits on.
- **Open**: questions nobody has decided, a page and a record that disagree, a line with no record.
- "Accepted limits", "Not wanted" and "Deferred" are left out when empty. A number is never reused.
- A bullet under Intent or Open never begins with a line's number (`- P7 and P8 disagree` reads as
  a line in the wrong section); name the line later in the sentence.
- A line is one or two sentences. When two sources of different standing meet in one behaviour,
  write two lines.

Every `P`, `L`, `N` and `D` line carries exactly one tag:

| Tag | When |
|---|---|
| `[owner <date>, <ID or issue>]` | A source explicitly says the owner decided, chose or accepted it. Never inferred. |
| `[owner asked <date>, <issue>]` | The owner asked for the change; the behaviour chosen is not attributed to them. |
| `[measured, <ID>]` | It rests on a spike, a measurement or a proof result the record names. |
| `[agent, <ID>]` | Recorded in §11 or an ADR with no attribution to the owner. |
| `[inferred]` | A docs page states it and no decision record was found. |

A date is `YYYY-MM-DD`, or `date not recorded`. The ID is where the sentence is: a §11 ID, an
issue number, a spec section (`spec §5.4`) or an ADR's name.

## How a line changes

- An `owner` line, a "Not wanted" line and a "Deferred" line change only on the owner's answer to
  a `product-decision` issue; the new tag cites that issue and its date.
- An `owner asked`, `agent` or `inferred` line may be changed by a fix that needs to. The fix
  edits the line in the same change, and its commit message names the line.
- A `measured` line changes with a new measurement, recorded where the old one was.
- A decision still goes in spec §11 first, as before; the brief's line points at it.
- A user-visible change edits its docs page, and the brief line it conforms to or changes, in the
  same change.

## A new feature, page, tool or menu item

- A new page, tool or menu item is added to its entry in `MAP.md` in the same change.
- A new feature gets its `MAP.md` entry and a brief with the owner's intent before its code.
- Changing an entry's name, tier or boundary, or a principle, is the owner's decision.

## The feature book

`docs/feature-book/` is a local site that shows this folder to a person making product decisions: the
map by area, a page per brief with each line's tag as a badge, the principles, and lists of the open
questions, the agent defaults, what is deferred or not wanted, and the owner's decisions by date.
`make feature-book` builds and serves it.

The owner asked for the book and on 2026-12-31 accepted the shape proposed to them:

- It is a generated view. `MAP.md` and the briefs stay the one source, nothing in the book is written
  by hand, and a change here shows at the next build.
- It is local only for now. Whether to publish it is undecided, to be settled after the owner has used
  it.
- It is read-only: a line changes here, by this file's rules.
- A `#n` links to the issue on GitHub; the book shows no live issue status.

The book counts `owner asked` lines apart from `owner` lines, as the tag table above has them.
