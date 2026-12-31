# The Assistant

Covers: The Assistant
Decision records: `designs/spec/11-decisions/assistant.md` (AI-1..AI-21), `swift-helper.md` (SA-2,
SA-4, SA-14; the rest of SA is the build), `creator-jobs.md` (CJ-3), `creator-jobs-2.md`
(CJ-10..CJ-12), `cut-by-transcript.md` (TR-5, TR-10, TR-11), `deepening.md` (#40), `deepening-4.md`
(#326), `precision-4.md` (PR-25), `cloud-captions.md` (R6-5, the key file); TX-13, TX-20, CJ-52,
VR-36, AU-65 and CO-31 each amend one line here; `designs/adr/roadmap-12-assistant.md`,
`designs/adr/swift-helper.md`

## Intent
MAP.md's reader (the owner, 2026-12-29) publishes video, is not an editor and wants the tool to do
the editing work, using AI, "the Assistant or an agent they connect", for the parts an editor does
by hand. The Assistant is the one of those two that needs nothing set up but a key: the owner asked
(2026-09-27) for an AI agent in the editor, "designed in the same way that the agent for
`~/devel/rasterize` is" (ADR roadmap-12). The person asks in plain words in the window they are
editing, and it reads and edits that window's project with the tools an outside agent has, each
change landing where they can see it and take it back. The bar the records hold it to: it runs on
the person's own Anthropic key, it never writes a file where the model chose without the person's
click, and it never sends their audio to a paid cloud service (AI-7, X5). How good its editing
must be, how it should speak, and whether this reader is expected to get an API key are not
recorded; see Open.

## Promises
- P1 [owner 2026-09-27, AI-4] The Assistant is a tab of the inspector. The tab is where it starts;
  see D1.
- P2 [agent, AI-4] Every editor window has one conversation, about that window's project. It
  survives a switch to another tab and a hidden inspector.
- P3 [agent, TX-20] It is the inspector's fifth tab, after Clip, Media, Document and Transcript,
  reached by View ▸ Assistant (⌃⌘A).
- P4 [inferred] View ▸ Assistant shows the inspector when it is hidden, picks the tab and puts the
  cursor in the message field. It is not a toggle: pressed again, it only returns the cursor.
- P5 [owner 2026-11-01, CJ-3] The Assistant works only while the person's own Anthropic key is
  present, and anything that would send without one refuses in the key's sentence.
- P6 [owner 2026-11-01, CJ-10] View ▸ Assistant stays enabled with no key, so the tab can say what
  is needed.
- P7 [agent, CJ-11] With no key the tab shows "Add your Anthropic API key in Settings to use the
  assistant." and Open Settings… in place of the message field. A conversation that cannot start
  for want of one says "No Anthropic API key is set. Set one in Frame Job ▸ Settings… ▸ Assistant."
- P8 [agent, AI-8] The key is saved in Settings ▸ Assistant into a file only the person's account
  can read. A saved key comes first; with none, `ANTHROPIC_API_KEY` in Frame Job's environment is
  used and never saved (AI-13). The key is never a tool argument, a launch argument or an answer.
- P9 [inferred] A saved key is never shown again: the field shows a row of dots of a fixed length.
  There is no Verify; the first message is the test, and a key Anthropic refuses shows at once in
  the transcript as `API error <status>: <message>`, with no retry.
- P10 [owner 2026-09-27, AI-11] The default model is `claude-opus-5-5` at medium effort, and the
  model is the person's to choose in Settings.
- P11 [agent, AI-11] No tool reads or writes the key, the model or the chat settings: neither the
  Assistant nor an agent over MCP can see or change them (AI-8, AI-20).
- P12 [agent, AI-20] A change of key or model ends the open conversation in every window; a change
  to a chat setting ends nothing.
- P13 [inferred] Save counts as a change even with the same key; retyping the model in use does
  not. The transcript stays and gains a note, the next message starts a new conversation, a running
  turn ends and a waiting question is declined. The model id is typed, not picked, and not checked.
- P14 [agent, AI-5] It edits only its own window's project. A call naming another open project is
  refused by name, and once its project has closed a call fails with "The assistant's project is
  no longer open."
- P15 [agent, AI-2] Its tools are the ones an agent has over MCP, through the same argument gate,
  with the same refusals and the same undo steps. There are no Assistant-only tools; what differs
  from X3 is only what is withheld from it and what it must ask about (P25 to P35).
- P16 [measured, ADR roadmap-12] `get_project`, `render_frame`, `undo` and `redo` are always at
  hand; it finds every other tool by searching for the job, so the person never names one. A
  withheld tool never turns up in that search.
- P17 [agent, AI-15] Each message carries, unseen, the window's state as it is when sent: the
  project's name and path, the open nest, the playhead and the selected clips. It is not updated
  during the turn.
- P18 [owner 2026-09-27, AI-10] Each tool call the Assistant makes is its own undo step. A turn is
  not grouped, which is this feature's reading of X2.
- P19 [agent, AI-10] Edit ▸ Undo names each step as it would for the same call from MCP.
- P20 [agent, AI-17] The transcript is one selectable text, and ⌘C copies across entries as plain
  text. The message field grows from one line to five, then scrolls. Return sends while idle and
  beeps otherwise; with ⇧, ⌘, ⌥ or ⌃ it starts a new line; it never answers a question or stops a
  turn. ⌘Z in the field undoes typing only, and typing never reaches the project's undo stack.
- P21 [agent, AI-14] The Assistant's own selection changes leave its tab showing. A click on a
  clip in the timeline or on the canvas still shows Clip.
- P22 [inferred] The transcript shows the person's message, the reply as it streams, faint working
  notes, one line per tool call (its name and the first 70 characters of its arguments), a
  `failed:` line with the first 200 characters of what a tool said, and errors in red. A call that
  works adds nothing more; its result is in the project.
- P23 [inferred] Send reads Stop while a turn runs or a question waits. The next message can be
  typed but not sent until the turn ends. A message that cannot be sent stays in the field, with
  the reason in red in the transcript.
- P24 [inferred] A conversation is kept in memory only: it is not saved with the project, and
  closing the window ends it. Clear empties it with no confirmation, ending a running turn and
  declining a waiting question; the project and the edits already made are untouched.
- P25 [agent, AI-7] `record_screen` is withheld, always: recording is a person at the Record
  button. `transcribe` with the cloud engine is refused with nothing sent, naming File ▸ Generate
  Captions…; on this Mac it runs. This is X5 for the Assistant: an agent the person connected may
  start a paid upload, the Assistant never.
- P26 [agent, #40] `close_project` is withheld: closing the project would close the window the
  conversation lives in.
- P27 [agent, TR-10] `transcribe_for_fillers` is withheld, naming Clip ▸ Remove Filler Words…,
  which shows what is uploaded and what it costs.
- P28 [owner 2026-09-27, AI-7] `export` and `save_project` ask first, in the chat: the call does
  not run until the person allows it.
- P29 [agent, AI-7] `export_captions` and `consolidate_media` ask first for the same reason, each
  writing where the model chose. The row names the tool and where it writes, with Allow and Deny,
  and waits with no time limit. Deny answers the call "The person declined: …"; Stop, Clear,
  closing the window and a helper that stopped decline a waiting question too.
- P30 [agent, AI-21] `new_project`, `render_frame` and `render_graphic` ask only when the call
  names a path, as do `new_project_from_range` (CJ-52) and `make_vertical_version` (VR-36). The
  question names the file that will be written, with the extension Frame Job adds, and says
  REPLACES when something is already there. A call that can only be refused on its path is not
  asked about; the tool's own refusal answers.
- P31 [agent, AI-21] Unasked: a render to a temporary file when no path is named, and
  `write_graphic`, `import_graphic_font`, `import_graphic_asset` and `import_graphic`, which write
  only inside the project's graphics folder.
- P32 [owner 2026-09-30, AI-19] While the window's Assistant waits on a question, the Assistant
  tab's title wears a dot, whichever tab is showing.
- P33 [agent, AI-19] The dot takes no click and no key, and the tab never switches itself. It goes
  at Allow, Deny, Stop, Clear, a key or model change, the helper's exit and the window's close.
- P34 [inferred] A question is answered by a click only. The transcript records the outcome with
  the question's sentence: `Allowed:`, `Declined:`, `Declined (stop):`, `Declined (close):` or
  `Declined (helper):`.
- P35 [agent, AI-7] An agent over MCP is never asked and has nothing withheld: these rules belong
  to the Assistant, not to the tools. A waiting question holds only its own window's Assistant.
- P36 [agent, AI-6] It writes or restyles a caption only because the person asked in the
  conversation, and each such edit is an ordinary undo step.
- P37 [owner 2026-09-30, TR-5] On the person's ask it may choose words to cut by their meaning, a
  false start. It reads the words through `get_transcript`, says what it will cut, then makes
  ordinary undoable cuts. It does not propose and wait (the owner, 2026-12-30, #853;
  `remove-filler-words.md` P30).
- P54 [agent, TR-5] `get_transcript` never uses the network.
- P38 [inferred] It checks its work by rendering a frame of the timeline as an export draws it,
  and is told to look before and after a visual edit and to keep the image small. Those frames go
  to Anthropic.
- P39 [owner 2026-11-13, SA-14] An image a tool answers whose base64 passes 10,485,760 bytes is
  not sent. The Assistant is told its size and to ask for a smaller one, and the conversation
  carries on.
- P55 [agent, SA-14] The transcript shows `failed: The image is too large to send: …` for it.
- P40 [agent, AI-16] Stop ends the request, declines a waiting question, answers every call not
  yet started "Cancelled by the user." and cancels an on-device transcription. Any other call
  already running finishes. Stop undoes nothing.
- P41 [agent, #326] Stop does not reach an export: it is already on the Export Queue, and stops by
  `cancel_export` or the queue's Cancel.
- P42 [agent, TR-11] Stop also ends `get_transcript`'s on-device run, and by their own records the
  timeline transcript's (TX-13), a loudness measurement (AU-65) and a wait for on-device analysis
  (CO-31 among them); nothing is made from a wait that was stopped.
- P43 [agent, SA-2] A turn ends after thirty requests to Anthropic, with no error line. The next
  message carries on from there.
- P44 [measured, AI-12] A tool call that arrives during a drag on the timeline, the canvas or an
  inspector slider waits for mouse-up, then runs as its own undo step above the drag's. It is
  never refused or lost, and the same holds for an agent over MCP.
- P45 [agent, AI-2] The Assistant's tool calls and MCP's take turns, one at a time, so two never
  work on a project at once.
- P46 [inferred] A rate limit, an outage or a failed connection is retried up to three times with
  nothing shown. A reply stops at 32,000 output tokens with "The reply was cut off at the output
  limit."; a request ended by Stop shows no error.
- P47 [agent, AI-9] A conversation is replaced by a summary only at the end of a turn that ended
  with a finished reply, once it is at or past the threshold: never inside a turn and never after
  Stop (SA-4). The pages add the thirty-request limit and a failed request. Earlier renders do not
  survive it.
- P48 [owner 2026-09-30, AI-20] The two chat settings are the person's, in Settings ▸ Assistant.
- P49 [agent, AI-20] "Compact when context reaches" is on at 300,000 tokens, from 20,000 to
  900,000; a typed number outside the range beeps and the field shows the stored one. "Clear old
  tool results past 150,000 tokens" is off, and its 150,000 is fixed.
- P50 [agent, AI-20] A change to either applies at once, with no Save, to every open conversation:
  the threshold at the end of the current turn, clearing from the next turn.
- P51 [agent, SA-4] A compaction that returns no summary, or an empty one, leaves the conversation
  as it was, says so, and is tried again after the next turn. A conversation that fills the
  model's window says "The reply was cut off because the conversation filled the model's context
  window."
- P52 [inferred] The Context row reads how full the model's window is as of the last response
  ("12,000 of 200,000 tokens · 6%"), shortens when the inspector is narrow, and its bar turns coral
  past 80%.
- P53 [inferred] What goes to Anthropic, under the person's key: their messages with P17's block,
  what the tools answer (the project's details with media file paths, transcripts it reads,
  refusals) and the frames it renders. Nothing of a conversation is written to disk.

## Accepted limits
- L1 [agent, AI-4] The transcript has only the inspector's width, and showing it hides the other
  tabs.
- L2 [agent, AI-5] One conversation cannot edit a second open project.
- L3 [agent, AI-7] Recording and cloud transcription stay menu-only, and every file the Assistant
  writes where it chose costs a click.
- L4 [agent, AI-10] A turn of ten calls takes ten Undos.
- L5 [agent, AI-11] The default model is the costliest, paid with the person's key.
- L6 [measured, AI-8] The key is a `0600` file, not a Keychain item: an ad-hoc signed build cannot
  read its own Keychain item after the next build without a modal (R6-5's measurement).
- L7 [agent, AI-12] A drag held down holds every caller's tool calls for as long as the mouse is
  down.
- L8 [agent, AI-14] A selection made by an MCP caller or a menu item while the Assistant tab shows
  does not bring the clip's properties forward; a click does.
- L9 [agent, AI-16] After Stop, `render_frame`, `render_graphic`, `import_media`, `save_project`,
  `new_project` and every main-thread tool run to their end. Clear, closing the window and a helper
  that stopped let a running call finish and drop its result.
- L10 [agent, AI-17] Accessibility sees the transcript as one text area. It scrolls to the newest
  line on every change, so a streaming reply can move a selection being dragged.
- L11 [agent, AI-19] A hidden inspector shows no dot, and a question in one window draws no
  attention in another.
- L12 [agent, AI-20] With compaction off, requests fail at the model's window until Clear. With
  clearing on, the model may fetch a result again, and each clearing costs one fresh prompt-cache
  write (AI-9).
- L13 [agent, SA-14] Not covered by P39: several images that each fit and together pass the API's
  limit on a request, and an image refused for its sides (8000 px, or 3000 px once a request holds
  more than 20). Either fails every later request until Clear.
- L14 [agent, #326] The Assistant cannot wait between asks of `export_status`; it learns how an
  export ended only when it asks again.
- L15 [agent, AI-2] One lane serves every caller, so a long call from one holds the others' calls.
- L16 [agent, TR-5] Its choice of a false start can be wrong; it cuts on its best guess without
  waiting and says which words it cut (the owner, 2026-12-30, #853; `remove-filler-words.md`
  P30), and undo takes back the cut.
- L17 [agent, AI-15] The block of P17 is the state at send time; after its own edits the Assistant
  reads the project again.

## Not wanted
- N1 [owner 2026-11-13, PR-25] `render_frame` scaling the image it answers to fit the API: "Take
  it out". The caller sizes its image, and for the Assistant that is a sentence in its prompt and
  P39's backstop.
- N2 [agent, AI-2] Tools only the Assistant has: every call goes through the one catalog.
- N3 [agent, AI-17] A message field with no undo of its own: ⌘Z while typing would then undo a
  project edit.
- N4 [agent, AI-19] The tab switching itself, or a note, when a question waits: the dot is all.
- N5 [agent, CJ-3] An on-device language model as a fallback when there is no key: Apple's
  FoundationModels is not used.
- N6 [agent, AI-7] A question put to an MCP caller: X3, a tool call never asks.

## Deferred
- D1 [owner 2026-09-30, #160] The Assistant in a floating window. The owner chose the tab to start
  and may move it after trying it, "one step at a time"; it waits until the owner asks, after
  using the tab for real work, and no agent raises it. AI-4 kept the move cheap.
- D2 [owner 2026-11-13, #620] The Assistant sizing the frames it looks at by rules of its own,
  apart from the MCP tool: "I don't want to design that right now." It needs the owner's go-ahead
  and a design.

## Open
- Intent: no record says how good the Assistant's editing must be, how it should speak (the pages
  say replies are a sentence or two), or what it should do when a request is beyond it. Best
  reading: the person who is not an editor says what they want and watches ordinary, undoable
  edits land. Is that right?
- Intent: MAP.md's reader "is not an editor", yet the Assistant needs an Anthropic API key from
  the Console, a typed model id and token settings. Is that reader expected to set those up, or is
  the Assistant today for someone more technical? X6 keeps own keys; nothing says who gets one.
- Not in a repo document (session notes, the owner, 2026-11-13): for people who publish video and
  are not editors, "AI integration should ramp up". MAP.md's paragraph of 2026-12-29 carries the
  reader but not that direction.
- The default model was the owner's choice of 2026-09-27 (P10). The price table now lists newer
  model families. Does the default stay until the owner changes it, or follow the newest?
- Frames and the project's details, media file paths among them, go to Anthropic whenever the
  Assistant looks or reads (P53). The privacy page and Settings' ⓘ say so; no record puts it to
  the owner beside X5's "unless they asked for it". Is using the Assistant that ask?
- Page-only lines nobody decided: thinking always on, three silent retries, the 32,000-token reply
  limit, the 70- and 200-character cuts, no Verify, and a conversation never saved (P9, P22, P24,
  P46). The thirty-request turn limit (P43) is recorded in SA-2 with no one asked.
- The ADR `roadmap-12-assistant.md` predates much of this: it lists AI-1..AI-18, a fourth tab, a
  Bun helper, 84 tools, and Stop reaching a running export. TX-20, SA-1, #326 and AI-19..AI-21
  amend each; the ADR was not updated.
- AI-8 calls `ANTHROPIC_API_KEY` "the one override", while AI-13 and `assistant/set-up` have a
  saved key come first. P8 follows AI-13 and the page.
- AS-1..AS-3 and AS-6..AS-12 in `docs/manual-checks.md` (a real conversation, Allow, Deny and
  Stop, how the tab reads, false starts with a real key): no record says a person has run them,
  and D1 waits on exactly that use.
