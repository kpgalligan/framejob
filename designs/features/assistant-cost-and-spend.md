# Assistant cost and spend

Covers: Assistant cost and spend
Decision records: `designs/spec/11-decisions/pricing.md` (P-1, P-2, P-4, P-5, P-7, P-8; P-3, P-6
and P-9 are the proofs' budgets, which no person using Frame Job meets), `swift-helper.md` (SA-3),
`rename.md` (NM-4, NM-5: the folder's and the sentences' new name); spec §4.3 (the Spend row),
§7.9 (the prices, the ledger, the turn's line); #162, #203, #810, #164, #599; #898 and #879 (the
owner's answers of 2026-12-31); `designs/adr/roadmap-13-pricing.md`, `designs/adr/swift-helper.md`

## Intent
The Assistant runs on the person's own Anthropic key (X6), so Anthropic bills them and Frame Job
never sees the bill. The owner asked for a price on every call the Assistant makes and,
"eventually", spend in the UI, with the rule that no price is kept by hand where a reliable online
source exists (ADR roadmap-13). So the person is shown what a turn, a conversation and a month
have come to, each as Frame Job's own estimate, with the Anthropic Console named as the truth for
the account (P-4). The bar the records hold it to: an amount that cannot be priced is said, never
shown as $0 (P-2), and a figure that is only a lower bound says "at least" (P-8). What the person
is meant to do with the figures (watch a budget, decide whether to go on) is not recorded; see
Open.

## Promises
- P1 [owner asked date not recorded, ADR roadmap-13] Every call the Assistant makes to Anthropic
  is priced, and what it has cost is shown in the app.
- P2 [owner 2026-12-31, #879] No price is kept by hand where a reliable online source exists.
  (The ADR `roadmap-13-pricing.md` held it as the owner's with no date; "Confirmed", with the
  $25 and $5 a month for the proofs' paid checks, P-3, which no person using Frame Job meets;
  Anthropic's was raised to $40 on 2026-11-12, P-9, and that raise stands.)
- P3 [agent, P-1] The prices are LiteLLM's published table of Anthropic prices: a copy built into
  the app, and a copy Frame Job keeps and refreshes at most once a day.
- P4 [agent, P-5] The kept copy is `anthropic-prices.json` in
  `~/Library/Application Support/Frame Job/`. A turn is priced with the prices in force when it
  started; a refresh that lands during a turn applies from the next one.
- P5 [agent, spec §7.9] A kept copy that is missing, unreadable or a day old is refreshed. A
  refresh that fails keeps the prices already in force and says why.
- P6 [inferred] The refresh is checked when a conversation starts, with a 30-second limit. It is a
  plain download from `raw.githubusercontent.com` made by the helper, carrying no key and no
  project data.
- P7 [agent, P-2] A response is priced from the usage and the model Anthropic reports for it, each
  kind of token at that model's rate. Every billed attempt inside it is priced at its own model, so
  a turn's amount takes in every response and the compaction summary.
- P8 [agent, P-2] What cannot be priced is shown as unknown with its reason, never as $0 and never
  at a base rate: a model the table lacks, a rate the table lacks for what was used, fast mode, a
  batch or priority tier, a US-only request.
- P9 [inferred] A request of more than 200,000 tokens is priced at the model's higher rates when
  the table lists them.
- P10 [agent, spec §7.9] Each turn ends with one line in the transcript, such as
  `Cost: $0.0182 · Frame Job's estimate at LiteLLM prices (cached 2026-10-25)`. The brackets say
  which table priced it (the bundled one, the kept copy or one just fetched) and its date, so a
  stale table is seen.
- P11 [inferred] The turn's amount shows four decimal places, a tiny positive amount reads "under
  $0.0001", and a turn with no response has no `Cost:` line. After a failed refresh the brackets
  add "; not refreshed:" and the reason; a table fetched but not saved adds "; the price cache
  could not be written:" and the reason.
- P12 [inferred] In the `Cost:` line an unpriced response reads "unknown (reason)", followed by
  "· at least $…" for the part of the turn that was priced.
- P13 [agent, P-8] A response cut short by Stop or by an error is priced once, from what had
  arrived, and the turn's line reads "at least $… (a response was cut short)". A request that
  failed before any response began has no price. No response is priced both whole and cut short.
- P14 [inferred] A response still arriving at Clear, at the window's close, at quit or at a change
  of key or model is not recorded, so the month's total lacks it; the responses already finished
  in that turn are counted. Stop first, and wait for the `Cost:` line, to have it counted (#810).
  (Until P29 is built.)
- P29 [owner 2026-12-31, #898] A reply still arriving when the conversation is cleared, the
  window closed or the app quit is still read until it is priced and added to the month's
  total. (Accepted as recommended. Not yet built.)
- P15 [owner 2026-11-12, SA-3] The conversation's Spend figure and Settings' month figure stay:
  when the helper was rebuilt in Swift, the owner kept both, accepted as recommended.
- P30 [owner 2026-12-31, #599] Both spend figures stay for a person on their own key. (Accepted
  as recommended: the recorded answer stands.)
- P16 [agent, P-7] The Assistant tab's Spend row, under Context, is the sum of the conversation's
  turns since the last Clear, or since a change of key or model ended the conversation. It is held
  in memory, and carries on from where it was when the helper stops and starts again.
- P17 [agent, spec §4.3] The row reads "Nothing yet" before the first response, then
  "$0.0532 · Frame Job's estimate"; "at least $… · Frame Job's estimate" when a response was cut
  short or could not be priced; or "unknown · Frame Job's estimate". It never reads $0. Its
  tooltip says the Anthropic Console shows what the account was billed.
- P18 [agent, P-8] Where the row's full figure does not fit the inspector's width it reads "≥"
  for "at least" and "<" for "under", still ending "· Frame Job's estimate" (#203).
- P19 [inferred] The row reads "under $0.0001" for a tiny positive amount, and "unknown" when
  nothing could be priced or the priced part is under $0.00005.
- P20 [agent, P-7] Settings ▸ Assistant shows what the Assistant has cost in the current calendar
  month, across every window, totalled from the ledger. The month is UTC's and its title says
  "(UTC)".
- P21 [agent, P-7] In the month's line a response that could not be priced is counted and said,
  never added as $0; a ledger line that cannot be read is counted and said; and a launch with no
  folder for a ledger says "This launch keeps no spend ledger."
- P22 [inferred] The month's sentences: "October 2026 (UTC): $1.24 over 87 responses.", "Nothing
  recorded in October 2026 (UTC).", "…: 5 responses; none could be priced.", "…: 87 responses; 3
  could not be priced, the rest came to $0.80." Totals round to the cent, and a positive amount
  under a cent reads "under $0.01". The count of unreadable lines is for the whole ledger.
- P23 [agent, P-7] The month's line is read when Settings opens and after each response recorded
  while Settings shows. During a read after a response, the sentence shown stays until the new one
  is ready, so the window does not jump twice per response.
- P24 [agent, P-4] Every figure says it is Frame Job's own estimate. Under the month's line a note
  reads "Frame Job's own estimate at LiteLLM prices, from its spend ledger. The Anthropic Console
  shows what your account was billed."
- P25 [agent, P-5] The ledger is the person's: `spend.jsonl` in
  `~/Library/Application Support/Frame Job/`, on the Mac, one line per response.
- P26 [agent, spec §7.9] A response is one reply from Anthropic, so a turn can count as several,
  and a compaction summary counts as one.
- P27 [agent, ADR roadmap-13] A ledger line holds the time in UTC, the service, the model, the
  token counts with their speed and tier, the prices used, and the dollars or why they are
  unknown, with a mark on a response cut short. It never holds the key or anything said in the
  conversation, and only the person's account can read the file.
- P28 [inferred] When a response's cost cannot be written, the transcript says so once per
  conversation, "The spend ledger … could not be written: …", and that response is missing from
  the month's total.

## Accepted limits
- L1 [agent, P-8] A response cut short is a lower bound: it is priced from its input and cached
  tokens and, in practice, none of the output that had streamed. How Anthropic bills a stopped
  stream is left to manual check AS-6.
- L2 [agent, P-8] Settings' month line adds a cut-short response's dollars like any other and does
  not say that a line was partial.
- L3 [agent, P-7] Near the turn of a month the UTC month differs from the person's own calendar
  month by up to a day.
- L4 [agent, P-2] An attempt Anthropic declined in a category it does not bill is priced all the
  same, an over-count.
- L5 [agent, P-1] LiteLLM's is a community table. A wrong row is caught only by a cross-check
  against Anthropic's pricing page, which the proofs run, over the models Frame Job uses.
- L6 [agent, P-5] Two conversations opened at once may both fetch the table.

## Not wanted
- N1 [owner 2026-09-30, #164] Comparing the ledger with what Anthropic billed, through its Admin
  usage-and-cost API: "Just not something we care about right now. Assume LiteLLM is close
  enough." The issue was closed as not planned. (Confirmed by the owner 2026-12-31, #879.)
- N2 [owner 2026-11-12, #599] Dropping the Spend row, the month's line and the ledger when the
  helper was rebuilt in Swift, as Doctored did, or pricing in the app from the helper's usage: the
  owner's answer was to keep both figures, priced in the helper, accepted as recommended.
- N3 [agent, P-1] A pricing library in place of the table: the one checked lacked the models Frame
  Job uses, and the repackagings of LiteLLM add a lag and a dependency for four multiplications.

## Open
- Intent: no record says what the figures are for. The owner asked for "a spend budget" beside the
  price on every call (ADR roadmap-13), and the budgets that were built are the proofs' own (P-3).
  Should a person using the Assistant be able to set a budget, or be warned at an amount, or are
  the three figures the whole of it?
- For #898's fix, not decided: how long a quit waits for the price, and a change of key or model,
  which the P14 line and the page list beside Clear, close and quit and the answer does not
  name.
- No tool answers these figures (X3 covers what a person can do, and reading a figure is not an
  edit). An agent connected over MCP is billed on its own account and sees none of this; no record
  says whether an agent should be able to read the ledger's totals.
- The daily price download is a request Frame Job makes without being asked. `assistant/privacy`
  names it, and P6 has it carry no key and no project data; no record puts it beside X13.
- No page or record says whether `spend.jsonl` is ever trimmed, or how a person starts it again
  short of deleting the file.
- Page-only lines nobody decided: four decimal places and "under $0.0001", cents and "under $0.01"
  in Settings, the 30-second limit, the higher rates past 200,000 tokens, the month's sentences
  (P6, P9, P11, P12, P19, P22, P28).
- P-5 calls the ledger "one JSON line per priced response"; the page and P-7 have a response that
  could not be priced written too, with its reason. P25 follows the page.
- The ADR `roadmap-13-pricing.md` predates SA-3 and #164's close: it places the price function in
  the helper's TypeScript, which is now Swift, and lists #164 as an open item.
- AS-4, AS-5 and AS-6 in `docs/manual-checks.md` (the figures against the Anthropic Console with a
  real key, a reply cut short) are marked owed since the Swift helper landed, and the ADR says
  every response priced by a proof was a stand-in server's. No record says a person has run them.
