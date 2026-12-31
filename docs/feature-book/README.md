# The feature book

A local, read-only site that shows `designs/features/` to a person making product decisions: every
feature by area, a page per brief with each line's tag as a badge, the principles, and lists of the
open questions, the agent defaults, what is deferred or not wanted, and the owner's decisions by date.
Built with [Starlight](https://starlight.astro.build/) on Astro, in the documentation site's theme.

From the repository root:

```sh
make feature-book         # build it, check it, then serve http://localhost:4331 until Ctrl-C
make feature-book-build   # the same without serving
```

The first run fetches the packages, so it needs the network. Astro needs Node 22.23.4 or later. The
make targets use `pnpm` where it runs and `corepack pnpm`, at the version `package.json` names, where
it does not.

In this folder:

```sh
pnpm install
pnpm dev        # write the data, then serve with live reload
pnpm build      # write the data, then build into dist/
pnpm preview    # serve dist/
```

## Where the text comes from

Nothing in the book is written by hand. `tools/proof/feature_book_data.py` reads `MAP.md`, the briefs
and the decision index into `src/data/book.json`, and `src/book.ts` is the only file that imports it.
To change what a page says, change the brief or the map, by the rules in `designs/features/README.md`,
and build again; `pnpm dev` does not see such a change until the data step runs again.

A brief or a map the script cannot read stops the build, naming the file and line. A map out of step
with the app's menus, tools, docs pages or decision files is warned of, and the book still builds.

A brief's text reaches a page only through an escaping expression in `src/components/Segments.astro`
and is never rendered as Markdown or HTML. `make test` checks the data step and the source;
`make feature-book-build` checks the built pages, their links and their anchors.

Generated, and ignored by git: `src/data/book.json`, `dist/`, `.astro/`, `node_modules/`.

## Theme

| Where | Shared or copied |
|---|---|
| `docs/site/src/fonts/font-face.css`, `src/styles/tokens.css`, `src/styles/boppa-llewyn.css` | Shared, by path in `astro.config.mjs`'s `customCss`. |
| `docs/site/public/` (the fonts, `OFL.txt`, the favicon) | Shared, as `publicDir`. |
| `docs/site/src/assets/boppa-llewyn-blocks.svg` | Shared, as the logo. |
| `docs/site/src/components/ProductWordmark.astro` | Shared, imported by `SiteTitle.astro`. |
| `src/components/ThemeSelect.astro`, `PageTitle.astro` | Copied verbatim: they import Starlight, which a file outside this folder resolves elsewhere. |
| `src/components/SiteTitle.astro` | Copied, with a "Feature book" pill in place of the version badge. |
| `src/styles/book.css` | The book's own blocks, drawn with the shared `--bl-*` tokens only. |

A component that imports `@astrojs/starlight` is copied, never shared.

## Local only, for now

The config has no `site` address, Astro's telemetry is off, and a page loads nothing from another host.
Its links out go to the repository on GitHub and to the documentation site. Whether to publish it is
undecided.
