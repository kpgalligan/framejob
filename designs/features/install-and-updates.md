# Install and updates

Covers: Install and updates
Decision records: `designs/spec/11-decisions/publishing.md` (PUB-1..PUB-9, PUB-13; PUB-10..PUB-12
are the build's notices and caches and hold no line here; PUB-14, the Help item, is
`editor-window.md` P30), `word-captions.md` (W-8, the macOS 26 minimum), spec §1 (where Frame Job
runs), spec §9 (the Frame Job menu); no ADR. `docs/manual-checks.md` REL-1..REL-4 are the owner's
checks of a published build. Issues #879, #895 and #896 hold the owner's answers of 2026-12-31.

## Intent
Frame Job is for someone who publishes video and is not an editor (MAP.md, the owner 2026-12-29).
The pages tell that person the download opens with nothing to set up, and that the downloaded copy
keeps itself current and installs an update only when told
(`getting-started/requirements-and-install`, `getting-started/updates`). No source says what
installing or updating must feel like, or how much a person may be asked; see Open.

## Promises
- P1 [agent, spec §1] Frame Job runs on an Apple silicon Mac and nowhere else.
- P2 [agent, W-8] The oldest system it opens on is macOS 26. (An M1 or M2's missing AV1 decoder is
  `av1-and-vp9-export.md` L4 and `media-import.md` L2.)
- P3 [inferred] Frame Job is free to download and use, with no subscription, and editing needs no
  API key. That there is no account is X6.
- P4 [agent, PUB-1] The one build for another person's Mac is `FrameJob.dmg` on a GitHub Release
  tagged `v<version>`: signed with a Developer ID, notarized and stapled. It is made only by a push
  to the `publish` branch, which is the owner's to ask for (root `CLAUDE.md`); every build made
  from the tree is ad-hoc signed.
- P5 [inferred] The download link, `releases/latest/download/FrameJob.dmg`, always gives the newest
  release. Installing is opening the DMG and dragging Frame Job to Applications.
- P6 [agent, PUB-1] On its first open the downloaded copy gets macOS's one "downloaded from the
  Internet" question, naming the developer, and no "damaged", "cannot be opened" or "unidentified
  developer" alert (REL-1).
- P7 [inferred] Frame Job itself asks for nothing the first time it opens: no account, no key and
  no system permission. It shows the Welcome window (`projects.md` P14); permissions come only at
  Record (`screen-recording.md` P9).
- P8 [owner 2026-10-04, PUB-2] The version is `<MAJOR.MINOR>.<run number>` and the build number is
  the run number, with the base in the `VERSION` file, as in Rasterize.
- P9 [agent, PUB-2] About Frame Job shows the two as "0.2.7 (7)" (REL-1). A copy built from the
  tree reads the base and build 0, "0.2 (0)", and a published copy with a blank version is refused
  before it is packed.
- P10 [owner 2026-10-27, PUB-6] The published copy updates itself with Sparkle 2, from a feed on
  the newest GitHub Release, beside `FrameJob.dmg`, one item per release.
- P11 [agent, PUB-6] Every shipped copy reads its updates from one fixed address, so the
  repository and the names `FrameJob.dmg` and `appcast.xml` never change.
- P12 [agent, PUB-7] Only the published copy has an updater. There, Frame Job ▸ Check for Updates…
  sits directly under About Frame Job, with no shortcut (spec §9); a copy built from source has no
  such item and never checks.
- P13 [agent, PUB-7] No agent tool checks for an update or installs one: the item edits no
  project, so X3 does not ask for a mirror.
- P14 [agent, PUB-9] The updater runs on Sparkle's own defaults: the second time Frame Job opens
  it asks whether to check automatically; allowed, it checks once a day; it installs nothing by
  itself.
- P15 [inferred] A found update shows its version, and Install Update then Install and Relaunch
  replace the app; with nothing newer it says so. The item is greyed while a check runs. A person
  may tick Sparkle's "Automatically download and install updates" in the prompt or the update
  window.
- P25 [owner 2026-12-31, #879] The updater offers automatic installs (the box in P15), and the
  record's "no automatic install" is corrected. (Accepted as recommended.)
- P26 [owner 2026-12-31, #895] The requirements page names 16 GB (X12). (Accepted as
  recommended. Not yet built: `getting-started/requirements-and-install` names no memory
  figure.)
- P16 [agent, PUB-9] An update is always the whole app, never a delta, and release notes are only a
  link to the release's page on GitHub.
- P17 [agent, PUB-9] Settings has no control for automatic checks.
- P18 [inferred] Automatic checks are turned off with `defaults write com.kgalligan.FrameJob
  SUEnableAutomaticChecks -bool NO`, Frame Job closed; Check for Updates… still works afterwards.
  The answer and the time of the last check are remembered.
- P19 [agent, PUB-8] Every update is signed with an EdDSA key the owner generated and no agent has
  seen, over the stapled DMG that is served; a publish with no key fails at its first step, so
  nothing ships unsigned.
- P24 [owner 2026-12-31, PUB-8, #879] The owner made the update-signing key, and the repository
  is public (PUB-6). ("Confirmed": both were stated as facts in the record.)
- P20 [inferred] A copy will not install an update whose signature does not match the key built
  into it.
- P21 [inferred] Only the published copy contacts GitHub about updates: for the feed when a person
  checks or allowed automatic checks, and for the update when they choose to install it
  (`getting-started/ai-and-your-keys`, "What stays on this Mac").
- P22 [agent, docs/manual-checks.md REL-3] An update keeps the Mac's grants: no Microphone or
  Screen Recording prompt comes again, because the Developer ID signature is the same across
  builds.
- P23 [owner 2026-12-19, PUB-13] The publish job runs on the owner's always-on Mac, a self-hosted
  runner labelled `framejob-publish`, and changes nothing there but its own work folder.

## Accepted limits
- L1 [agent, PUB-5] The notarization ticket is stapled to the DMG, not the app: an app copied out
  of it is verified online on its first launch, and a Mac with no network then is told the app
  cannot be checked.
- L2 [agent, PUB-6] An installed copy sees only the newest release's feed, so a release that is
  not Latest is never offered.
- L3 [agent, PUB-2] The third number does not reset when the base rises (0.2.41 is followed by
  0.3.42), and renaming or recreating the workflow file restarts the counter, so build numbers
  would go backwards.
- L4 [agent, PUB-1] The publish workflow does not run `make test`: the tree pushed to `publish` is
  as tested as whoever pushed it left it.
- L5 [measured, PUB-7] A Distribution build made on the tree cannot be launched: ad-hoc signed
  and hardened, it is refused the Sparkle framework it loads (measured 2026-10-27). It is only
  ever checked.
- L6 [agent, PUB-13] A publish waits while the owner's Mac is off or its runner is stopped, and an
  outside collaborator's fork pull request waits for the owner's approval before its workflows
  run.

## Deferred
- D1 [owner 2026-12-31, #896] A Settings box for automatic update checks: a small candidate.
  (Accepted as put: "I'd add one, as a small candidate". Until then P18's Terminal command is
  the way.)

## Open
- Intent: what installing and updating must feel like for someone who is not an editor is in no
  record. Best reading from the pages: nothing to set up, and never an install the person did not
  ask for. For the owner to confirm or replace.
- Sparkle's defaults (P14, P16, P17) were adopted whole with no attribution to the owner. The one
  a person meets oddly: turning automatic checks off takes a Terminal command (P18), since PUB-9
  left `SUEnableAutomaticChecks` unset "because no Settings toggle exists". A Settings control is
  now a candidate (the D1 line).
- That an update with a wrong signature is refused (P20) is on `getting-started/updates` only;
  PUB-8 records that nothing ships unsigned, not what an installed copy does with a bad one.
- What a person sees on an Intel Mac or an older macOS has no record; the page says only that it
  cannot run.
- Not in a repo document: the session note `open-source-byo-keys` has the owner, 2026-11-13,
  wanting a Mac App Store build eventually (a paid app, its price buying the convenience of the
  store's updates) and, 2026-11-14, a pay-what-you-want download page with a small free link.
  Today's page links the DMG directly and P3 says free. On 2026-12-31 the owner said both are
  wanted: `contribute.md` D1 and D2 (#883, #884).
