#!/usr/bin/env python3
"""Catalogs the built feature videos for publishing (road map "feature-videos" FV0).

    python3 tools/demo-video/catalog.py

Reads every $FJ_DEMO_VIDEOS/out/<slug>/ (default ~/devel/framejob-videos) that holds its movie,
<slug>.mp4: build.py's report.json, the <slug>.meta.json sidecar, the captions, the thumbnail
and stills/contact.png when there is one. Joins each to its storyboard in
tools/demo-video/stories (title card, format, docs pages, media) and each media file's row in
footage/CREDITS.md, checks each page against docs/site/src/content/docs/<page>.mdx, and writes
catalog.json and CATALOG.md beside out/. Paths in both are relative to that folder.

Where a video is published is the owner's to fill in: each entry's `hosting` ({"bunny": null})
and `status` ("ready" for a new entry). A re-run keeps whatever those two hold in the
catalog.json it replaces, and refreshes everything else. Ported from Doctored's
`scripts/demo-video/catalog.py`, with no YouTube keys.
"""

import fnmatch
import importlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
VIDEOS = Path(os.environ.get("FJ_DEMO_VIDEOS", "~/devel/framejob-videos")).expanduser()
PAGES = REPO / "docs" / "site" / "src" / "content" / "docs"  # a page is <name>.mdx here


def stories():
    """{slug: (module name, STORY)} for every storyboard that imports; one that does not is named
    on stderr and left out (another agent may be halfway through writing it)."""
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE / "stories"))
    found = {}
    for path in sorted((HERE / "stories").glob("*.py")):
        try:
            story = importlib.import_module(path.stem).STORY
        except Exception as error:  # noqa: BLE001 - any broken storyboard is only skipped
            print(f"catalog: stories/{path.name} does not import: {error}", file=sys.stderr)
            continue
        found[story["slug"]] = (path.stem, story)
    return found


def credits():
    """{file: credit} from footage/CREDITS.md: a table row's author, source and the row as
    written, or for a file named in a paragraph instead (the owner's own recordings, a file the
    pipeline made), that paragraph as the note."""
    path = VIDEOS / "footage" / "CREDITS.md"
    if not path.exists():
        return {}
    rows = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        row = re.match(r"\|\s*`([^`]+)`\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|$", line)
        if row:
            rows[row[1]] = {"author": row[2], "source": row[3], "row": line}
            continue
        for name in re.findall(r"`([^`/]+\.[A-Za-z0-9]+)`", line):
            rows.setdefault(name, {"author": None, "source": None, "note": line})
    return rows


def credit_for(name, rows):
    """The credit row for `name`: the row keyed by it exactly, else the first row whose key is a
    pattern it matches."""
    if name in rows:
        return rows[name]
    return next((row for key, row in rows.items()
                 if any(c in key for c in "*?[") and fnmatch.fnmatchcase(name, key)), None)


def read_json(path):
    if not path.exists():
        return {}
    with open(path) as f:
        return json.load(f)


def relative(path):
    return str(path.relative_to(VIDEOS)) if path.exists() else None


def entry(folder, story, credit_rows, previous):
    slug = folder.name
    movie = folder / f"{slug}.mp4"
    report = read_json(folder / "report.json")
    meta = read_json(folder / f"{slug}.meta.json")
    module, board = story if story else (None, {})
    export = report.get("export", {})
    loudness = export.get("loudness", {})
    pages = board.get("pages") or report.get("pages") or []
    unknown = [p for p in pages if not (PAGES / f"{p}.mdx").exists()]
    if unknown:
        print(f"catalog: {slug}: no docs/site page {unknown}", file=sys.stderr)
    media = report.get("media") or board.get("media") or []
    card = board.get("title", {})
    old = previous.get(slug, {})
    return {
        "slug": slug,
        "title": meta.get("title") or card.get("title") or slug,
        "feature": card.get("title"),
        "kicker": card.get("kicker"),
        "subtitle": card.get("subtitle"),
        "story": f"tools/demo-video/stories/{module}.py" if module else None,
        "format": report.get("format") or meta.get("format") or board.get("format", "long"),
        "seconds": meta.get("seconds") or report.get("seconds"),
        "movie": relative(movie),
        "bytes": movie.stat().st_size,
        "captions": relative(folder / meta.get("captions", f"{slug}.srt")),
        "thumbnail": relative(folder / meta.get("thumbnail", f"{slug}.thumbnail.png")),
        "contact_sheet": relative(folder / "stills" / "contact.png"),
        "chapters": meta.get("chapters", []),
        "description": meta.get("description"),
        "tags": meta.get("tags", []),
        "pages": pages,
        "pages_missing": unknown,
        "media": [{"file": name, "credit": credit_for(name, credit_rows)} for name in media],
        "codec": export.get("codec") or export.get("preset"),
        "size": [export.get("width"), export.get("height")] if export.get("width") else None,
        "fps": export.get("fps"),
        "loudness": {"integrated_lufs": loudness.get("integrated_lufs"),
                     "true_peak_dbtp": loudness.get("true_peak_dbtp"),
                     "summary": loudness.get("summary")} if loudness else None,
        "built": report.get("built"),
        "owner_prefs_changed": report.get("take", {}).get("owner_prefs_changed"),
        "findings": len(report.get("findings", [])),
        "hosting": old.get("hosting") or {"bunny": None},
        "status": old.get("status") or "ready",
    }


def clock(seconds):
    if seconds is None:
        return "?"
    seconds = round(seconds)
    return "%d:%02d" % (seconds // 60, seconds % 60)


def credit_text(credit):
    if not credit:
        return "no row in footage/CREDITS.md"
    if credit.get("author"):
        return f"{credit['author']}, {credit['source']}"
    return credit["note"]


def markdown(videos, unbuilt):
    lines = ["# Frame Job feature videos", "",
             "Written by `tools/demo-video/catalog.py` from out/ and the storyboards; "
             "catalog.json holds the same entries. Paths are relative to this folder. "
             "Hosting and status are the owner's to fill in (catalog.json), and a re-run "
             "keeps them.", "",
             "| Video | Format | Length | Docs pages | Movie | Findings | Status |",
             "|---|---|---|---|---|---|---|"]
    for v in videos:
        lines.append(f"| {v['title']} (`{v['slug']}`) | {v['format']} | {clock(v['seconds'])} | "
                     f"{', '.join(v['pages']) or '-'} | {v['bytes'] / 1e6:.1f} MB | "
                     f"{v['findings']} | {v['status']} |")
    for v in videos:
        lines += ["", f"## {v['title']}", "",
                  f"- Slug `{v['slug']}`, {v['format']}, {clock(v['seconds'])}, "
                  f"{v['codec'] or '?'}"
                  + (f", {v['loudness']['summary']}" if v["loudness"] else ""),
                  f"- Movie `{v['movie']}`; captions `{v['captions']}`; thumbnail "
                  f"`{v['thumbnail']}`"
                  + (f"; contact sheet `{v['contact_sheet']}`" if v["contact_sheet"] else ""),
                  f"- Storyboard `{v['story']}`; docs pages: "
                  + (", ".join(f"`docs/site/src/content/docs/{p}.mdx`" for p in v["pages"])
                     or "none")
                  + (f" (missing: {', '.join(v['pages_missing'])})" if v["pages_missing"] else ""),
                  "- Media: " + ("; ".join(f"`{m['file']}`: {credit_text(m['credit'])}"
                                           for m in v["media"]) or "none"),
                  f"- Tags: {', '.join(v['tags'])}",
                  f"- Hosting: Bunny {v['hosting'].get('bunny') or '-'}",
                  "", "Description:", "", "```", v["description"] or "", "```"]
    if unbuilt:
        lines += ["", "## Storyboards without a movie", "",
                  ", ".join(f"`{s}`" for s in unbuilt)]
    return "\n".join(lines) + "\n"


def main():
    boards = stories()
    credit_rows = credits()
    catalog_path = VIDEOS / "catalog.json"
    previous = {v["slug"]: v for v in read_json(catalog_path).get("videos", [])}
    videos = []
    for folder in sorted(p for p in (VIDEOS / "out").glob("*") if p.is_dir()):
        if not (folder / f"{folder.name}.mp4").exists():
            continue  # a video still being made, or one whose take failed
        videos.append(entry(folder, boards.get(folder.name), credit_rows, previous))
    unbuilt = sorted(set(boards) - {v["slug"] for v in videos})
    with open(catalog_path, "w") as f:
        json.dump({"videos": videos, "storyboards_without_a_movie": unbuilt}, f, indent=1,
                  ensure_ascii=False)
    (VIDEOS / "CATALOG.md").write_text(markdown(videos, unbuilt))
    print(f"catalog: {len(videos)} videos ({', '.join(v['slug'] for v in videos)}) in "
          f"{catalog_path} and CATALOG.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
