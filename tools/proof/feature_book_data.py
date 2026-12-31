#!/usr/bin/env python3
"""The feature book's data (`docs/feature-book/`): `designs/features/` read into the one JSON file the
site renders. No app, no network, no node, stdlib only. The site holds no text of a brief, the map or
a principle of its own, and no JavaScript that parses one: this file is the only reader.

    python3 tools/proof/feature_book_data.py [--out PATH]   # write src/data/book.json (or PATH)
    python3 tools/proof/feature_book_data.py --check        # the tree; nothing written (make test)
    python3 tools/proof/feature_book_data.py --selftest     # CONTROLs + T1..T16 (make test)
    python3 tools/proof/feature_book_data.py --built DIST   # the built site (make feature-book-build)

The rows. A problem in one of `READING` means the tree cannot be read into a book, and nothing is
written; under `--check` every row is a problem.

  M1-M5, B1-B3  `feature_map_proof.py`'s, passed on in its own words;
  K2  every entry of the map has a summary and a tier;
  K3  the map has at least one principle, and no principle's id twice;
  K4  every numbered line's tag splits into its kind, its date and the rest;
  K5  `docs/site/astro.config.mjs` holds the documentation site's address;
  K6  the "Every decision" table of `designs/spec/11-decisions/README.md` has an ID row;
  S1  every quoted relative path into `docs/site/` in the book's config and source exists;
  S2  no `set:html` in the book's source, but the one line of a copied `ProductWordmark.astro` that
      inlines its own SVG file: a brief's text reaches a page only through an escaping expression;
  H1  the built site's HTML files are exactly the pages the data asks for (and a 404 page);
  H2  every root-relative or `#` link names a file the site has and an id in it;
  H3  the search index is there;
  H4  no script, image, stylesheet, preload or icon comes from another host;
  H5  every outside link goes to the repository or the documentation site.

A writing run prints M2-M5 (the map against the live menus, tools, pages and decision files) as WARN
and writes the file: a map one menu item behind still makes a book worth reading. The file has no
time in it, so an unchanged tree gives the same bytes.

`--selftest` works on copies under `tools/proof/work/feature_book/`, fresh for each case and removed
at the end. An edit finds its place by kind, never by a feature's name. Exit 0 when all hold.
"""

import argparse
import contextlib
import functools
import html.parser
import io
import json
import os
import re
import shutil
import sys
import urllib.parse

import docs_site_proof
import feature_map_proof as proof
import spec_index_proof

ROOT = proof.ROOT
WORK = os.path.join(ROOT, "tools", "proof", "work", "feature_book")
BOOK = "docs/feature-book"
OUT = os.path.join(ROOT, "docs", "feature-book", "src", "data", "book.json")
SITE_CONFIG = "docs/site/astro.config.mjs"
INDEX = f"{proof.DECISIONS}/README.md"
REPO_URL = "https://github.com/kpgalligan/framejob"

READING = ("M1", "B1", "B2", "B3", "K2", "K3", "K4", "K5", "K6")
KINDS = ("owner", "owner-asked", "agent", "measured", "inferred")

TAG_PARTS = re.compile(r"^\[(owner asked|owner|measured|agent|inferred)"
                       rf"(?: ({proof.DATE}))?(?:, (.*))?\]$")
UNDATED = "date not recorded"
CODE = re.compile(r"`([^`]+)`")
HELD = "\ue000"  # stands for one code span while the runs and links around it are found
RUN = r"\*\*(?=\S)(?P<strong>.+?)(?<=\S)\*\*|\*(?=[^\s*])(?P<em>[^*]+?)(?<=\S)\*"
ISSUE = re.compile(r"#(\d+)")

SHARED_PATH = re.compile(r"""["'](\.\.?/[^"'\s]*)["']""")
RAW_HTML = "set:html"
WORDMARK = "src/components/ProductWordmark.astro"
WORDMARK_LINE = "<Fragment set:html={svg} />"
SOURCE_ENDINGS = (".astro", ".css", ".js", ".mjs", ".ts", ".md", ".mdx")


# Reading

def slug_of(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def decision_index(root: str) -> dict[str, str]:
    """Each decision ID and the file its row names. A cell `#a, #b` is two IDs."""
    index = {}
    path = os.path.join(root, INDEX)
    if not os.path.isfile(path):
        return index
    for line in proof.read(root, INDEX).splitlines():
        row = spec_index_proof.ID_ROW.match(line)
        if not row or row["id"] in (spec_index_proof.NO_ID, "ID"):
            continue
        for ident in row["id"].split(", "):
            index.setdefault(ident, row["name"])
    return index


@functools.lru_cache(maxsize=8)
def token_pattern(names: frozenset) -> re.Pattern:
    """A run, or a name, an issue number standing for itself, as a whole token, longest first."""
    listed = [re.escape(name) for name in sorted(names, key=lambda name: (-len(name), name))]
    refs = "|".join(listed + [r"#\d+"])
    firsts = "".join(sorted({re.escape(name[0]) for name in names} | {"#"}))
    # The look at the first character spares a thousand names at every other one.
    return re.compile(rf"{RUN}|(?=[{firsts}])(?<![\w#-])(?P<ref>{refs})(?!\w|-\w)")


def segments(text: str, index: dict[str, str], principles: set[str]) -> list[dict]:
    """A line's text as the pieces a page draws: code spans first, then the strong and em runs
    outside them (a run may hold a code span), then the links outside the runs."""
    codes = [match[1] for match in CODE.finditer(text)]
    masked, pieces, taken = CODE.sub(HELD, text), [], 0

    def plain(part, flag=None):
        nonlocal taken
        for piece in re.split(f"({HELD})", part):
            if not piece:
                continue
            made = {"t": "text", "v": piece}
            if piece == HELD:
                made = {"t": "code", "v": codes[taken]}
                taken += 1
            if flag:
                made[flag] = True
            pieces.append(made)

    at = 0
    for match in token_pattern(frozenset(index) | frozenset(principles)).finditer(masked):
        plain(masked[at:match.start()])
        at = match.end()
        if match["ref"] is None:
            flag = "strong" if match["strong"] is not None else "em"
            plain(match[flag], flag)
            continue
        name = match["ref"]
        ref, issue = {"t": "ref", "v": name}, ISSUE.fullmatch(name)
        if issue:
            ref["issue"] = int(issue[1])
        if name in index:
            ref["file"] = index[name]
        elif name in principles:
            ref["principle"] = name
        pieces.append(ref)
    plain(masked[at:])
    return pieces


def head_of(lines: list[str]) -> tuple[str, list[str], str]:
    """A brief's title, the entries it covers and its decision records, above the first section."""
    title, covers, records = "", [], []
    in_records = False
    for line in lines:
        if line.startswith("## "):
            break
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("Covers: "):
            covers = line[len("Covers: "):].split("; ")
        elif line.startswith("Decision records:"):
            in_records = True
            records.append(line[len("Decision records:"):].strip())
            continue
        elif in_records and line.strip():
            records.append(line.strip())
            continue
        in_records = False
    return title, covers, " ".join(part for part in records if part)


def split_tag(tag: str) -> dict | None:
    parts = TAG_PARTS.match(tag)
    if not parts or (parts[2] is not None) != parts[1].startswith("owner"):
        return None
    return {"kind": parts[1].replace(" ", "-"), "date": None if parts[2] in (None, UNDATED) else parts[2],
            "rest": parts[3] or ""}


def read_brief(root: str, name: str, cut) -> tuple[dict, list[tuple[str, str]]]:
    """One brief as the book has it; `cut` is `segments` with its index and principles."""
    path = f"{proof.FEATURES}/{name}"
    lines = proof.read(root, path).splitlines()
    title, covers, records = head_of(lines)
    counts = dict.fromkeys(("owner", "owner_asked", "agent", "measured", "open"), 0)
    sections, problems, paragraph = [], [], []
    items = {start: (end, text) for _, start, end, text in proof.brief_items(lines)}

    def close():
        if paragraph and sections:
            sections[-1]["blocks"].append({"kind": "text", "text": cut(" ".join(paragraph))})
        paragraph.clear()

    i = next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))
    while i < len(lines):
        line = lines[i]
        if i not in items:
            if not line.strip() or proof.HEADING.match(line):
                close()
                if line.startswith("## "):
                    sections.append({"name": line[3:], "id": slug_of(line[3:]), "blocks": []})
            else:
                paragraph.append(line.strip())
            i += 1
            continue
        close()
        end, text = items[i]
        blocks, numbered = sections[-1]["blocks"], proof.NUMBERED.match(text)
        if numbered:
            ident, rest = numbered[1] + numbered[2], text[numbered.end():].strip()
            found = proof.TAG.match(rest)
            tag = split_tag(found[0]) if found else None
            if tag is None:
                problems.append(("K4", f"{path}:{i + 1}: {ident} has no tag that splits into a kind, "
                                       f"a date and the rest: \"{rest[:60]}\""))
            else:
                key = {"owner-asked": "owner_asked", "inferred": "agent"}.get(tag["kind"], tag["kind"])
                counts[key] += 1
                blocks.append({"kind": "line", "id": ident, "anchor": ident.lower(), "line": i + 1,
                               "tag": tag | {"rest": cut(tag["rest"])},
                               "text": cut(rest[found.end():].strip())})
        elif sections[-1]["name"] == "Open":
            counts["open"] += 1
            blocks.append({"kind": "open", "anchor": f"open-{counts['open']}", "text": cut(text[2:])})
        else:
            blocks.append({"kind": "text", "text": cut(text[2:])})
        i = end
    close()
    return {"slug": name[:-len(".md")], "title": title, "source": path, "covers": covers,
            "records": cut(records), "counts": counts, "sections": sections}, problems


def every_ref(value):
    """Every `ref` segment anywhere in a piece of the book."""
    if isinstance(value, dict):
        if value.get("t") == "ref":
            yield value
        else:
            for inner in value.values():
                yield from every_ref(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from every_ref(inner)


def every_line(book: dict):
    for brief in book["briefs"]:
        for section in brief["sections"]:
            yield from (block for block in section["blocks"] if block["kind"] == "line")


@functools.lru_cache(maxsize=1)
def live_names() -> tuple[set[str], set[str]]:
    return docs_site_proof.product_tools(), docs_site_proof.menu_items()


def build(root: str) -> tuple[dict | None, list[tuple[str, str]]]:
    """The book and every problem; no book when a READING row has one."""
    problems = proof.check(root, *live_names())
    if not os.path.isfile(os.path.join(root, proof.MAP)):
        return None, problems
    found, _ = proof.parse_map(proof.read(root, proof.MAP))
    for entry in found.entries:
        for what in ("summary", "tier"):
            if not entry[what]:
                problems.append(("K2", f"{proof.MAP}:{entry['line']}: \"{entry['name']}\" has no {what}"))
    if not found.principles:
        problems.append(("K3", f"{proof.MAP}: no principle under \"## {proof.PRINCIPLES}\""))
    lines_of = {}
    for principle in found.principles:
        if principle["id"] in lines_of:
            problems.append(("K3", f"{proof.MAP}:{principle['line']}: {principle['id']} is already at "
                                   f"line {lines_of[principle['id']]}"))
        lines_of.setdefault(principle["id"], principle["line"])
    config = os.path.join(root, SITE_CONFIG)
    address = docs_site_proof.site_address(proof.read(root, SITE_CONFIG)) if os.path.isfile(config) else None
    if not address:
        problems.append(("K5", f"{SITE_CONFIG}: no `site` with an https:// address"))
    index = decision_index(root)
    if not index:
        problems.append(("K6", f"{INDEX}: no row of the \"Every decision\" table has an ID"))

    def cut(text):
        return segments(text, index, set(lines_of))

    def unreadable():
        return any(row in READING for row, _ in problems)

    if unreadable():
        return None, problems
    briefs = []
    for name in proof.brief_files(root):
        brief, faults = read_brief(root, name, cut)
        briefs.append(brief)
        problems += faults
    if unreadable():
        return None, problems
    brief_of = {name: brief["slug"] for brief in briefs for name in brief["covers"]}
    counts = {key: sum(brief["counts"][key] for brief in briefs)
              for key in ("owner", "owner_asked", "agent", "measured", "open")}
    counts |= {"areas": len(found.areas), "entries": len(found.entries), "briefs": len(briefs),
               "principles": len(found.principles),
               "lines": sum(value for key, value in counts.items() if key != "open")}
    cited = [(brief["slug"], {ref["principle"] for ref in every_ref(brief) if "principle" in ref})
             for brief in briefs]
    return {
        "meta": {"repo_url": REPO_URL, "docs_url": address, "counts": counts},
        "areas": [{"name": area, "slug": slug_of(area),
                   "entries": [entry["name"] for entry in found.entries if entry["area"] == area]}
                  for area in found.areas],
        "entries": [{"name": entry["name"], "tier": entry["tier"], "area": entry["area"],
                     "summary": cut(entry["summary"]), "brief": brief_of.get(entry["name"]),
                     "pages": entry["pages"], "tools": entry["tools"], "menus": entry["menus"],
                     "decisions": cut(entry["decisions"])} for entry in found.entries],
        "briefs": briefs,
        "principles": [{"id": principle["id"], "anchor": principle["id"].lower(),
                        "text": cut(principle["text"]),
                        "cited_by": [slug for slug, ids in cited if principle["id"] in ids]}
                       for principle in found.principles],
    }, problems


# The book's source and the built site

def source_files(root: str) -> list[str]:
    """The book's config and every text file of its source, but the data."""
    folder, paths = os.path.join(root, BOOK), []
    if os.path.isfile(os.path.join(folder, "astro.config.mjs")):
        paths.append("astro.config.mjs")
    for place, _, names in os.walk(os.path.join(folder, "src")):
        paths += [os.path.relpath(os.path.join(place, name), folder) for name in names
                  if name.endswith(SOURCE_ENDINGS)]
    return sorted(paths)


def source_rows(root: str) -> list[tuple[str, str]]:
    problems = []
    for path in source_files(root):
        shown = f"{BOOK}/{path}"
        wordmark, held = path == WORDMARK, 0
        for number, line in enumerate(proof.read(root, shown).splitlines(), 1):
            for quoted in SHARED_PATH.findall(line):
                target = quoted.partition("?")[0]
                if "/site/" in target and not os.path.exists(
                        os.path.join(root, os.path.dirname(shown), target)):
                    problems.append(("S1", f"{shown}:{number}: {quoted} does not exist"))
            if RAW_HTML in line:
                held += 1
                if not wordmark or line.strip() != WORDMARK_LINE or held > 1:
                    problems.append(("S2", f"{shown}:{number}: {RAW_HTML} (a page draws the book's text "
                                           "as an escaping expression)"))
            if wordmark and re.search("book", line, re.I):
                problems.append(("S2", f"{shown}:{number}: the copied wordmark reads nothing of the book"))
        if wordmark and not held:
            problems.append(("S2", f"{shown}:1: no \"{WORDMARK_LINE}\" line"))
    return problems


class Page(html.parser.HTMLParser):
    """A built page's ids, its links, and what it loads."""

    LOADS = {"stylesheet", "preload", "modulepreload", "icon"}

    def __init__(self, text: str):
        super().__init__()
        self.ids, self.hrefs, self.anchors, self.loads = set(), [], [], []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = {name: value or "" for name, value in attrs}
        if "id" in values:
            self.ids.add(values["id"])
        if "href" in values:
            self.hrefs.append(values["href"])
            if tag == "a":
                self.anchors.append(values["href"])
            elif tag == "link" and self.LOADS & set(values.get("rel", "").split()):
                self.loads.append(values["href"])
        if tag in ("script", "img") and "src" in values:
            self.loads.append(values["src"])


def wanted_pages(book: dict) -> set[str]:
    folders = ["principles", "open", "deferred", "not-wanted", "owner-decisions", "agent-defaults"]
    folders += [f"agent-defaults/{area['slug']}" for area in book["areas"]]
    folders += [f"features/{brief['slug']}" for brief in book["briefs"]]
    return {"index.html"} | {f"{folder}/index.html" for folder in folders}


def built_rows(dist: str, book: dict) -> list[tuple[str, str]]:
    problems, files, pages = [], set(), {}
    for place, _, names in os.walk(dist):
        files |= {os.path.relpath(os.path.join(place, name), dist) for name in names}
    for path in sorted(path for path in files if path.endswith(".html")):
        with open(os.path.join(dist, path), encoding="utf-8") as handle:
            pages[path] = Page(handle.read())
    wanted = wanted_pages(book)
    problems += [("H1", f"{path}: missing") for path in sorted(wanted - set(pages))]
    problems += [("H1", f"{path}: no such page is asked for")
                 for path in sorted(set(pages) - wanted - {"404.html"})]
    if "pagefind/pagefind.js" not in files:
        problems.append(("H3", "pagefind/pagefind.js: missing"))
    for path, page in pages.items():
        for href in sorted(set(page.hrefs)):
            if not href.startswith(("/", "#")) or href.startswith("//"):
                continue
            place, _, fragment = href.partition("#")
            place = urllib.parse.unquote(place.partition("?")[0])
            target = path
            if place:
                target = place.lstrip("/")
                if target not in files:
                    target = os.path.join(target, "index.html").lstrip("/")
            if target not in files:
                problems.append(("H2", f"{path}: {href} names no file"))
            elif fragment and (target not in pages
                               or urllib.parse.unquote(fragment) not in pages[target].ids):
                problems.append(("H2", f"{path}: {href} names no id in {target}"))
        problems += [("H4", f"{path}: loads {address}") for address in sorted(set(page.loads))
                     if address.startswith(("http", "//"))]
        problems += [("H5", f"{path}: links to {href}") for href in sorted(set(page.anchors))
                     if href.startswith(("http", "//"))
                     and not href.startswith((book["meta"]["repo_url"], book["meta"]["docs_url"]))]
    return problems


# The commands

def print_rows(word: str, rows: list[tuple[str, str]]) -> None:
    for row, message in sorted(rows):
        print(f"{word} {row} {message}")


def counts_line(book: dict | None, problems: int, warnings: int) -> str:
    start = f"feature book: {problems} problems, {warnings} warnings"
    if book is None:
        return f"{start} (the tree cannot be read into a book)"
    counts = book["meta"]["counts"]
    return (f"{start} ({counts['areas']} areas, {counts['entries']} entries, {counts['briefs']} briefs, "
            f"{counts['principles']} principles, {counts['lines']} lines: {counts['owner']} owner, "
            f"{counts['owner_asked']} owner asked, {counts['agent']} agent, {counts['measured']} "
            f"measured; {counts['open']} open; {sum(1 for _ in every_ref(book))} links)")


def write_book(root: str, out: str) -> int:
    book, problems = build(root)
    stopping = [problem for problem in problems if problem[0] in READING]
    warnings = [problem for problem in problems if problem[0] not in READING]
    print_rows("FAIL", stopping)
    print_rows("WARN", warnings)
    if book is not None:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(book, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
    print(counts_line(book, len(stopping), len(warnings)))
    return 1 if book is None else 0


def check_tree(root: str) -> int:
    book, problems = build(root)
    problems = problems + source_rows(root)
    print_rows("FAIL", problems)
    print(counts_line(book, len(problems), 0))
    return 1 if problems else 0


def check_built(dist: str) -> int:
    book, problems = build(ROOT)
    if book is None:
        print_rows("FAIL", problems)
        print(counts_line(book, len(problems), 0))
        return 1
    if not os.path.isdir(dist):
        print(f"FAIL H1 {dist}: no such folder")
        return 1
    problems = built_rows(dist, book)
    print_rows("FAIL", problems)
    print(f"feature book, built: {len(problems)} problems ({len(wanted_pages(book))} pages)")
    return 1 if problems else 0


# The selftest

def fresh_copy() -> None:
    shutil.rmtree(WORK, ignore_errors=True)
    for folder in (proof.FEATURES, proof.DECISIONS):
        shutil.copytree(os.path.join(ROOT, folder), os.path.join(WORK, folder))
    for path in (proof.SITE_LIST, SITE_CONFIG):
        put(path, proof.read(ROOT, path))


def put(path: str, text: str) -> None:
    full = os.path.join(WORK, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as handle:
        handle.write(text)


def put_lines(path: str, lines: list[str]) -> None:
    put(path, "\n".join(lines) + "\n")


def first_brief() -> tuple[str, str, list[str]]:
    name = proof.brief_files(WORK)[0]
    path = f"{proof.FEATURES}/{name}"
    return name[:-len(".md")], path, proof.read(WORK, path).splitlines()


def need(held: bool, what: str) -> None:
    if not held:
        raise AssertionError(what)


def built_copy() -> dict:
    """The copy's book, which must have no problem."""
    book, problems = build(WORK)
    need(book is not None and not problems, f"problems {problems[:5]}")
    return book


def brief_named(book: dict, slug: str) -> dict:
    return next(brief for brief in book["briefs"] if brief["slug"] == slug)


def add_promise(tag: str, text: str) -> tuple[dict, dict, dict]:
    """A promise put after the first brief's last: its block, and the brief's counts before and
    after."""
    slug, path, lines = first_brief()
    before = brief_named(built_copy(), slug)["counts"]
    numbers = [int(match[2]) for match in map(proof.NUMBERED.match, lines) if match and match[1] == "P"]
    ident = f"P{max(numbers) + 1}"
    _, _, end, _ = [item for item in proof.brief_items(lines) if item[0] == "Promises"][-1]
    put_lines(path, lines[:end] + [f"- {ident} {tag} {text}"] + lines[end:])
    brief = brief_named(built_copy(), slug)
    block = next(block for section in brief["sections"] for block in section["blocks"]
                 if block.get("id") == ident)
    return block, before, brief["counts"]


def control() -> None:
    book = built_copy()
    kinds, opened, briefs = dict.fromkeys(KINDS, 0), 0, 0
    folder = os.path.join(WORK, proof.FEATURES)
    for name in os.listdir(folder):
        if name in ("MAP.md", "README.md"):
            continue
        briefs += 1
        text = proof.read(WORK, f"{proof.FEATURES}/{name}")
        for kind in re.findall(r"^- [PLND]\d+\s+\[(owner\s+asked|owner|agent|measured|inferred)\b",
                               text, re.M):
            kinds["-".join(kind.split())] += 1
        opened += len(re.findall(r"^- ", text.partition("\n## Open\n")[2], re.M))
    entries = len(re.findall(r"^### ", proof.read(WORK, proof.MAP), re.M))
    read_kinds = dict.fromkeys(KINDS, 0)
    for line in every_line(book):
        read_kinds[line["tag"]["kind"]] += 1
    counts = book["meta"]["counts"]
    need(read_kinds == kinds, f"kinds {read_kinds}, counted {kinds}")
    need((counts["entries"], counts["briefs"], counts["open"], counts["lines"])
         == (entries, briefs, opened, sum(kinds.values())), f"{counts}, counted {entries} entries, "
         f"{briefs} briefs, {opened} open, {kinds}")
    need((counts["owner"], counts["owner_asked"], counts["agent"], counts["measured"])
         == (kinds["owner"], kinds["owner-asked"], kinds["agent"] + kinds["inferred"],
             kinds["measured"]), f"{counts} against {kinds}")


def owner_line() -> None:
    block, before, after = add_promise("[owner 2026-01-02, #5]",
                                       "Zz {x} <y> `a *b*` then *e* and *label: `code`*.")
    tag, text = block["tag"], block["text"]
    need((tag["kind"], tag["date"]) == ("owner", "2026-01-02"), f"tag {tag}")
    need([ref["issue"] for ref in tag["rest"]] == [5], f"rest {tag['rest']}")
    need(text == [{"t": "text", "v": "Zz {x} <y> "}, {"t": "code", "v": "a *b*"},
                  {"t": "text", "v": " then "}, {"t": "text", "v": "e", "em": True},
                  {"t": "text", "v": " and "}, {"t": "text", "v": "label: ", "em": True},
                  {"t": "code", "v": "code", "em": True}, {"t": "text", "v": "."}], f"text {text}")
    need(after == before | {"owner": before["owner"] + 1}, f"counts {before} to {after}")


def asked_line() -> None:
    block, before, after = add_promise("[owner asked date not recorded, #7]", "Zz.")
    need((block["tag"]["kind"], block["tag"]["date"]) == ("owner-asked", None), f"tag {block['tag']}")
    need(after == before | {"owner_asked": before["owner_asked"] + 1}, f"counts {before} to {after}")


def decision_line() -> None:
    ident, name = next(iter(decision_index(WORK).items()))
    block, _, _ = add_promise(f"[agent, {ident}]", "Zz.")
    rest = block["tag"]["rest"]
    need(len(rest) == 1 and rest[0]["v"] == ident and rest[0].get("file") == name, f"rest {rest}")


def open_bullet() -> None:
    slug, path, lines = first_brief()
    before = brief_named(built_copy(), slug)["counts"]["open"]
    while not lines[-1].strip():
        lines.pop()
    need(lines.index("## Open") == max(i for i, line in enumerate(lines) if line.startswith("## ")),
         "Open is not the last section")
    put_lines(path, lines + ["- Zz `one", "  span` end."])
    brief = brief_named(built_copy(), slug)
    block = brief["sections"][-1]["blocks"][-1]
    need(brief["counts"]["open"] == before + 1, f"open {before} to {brief['counts']['open']}")
    need(block == {"kind": "open", "anchor": f"open-{before + 1}",
                   "text": [{"t": "text", "v": "Zz "}, {"t": "code", "v": "one span"},
                            {"t": "text", "v": " end."}]}, f"block {block}")


def principle_cited() -> None:
    cited = next(item for item in built_copy()["principles"] if item["id"] == "X2")["cited_by"]
    name = next(name for name in proof.brief_files(WORK) if name[:-len(".md")] not in cited)
    path = f"{proof.FEATURES}/{name}"
    lines = proof.read(WORK, path).splitlines()
    at = lines.index("## Open") + 1
    put_lines(path, lines[:at] + ["- Zz, as X2 has it."] + lines[at:])
    after = next(item for item in built_copy()["principles"] if item["id"] == "X2")["cited_by"]
    need(sorted(after) == sorted(cited + [name[:-len(".md")]]), f"cited by {after}")


def stops(row: str, named: str) -> None:
    """The copy gives no book, every problem of `row` and one naming `named`, and writes no file."""
    book, problems = build(WORK)
    need(book is None and {failed for failed, _ in problems} == {row}
         and any(named in message for _, message in problems),
         f"wanted {row} {named!r}, book {book is not None}, problems {problems[:5]}")
    code, text, out = writing_run()
    need(code == 1 and not os.path.exists(out) and f"FAIL {row} " in text, f"exit {code}: {text}")


def writing_run() -> tuple[int, str, str]:
    out, printed = os.path.join(WORK, "out", "book.json"), io.StringIO()
    with contextlib.redirect_stdout(printed):
        code = write_book(WORK, out)
    return code, printed.getvalue(), out


def no_summary() -> None:
    lines = proof.read(WORK, proof.MAP).splitlines()
    at = next(i for i, line in enumerate(lines) if proof.ENTRY.match(line))
    end = next(i for i in range(at + 1, len(lines)) if lines[i].startswith("- "))
    put_lines(proof.MAP, lines[:at + 1] + lines[end:])
    stops("K2", f"MAP.md:{at + 1}: ")


def principle_twice() -> None:
    lines = proof.read(WORK, proof.MAP).splitlines()
    at = next(i for i, line in enumerate(lines) if proof.PRINCIPLE.match(line))
    ident = proof.PRINCIPLE.match(lines[at])[1]
    put_lines(proof.MAP, lines[:at] + [f"- {ident} Zz."] + lines[at:])
    stops("K3", f"MAP.md:{at + 2}: {ident} is already at line {at + 1}")


def no_tag() -> None:
    _, path, lines = first_brief()
    start, end, text = next((start, end, text) for _, start, end, text in proof.brief_items(lines)
                            if proof.NUMBERED.match(text))
    put_lines(path, lines[:start] + [proof.TAG.sub("", text, count=1)] + lines[end:])
    stops("B3", "is not followed by a tag")


def no_brief() -> None:
    slug, path, _ = first_brief()
    covers = brief_named(built_copy(), slug)["covers"]
    os.remove(os.path.join(WORK, path))
    book = built_copy()
    need(all(entry["brief"] is None for entry in book["entries"] if entry["name"] in covers)
         and sum(entry["brief"] is None for entry in book["entries"]) == len(covers), f"{covers}")


def rows_of(problems: list[tuple[str, str]], *wanted: str) -> None:
    need([row for row, _ in problems] == list(wanted), f"wanted {wanted}, problems {problems[:5]}")


def missing_shared_file() -> None:
    put(f"{BOOK}/astro.config.mjs", "const a = '../site/astro.config.mjs';\n")
    rows_of(source_rows(WORK))
    put(f"{BOOK}/astro.config.mjs", "const a = '../site/zz-none.css';\n")
    rows_of(source_rows(WORK), "S1")


def raw_html() -> None:
    page, mark = f"{BOOK}/src/pages/index.astro", f"{BOOK}/{WORDMARK}"
    put(page, "<p>{segment.v}</p>\n")
    rows_of(source_rows(WORK))
    put(page, "<p set:html={segment.v} />\n")
    rows_of(source_rows(WORK), "S2")
    os.remove(os.path.join(WORK, page))
    put(mark, f"<span>\n  {WORDMARK_LINE}\n</span>\n")
    rows_of(source_rows(WORK))
    put(mark, f"<span>\n  {WORDMARK_LINE}\n  {WORDMARK_LINE}\n</span>\n")
    rows_of(source_rows(WORK), "S2")


def built_case(edit=None) -> list[tuple[str, str]]:
    """The rows over a made-up site with every page the copy's book asks for, after `edit`."""
    book = built_copy()
    dist = os.path.join(WORK, "dist")
    line = next(f"/features/{brief['slug']}/" for brief in book["briefs"])
    shown = (f'<link rel="stylesheet" href="/a.css"><h1 id="_top">Zz</h1><a href="#_top">a</a>'
             f'<a href="{line}#_top">b</a><a href="{book["meta"]["docs_url"]}/a/">c</a>'
             f'<a href="{REPO_URL}/issues/1">d</a>')
    files = {page: shown for page in wanted_pages(book)}
    files |= {"a.css": "", "pagefind/pagefind.js": ""}
    if edit:
        edit(files)
    for path, text in files.items():
        put(f"dist/{path}", text)
    return built_rows(dist, book)


def built_control() -> None:
    rows_of(built_case())


def page_removed() -> None:
    rows_of(built_case(lambda files: files.pop("deferred/index.html")), "H1")


def added(text: str):
    def edit(files):
        files["open/index.html"] += text
    return edit


def dangling_fragment() -> None:
    rows_of(built_case(added('<a href="/deferred/#zz">e</a>')), "H2")


def outside_stylesheet() -> None:
    rows_of(built_case(added('<link rel="stylesheet" href="https://example.com/a.css">')), "H4")


def outside_link() -> None:
    rows_of(built_case(added('<a href="https://example.com/">e</a>')), "H5")


def map_behind() -> None:
    lines = proof.read(WORK, proof.MAP).splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("- tools: "))
    rest = lines[at][len("- tools: "):].split(", ")[1:]
    lines[at:at + 1] = ["- tools: " + ", ".join(rest)] if rest else []
    put_lines(proof.MAP, lines)
    book, problems = build(WORK)
    need(book is not None, f"no book: {problems[:5]}")
    rows_of(problems, "M3")
    code, text, out = writing_run()
    need(code == 0 and os.path.isfile(out) and "WARN M3 " in text, f"exit {code}: {text}")
    with contextlib.redirect_stdout(io.StringIO()):
        code = check_tree(WORK)
    need(code == 1, f"--check exits {code}")


CASES = [
    ("T1", "an owner's line: its tag, its text verbatim, a code span in an emphasis", owner_line),
    ("T2", "an `owner asked` line with no date is not counted as the owner's", asked_line),
    ("T3", "a decision's ID links its file", decision_line),
    ("T4", "an Open bullet with a code span broken over two lines", open_bullet),
    ("T5", "a principle's `cited_by`", principle_cited),
    ("T6", "an entry with no summary (K2)", no_summary),
    ("T7", "a principle's id repeated (K3)", principle_twice),
    ("T8", "a tag removed: no book, no file (B3)", no_tag),
    ("T9", "an entry whose brief is gone", no_brief),
    ("T10", "a shared path that does not exist (S1)", missing_shared_file),
    ("T11", "raw HTML in the source, and the wordmark's one line (S2)", raw_html),
    ("CONTROL", "a made-up built site shows 0 problems", built_control),
    ("T12", "a page removed (H1)", page_removed),
    ("T13", "a link to an id that is not there (H2)", dangling_fragment),
    ("T14", "a stylesheet from another host (H4)", outside_stylesheet),
    ("T15", "a link to another host (H5)", outside_link),
    ("T16", "a map behind the tree is warned of, and --check fails it (M3)", map_behind),
]


def selftest() -> int:
    held = 0
    try:
        try:
            fresh_copy()
            control()
        except Exception as error:  # an instrument that cannot run is a FAIL
            print(f"FAIL CONTROL: {type(error).__name__}: {error}")
            print("the tree itself has problems, or its counts differ, so no selftest case was run")
            return 1
        held += 1
        print("ok   CONTROL: the copy shows 0 problems, and its totals are an independent count's")
        for row, what, case in CASES:
            try:
                fresh_copy()
                case()
                held += 1
                print(f"ok   {row}: {what}")
            except Exception as error:  # an instrument that cannot run is a FAIL
                print(f"FAIL {row}: {what} — {type(error).__name__}: {error}")
    finally:
        shutil.rmtree(WORK, ignore_errors=True)
    print(f"{held}/{len(CASES) + 1} selftest cases held")
    return 0 if held == len(CASES) + 1 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", metavar="PATH", default=OUT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--built", metavar="DIST")
    arguments = parser.parse_args()
    if arguments.selftest:
        return selftest()
    if arguments.check:
        return check_tree(ROOT)
    if arguments.built:
        return check_built(arguments.built)
    return write_book(ROOT, arguments.out)


if __name__ == "__main__":
    sys.exit(main())
