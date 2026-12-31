# Share a graphic

Covers: Share a graphic
Decision records: `designs/spec/11-decisions/graphics-7.md` (G-46 the package and Export…, G-47
opening one, G-49 the link); `assistant.md` (AI-7, AI-21: which of the two tools asks first); spec
§7.9c (`export_graphic`, `import_graphic`), §9 (the sheet's Export… and From File…); issues #384
and #385 (both closed; #385 holds the owner's answer of 2026-12-31 on a progress window); #879
(the owner's answers of 2026-12-31); `docs/manual-checks.md` GR-15, GR-16, GR-18

## Intent
A person who has a graphic, a bundled template or a module written for them, gives it to someone
else who has Frame Job, or moves it to another project, as one file that carries the fonts and
pictures it draws with (`graphics/share-a-graphic`). The person who receives it opens the file or
clicks a link on a web page, and sees what will be copied before anything is. The owner called
Export "the start of how we can share reusable graphics" (a session note of 2026-10-29; see
Open). Who shares, with whom, and what sharing should grow into are in no record; see Open.

## Promises

Export
- P1 [owner asked 2026-10-29, G-46] The Insert Graphic sheet has Export…, which writes the chosen
  graphic as one `.fjgraphic` file, a package.
- P2 [agent, G-46] A package holds the module and only the project's fonts and pictures the
  graphic was seen to use. Frame Job's own fonts are never packed, so a bundled template's package
  holds its module and nothing else.
- P3 [agent, G-46] To see what is used, Frame Job draws the graphic: every frame with the default
  properties, or 900 spread evenly over a longer one; then each other Enum choice and each
  Boolean's other value, one at a time, at most 32 of them, over 30 frames each.
- P4 [agent, G-46] A font is packed when the graphic drew or measured text with it or fell back to
  it, a picture when the module's `asset(name)` reached it. A frame that fails to draw is skipped.
- P5 [agent, G-46] Export… sits at the sheet's far left, with From File… to its right, and is
  enabled when a graphic is chosen and compiles. Its save panel slides over the sheet, named
  `<module>.fjgraphic`; the sheet stays open and its message line carries the result or the
  refusal.
- P6 [inferred] Export… is also dimmed while another export runs. The line reads "Exporting
  <title>…", then "Exported <title> to <file>:" and the files the package holds.
- P7 [agent, G-46] Exporting changes nothing in the project and is not an undo step. Saving over
  a file replaces it whole.
- P8 [inferred] When an export fails, a file already at that place is left as it was.
- P9 [agent, G-46] A package is a zip with nothing compressed: `manifest.json`, the module, then
  `fonts/` and `assets/`. The manifest gives the format (1), the module, its title, category and
  description, the Frame Job version, and each file's path, name, size and SHA-256.
- P10 [agent, G-46] The same graphic exported twice by the same version of Frame Job gives
  byte-identical files.
- P11 [agent, G-46] A font or picture whose name a package cannot hold (a `:` or `\`, a control
  character, a leading `.`) is never refused at export. It is stored under a tidied name
  (`a:b.ttf` as `a-b.ttf`) and the manifest keeps the original, which an import gives back.
- P12 [agent, G-46] A package larger than about 4 GiB is refused.

Opening a package
- P13 [owner 2026-10-29, G-47] Frame Job opens a `.fjgraphic` file. The file was chosen as the
  first way a shared graphic gets into a project, ahead of a link ("start with the extension for
  now").
- P14 [agent, G-47] A person's doors are the Finder (a double-click, Open With, a drop on the Dock
  icon, a browser opening its download) and From File… in the Insert Graphic sheet, which takes a
  `.fjgraphic` beside a `.js` (`motion-graphics.md` P15). File ▸ Open… does not list the type, and
  no menu item imports one.
- P15 [agent, G-47] From the Finder the package goes into the front project, or into a new
  untitled project when none is open. From File… imports into its own window's project.
- P16 [agent, G-47] A package opened while Frame Job is not running waits until launch and any
  reopened projects are back, so it lands once, in one project, with no Welcome window and no
  second project.
- P17 [agent, G-47] Finder calls the file a Frame Job Graphic. A browser does not unpack a
  downloaded package, and the Finder does not offer Archive Utility to open it.
- P18 [agent, G-49] A Debug build never takes the file type or the link from the installed Frame
  Job: it ranks itself second for the file (G-47 (h)) and claims `framejob-debug`, not `framejob`.

Checks, and the Import Graphic sheet
- P19 [agent, G-47] A package is checked before anything is copied. A failure copies nothing and
  reads "<file> cannot be imported: <reason>".
- P20 [agent, G-47] What fails: an empty file; a file that is no zip, or a damaged one; a
  compressed entry; an entry that differs from the manifest by path, size or SHA-256; a font that
  is not `.ttf` or `.otf` or does not load; a picture of another kind, with a name `asset(name)`
  cannot use, or empty.
- P21 [agent, G-47] A package in a later format is refused as "the package is format N; this
  Frame Job reads format 1 — a newer Frame Job wrote it".
- P22 [agent, G-47] A refusal before the sheet is an alert on the project's window, or an alert
  of the whole app when no project is open.
- P23 [agent, G-47] The Finder and From File… ask first. The Import Graphic sheet shows the title,
  the description, the module's name and what happens to it, each font and picture with "(already
  here)" or "(as <name>)", and "Importing copies these files into this project's graphics. It is
  not an Undo step." Import copies; Cancel copies nothing.
- P24 [agent, G-47] Import plans again when it is pressed, so a project that changed under the
  sheet is seen; a refusal then stays in the sheet.
- P25 [inferred] Frame Job beeps at that refusal. A package refused before the sheet opens no
  project, and From File… closes the Insert Graphic sheet before its file panel opens.
- P26 [agent, G-47] An import never replaces a file. Each file keeps the name the package gives
  it unless that name is taken; a file of that name with the same contents is used as it is.
- P27 [agent, G-47] A different module of that name is copied as `<name>-2`, `-3` and so on, and
  a different font likewise (`Inter-2.ttf`). A font is found by its family, so its new file name
  changes no picture.
- P28 [agent, G-47] A module name is taken while the project holds a module of that name or any
  clip still draws it.
- P29 [agent, G-47] A different picture of that name stops the whole import:
  "graphics/assets/<name> already holds a different picture, and this graphic reaches its own by
  asset("<name>"), so it cannot be renamed; rename or remove the project's file and import again".
- P30 [agent, G-47] An import copies files and nothing else: it places no clip, is not an undo
  step and never marks the project edited. An untitled project keeps the files at its first save.
- P31 [agent, G-47] A copy that fails part-way removes every file it wrote and says
  "graphics/<path> could not be written: <why>".
- P32 [agent, G-47] After Import the Insert Graphic sheet opens on This Project with the graphic
  chosen, and its line reads "Imported <title> as <module>. Added: … Already here: …."

A link on a web page
- P33 [owner asked 2026-11-10, G-49] A `framejob://graphic?src=<https address>` link on a web
  page sends a graphic to Frame Job in one click: Frame Job downloads the package itself and hands
  it to the same checks and the same Import Graphic sheet as a file from the Finder.
- P34 [agent, G-49] Nothing is imported without the sheet's Import. For a linked package the
  sheet names the site: "From: <host>", or "From: <final host> (the link named <first host>)" when
  the server redirected to another. A file from the Finder or From File… has no such line.
- P35 [agent, G-49] The link is refused unless it is exactly this: at most 2,048 bytes, the
  action `graphic`, one `src` and no other key, and no user name, password, port, path or fragment.
- P36 [agent, G-49] `src`, and every address a redirect names, must be `https`, plain ASCII of at
  most 2,048 bytes, with no user name or password, and its host a public name: not a numeric
  address, a one-word name or a name ending in a dot, `.local`, `.localhost`, `.internal`,
  `.home.arpa`, `.lan` or `.home`. It may name any port.
- P37 [agent, G-49] The download is one request with no cookies and no sign-in: at most 5
  redirects, only a reply with status 200, only one reply, at most 32 MiB (33,554,432 bytes), 30 s
  with no byte and 120 s in all.
- P38 [agent, G-49] One link at a time: a link that arrives during a download is refused, "Frame
  Job is already fetching a graphic from <host>".
- P39 [agent, G-49] Nothing is asked before the download and no progress shows. The browser has
  already asked whether to open Frame Job, the download is bounded, and it ends in the sheet or
  in an alert.
- P40 [agent, G-49] A link that cannot be opened is one alert, "This link cannot be opened."
  before the download or "The graphic from <host> could not be opened." after it began, with the
  rule's own sentence under it. When the link started Frame Job and nothing is open, the Welcome
  window follows.
- P41 [agent, G-49] The downloaded file sits in a temporary folder that is removed once the
  package has been read, or at any refusal.

An agent
- P42 [agent, G-46] `export_graphic` is Export… writing to a path, which gains `.fjgraphic` when
  it lacks it. It answers the path, the package's files, the frames drawn and the frames that
  failed. It writes nothing for an unknown graphic, a module that does not compile or a folder
  that does not exist.
- P43 [agent, G-46] In the Assistant `export_graphic` asks first, because it writes a file where
  the model chose (`assistant.md` P29 and P30 hold how the question reads).
- P44 [agent, G-47] `import_graphic` is Import without the sheet, into the project its call
  names. It answers the module's name, `renamed_from` when the name changed, the title, whether
  the module was written or reused, each font and picture with what happened to it, and a note.
  The Assistant does not ask before it (`assistant.md` P31).

## Accepted limits
- L1 [agent, G-46] Text and Asset properties are drawn only at their defaults (P3), so a font or
  picture the graphic reaches only through someone's own text or another picture choice is not
  packed. The export's file list is where a person sees it missing.
- L2 [agent, G-47] A module that does not compile passes the checks and is imported; the Insert
  Graphic sheet lists it with its error.
- L3 [agent, G-47] Two font files of one family in a project draw with whichever the engine
  picks, which an import that adds `Inter-2.ttf` beside `Inter.ttf` (P27) can bring about.
- L4 [agent, G-49] A public name that resolves to a private address is not detected (P36 tests
  the name). Accepted because the request carries no cookie, sign-in or body, an answer is read
  only over a certificate the system trusts for that name, and the sheet names the host.
- L5 [agent, G-49] Quitting during a download leaves its folder to the system's own clean-up of
  temporary files.
- L6 [agent, G-49] No script sees a real click: which build macOS hands the link to, a launch by
  a link, the browser's question, a real certificate and how the alert reads are the manual check
  GR-18, and GR-15 and GR-16 are the same for the file.

## Not wanted
- N1 [owner 2026-12-31, G-49, #879] An agent tool that fetches a graphic from a web address: an
  exception to X3, confirmed. "The only one I'm less sure of is the web link, but if the user is
  calling the MCP, their agent can make the request and pass the graphic to Frame Job."
- N2 [agent, G-49] The record's reason (G-49 (k)): such a tool would let an agent make requests
  from the person's Mac to an address of its choosing. `import_graphic` with a path stays the
  agent's door.

## Deferred
- D1 [owner 2026-12-31, #385] A progress window with Cancel for a shared graphic's download:
  decided "After manual test", once the owner has run manual check GR-18.

## Open
- Intent: who shares graphics, with whom, and what this is the start of (a gallery, a site of
  graphics, creators trading their own) are in no record. Best reading: a creator passing a
  graphic an agent made for them to another Frame Job user, or carrying it between their own
  projects, and a web page offering graphics by link. Is that right?
- Not in a repo document: the owner's "the start of how we can share reusable graphics" and the
  ask for Export "at the far left" are in the session note `graphic-browser-2026-10-29` only.
  G-46's heading says "(owner, 2026-10-29; phase 2 of 2 of the graphic browser)" with no words of
  the owner's, so the line taken from it (P1) carries the button and the file alone. What a
  package holds (P2 to P4) is the agent's, left as such by the owner on 2026-12-31 (#879).
- A progress window or a Cancel for the download (P39) waits on the owner's run of GR-18 (the D1
  line); no run is recorded.
- The limit that an export can leave out a font or picture (L1) was accepted by an agent, and
  the page tells the person to make it the property's default and export again. Should Export say
  so itself when a Text or Asset property exists?
- `graphics/share-a-graphic` says a name that differs only in case "counts as taken"; G-47 (d)
  says, of a font, that such a name "is a different file". They agree for a font (it is copied
  under a new name), but neither says what a picture whose name differs only in case does; the
  page's rule would stop the import with P29's sentence, which names a file the project does not
  hold under that spelling.
- The page says a package holds at most 65,535 files; G-46 records only the size limit (P12).
- G-49's "begin all" (the owner, 2026-11-10) started the work on #385; the link's rules (P34 to
  P41) are the agent's and were not put to the owner, who left them as agents' defaults on
  2026-12-31 (#879).
