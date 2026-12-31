#!/usr/bin/env python3
"""The feature map (`designs/features/MAP.md`) and the briefs beside it against the tree. No app, no
build, no network, stdlib only. `designs/features/README.md` is the rule; this file is its check.

The map says which feature every docs page, agent tool and menu item belongs to, and a brief says
what a feature promises and who decided it. Neither is worth reading once it has drifted:

  M1  the map parses: every `### ` line is `### <Name> · <tier>` with a tier in `TIERS`, no name is
      used twice, an entry's list is `- pages: `, `- tools: `, `- menus: ` and `- decisions: `, each
      at most once, on one line, none empty, its items separated by exactly `, `; and the
      sections "Reference pages (not features)", with its one `- pages: ` line, and "Decision series
      with no feature" are there once;
  M2  every page in `docs/site/src/data/features.json` is in exactly one entry (the reference pages
      count as one), and no entry has a page the site doesn't;
  M3  the same for every product tool (`docs_site_proof.product_tools`);
  M4  the same for every menu item (`docs_site_proof.menu_items`);
  M5  every file in `designs/spec/11-decisions/`, its number dropped (`audio-sync-2b` is
      `audio-sync`), is named by a `- decisions: ` line or in backticks under "Decision series with
      no feature", as a whole word: `audio-sync` does not name `audio`;
  B1  a brief has one `Covers: ` line, above its first section, whose names, separated by `; `, are
      entries of the map, and no entry is covered twice, in one brief or in two;
  B2  a brief's sections are among `SECTIONS`, each once and in that order, and `REQUIRED` are there;
  B3  every item of Promises, Accepted limits, Not wanted and Deferred starts with its section's
      letter and a number, then exactly one tag in a shape README.md lists; no such item is in
      another section, and no number is used twice in a file.

    python3 tools/proof/feature_map_proof.py             # the tree (make test)
    python3 tools/proof/feature_map_proof.py --selftest  # CONTROL + 25 cases

The tree run writes nothing. `--selftest` copies the map, the briefs, the decision files and
`features.json` to `tools/proof/work/feature_map/` (fresh for each case, removed at the end) and
requires the copy to show 0 problems (CONTROL), then each of 25 edits to fail exactly its own row in
a message naming what was edited. When CONTROL fails the fault is the tree's: its problems are
printed as the tree run prints them and no edit is tried. An edit finds its place by kind (the first entry, the first brief,
the first numbered promise), never by a feature's name or an item's number, so a change to the map
or a brief does not break it. Exit 0 when all hold, 1 otherwise.
"""

import argparse
import collections
import json
import os
import re
import shutil
import sys

import docs_site_proof

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, "tools", "proof", "work", "feature_map")

FEATURES = "designs/features"
MAP = f"{FEATURES}/MAP.md"
DECISIONS = "designs/spec/11-decisions"
SITE_LIST = "docs/site/src/data/features.json"

SECTIONS = ("Intent", "Promises", "Accepted limits", "Not wanted", "Deferred", "Open")
REQUIRED = ("Intent", "Promises", "Open")
OWN_SECTION = {"P": "Promises", "L": "Accepted limits", "N": "Not wanted", "D": "Deferred"}
TIERS = ("headline", "standard", "foundation")

REFERENCE = "Reference pages (not features)"
NO_FEATURE = "Decision series with no feature"

ENTRY = re.compile(r"^### (\S(?:.*\S)?) · (%s)$" % "|".join(TIERS))
ITEM_LINE = re.compile(r"^- (pages|tools|menus|decisions):(?: (.*))?$")
# A decision file's base name as a whole word, and the number a series' later files end in.
TOKEN = re.compile(r"(?<![A-Za-z0-9-])[a-z0-9]+(?:-[a-z0-9]+)*(?![A-Za-z0-9-])")
FILE_NUMBER = re.compile(r"-\d+b?$")

HEADING = re.compile(r"^#{1,6} ")
NUMBERED = re.compile(r"^- ([PLND])(\d+)\b")
DATE = r"(?:\d{4}-\d{2}-\d{2}|date not recorded)"
REST = r"[^\]]*[^\]\s][^\]]*"
TAG = re.compile(rf"\[(?:owner(?: asked)? {DATE}, {REST}|(?:measured|agent), {REST}|inferred)\]")
# The map's cross-cutting principles: the section, by its heading's first word, and an item of it.
PRINCIPLES = "Principles"
PRINCIPLE = re.compile(r"^- (X\d+) (.*)$")
# What reads as a tag, well formed or not, and is not a link: an item may hold only one.
TAG_LIKE = re.compile(r"\[(?:owner|measured|agent|inferred)\b[^\]]*\](?!\()")


class Map:
    """MAP.md as read: `entries` is a list, so that a repeated name keeps both."""

    def __init__(self):
        # {"name", "line", "tier", "area", "summary", "decisions", "pages", "tools", "menus"}
        self.entries = []
        self.areas = []        # each `## ` heading that holds an entry, in file order
        self.principles = []   # {"id", "line", "text"}
        self.reference = []    # the reference section's pages
        self.decisions = set()  # base names of decision files, from both places that name them


def read(root: str, path: str) -> str:
    with open(os.path.join(root, path), encoding="utf-8") as handle:
        return handle.read()


def markdown_files(root: str, folder: str, leave_out: tuple) -> list[str]:
    path = os.path.join(root, folder)
    return sorted(name for name in os.listdir(path)
                  if name.endswith(".md") and name not in leave_out
                  and os.path.isfile(os.path.join(path, name)))


def split_items(value: str) -> tuple[list[str], bool]:
    """A `, ` list's items, and whether it is separated by exactly that."""
    pieces = value.split(",")
    clean = all(piece == (" " if i else "") + piece.strip() and piece.strip()
                for i, piece in enumerate(pieces))
    return [piece.strip() for piece in pieces if piece.strip()], bool(clean)


def base_names(text: str) -> set[str]:
    return {FILE_NUMBER.sub("", token) for token in TOKEN.findall(text)}


def parse_map(text: str) -> tuple[Map, list[tuple[str, str]]]:
    found, problems = Map(), []
    sections = collections.Counter()
    reference_lines = 0
    section, entry, listed = None, None, set()
    area, principle = None, None

    def fault(number, message):
        problems.append(("M1", f"{MAP}:{number}: {message}"))

    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            section, entry = line[3:], None
            area, principle = section, None
            sections[section] += 1
            continue
        if line.startswith("### "):
            match = ENTRY.match(line)
            name = match[1] if match else line[4:].rpartition(" · ")[0].strip() or line[4:].strip()
            if not match:
                fault(number, f"\"{line}\" is not \"### <Name> · <tier>\", a tier one of "
                              + ", ".join(TIERS))
            for other in found.entries:
                if other["name"] == name:
                    fault(number, f"the entry \"{name}\" is already at line {other['line']}")
                    break
            entry = {"name": name, "line": number, "tier": match[2] if match else None,
                     "area": area, "summary": "", "decisions": "",
                     "pages": [], "tools": [], "menus": []}
            found.entries.append(entry)
            if area is not None and area not in found.areas:
                found.areas.append(area)
            section, listed = None, set()
            continue
        match = ITEM_LINE.match(line)
        if entry is not None:
            if match:
                kind, value = match[1], match[2] or ""
                if kind in listed:
                    fault(number, f"\"{entry['name']}\" has a second \"- {kind}:\" line")
                listed.add(kind)
                if not value.strip():
                    fault(number, f"\"{entry['name']}\" has an empty \"- {kind}:\" line")
                elif kind == "decisions":
                    entry["decisions"] = value.strip()
                    found.decisions |= base_names(value)
                else:
                    items, clean = split_items(value)
                    entry[kind] += items
                    if not clean:
                        fault(number, f"\"{entry['name']}\" has a \"- {kind}:\" line whose items "
                                      "are not separated by exactly \", \"")
            elif line.startswith("- "):
                fault(number, f"\"{entry['name']}\" has \"{line}\", not a pages, tools, menus or "
                              "decisions line")
            elif line.strip() and listed:
                fault(number, f"\"{entry['name']}\" has \"{line}\" after its list began; a list is "
                              "one line")
            elif line.strip():
                entry["summary"] = f"{entry['summary']} {line.strip()}".lstrip()
        elif section is not None and section.startswith(PRINCIPLES):
            item = PRINCIPLE.match(line)
            if item:
                principle = {"id": item[1], "line": number, "text": item[2].strip()}
                found.principles.append(principle)
            elif principle is not None and line.startswith(" ") and line.strip():
                principle["text"] += " " + line.strip()
            else:
                principle = None
        elif section == REFERENCE and match and match[1] == "pages":
            reference_lines += 1
            items, clean = split_items(match[2] or "")
            found.reference += items
            if not clean:
                fault(number, f"\"{REFERENCE}\" has a \"- pages:\" line whose items are not "
                              "separated by exactly \", \"")
        elif section == NO_FEATURE:
            for words in re.findall(r"`([^`]+)`", line):
                found.decisions |= base_names(words)
    for name in (REFERENCE, NO_FEATURE):
        if sections[name] != 1:
            problems.append(("M1", f"{MAP}: \"## {name}\" is there {sections[name]} times, not once"))
    if sections[REFERENCE] and reference_lines != 1:
        problems.append(("M1", f"{MAP}: \"## {REFERENCE}\" has {reference_lines} \"- pages:\" "
                               "lines, not one"))
    return found, problems


def site_pages(root: str) -> set[str]:
    return {feature["page"] for section in json.loads(read(root, SITE_LIST))["sections"]
            for feature in section["features"]}


def assignment_rows(row: str, what: str, wanted: set[str],
                    holders: list[tuple[str, list[str]]]) -> list[tuple[str, str]]:
    """M2, M3 or M4: `wanted` against the items each `(entry name, items)` holds."""
    problems, owners = [], {}
    for name, items in holders:
        for item in items:
            owners.setdefault(item, []).append(name)
    for item in sorted(wanted - set(owners)):
        problems.append((row, f"{MAP}: the {what} \"{item}\" is in no entry"))
    for item, names in sorted(owners.items()):
        if len(names) > 1:
            problems.append((row, f"{MAP}: the {what} \"{item}\" is assigned {len(names)} times: "
                                  + ", ".join(f"\"{name}\"" for name in names)))
        if item not in wanted:
            problems.append((row, f"{MAP}: \"{names[0]}\" has the {what} \"{item}\", which does "
                                  "not exist"))
    return problems


def map_rows(root: str, tools: set[str], menus: set[str]) -> tuple[list[str], list[tuple[str, str]]]:
    if not os.path.isfile(os.path.join(root, MAP)):
        return [], [("M1", f"{MAP}: missing")]
    found, problems = parse_map(read(root, MAP))

    def holders(kind):
        return [(entry["name"], entry[kind]) for entry in found.entries]

    problems += assignment_rows("M2", "page", site_pages(root),
                                holders("pages") + [(REFERENCE, found.reference)])
    problems += assignment_rows("M3", "tool", tools, holders("tools"))
    problems += assignment_rows("M4", "menu item", menus, holders("menus"))
    series = {}
    for name in markdown_files(root, DECISIONS, ("README.md",)):
        series.setdefault(FILE_NUMBER.sub("", name[:-len(".md")]), []).append(name)
    for base, files in sorted(series.items()):
        if base not in found.decisions:
            problems.append(("M5", f"{MAP}: no entry's decisions, nor \"{NO_FEATURE}\", names "
                                   f"{base} ({DECISIONS}/: {', '.join(files)})"))
    return [entry["name"] for entry in found.entries], problems


def brief_files(root: str) -> list[str]:
    return markdown_files(root, FEATURES, ("MAP.md", "README.md"))


def brief_items(lines: list[str]) -> list[tuple[str | None, int, int, str]]:
    """Every item as `(section, first line's index, index past its last line, joined text)`."""
    items, section, i = [], None, 0
    while i < len(lines):
        if lines[i].startswith("## "):
            section = lines[i][3:]
        if not lines[i].startswith("- "):
            i += 1
            continue
        end = i + 1
        while (end < len(lines) and lines[end].strip() and not lines[end].startswith("- ")
               and not HEADING.match(lines[end])):
            end += 1
        items.append((section, i, end, " ".join(line.strip() for line in lines[i:end])))
        i = end
    return items


def section_rows(path: str, lines: list[str]) -> list[tuple[str, str]]:
    """B2 for one brief."""
    problems, seen, disordered = [], [], False
    for number, line in enumerate(lines, 1):
        if not line.startswith("## "):
            continue
        name = line[3:]
        if name not in SECTIONS:
            problems.append(("B2", f"{path}:{number}: \"## {name}\" is not a brief's section"))
        elif name in seen:
            problems.append(("B2", f"{path}:{number}: a second \"## {name}\""))
        else:
            late = [other for other in seen if SECTIONS.index(other) > SECTIONS.index(name)]
            if late and not disordered:
                disordered = True
                problems.append(("B2", f"{path}:{number}: \"## {name}\" comes after "
                                       f"\"## {late[0]}\""))
            seen.append(name)
    for name in REQUIRED:
        if name not in seen:
            problems.append(("B2", f"{path}: no \"## {name}\""))
    return problems


def item_rows(path: str, lines: list[str]) -> list[tuple[str, str]]:
    """B3 for one brief."""
    problems, used = [], {}
    letters = {section: letter for letter, section in OWN_SECTION.items()}
    for section, start, _, text in brief_items(lines):
        where = f"{path}:{start + 1}"
        numbered = NUMBERED.match(text)
        if numbered:
            ident, key = numbered[1] + numbered[2], (numbered[1], int(numbered[2]))
            if key in used:
                problems.append(("B3", f"{where}: {ident} is already at line {used[key]}"))
            used.setdefault(key, start + 1)
            if section != OWN_SECTION[numbered[1]]:
                problems.append(("B3", f"{where}: {ident} is outside "
                                       f"\"## {OWN_SECTION[numbered[1]]}\""))
                continue
        if section not in letters:
            continue
        if not numbered or not text[numbered.end():].startswith(" "):
            problems.append(("B3", f"{where}: \"{text[:60]}\" does not start with "
                                   f"\"- {letters[section]}<number> \""))
            continue
        rest = text[numbered.end() + 1:]
        tag = TAG.match(rest)
        if not tag:
            problems.append(("B3", f"{where}: {ident} is not followed by a tag README.md lists: "
                                   f"\"{rest[:60]}\""))
            continue
        second = TAG_LIKE.search(rest, tag.end())
        if second:
            problems.append(("B3", f"{where}: {ident} has a second tag, {second[0]}"))
    return problems


def brief_rows(root: str, entries: list[str]) -> list[tuple[str, str]]:
    problems, covered = [], {}
    for name in brief_files(root):
        path = f"{FEATURES}/{name}"
        lines = read(root, path).splitlines()
        covers = [i for i, line in enumerate(lines) if line.startswith("Covers: ")]
        first = next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))
        if len(covers) != 1:
            problems.append(("B1", f"{path}: {len(covers)} \"Covers: \" lines, not one"))
        for i in covers:
            where = f"{path}:{i + 1}"
            if i > first:
                problems.append(("B1", f"{where}: \"Covers: \" is below the first section"))
            for entry in lines[i][len("Covers: "):].split("; "):
                if entry not in entries:
                    problems.append(("B1", f"{where}: covers \"{entry}\", which is no entry of "
                                           f"{MAP}"))
                elif entry in covered:
                    problems.append(("B1", f"{where}: covers \"{entry}\", which {covered[entry]} "
                                           "covers already"))
                else:
                    covered[entry] = where
        problems += section_rows(path, lines)
        problems += item_rows(path, lines)
    return problems


def check(root: str, tools: set[str], menus: set[str]) -> list[tuple[str, str]]:
    entries, problems = map_rows(root, tools, menus)
    if not os.path.isfile(os.path.join(root, MAP)):
        return problems  # the one fault; without it every brief's Covers line would fail as well
    return problems + brief_rows(root, entries)


def print_problems(problems: list[tuple[str, str]]) -> None:
    for row, message in sorted(problems):
        print(f"FAIL {row} {message}")


# The selftest

def fresh_copy() -> None:
    shutil.rmtree(WORK, ignore_errors=True)
    for folder in (FEATURES, DECISIONS):
        shutil.copytree(os.path.join(ROOT, folder), os.path.join(WORK, folder))
    os.makedirs(os.path.dirname(os.path.join(WORK, SITE_LIST)))
    shutil.copyfile(os.path.join(ROOT, SITE_LIST), os.path.join(WORK, SITE_LIST))


def snapshot() -> dict[str, bytes]:
    contents = {}
    for folder, _, names in os.walk(WORK):
        for name in names:
            with open(os.path.join(folder, name), "rb") as handle:
                contents[os.path.join(folder, name)] = handle.read()
    return contents


def write_lines(path: str, lines: list[str]) -> None:
    with open(os.path.join(WORK, path), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def first_brief() -> str:
    return f"{FEATURES}/{brief_files(WORK)[0]}"


def the_item() -> tuple[str, list[str], int, int, str, str]:
    """The first numbered promise of the first brief that has one: the brief, its lines, the item's
    first line and the one past its last, its text on one line, and its number (`P<n>`)."""
    for name in brief_files(WORK):
        path = f"{FEATURES}/{name}"
        lines = read(WORK, path).splitlines()
        for section, start, end, text in brief_items(lines):
            numbered = NUMBERED.match(text)
            if section == OWN_SECTION["P"] and numbered and numbered[1] == "P":
                return path, lines, start, end, text, "P" + numbered[2]
    raise LookupError("no brief has a numbered promise")


# Each edit changes the copy and answers the text a message of its row has to hold.

def misspell_tier() -> str:
    lines = read(WORK, MAP).splitlines()
    at = next(i for i, line in enumerate(lines) if ENTRY.match(line))
    lines[at] += "x"
    write_lines(MAP, lines)
    return lines[at]


def repeat_entry() -> str:
    lines = read(WORK, MAP).splitlines()
    heading = next(line for line in lines if ENTRY.match(line))
    at = lines.index(f"## {REFERENCE}")
    write_lines(MAP, lines[:at] + [heading, ""] + lines[at:])
    return f"the entry \"{ENTRY.match(heading)[1]}\" is already"


def add_unknown_line() -> str:
    lines = read(WORK, MAP).splitlines()
    at = next(i for i, line in enumerate(lines) if ITEM_LINE.match(line))
    write_lines(MAP, lines[:at + 1] + ["- page: x"] + lines[at + 1:])
    return "\"- page: x\""


def kind_lines(kind: str) -> tuple[list[str], list[int], int]:
    """The map's lines, which of them are of a kind, and the first with two or more items."""
    lines = read(WORK, MAP).splitlines()
    places = [i for i, line in enumerate(lines) if line.startswith(f"- {kind}: ")]
    return lines, places, next(i for i in places if ", " in lines[i])


def drop_item(kind: str) -> str:
    lines, _, at = kind_lines(kind)
    lines[at], _, item = lines[at].rpartition(", ")
    write_lines(MAP, lines)
    return f"\"{item}\" is in no entry"


def add_unknown_item(kind: str) -> str:
    lines, _, at = kind_lines(kind)
    lines[at] += ", zz-no-such-item"
    write_lines(MAP, lines)
    return "\"zz-no-such-item\", which does not exist"


def assign_twice(kind: str) -> str:
    lines, places, at = kind_lines(kind)
    item = lines[at].rpartition(", ")[2]
    lines[next(i for i in places if i != at)] += f", {item}"
    write_lines(MAP, lines)
    return f"\"{item}\" is assigned 2 times"


def add_decision_file() -> str:
    write_new(f"{DECISIONS}/zz-unnamed-2.md", "")
    return "names zz-unnamed ("


def write_new(path: str, text: str) -> None:
    with open(os.path.join(WORK, path), "x", encoding="utf-8") as handle:
        handle.write(text)


def cover_no_entry() -> str:
    path = first_brief()
    write_lines(path, ["Covers: Zz No Such Entry" if line.startswith("Covers: ") else line
                       for line in read(WORK, path).splitlines()])
    return "\"Zz No Such Entry\""


def drop_covers() -> str:
    path = first_brief()
    write_lines(path, [line for line in read(WORK, path).splitlines()
                       if not line.startswith("Covers: ")])
    return f"{path}: 0 \"Covers: \" lines"


def copy_brief() -> str:
    path = first_brief()
    write_new(f"{FEATURES}/zz-copy.md", read(WORK, path))
    return f"which {path}:"


def append_history() -> str:
    path = first_brief()
    write_lines(path, read(WORK, path).splitlines() + ["", "## History", "", "Zz."])
    return "\"## History\""


def move_open_first() -> str:
    path = first_brief()
    lines = read(WORK, path).splitlines()
    start = lines.index("## Open")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    moved, rest = lines[start:end], lines[:start] + lines[end:]
    at = rest.index("## Intent")
    write_lines(path, rest[:at] + moved + [""] + rest[at:])
    return "comes after \"## Open\""


def cut_at_open() -> str:
    path = first_brief()
    lines = read(WORK, path).splitlines()
    write_lines(path, lines[:lines.index("## Open")])
    return f"{path}: no \"## Open\""


def promise_in_open() -> str:
    path, lines, *_ = the_item()
    numbers = [int(match[2]) for match in map(NUMBERED.match, lines) if match and match[1] == "P"]
    ident = f"P{max(numbers) + 1}"
    at = lines.index("## Open") + 1
    write_lines(path, lines[:at] + [f"- {ident} [inferred] Zz."] + lines[at:])
    return f"{ident} is outside"


def edit_tag(replacement: str) -> str:
    """THE ITEM on one line, its tag replaced (`\\g<0>` is the tag itself)."""
    path, lines, start, end, text, ident = the_item()
    changed, count = TAG.subn(replacement, text, count=1)
    if not count:
        raise LookupError(f"{path}: {ident} has no tag")
    write_lines(path, lines[:start] + [changed] + lines[end:])
    return ident


def remove_tag() -> str:
    return f"{edit_tag('')} is not followed by a tag"


def add_second_tag() -> str:
    return edit_tag(r"\g<0> [inferred]") + " has a second tag, [inferred]"


def undate_tag() -> str:
    return f"{edit_tag('[owner, X-1]')} is not followed by a tag"


def repeat_item() -> str:
    path, lines, _, end, text, ident = the_item()
    write_lines(path, lines[:end] + [text] + lines[end:])
    return f"{ident} is already"


def add_unnumbered() -> str:
    path, lines, start, *_ = the_item()
    write_lines(path, lines[:start] + ["- Zz has no number."] + lines[start:])
    return "\"- Zz has no number.\""


CASES = [
    ("M1", "a tier misspelt", misspell_tier),
    ("M1", "an entry name repeated", repeat_entry),
    ("M1", "an unknown `- page: x` line", add_unknown_line),
] + [
    (row, f"{what} {done}", lambda edit=edit, kind=kind: edit(kind))
    for row, kind, what in (("M2", "pages", "a page"), ("M3", "tools", "a tool"),
                            ("M4", "menus", "a menu item"))
    for done, edit in (("dropped", drop_item), ("that does not exist", add_unknown_item),
                       ("assigned a second time", assign_twice))
] + [
    ("M5", "a decision file no one names", add_decision_file),
    ("B1", "`Covers:` naming no entry", cover_no_entry),
    ("B1", "no `Covers:` line", drop_covers),
    ("B1", "a brief copied", copy_brief),
    ("B2", "a History section", append_history),
    ("B2", "Open before Intent", move_open_first),
    ("B2", "no Open", cut_at_open),
    ("B3", "a promise in Open", promise_in_open),
    ("B3", "a tag removed", remove_tag),
    ("B3", "a second tag", add_second_tag),
    ("B3", "an owner tag with no date", undate_tag),
    ("B3", "a number used twice", repeat_item),
    ("B3", "an unnumbered promise", add_unnumbered),
]


def selftest() -> int:
    tools, menus = docs_site_proof.product_tools(), docs_site_proof.menu_items()
    try:
        try:
            fresh_copy()
            problems = check(WORK, tools, menus)
        except Exception as error:  # an instrument that cannot run is a FAIL
            print(f"FAIL CONTROL: {type(error).__name__}: {error}")
            return 1
        if problems:
            print("FAIL CONTROL: the tree itself has problems, so no selftest case was run; fix these "
                  "in the files they name:")
            print_problems(problems)
            return 1
        print("ok   CONTROL: the copy shows 0 problems")
        held = 1
        for row, what, edit in CASES:
            try:
                fresh_copy()
                before = snapshot()
                named = edit()
                if snapshot() == before:
                    raise RuntimeError("the edit changed nothing")
                problems = check(WORK, tools, menus)
                ok = ({failed for failed, _ in problems} == {row}
                      and any(named in message for _, message in problems))
                detail = "" if ok else f" — wanted {named!r}, problems {problems[:5]}"
            except Exception as error:  # an instrument that cannot run is a FAIL
                ok, detail = False, f" — {type(error).__name__}: {error}"
            held += ok
            print(f"{'ok  ' if ok else 'FAIL'} {row}: {what}{detail}")
    finally:
        shutil.rmtree(WORK, ignore_errors=True)
    print(f"{held}/{len(CASES) + 1} selftest cases held")
    return 0 if held == len(CASES) + 1 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--selftest", action="store_true")
    arguments = parser.parse_args()
    if arguments.selftest:
        return selftest()
    tools, menus = docs_site_proof.product_tools(), docs_site_proof.menu_items()
    problems = check(ROOT, tools, menus)
    print_problems(problems)
    print(f"feature map: {len(problems)} problems ({len(site_pages(ROOT))} pages, {len(tools)} "
          f"tools, {len(menus)} menu items, {len(map_rows(ROOT, tools, menus)[0])} entries, "
          f"{len(brief_files(ROOT))} briefs)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
