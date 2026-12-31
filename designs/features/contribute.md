# Contribute

Covers: Contribute
Decision records: `designs/spec/11-decisions/tips.md` (TIP-1 to TIP-9, the whole series, and its
opening paragraph, which holds the owner's words of 2026-11-14). The decisions were made with no
road map, so there is no ADR. TIP-6 leans on `chrome-inspector-keys.md` (CI-4) and
`cloud-captions.md` (R6-12), TIP-8 on `agent-connection.md` (MC-6). The person checks are
`docs/manual-checks.md` CH-7 to CH-10. The code, the defaults keys and the IDs keep the name
"Tips" (TIP-9). Issues #879, #882, #883 and #884 hold the owner's answers of 2026-12-31.

## Intent
Frame Job is free and open source and made by one developer; a contribution is money a person
gives to keep the work going, and nothing is locked without one (`reference/contribute`, TIP-1).
Frame Job asks for it rarely (MAP.md) and never in a way that stops work. The word is the owner's:
"Tip sounds too close to begging. I want to foster a sense of working together" (TIP-9). An export
an agent makes is use like any other, because that person "is getting value from the app, and
getting something that other video apps don't really offer" (the owner, `tips.md`), which is the
person MAP.md says Frame Job is for (the owner, 2026-12-29). The owner called the toolbar button an
experiment that may be removed (`tips.md`). What the contributions are meant to pay for is in no
repo document; see Open.

## Promises

*What the owner asked for*

- P1 [owner asked 2026-11-14, tips.md] Frame Job has a dialog that asks for a contribution.
- P2 [owner asked 2026-11-14, tips.md] The editor has a green button for it, to the right of
  Export…. (To be removed: P33.)
- P33 [owner 2026-12-31, #882] The toolbar's Contribute button goes, and Settings keeps a
  Contribute button. ("Let's remove the toolbar button. Leave a contribute button in settings."
  Not yet built: the P13, P18 and P20 lines describe the button until then.)
- P3 [owner asked 2026-11-14, tips.md] Frame Job also asks by itself, on a schedule set first by
  use and then by the calendar.
- P4 [owner asked 2026-11-14, tips.md] A section of Settings turns the automatic ask and the
  button off.
- P5 [owner 2026-11-14, TIP-9] What a person reads says "Contribute" and "contribution", in the
  app and on the site.
- P6 [owner 2026-11-14, TIP-9] The page a contribution is made on is at `/frame-job/contribute`.
- P7 [owner 2026-11-14, TIP-4] An agent's `export` counts toward the contribution reminder, as a
  person's export does.
- P8 [owner 2026-11-14, tips.md] The Contribute window opens for an export made over MCP too, the
  owner assuming it does not prevent further MCP calls.

*What a contribution is*

- P9 [agent, TIP-1] A contribution is voluntary and nothing in Frame Job is locked without one.
  Frame Job takes no payment itself: the window says what a contribution does and opens one page,
  `https://boppallewyn.com/frame-job/contribute/`, in the person's browser.
- P10 [agent, TIP-1] Frame Job never learns whether anyone contributed (X13), so nothing changes
  after one: there is no thank-you, nothing to restore, and the reminder goes on by its schedule.
- P11 [agent, TIP-9] Only the site says a contribution is money, so that a reader who expects a
  guide to contributing code knows before the browser opens. It names no amount and says nothing
  of how the page takes it.

*The window*

- P12 [agent, TIP-2] It is a small window of its own titled "Contribute", not a sheet and not an
  alert, so no window and no agent call waits on it and editing goes on while it is open.
- P13 [agent, TIP-2] It opens three ways: the toolbar's Contribute button, Settings' Contribute…
  button (with or without a project open) and the automatic ask. It has no menu item, is not
  listed in the Window menu and does not remember where it was put.
- P14 [agent, TIP-9] It reads: the heading "Frame Job is free and open source"; "Frame Job is made
  by one developer and shared as open source. If it is useful to you, a contribution helps keep
  the work going. Contributions are voluntary, and nothing in Frame Job is locked without one.";
  the hint "You can turn this reminder off in Frame Job ▸ Settings… ▸ Contributions."; and the
  buttons "Contribute" and "Not Now".
- P15 [agent, TIP-2] Return presses Contribute and Escape presses Not Now.
- P16 [inferred] Contribute opens the page and closes the window; Not Now and the window's close
  button close it.
- P17 [owner 2026-12-31, TIP-2, #879] No agent tool opens the Contribute window, and none reads or
  changes the Contribute setting (TIP-6). ("Confirm": exceptions to X3, named in the principle.)
- P34 [agent, TIP-2] The reasons recorded: showing the window is not an edit, and the box is a
  person's setting.

*The button and Settings*

- P18 [agent, TIP-6] The toolbar button reads "Contribute", with the tooltip "Contribute to Frame
  Job" (TIP-9), directly after Export… and with no symbol. It is one leaf green with a white label
  in both appearances, and a different green from the mint that marks actions.
- P19 [agent, TIP-6] Settings ▸ Contributions is the last section: one sentence ("Frame Job is
  free and open source, made by one developer. Contributions are voluntary and help keep the work
  going."), the box "Show the Contribute button and the yearly reminder", ticked by default, and a
  "Contribute…" button.
- P20 [agent, TIP-6] Unticking the box removes the button from every open editor at once and
  stops the automatic ask. The section's own Contribute… button is never hidden or dimmed and
  opens the window whatever the box says.
- P21 [agent, TIP-5] Exports go on being counted while the box is unticked, so ticking it again
  picks the schedule up where use has brought it.

*When Frame Job asks*

- P22 [owner 2026-12-31, TIP-3, #879] The first ask comes after 5 exports and 30 days. ("Confirm".)
- P35 [agent, TIP-3] That is at least 5 exports counted and at least 30 × 24 hours since the first
  counted export. It is elapsed time, not thirty days of use, and it runs from the first export,
  not the first launch.
- P23 [owner 2026-12-31, TIP-3, #879] Later asks come only in December, and a December is skipped
  when it falls within six months of the last ask. ("Confirm".)
- P36 [agent, TIP-3] A December is skipped whole when its 1 December is less than six calendar
  months after the last ask: an ask after the start of 1 June skips that year's December, one at
  or before it does not.
- P24 [agent, TIP-3] December is the Gregorian month in the Mac's time zone, whatever calendar the
  Mac shows. A clock set back before the last ask or the first export makes nothing due.
- P25 [agent, TIP-5] Two things count as having been asked: the automatic ask being shown, and a
  press of Contribute in the window however it was opened. Opening the window by hand and choosing
  Not Now, or closing it, changes nothing about the next ask.
- P26 [agent, TIP-4] Every export that completes counts, whoever started it: Export… and Add to
  Queue in the export sheet, an agent's `export` and the Assistant's. It is counted when it
  succeeds; a cancel, a failure and a call the tool refused count nothing.
- P27 [agent, TIP-4] The ask is judged only when a counted export completes, and shown then: for
  Export…, when its result sheet is closed (Close or Show in Finder); for a queued job, a
  person's or an agent's, when the job completes.
- P28 [agent, TIP-4] The automatic ask comes to the front without taking the keyboard, so a Return
  typed into the editor cannot press Contribute. Opened from either button, the window does take
  the keyboard.
- P29 [agent, TIP-4] It makes no tool call wait: `export_status`, the next `export` and every
  other tool answer as they did. When Frame Job is behind another app the window waits there and
  does not bring Frame Job forward.
- P30 [agent, TIP-4] A client that exports in a loop is asked once, at the export that made the
  ask due.

*What is kept, and which copy counts*

- P31 [agent, TIP-5] Frame Job keeps four things in its macOS preferences on that Mac and nowhere
  else: the box, the count of exports, the date of the first counted export and the date it last
  asked. No project holds any of it.
- P32 [agent, TIP-8] A test copy on its own socket (one started with `RC_AGENT_SOCKET` set) counts
  no export and never asks, from any door, an Export… made by hand in that copy included. The
  published build judges itself the same way.

## Accepted limits
- L1 [agent, TIP-3] A person who exports nothing in December is not asked that year.
- L2 [agent, TIP-4] After Show in Finder the window appears behind the Finder and is found on
  return.
- L3 [agent, TIP-4] An editor window closed with its export's result sheet still up never ends
  that sheet: the export is counted and the ask waits for the next one.
- L4 [agent, TIP-4] After an agent's export, the Contribute window may be the one that takes the
  keyboard when the person comes back to Frame Job, and there Return is Contribute.
- L5 [agent, TIP-5] The count and dates are per Mac and per build: a reinstall on another Mac
  starts again.
- L6 [agent, TIP-8] A person who runs their everyday copy with `RC_AGENT_SOCKET` set is never
  counted or asked.
- L8 [agent, TIP-9] The page's first address, `/frame-job/tips/`, has no redirect.

## Not wanted
- N1 [owner 2026-11-14, TIP-9] The word "tip" in anything a person reads: it "sounds too close to
  begging".
- N2 [owner 2026-11-14, TIP-4] Counting only the exports a person confirmed in the export sheet,
  as first built: the owner overruled it, a person whose agent exports for them is using Frame Job.
- N3 [agent, TIP-2] A sheet or an app-wide alert for the ask: two of its doors have no project
  window, and an alert would stop every window and sit in front of an agent's calls.
- N4 [agent, TIP-2] A menu item or a place in the Window menu: a two-button dialog is not a place
  to come back to, and both buttons reopen it.
- N5 [agent, TIP-3] Counting thirty separate days of use (an occasional user would wait a year),
  or counting from the first launch (a copy opened and never exported from has not been used).
- N6 [agent, TIP-1] A payment taken in the app, or any record of who contributed.

## Deferred
- D1 [owner 2026-12-31, #883] A paid Mac App Store build with no reminder: wanted, "much more
  work and a separate effort". ("both are wanted. The mac app store is much more work and a
  separate effort. The "pay what you want" link could be done today quickly.") It waits on
  that effort being taken up.
- D2 [owner 2026-12-31, #884] A pay-what-you-want download page with a small free link: wanted,
  and small ("could be done today quickly"). It waits on the owner saying when.

## Open
- Intent: no repo document says what contributions are meant to pay for, or what would count as
  the reminder working. Best reading: modest support for one developer's time, asked for without
  getting in the way. Is that right?
- The owner called the toolbar button an experiment that may be removed (`tips.md`), and on
  2026-12-31 had it removed (P33). For #882's fix, not decided: the Settings box's new words,
  now that it has no button to show or hide.
- The schedule's numbers were confirmed by the owner on 2026-12-31 (P22, P23); their edges stay
  an agent's (P24, P35, P36). The download page's own ask and a Mac App Store build with no
  reminder, which were only in session notes of 2026-11-13 and 2026-11-14, are the D1 and D2
  lines.
- TIP-9 says "the app's own strings stay as the owner gave them" without saying which strings the
  owner wrote; the wording of P14, P18 and P19 is tagged agent.
- The contribution page exists (it answered on 2026-12-31), so the line that said Contribute
  opens a missing page, L7, is gone and its number retired.
- Stale record: TIP-9 accepts the missing redirect because "the site [has] no public address
  yet"; the documentation site has one now. TIP-6 measures the toolbar at a 900 pt window, and X15
  sets the smallest window at 1280 × 720 pt.
- Spec §3's toolbar list does not hold the Contribute button (`editor-window.md`, Open).
- What the window's two buttons do after they are pressed (P16) has no decision record;
  `reference/contribute` states it.
