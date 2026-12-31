#!/usr/bin/env python3
"""The documentation site (`docs/site/`) against the tree. No app, no build, no network, stdlib
only; `pnpm build` in `docs/site/` is what proves the site renders and its links land.

A user-visible change has to reach the site, and nothing about the site's build notices a menu
item or an agent tool it has never heard of. These rows do:

  D1  every page has a title and a description;
  D2  the sidebar and the pages are one-to-one;
  D3  every feature in `src/data/features.json` names a page, and an anchor that page has;
  D4  every product tool in `AgentCatalog*.swift` has a heading on an `mcp/` page, and no dev tool
      (`AgentServer+DevTools.swift`) is named anywhere;
  D5  every menu item in `AppDelegate+*Menu*.swift` and `EditorViewController+GraphicMenus.swift`
      is on a reference page;
  D6  no page names something internal: a decision ID, a road map, an `rc_*` export, a source
      file, a dev launch default;
  D7  no page or data file holds a local path;
  D8  every `<Shot>` names a capture that exists in both looks;
  D9  no page uses the words `docs/site/CLAUDE.md` bans;
  D10 every tool an `AtAGlance` names is a product tool, and every step of a menu path written on
      a page is a string in `app/Sources` (`MACOS_MENU` allows what macOS draws itself), so a
      renamed menu item can't stay on the site under its old name;
  D11 the site replaced the user guide, so `docs/guide/` does not exist and no text file the gate
      hashes, whatever its suffix, outside `archive/`, `designs/adr/` and `GUIDE_ALLOWED`, links
      into it (a relative link, or a GitHub URL of this repository);
  D12 no page has a `{` in its prose: MDX reads one as code, and the site then fails to build
      (`node docs/site/scripts/check-pages.mjs` parses a page whole; this row needs no node);
  D13 the numbers of agent tools stated on `mcp/tools`, on `mcp/overview` and in the feature list's
      `mcp-tool-catalog` row are the catalog's: an edit tool is an `opTool(`, an app tool a `tool(`,
      and a place that no longer states a number it should (`COUNT_PLACES`) fails too;
  D14 the site's address is one address: `site` in `astro.config.mjs` holds it, `README.md` links
      and a string in `app/Sources` are on it, each names a page (and an anchor) in the tree by its
      published path, and no `README.md` link points at a page's source.

    python3 tools/proof/docs_site_proof.py                       # the tree (make test)
    python3 tools/proof/docs_site_proof.py --pages a.mdx b.mdx   # those pages: D1, D6–D9, D12
    python3 tools/proof/docs_site_proof.py --guide               # D11 alone (make gate's names)
    python3 tools/proof/docs_site_proof.py --selftest            # CONTROL + M1..M24

`--selftest` copies the site's inputs to `tools/proof/work/docs_site/` and requires the copy to
show no problem (CONTROL), then sixteen mutants, each on a fresh copy, to show a problem in exactly
its row; then D11's CONTROL on a scratch root, `tools/proof/work/docs_site_guide/`, and its four
mutants; then D14's CONTROL over the tree's own texts and its four, each to show one problem, its
own: twenty-four mutants in all. Exit 0 when all hold, 1 otherwise.
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SITE = os.path.join(ROOT, "docs", "site")
WORK = os.path.join(ROOT, "tools", "proof", "work", "docs_site")
SOURCES = os.path.join(ROOT, "app", "Sources")

# A menu's own title is not an item, and macOS writes these rows' text itself.
MENU_SKIP = {"MainMenu", "Services", "Open Recent"}

# The menus, and the steps of a menu path macOS draws or the app words as it runs: File's document
# items, Undo's name for the edit, and a Settings section's info button.
TOP_MENUS = {"File", "Edit", "Insert", "Clip", "Track", "Mark", "View", "Window", "Help",
             "Frame Job"}
MACOS_MENU = re.compile(r"^(?:Revert To|Move To…|Share|Close All|Undo .+|Redo .+|ⓘ|.+, for the key)$")

# Decision IDs by prefix. AC-3 is an audio format, so AC is not among them.
INTERNAL = (
    (re.compile(r"\b(?:AI|AP|AS|AU|CAM|CJ|CO|CU|CX|FC|GR|HD|MC|MT|NM|PR|PUB|REC|RMP|SH|SR|SW|SY|TL"
                r"|TR|TU|TX|VR)-\d+\b|\bG-\d{1,3}\b"), "a decision ID"),
    (re.compile(r"§\s?\d"), "a spec section"),
    (re.compile(r"\broad ?map\b", re.I), "a road map"),
    (re.compile(r"\brc_[a-z_]+"), "an rc_ export"),
    (re.compile(r"-RCDev|FRAMEJOB_DEV_TOOLS"), "a dev default"),
    (re.compile(r"app/Sources|core/src|tools/proof|\b\w+\.swift\b|\b\w+\.rs\b"), "a source file"),
    (re.compile(r"(?<![\w&/#])#\d{3}\b"), "an issue number"),
)
LOCAL_PATH = re.compile(r"/Users/[a-z]|/private/(?:tmp|var)|/var/folders/")
BANNED = re.compile(r"\b(?:seamless(?:ly)?|effortless(?:ly)?|robust|powerful|simply|supercharge"
                    r"|unleash)\b", re.I)
FENCE = re.compile(r"^```.*?^```", re.M | re.S)

# D13. The places that state how many tools an agent gets, and the kinds each states: every tool,
# the edit tools, the app tools. A place is a page, or `#` and a feature's id.
TOOL_COUNT = re.compile(r"\b(\d+) (?:(edit|app) )?tools\b")
COUNT_PLACES = {
    "mcp/tools": ("all", "edit", "app"),
    "mcp/overview": ("all",),
    "#mcp-tool-catalog": ("all", "edit", "app"),
}

# D11. The history keeps its links to the retired guide; the guide itself existing is its own row.
# Every other listed file is read, whatever its suffix, unless it is binary (a NUL byte, or not
# UTF-8): a PNG, a font, a test video.
GUIDE_EXEMPT = ("archive/", "designs/adr/", "docs/guide/")
# The files the tree needs let past, each for its reason:
GUIDE_ALLOWED = {
    # this proof: its selftest's fixtures are links into the guide (relative and GitHub URLs)
    "tools/proof/docs_site_proof.py",
}
GUIDE_WORK = os.path.join(ROOT, "tools", "proof", "work", "docs_site_guide")
GUIDE_LINKS = (
    re.compile(r"\]\(\s*<?([^)\s>]+)"),                              # [text](target)
    re.compile(r"^\s{0,3}\[[^\]\n]+\]:\s*<?([^\s>]+)", re.M),          # [ref]: target
    re.compile(r"\b(?:href|src)\s*=\s*[\"']([^\"']+)[\"']"),          # href="target"
    re.compile(r"(https?://[^\s)\]>\"'`]+)"),                         # a bare URL
)

# D14. The site's address in its own config, and where the pages' sources are.
SITE_ADDRESS = re.compile(r"^\s*site:\s*[\"'](https://[^\"'\s]+)[\"']", re.M)
PAGE_SOURCES = "docs/site/src/content/docs/"


def content_dir(site):
    return os.path.join(site, "src", "content", "docs")


def pages(site):
    """{slug: path} for every page, the home page's slug being ''."""
    found = {}
    base = content_dir(site)
    for path in glob.glob(os.path.join(base, "**", "*.md*"), recursive=True):
        slug = os.path.relpath(path, base).rsplit(".", 1)[0]
        found["" if slug == "index" else slug] = path
    return found


def split_page(text):
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    return (match.group(1), match.group(2)) if match else ("", text)


def slugify(text):
    """A heading's anchor, as Starlight makes it (github-slugger)."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("`", "").replace("*", "").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(text):
    """Every anchor a page has: its headings, numbered as repeats are, and any explicit id."""
    body = FENCE.sub("", split_page(text)[1])
    seen, found = {}, set()
    for heading in re.findall(r"^#{2,6}\s+(.+?)\s*$", body, re.M):
        slug = slugify(heading)
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        found.add(slug if count == 0 else f"{slug}-{count}")
    found.update(re.findall(r"""\bid=["']([^"']+)["']""", body))
    return found


def headings(text):
    return {slugify(heading) for heading in
            re.findall(r"^#{2,6}\s+(.+?)\s*$", FENCE.sub("", split_page(text)[1]), re.M)}


def catalog_rows():
    """{tool: the function its catalog row calls}: `opTool` for an edit tool, `tool` for an app
    tool."""
    rows = {}
    for path in glob.glob(os.path.join(SOURCES, "AgentCatalog*.swift")):
        for call, name in re.findall(r'\b([A-Za-z]*[Tt]ool)\(\s*(?:name:\s*)?"([a-z][a-z0-9_]+)"',
                                     open(path, encoding="utf-8").read()):
            rows[name] = call
    return rows


def product_tools():
    return set(catalog_rows())


def tool_counts():
    """How many tools the catalog holds, by the kinds the site states."""
    calls = list(catalog_rows().values())
    return {"all": len(calls), "edit": calls.count("opTool"), "app": calls.count("tool")}


def count_rows(texts, data, counts):
    """D13 for every place in `COUNT_PLACES`."""
    problems = []
    summaries = {"#" + feature["id"]: feature["summary"]
                 for section in data["sections"] for feature in section["features"]}
    for place, kinds in COUNT_PLACES.items():
        stated = [(kind or "all", int(number)) for number, kind in
                  TOOL_COUNT.findall(summaries.get(place) or texts.get(place) or "")]
        for kind, number in stated:
            if number != counts[kind]:
                problems.append(("D13", f"{place}: says {number} tools ({kind}), "
                                        f"the catalog has {counts[kind]}"))
        for kind in kinds:
            if kind not in {found for found, _ in stated}:
                problems.append(("D13", f"{place}: states no number of tools ({kind})"))
    return problems


def dev_tools():
    text = open(os.path.join(SOURCES, "AgentServer+DevTools.swift"), encoding="utf-8").read()
    return set(re.findall(r'^\s+"([a-z][a-z0-9_]+)": \{ \$0\.', text, re.M))


def menu_items():
    titles = set()
    files = glob.glob(os.path.join(SOURCES, "AppDelegate+*Menu*.swift"))
    for path in files + [os.path.join(SOURCES, "EditorViewController+GraphicMenus.swift")]:
        text = open(path, encoding="utf-8").read()
        titles |= set(re.findall(r'\b(?:item|tagged)\(\s*"((?:[^"\\]|\\.)+)"', text))
        titles |= set(re.findall(r'NSMenu(?:Item)?\(\s*title:\s*"((?:[^"\\]|\\.)+)"', text))
    return {title for title in titles if "\\" not in title and title not in MENU_SKIP}


def app_strings():
    found = set()
    for path in glob.glob(os.path.join(SOURCES, "*.swift")):
        found |= set(re.findall(r'"((?:[^"\\\n]|\\.)+)"', open(path, encoding="utf-8").read()))
    return found


def named_things(slug, text, tools, strings):
    """D10 for one page."""
    problems = []
    for block in re.findall(r"""tools=(\{\[[^\]]*\]\}|"[^"]*")""", text):
        for name in re.findall(r"[a-z][a-z0-9_]+", block):
            if name not in tools:
                problems.append(("D10", f"{slug}: no tool {name}"))
    paths = re.findall(r"\*\*([^*\n]+?▸[^*\n]*?)\*\*", text)
    paths += re.findall(r"""['"]((?:%s) ▸ [^'"\n]+)['"]""" % "|".join(TOP_MENUS), text)
    for path in paths:
        steps = [step.strip() for step in path.split("▸") if step.strip()]
        if not steps or steps[0] not in TOP_MENUS:
            continue
        for step in steps[1:]:
            step = re.sub(r"\s*\(.*$", "", step)
            known = {step, step + "…", step.rstrip("…")} & strings
            if not known and not MACOS_MENU.match(step):
                problems.append(("D10", f"{slug}: no menu step \"{step}\" in {path}"))
    return problems


def bare_braces(body):
    """The offset of each `{` in a page's prose: outside its code fences, code spans, tags (their
    attributes included), escapes, `{/* comments */}` and import and export lines."""
    found, at, size = [], 0, len(body)
    while at < size:
        char, start = body[at], at == 0 or body[at - 1] == "\n"
        line_end = (body.find("\n", at) + 1) or size
        if start and body.startswith(("import ", "export "), at):
            at = line_end
        elif start and (fence := re.match(r"[ \t]*(`{3,}|~{3,})", body[at:line_end])):
            close = re.compile(rf"^[ \t]*{re.escape(fence.group(1))}[`~]*[ \t]*$", re.M).search(
                body, line_end)
            at = close.end() if close else size
        elif char == "\\":
            at += 2
        elif char == "`":
            run = re.match(r"`+", body[at:]).group(0)
            blank = body.find("\n\n", at)
            close = re.compile(rf"(?<!`){run}(?!`)").search(
                body, at + len(run), blank if blank != -1 else size)
            at = close.end() if close else at + len(run)
        elif char == "<" and re.match(r"</?[A-Za-z>]", body[at:at + 3]):
            depth, quote, at = 0, None, at + 1
            while at < size and (quote or depth or body[at] != ">"):
                inside = body[at]
                if quote:
                    quote = None if inside == quote else quote
                elif inside in "\"'":
                    quote = inside
                else:
                    depth += (inside == "{") - (inside == "}")
                at += 1
            at += 1
        elif body.startswith("{/*", at):
            close = body.find("*/}", at)
            at = close + 3 if close != -1 else size
        else:
            if char == "{":
                found.append(at)
            at += 1
    return found


def page_rows(slug, path):
    """D1, D6, D7, D8, D9 and D12 for one page."""
    text = open(path, encoding="utf-8").read()
    head, body = split_page(text)
    problems = []
    for key in ("title", "description"):
        if not re.search(rf"^{key}:\s*\S", head, re.M):
            problems.append(("D1", f"{slug}: no {key}"))
    for number, line in enumerate(text.split("\n"), 1):
        if line.startswith(("import ", "export ")):
            continue
        for pattern, what in INTERNAL:
            found = pattern.search(line)
            if found:
                problems.append(("D6", f"{slug}:{number}: {what}: {found.group(0)}"))
        if LOCAL_PATH.search(line):
            problems.append(("D7", f"{slug}:{number}: a local path"))
        found = BANNED.search(line)
        if found:
            problems.append(("D9", f"{slug}:{number}: {found.group(0)}"))
    first = text.count("\n", 0, len(text) - len(body)) + 1
    for number in sorted({first + body.count("\n", 0, at) for at in bare_braces(body)}):
        problems.append(("D12", f"{slug}:{number}: a {{ outside backticks, which MDX reads as code"))
    site = path.split(os.sep + os.path.join("src", "content", "docs"))[0]
    for name in re.findall(r'<Shot[^>]*\bname="([^"]+)"', body):
        for look in ("light", "dark"):
            if not os.path.exists(os.path.join(site, "src", "assets", "screens",
                                               f"{name}.{look}.webp")):
                problems.append(("D8", f"{slug}: no capture {name}.{look}"))
    return problems


def check(site, tools, devs, menus, strings, counts):
    problems = []
    found = pages(site)
    texts = {slug: open(path, encoding="utf-8").read() for slug, path in found.items()}

    for slug, path in found.items():
        problems += page_rows(slug, path)
        problems += named_things(slug, texts[slug], tools, strings)

    sidebar = open(os.path.join(site, "sidebar.mjs"), encoding="utf-8").read()
    listed = set(re.findall(r"'([a-z0-9-]+/[a-z0-9-]+)'", sidebar))
    listed |= set(re.findall(r"slug: '([a-z0-9-]+)'", sidebar))
    for slug in sorted(set(found) - listed - {""}):
        problems.append(("D2", f"{slug}: not in the sidebar"))
    for slug in sorted(listed - set(found)):
        problems.append(("D2", f"{slug}: in the sidebar, with no page"))

    data = json.load(open(os.path.join(site, "src", "data", "features.json"), encoding="utf-8"))
    known = {slug: anchors(text) for slug, text in texts.items()}
    for section in data["sections"]:
        for feature in section["features"]:
            page, anchor = feature["page"], feature.get("anchor")
            if page not in known:
                problems.append(("D3", f"{feature['name']}: no page {page}"))
            elif anchor and anchor not in known[page]:
                problems.append(("D3", f"{feature['name']}: {page} has no #{anchor}"))
    problems += count_rows(texts, data, counts)

    documented = set()
    for slug, text in texts.items():
        if slug.startswith("mcp/"):
            documented |= {heading.replace("-", "_") for heading in headings(text)}
    for tool in sorted(tools - documented):
        problems.append(("D4", f"{tool}: no heading on an mcp/ page"))
    for slug, text in texts.items():
        for tool in devs:
            if re.search(rf"\b{tool}\b", text):
                problems.append(("D4", f"{slug}: names the dev tool {tool}"))

    reference = "\n".join(text for slug, text in texts.items() if slug.startswith("reference/"))
    for title in sorted(menus):
        if title not in reference:
            problems.append(("D5", f"{title}: on no reference page"))

    for name in glob.glob(os.path.join(site, "src", "data", "*")):
        if LOCAL_PATH.search(open(name, encoding="utf-8").read()):
            problems.append(("D7", f"{os.path.basename(name)}: a local path"))
    return problems


def listed(root):
    """The tracked and untracked, not ignored, files under `root`, repo-relative: the list
    `gate.py` hashes. A failed git call raises."""
    out = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=root,
                         capture_output=True, check=True).stdout
    return [path for path in out.decode("utf-8", "replace").split("\0") if path]


def guide_rows(root, paths):
    """D11: the user guide was retired for the site, so `docs/guide/` must not exist and no text
    file outside the history (`GUIDE_EXEMPT`) and `GUIDE_ALLOWED` may link into it."""
    problems = []
    if os.path.exists(os.path.join(root, "docs", "guide")):
        problems.append(("D11", "docs/guide exists"))
    seen = set()
    for path in paths:
        if path.startswith(GUIDE_EXEMPT) or path in GUIDE_ALLOWED:
            continue
        full = os.path.join(root, path)
        if not os.path.isfile(full):
            continue
        with open(full, "rb") as source:
            data = source.read()
        if b"\0" in data:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in GUIDE_LINKS:
            for match in pattern.finditer(text):
                target = re.split(r"[#?]", match.group(1), maxsplit=1)[0]
                if not target:
                    continue
                if "://" in target:
                    flagged = ("github.com/kpgalligan/framejob/" in target
                               and re.search(r"/docs/guide(?:/|$)", target) is not None)
                elif re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith("/"):
                    flagged = False
                else:
                    resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
                    flagged = resolved == os.path.join("docs", "guide") or resolved.startswith(
                        os.path.join("docs", "guide") + os.sep)
                line = text.count("\n", 0, match.start()) + 1
                if flagged and (path, line, target) not in seen:
                    seen.add((path, line, target))
                    problems.append(("D11", f"{path}:{line}: links into docs/guide: {target}"))
    return problems


def site_address(config):
    """The published address in `astro.config.mjs`, with no trailing slash, or None."""
    match = SITE_ADDRESS.search(config)
    return match.group(1).rstrip("/") if match else None


def readme_links(text):
    """[(line, target)] for every link, once each: a Markdown link's URL is a bare URL too."""
    found = set()
    for pattern in GUIDE_LINKS:
        for match in pattern.finditer(text):
            target = match.group(1)
            if pattern is GUIDE_LINKS[-1]:
                target = target.rstrip(".,;:!?")  # the sentence's, not the URL's
            found.add((text.count("\n", 0, match.start(1)) + 1, target))
    return sorted(found)


def site_rows(config, readme, strings, known):
    """D14: the site's config, the README and the app hold one address, and every URL on it names
    a page in the tree. `known` is {slug: anchors}."""
    address = site_address(config)
    if address is None:
        return [("D14", "astro.config.mjs: no `site` with an https:// address")]
    problems = []
    links = readme_links(readme)
    for line, target in links:
        if PAGE_SOURCES in target:
            problems.append(("D14", f"README.md:{line}: links a page's source: {target}"))

    def on_site(url):
        return url == address or url.startswith((address + "/", address + "?", address + "#"))

    readme_urls = [(f"README.md:{line}", target) for line, target in links if on_site(target)]
    app_urls = [("app/Sources", string) for string in sorted(strings) if on_site(string)]
    for where, urls in (("README.md: no link", readme_urls), ("app/Sources: no string", app_urls)):
        if not urls:
            problems.append(("D14", f"{where} on {address}"))
    for where, url in readme_urls + app_urls:
        parts = urllib.parse.urlsplit(url)
        path = parts.path.removeprefix("/")
        slug = path.removesuffix("/")
        if path and (slug == path or not slug or slug not in known):
            problems.append(("D14", f"{where}: no page at {url}"))
        elif parts.fragment and parts.fragment not in known[slug]:
            problems.append(("D14", f"{where}: no #{parts.fragment} at {url}"))
    return problems


def site_inputs():
    """What `site_rows` reads, from the tree."""
    texts = []
    for path in (os.path.join(SITE, "astro.config.mjs"), os.path.join(ROOT, "README.md")):
        with open(path, encoding="utf-8") as source:
            texts.append(source.read())
    known = {}
    for slug, path in pages(SITE).items():
        with open(path, encoding="utf-8") as source:
            known[slug] = anchors(source.read())
    return texts[0], texts[1], app_strings(), known


def report(problems):
    for row, message in sorted(problems):
        print(f"{row} {message}")
    print(f"docs site: {len(problems)} problems")
    return 1 if problems else 0


def fresh_copy():
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    for part in ("src/content/docs", "src/data", "src/assets/screens"):
        shutil.copytree(os.path.join(SITE, part), os.path.join(WORK, part))
    shutil.copy(os.path.join(SITE, "sidebar.mjs"), WORK)
    return WORK


def edit(path, change):
    with open(path, encoding="utf-8") as source:
        text = source.read()
    with open(path, "w", encoding="utf-8") as target:
        target.write(change(text))


def selftest():
    tools, devs, menus, strings = product_tools(), dev_tools(), menu_items(), app_strings()
    counts = tool_counts()
    page = "src/content/docs/timeline/markers.mdx"

    def in_page(site, line):
        edit(os.path.join(site, page), lambda text: text + f"\n{line}\n")

    def bad_anchor(site):
        path = os.path.join(site, "src/data/features.json")
        data = json.load(open(path, encoding="utf-8"))
        data["sections"][0]["features"][0]["anchor"] = "no-such-heading"
        json.dump(data, open(path, "w", encoding="utf-8"))

    def drop_description(site):
        edit(os.path.join(site, page), lambda text: re.sub(r"^description:.*\n", "", text, count=1, flags=re.M))

    def off_sidebar(site):
        edit(os.path.join(site, "sidebar.mjs"), lambda text: text.replace("'timeline/markers',", ""))

    def restate(site, part, kind, said):
        """The first number of `kind` tools stated in `part` becomes `said`."""
        old = f"{counts[kind]} tools" if kind == "all" else f"{counts[kind]} {kind} tools"
        edit(os.path.join(site, part), lambda text: text.replace(old, said, 1))

    mutants = [
        ("M1", "D1", drop_description, set()),
        ("M2", "D2", off_sidebar, set()),
        ("M3", "D3", bad_anchor, set()),
        ("M4", "D4", lambda site: None, {"tool": "a_tool_nobody_wrote_up"}),
        ("M5", "D5", lambda site: None, {"menu": "A Menu Item Nobody Wrote Up"}),
        ("M6", "D6", lambda site: in_page(site, "Decided in AU-12."), set()),
        ("M7", "D7", lambda site: in_page(site, "See /Users/someone/project."), set()),
        ("M8", "D8", lambda site: in_page(site, '<Shot name="no-such-capture" alt="x" />'), set()),
        ("M9", "D9", lambda site: in_page(site, "A seamless experience."), set()),
        ("M10", "D10", lambda site: in_page(site, '<AtAGlance tools="a_tool_nobody_built" />'), set()),
        ("M11", "D10", lambda site: in_page(site, "Choose **Clip ▸ Fold Space**."), set()),
        ("M16", "D12", lambda site: in_page(site, 'It says "set_video {stage: {}} films it", as '
                                                  '`{stage: {}}` may.'), set()),
        ("M17", "D13", lambda site: restate(site, "src/content/docs/mcp/tools.mdx", "edit",
                                            f"{counts['edit'] - 1} edit tools"), set()),
        ("M18", "D13", lambda site: restate(site, "src/content/docs/mcp/overview.mdx", "all",
                                            f"{counts['all'] + 1} tools"), set()),
        ("M19", "D13", lambda site: restate(site, "src/data/features.json", "all",
                                            f"{counts['all'] - 1} tools"), set()),
        ("M20", "D13", lambda site: restate(site, "src/content/docs/mcp/overview.mdx", "all",
                                            "many tools"), set()),
    ]

    failed = 0
    control = check(fresh_copy(), tools, devs, menus, strings, counts)
    print(f"CONTROL {'pass' if not control else 'fail'}: {len(control)} problems")
    failed += bool(control)
    for name, row, mutate, extra in mutants:
        site = fresh_copy()
        mutate(site)
        found = check(site, tools | ({extra["tool"]} if "tool" in extra else set()), devs,
                      menus | ({extra["menu"]} if "menu" in extra else set()), strings, counts)
        rows = {problem[0] for problem in found}
        held = rows == {row}
        print(f"{name} {'pass' if held else 'fail'}: wanted {row}, got {sorted(rows)}")
        failed += not held
    shutil.rmtree(WORK, ignore_errors=True)

    # D11 on a root of its own: a link into the guide from the README, the app or a proof script
    # is caught, the history's links and the site's root-absolute links are not, a binary file
    # and an allowed file are not read, and a listed file that is gone from disk is skipped.
    guide_files = {
        "README.md": "[Audio](docs/site/src/content/docs/audio/how-audio-works.mdx)\n",
        "archive/old.md": "[Old](../docs/guide/audio.md)\n",
        "designs/adr/old.md": "[Old](../../docs/guide/audio.md)\n",
        "docs/site/x.mdx": "[Markers](/timeline/markers/)\n",
        "tools/proof/docs_site_proof.py": "# https://github.com/kpgalligan/framejob/blob/main/docs/guide/\n",
        "media/clip.bin": "\0https://github.com/kpgalligan/framejob/blob/main/docs/guide/\n",
    }

    def guide_root():
        shutil.rmtree(GUIDE_WORK, ignore_errors=True)
        for path, text in guide_files.items():
            os.makedirs(os.path.dirname(os.path.join(GUIDE_WORK, path)), exist_ok=True)
            with open(os.path.join(GUIDE_WORK, path), "w", encoding="utf-8") as target:
                target.write(text)
        return GUIDE_WORK, sorted(guide_files) + ["gone.md"]

    def make_guide(root, paths):
        os.makedirs(os.path.join(root, "docs", "guide"))
        return paths

    def readme_link(root, paths):
        edit(os.path.join(root, "README.md"), lambda text: text + "[Audio](docs/guide/audio.md#fades)\n")
        return paths

    def app_link(root, paths):
        os.makedirs(os.path.join(root, "app", "Sources"))
        with open(os.path.join(root, "app", "Sources", "Help.swift"), "w", encoding="utf-8") as target:
            target.write('let help = "https://github.com/kpgalligan/framejob/blob/main/docs/guide/README.md"\n')
        return paths + ["app/Sources/Help.swift"]

    try:
        control = guide_rows(*guide_root())
    except Exception as error:  # a raise is a failed CONTROL, never a crash
        control = [("D11", f"raised {error!r}")]
    print(f"CONTROL (D11) {'pass' if not control else 'fail'}: {len(control)} problems")
    failed += bool(control)
    def proof_link(root, paths):
        os.makedirs(os.path.join(root, "tools", "proof"), exist_ok=True)
        with open(os.path.join(root, "tools", "proof", "x_proof.py"), "w", encoding="utf-8") as target:
            target.write('"""Its rows are in [MCP](../../docs/guide/mcp.md#tools)."""\n')
        return paths + ["tools/proof/x_proof.py"]

    for name, mutate in (("M12", make_guide), ("M13", readme_link), ("M14", app_link),
                         ("M15", proof_link)):
        root, paths = guide_root()
        rows = {problem[0] for problem in guide_rows(root, mutate(root, paths))}
        held = rows == {"D11"}
        print(f"{name} {'pass' if held else 'fail'}: wanted D11, got {sorted(rows)}")
        failed += not held
    shutil.rmtree(GUIDE_WORK, ignore_errors=True)

    # D14 over the tree's own texts, each mutant in memory.
    config, readme, strings, known = site_inputs()
    control = site_rows(config, readme, strings, known)
    print(f"CONTROL (D14) {'pass' if not control else 'fail'}: {len(control)} problems")
    failed += bool(control)
    address = site_address(config) or "https://no.address"
    link = re.compile(re.escape(address) + r"/([a-z0-9-]+/[a-z0-9-]+)/")
    for name, wanted, inputs in (
        ("M21", "no `site`", (SITE_ADDRESS.sub("", config), readme, strings)),
        ("M22", "no page at", (config, link.sub(address + "/no/such-page/", readme, count=1),
                               strings)),
        ("M23", "a page's source", (config, link.sub(PAGE_SOURCES + r"\1.mdx", readme, count=1),
                                    strings)),
        ("M24", "app/Sources: no string", (config, readme, {
            string.replace(address, address + ".example") for string in strings})),
    ):
        found = site_rows(*inputs, known)
        held = len(found) == 1 and wanted in found[0][1]
        print(f"{name} {'pass' if held else 'fail'}: wanted D14 ({wanted}), got "
              f"{[message for _, message in found]}")
        failed += not held
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--pages", nargs="+")
    parser.add_argument("--guide", action="store_true")
    arguments = parser.parse_args()
    if arguments.selftest:
        return selftest()
    if arguments.pages:
        problems = []
        for path in arguments.pages:
            path = os.path.abspath(path)
            problems += page_rows(os.path.relpath(path, content_dir(SITE)), path)
        return report(problems)
    if arguments.guide:
        return report(guide_rows(ROOT, listed(ROOT)))
    return report(check(SITE, product_tools(), dev_tools(), menu_items(), app_strings(),
                        tool_counts())
                  + guide_rows(ROOT, listed(ROOT)) + site_rows(*site_inputs()))


if __name__ == "__main__":
    sys.exit(main())
