# Agent access

Covers: Agent access
Decision records: `designs/spec/11-decisions/`: `agent-connection.md` (MC-1..MC-7), `deepening.md`
(D2-1, D3-1, #21), `deepening-5.md` (#525), `deepening-7.md` (#841), `deepening-8.md` (#734, #763),
`assistant.md` (AI-2, AI-3, AI-10, AI-12), `precision-4.md` (PR-22, PR-24, PR-25; PR-23 taken out),
`creator-jobs-1b.md` (CJ-25), `creator-jobs-3.md` (CO-6), `grading.md` (GR-4, GR-5), `grading-2.md`
(GR-10), `graphics-6.md` (G-38), `cloud-captions.md` (R6-12); spec §5.1, §5.5, §7.9;
`designs/adr/roadmap-14-agent-socket.md`, `designs/adr/roadmap-07-deepening.md`; issue #598 (the
owner's answer of 2026-12-30)

## Intent
The person Frame Job is for publishes video, is not an editor and wants the tool to do the editing
work; they "would use AI, the Assistant or an agent they connect, for the parts an editor does by
hand" (MAP.md, the owner, 2026-12-29). Agent access is the second of those doors: an agent the
person already runs, such as Claude Code, connects from outside, brings its own model, and drives
the whole editor. It reads the project, makes every edit a person can make (X3) and renders a frame
to check its work (MAP.md's entry). Connecting must stay out of the way: an MCP client "should be
able to start before" Frame Job does, and "Opening an MCP client must not open a video editor"
(road map 14's opening; MC-4). An outside agent is told what is so and left to manage itself: "MCP
callers need to be smart enough to handle these situations" (the owner, 2026-11-13, PR-24). How far
that trust goes, which clients matter most and whether scripted use is part of the intent are not
recorded; see Open.

## Promises

*Connecting*

- P1 [owner 2026-10-01, archive/roadmap-14.md (MC-1)] Frame Job listens for agents on a local Unix
  socket in the `Agent` folder of its support folder, whenever it runs. There is no network port
  and no switch that turns it on or off.
- P57 [agent, MC-1] The socket's path is `~/Library/Application Support/Frame Job/Agent/agent.sock`.
- P2 [agent, MC-2] The socket's folder is the person's alone (`0700`), and that is the whole
  protection: only programs running as the person can connect. A folder that is someone else's, or
  open to group or others, is never repaired: Frame Job logs why the socket is "not bound" and
  runs as usual, with no dialog, out of every agent's reach.
- P3 [agent, MC-2] One copy of Frame Job holds the socket. A later copy leaves a socket that
  answers alone and opens none; a leftover from a crash is replaced; a file at the path that is
  not a socket is left alone; quitting removes the socket, and a call in flight cannot hold up
  the quit.
- P4 [owner 2026-10-01, archive/roadmap-14.md (MC-3)] An MCP client connects through
  `framejob-mcp`, a small stdio helper inside the app (`Contents/Helpers/`).
- P5 [owner 2026-10-01, archive/roadmap-14.md (MC-4)] Starting a client never opens Frame Job: the
  helper answers the client's start-up and its request for the tool list itself. The first tool
  call that finds no Frame Job running opens it in the background, never in front.
- P6 [agent, MC-4] That holds after a quit in mid-session too: the next tool call opens Frame Job
  again. Several clients that find none running open one copy between them.
- P7 [agent, MC-4] The helper waits up to 60 s for a copy it launched. Past that the call fails
  ("Frame Job did not answer at … within 60 s of launching …") and that session launches no
  other: its later calls add "that instance may still be running, so this session will not launch
  another — quit it and check …".
- P8 [agent, roadmap-14 ADR] The tool list comes from the running app, or from a copy stored in
  the app when Frame Job is not running or does not answer within 5 s. When the list a client was
  given differs from the running app's, the helper sends `notifications/tools/list_changed` after
  the next forwarded call; lists are compared by content, not key order.
- P9 [inferred] The helper launches only the Frame Job it sits in. Moved out of the app it cannot
  list the tools while Frame Job is closed, and a call that finds none fails with "framejob-mcp is
  not inside a Frame Job bundle: …". It does not check which copy answers on the socket.
- P10 [inferred] The helper never times out a forwarded call, answers `ping` itself while a long
  call holds the app, and exits when its client closes. A call it could not deliver comes back as
  an ordinary tool result with `isError: true` and a sentence, such as "could not connect to Frame
  Job at …".
- P11 [inferred] A client that speaks HTTP over a Unix socket can skip the helper: each request is
  one JSON-RPC `POST /mcp` with one JSON reply, no event stream and no session, so a script can
  post `tools/call` with no `initialize`. A body over 8 MiB is refused, and such a client gets no
  stored tool list and no launch.
- P12 [inferred] Frame Job speaks MCP revisions `2024-11-05`, `2025-03-26` and `2025-06-18`: the
  one a client asks for, or `2025-06-18` for any other.
- P13 [owner 2026-10-02, MC-7] Settings opens on an MCP section: a visible blurb on how a client
  reaches Frame Job, and Copy MCP Command below it. There is no Tools menu.
- P58 [agent, MC-7] The section shows the helper's path between the blurb and the button, and the
  button copies the Claude Code command for the copy of Frame Job that is running.
- P14 [agent, MC-7] The button is enabled exactly while the helper is there and can be run;
  otherwise the status line reads "framejob-mcp is missing from this copy of Frame Job." After a
  press it reads "Copied. Paste it into Terminal and press Return." No tool does the same, since
  the button is not an edit.
- P15 [agent, MC-6] `RC_AGENT_SOCKET` moves the socket, for the app and the helper alike, so a
  test copy stays apart from the everyday one. A copy the helper launches for such a socket does
  not restore last time's windows and logs to `framejob-launch.log` beside the socket; a launch
  for the person's own socket does neither.

*The tools*

- P16 [agent, D3-1] There is one tool for each edit, named as the edit is and taking its
  arguments, and each tool publishes its arguments as JSON Schema in `tools/list`: every name,
  kind, closed list, bound and required argument. The schema is never wider than what the tool
  accepts.
- P17 [agent, D3-1] Where a tool takes more or less than its edit does, the schema says so: a
  boolean also sent as `"true"`, `"1"`, `"false"` or `"0"`, a plain string for `add_text_clip`'s
  `text` and `add_shape_clip`'s `shape`, and a speed `rate` brought into ×0.1–×1000 where most
  out-of-range values are refused.
- P18 [agent, D3-1] A null that means something must be sent, never left out, so a forgotten
  value cannot remove something: `set_transition`'s `kind`, `add_zoom_action`'s `region`, and
  `set_media_color`'s `color` and `set_media_cursor`'s `cursor`, whose schemas publish the null
  (#763).
- P19 [inferred] Every tool takes an optional `project`, the path of an open project as
  `get_project` reports it; left out, the call goes to the frontmost open project, whether or not
  Frame Job is the active app. A path no open project has answers "No open project is at …", and
  with none open "No project is open. Call open_project or new_project first."
- P20 [agent, spec §7.9] An edit tool also takes `scope`, a nest's id. Without one an edit lands
  in the nest the window has open, so a call and the window mean the same timeline; a `scope` the
  call names outranks the open one.
- P21 [agent, spec §5.1] Every time is in ticks, 600,000 to the second, not frames or timecode.
- P22 [inferred] Clip, track, marker and media ids share one number series, so an id names one
  thing; `tracks[0]` is the back of the stack. An id nothing has answers where to look: "No clip
  has id 17. get_project lists the clips."

*What a call does*

- P23 [agent, AI-2] One tool call runs at a time, across every connected client and the
  Assistant. A call that arrives during another waits its turn; it is never failed for that.
- P24 [agent, AI-12] A call made while the person is dragging a clip, a canvas handle or an
  inspector slider, in any open project, waits for the mouse to come up. It is never refused or
  lost, and it lands as its own undo step after the drag's.
- P25 [agent, MC-5] X3's "never puts up a question" belongs to the call, not to the app: a
  person's own click still gets the question while an agent's call runs. An agent's import treats
  the ffmpeg offer as declined, and the stored setting decides alone.
- P26 [inferred] Where the window would ask, the call is answered instead: a missing system
  permission is refused saying where to give it, `close_project` with unsaved changes is refused
  unless `discard: true`, and a track that holds clips is refused naming `with_clips: true`.
- P27 [agent, AI-10] X2 for an agent: each call is its own undo step, named as the same command
  is in the Edit menu. Calls are never grouped into a turn.
- P28 [inferred] An agent's edit shows in the window at once and marks the project edited, with
  Frame Job active or not, and `undo` takes back the last step whoever made it. A tool that only
  reads, or only changes what the window shows (`set_playhead`, `set_range`, `set_selection`,
  `set_scope`), makes no undo step.
- P29 [agent, CJ-25] A call that needs a file analysed on the Mac waits at most 60 s, with the
  calls behind it. What was analysed is kept, so the same call made again carries on from there.
- P30 [agent, G-38] A call that edits a project or moves a playhead counts as activity and stops
  Background render; a call that only reads does not.
- P31 [agent, R6-12] No tool reads or writes Settings: the keys, the Assistant's model, the
  AssemblyAI region, Background render. A cloud tool uses the saved key and refuses where it
  would send without one: "No AssemblyAI API key is set. Set one in Frame Job ▸ Settings… ▸
  Transcription."
- P32 [inferred] The Assistant's own rules, the tools it cannot call and those it asks about
  first, do not bind a connected client: it calls every tool directly and nothing asks the person.
  A client brings its own model, so it needs no key in Frame Job.
- P33 [inferred] There is no headless mode and no command-line tool: Frame Job runs in the
  person's logged-in session, and a project a tool opens or makes gets a window.

*What a call takes and answers*

- P34 [agent, #21] Every call's argument names are checked against the schema its tool published
  before the tool runs, for every tool. A name the tool does not take, null included, stops the
  call naming the tool, the stranger and everything the tool does take: "trim_start does not take
  speed. It takes alone, clip, to, project and scope."
- P35 [agent, #21] A whole number is read exactly: 3.7 where an id belongs is refused, never
  rounded. A value a tool cannot read is refused by the argument's name ("discard must be true or
  false."), and so is a required argument left out ("Missing required argument: clip (an id)").
- P36 [agent, D2-1] A call that names nothing to change is an error naming what is missing, not a
  "no change": `set_track`, `set_marker`, `set_canvas` and `set_transition_style` with no keys,
  and `ripple_delete_ranges` with an empty `ranges`.
- P37 [inferred] Every other list that says what to act on is refused empty, by name: "clips is
  empty — name at least one clip." Where a tool takes `clips`, one id may stand for the list, and
  `set_selection`'s empty `clips` selects nothing.
- P38 [agent, roadmap-07 ADR] A patch holds only what changes: a key left out keeps its value at
  every depth, `null` clears a key that can be cleared, and a list replaces the whole list.
- P39 [agent, roadmap-07 ADR] A bad key or value in a patch is refused by its dotted path, with
  the value sent (`unknown key "gate.knee" in an audio patch`). Nothing is dropped, corrected or
  clamped, a colour is exactly four numbers from 0 to 1, and a refused patch changes none of the
  clips it named.
- P40 [agent, roadmap-07 ADR] An edit answers one of four ways. Landed: `ok: true`, the ids it
  created and a short project summary. No change: "<Step> made no change: the project is already
  in that state." Refused: "<Step> was refused at <edit>: <reason>", in the rule's own sentence,
  naming the argument that would let it through where there is one. Or an error naming the
  argument. Only the first changes the project or makes an undo step.
- P41 [inferred] Every answer is an ordinary tool result a model can read: a refusal, an error and
  a no-change answer carry `isError: true`, and a tool name that does not exist answers "Unknown
  tool: …". JSON-RPC errors are kept for the protocol itself.
- P42 [agent, #525] An error macOS raises inside a call fails that call, not Frame Job: "<tool>
  failed on an internal exception (…). Frame Job is still running, but part of the call may have
  happened."

*Reading the project: `get_project`*

- P43 [inferred] `get_project` returns the whole project as JSON, the document every edit changes,
  with the window's own state beside it: path, name, `unsaved_changes`, duration, playhead,
  selection, in/out range and open nest. It changes nothing.
- P44 [agent, spec §7.9] With a nest open it reports that nest as if it were the project, so the
  ids read are the ones the next edit can name.
- P45 [inferred] `missing_media` and `pending_reverses` appear only when there are some, and
  `graphics` lists each graphic module with whether it compiles and the clips it draws.

*Checking the picture: `render_frame`*

- P46 [agent, spec §7.9] `render_frame` draws one frame of the finished timeline as an export
  draws it, and answers it as an image the model can see and a file on disk. It is not a
  screenshot: it needs no Screen Recording permission and no window in view.
- P47 [inferred] With no arguments it draws the frame under the playhead at the canvas's size
  into a temporary PNG. It writes PNG, JPEG or HEIC by `format` or the path's extension, into a
  folder that must already exist, and a PNG is byte for byte what File ▸ Save Frame… writes.
- P48 [owner 2026-11-13, PR-22] The image the model sees is an 8-bit PNG copy when the frame is
  deeper than 8 bits. `full_depth_image: true` sends the file itself.
- P59 [agent, PR-22] A HEIC file of any depth is sent as an 8-bit PNG copy too. The answer says
  when the image is a copy, and the file keeps the frame's full depth.
- P49 [owner 2026-11-13, PR-25] The image is never scaled for its size: it is the file's size,
  which is `max_width`'s or the canvas's, and it is sent as it is. Sizing the image is the
  caller's job.
- P60 [agent, PR-25] Nor is the image refused for its size, or capped for its bytes. `max_width`
  takes 16 to 8192 px, the height following.
- P50 [agent, PR-24] The tool's description and the site state the model API's image limits as
  the API's own, not as anything Frame Job does: 5 MB of base64 an image on Amazon Bedrock and
  10 MB on the Anthropic API, 8000 px a side, 3000 px a side past 20 images, 2576 px before the
  newest models scale it down.
- P51 [agent, GR-4] The window's view switches never reach `render_frame`; an agent asks for the
  picture in the call: `ungraded`, `selection`, `sdr_version`, `burn_in_timecode`.
- P52 [agent, GR-10] `waveform`, `parade`, `histogram` and `vectorscope` measure the frame as it
  was written, through the analyser the View ▸ Scopes panel uses. The headline figures are in the
  answer and the counts in a JSON file beside the image.
- P53 [agent, CO-6] A clip with Remove Background waits up to 30 s for the masks its frame needs,
  then is drawn whole, and the answer says so: "Clip 12 is drawn uncut: its person masks were not
  ready within 30 s."
- P54 [owner asked 2026-12-28, #734] A reversed clip whose backwards copy is not made yet is drawn
  as a slate and named: "Clip 12 is drawn as a slate: its reversed copy is not ready."
  `pending_reverses` in `get_project` lists every such clip, and nothing waits for the copy.
- P55 [inferred] A graphic that failed, warned or does not compile, and a cursor that could not be
  drawn, are named in the answer between the frame's sizes and "Written to …". A time past the
  end, missing media or an empty timeline draws nothing: "No frame at …".
- P56 [inferred] With a nest open it draws that nest at its own size and from its own zero. It
  takes no `scope`; `set_scope` opens the nest first.

## Accepted limits
- L1 [agent, MC-1] Any program running as the person can drive Frame Job while it runs, with no
  password, no approval for each client and no way to turn that off. A client that speaks only
  HTTP over TCP cannot connect without the helper.
- L2 [agent, AI-2] One lock serves every caller, so a long call (a recording, a transcription, an
  analysis wait of up to 60 s) holds the calls of every other client and of the Assistant. An
  export is not one of them: it answers at once and runs in the queue (#326).
- L3 [agent, AI-12] A call, and every call behind it, waits for as long as the mouse is held down
  in a drag. There is no time limit.
- L4 [agent, MC-4] A session whose launch timed out launches nothing more until the client starts
  it again; it does use a Frame Job that is already listening.
- L5 [agent, AI-10] A turn of ten calls is ten Undos.
- L6 [agent, MC-5] An agent's import of a file macOS cannot read never asks about converting it:
  the call answers the refusal, which names the setting, with no progress and no cancel.
- L7 [agent, #525] After an error macOS raised inside a call, part of the call may have happened;
  the project is read back before going on.
- L8 [measured, roadmap-14 ADR] A background launch shows a window without making Frame Job the
  active app, about 1.1 s cold and 0.5 s warm. An ad-hoc signed copy still in quarantine never
  starts and shows no dialog; a notarized build was not measured.
- L9 [agent, roadmap-14 ADR] Whether a client reads the tool list again after `list_changed` is
  unmeasured: Claude Code's behaviour is assumed from its documentation and Claude Desktop's is
  unknown (manual checks AC-1, AC-2).
- L10 [measured, PR-22] A frame's image can pass the model API's limits and is sent anyway: the
  8-bit image of a 3840 × 2160 frame of noisy footage read 6,782,656 bytes of base64, past Amazon
  Bedrock's 5 MB. `max_width` is the way under.
- L11 [owner 2026-12-30, #598] How many open projects an agent's calls stay prompt at is left
  unstated; #598's slow calls are to be measured again on a quiet Mac first (accepted as
  recommended).

## Not wanted
- N1 [owner 2026-10-01, archive/roadmap-14.md (MC-1)] A TCP listener, or a switch for agent
  connections: the socket is listened on "always, and nowhere else".
- N9 [agent, MC-1] A switch kept as a safeguard: it guarded nothing a socket leaves open.
- N10 [agent, roadmap-14 ADR] A listener that is off until someone turns it on: a client started
  before Frame Job never saw its tools.
- N2 [owner 2026-11-13, PR-25] Scaling `render_frame`'s image down to fit the API's limit (PR-23,
  built, then taken out): "Scaling images automatically may not be what the caller actually
  wants."
- N3 [owner 2026-11-13, PR-24] A cap on an image's sides: "If the tool description describes the
  situation, leave it alone."
- N11 [agent, PR-24] A refusal or a new argument for an image's sides: `max_width` is the
  caller's control.
- N4 [agent, MC-4] Opening Frame Job when a client starts or lists the tools: "Opening an MCP
  client must not open a video editor."
- N5 [agent, MC-2] Loosening or repairing a socket folder with the wrong owner or mode: the
  folder's mode is the whole access control.
- N6 [agent, roadmap-14 ADR] One app-wide "a call is running" rule for questions: it would make a
  person's own import refuse without a word while any tool call ran, so it is decided call by call.
- N7 [agent, AI-2] Tools only the Assistant has: it and a connected client call the same tools,
  through the same checks, refusals and undo steps.
- N8 [agent, PR-22] A `depth` argument for the file `render_frame` writes: `full_depth_image`
  chooses the image the model sees and nothing else.

## Open
- Intent: no record says how connecting must feel, which clients matter (Copy MCP Command writes
  the Claude Code command only; every other client is set up by hand), or whether a script
  posting to the socket is a use Frame Job means to serve or a side effect. Is "any agent, on the
  person's own Mac, with no setup beyond one pasted command" the bar?
- Trust: a connected client can export over a file, send audio to AssemblyAI on the person's key
  and record the screen with no question from Frame Job (the line on the Assistant's rules, and
  X5's "or an agent they connected"). MC-1 accepts that any program running as the person can
  connect; no record asks the owner whether a connected agent should ever be asked or limited.
- The owner's reason for the socket is in a session note only (2026-10-02, not in a repo
  document): HTTP on a fixed port was brittle when Claude Code started before Frame Job, and they
  "chose launch-on-call, socket always on, no TCP at all".
- The attribution behind the lines on the socket, the helper and the launch on a first call is
  "The shape, agreed with the user 2026-10-01" in the archived road map; §11's MC-1, MC-3 and
  MC-4 and the ADR name no one. Should §11 say so?
- Contradiction: MC-3 calls the helper "the one supported client configuration";
  `mcp/helper-and-socket` and `mcp/overview` document connecting to the socket directly and
  posting from a script. Is the direct socket supported, or only described?
- Spec §7.9 still counts "one hundred and four product tools" and "thirty-six" app tools; the
  site and the root rulebook count 126, as 70 edit tools and 56 app tools.
- `mcp/what-a-call-answers` marks a call that changed nothing `isError: true` while saying
  "nothing was wrong". No record decides that mark. Should a no-change answer read as an error to
  a model?
- Settings has no tool by two separate records (R6-12 for the key and region, G-38 for
  Background render) and by the pages; no record states it as one rule, or says whether Settings
  sits outside X3.
- "No headless mode" is on `mcp/overview` only. Is it not wanted, or not built?
- `mcp/helper-and-socket` adds a `0600` socket and the refusal of a symlinked folder; MC-2
  records only the folder's mode and owner. The helper's 8 MiB limits, `RC_MCP_LAUNCH_WAIT`, the
  three protocol revisions and the socket's HTTP replies have no decision record either.
- The number of open projects is left unstated by the owner (L11, #598). No line says how many
  closed documents an instance may have carried before calls stop (#642); `tools/proof/README.md`
  only tells a proof to relaunch between sessions.
- The Assistant sizing its own frames apart from the tool is the owner's "I don't want to design
  that right now" (2026-11-13, #620); it belongs to The Assistant's brief, and the lines on the
  image's size here stand either way.
- Manual checks AC-1 to AC-5 (a client reading the list again, Claude Code reaching Frame Job
  through the helper, the copied command, a person's import still asking during a call) are the
  owner's; no record says they were run.
