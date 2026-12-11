"""One take of a feature video (road map "feature-videos" FV0, spec §11 FV-22…FV-28): the
subject copy driven beat by beat while the assembly copy records it, the attempts, the clean-up
and the spend ledger line; and `--check`, the background check of a story's targets (FV-34).

Cut from Doctored's `scripts/demo-video/build.py` (`wait_for_idle`, `record_once`, `record`)
and changed for Frame Job: each attempt is its own launch of the subject on a cleared domain,
with its project built over MCP and saved, closed and reopened so the undo stack starts empty
(FV-26); the recorder is the assembly copy, recording the display with its system audio and a
separate cursor (FV-23); `record_screen` runs on a daemon thread joined only when the beats ended
without an exception, so a signal's clean-up never waits out the recording (stopping the
recorder instance ends it, and that attempt's movie is abandoned). What the subject is handed
lives under the take's shown folder (`take.demo_folder()`, spec §11 FV-59) and the lent keys,
the assembly copy and the recorder in a per-user temporary folder; `subject_paths` holds every
path inside the first, and a take that showed a system file panel is refused.
"""

import json
import math
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import cues
import spend
import take
import voice
import windows

import mcp  # noqa: E402  (on the path through take)
import proof_defaults  # noqa: E402

ATTEMPT_OVERHEAD = 150     # a launch's 60 s wait, record_screen's 75 s finish, the setup calls
# The FV0 record's measured assembly (designs/feature-videos.md): 15-18 s for the 35 s prototype,
# its export 7-12 s. A long video runs about three times as long; doubled for headroom.
ASSEMBLY_ALLOWANCE = 120
RECORD_FINISH = 75         # seconds record_screen may take past its span to write and land
FOOTAGE = take.VIDEOS / "footage"
FLAT = 16                  # a picture whose ymax - ymin is under this is flat (FV-23)


def recorded_seconds(beats):
    """The seconds `record_screen` is asked for: Doctored's estimate, at most 600."""
    return min(600, math.ceil(cues.WARMUP + sum(b["_estimate"] for b in beats) * 1.25 + 6))


def worst_case(beats, idle_limit, attempts):
    """The longest a take can run, printed before the lock (FV-25)."""
    return math.ceil(attempts * (idle_limit + recorded_seconds(beats) + ATTEMPT_OVERHEAD)
                     + ASSEMBLY_ALLOWANCE)


def wait_for_idle(seconds, limit, clock=None, now=time.monotonic, sleep=time.sleep, log=None):
    """Waits until the Mac has had `seconds` without keyboard or mouse input, for at most
    `limit` seconds, and past it ends the build in its sentence (FV-25)."""
    clock = clock or take.idle_seconds
    if clock() >= seconds:
        return
    (log or take.log)(f"waiting for {seconds:g} s without keyboard or mouse input (at most "
                      f"{limit:g} s)")
    deadline = now() + limit
    while clock() < seconds:
        if now() >= deadline:
            raise SystemExit(f"no {seconds:g} s without keyboard or mouse input in {limit:g} s; "
                             "nothing was recorded. Run it again when the Mac is free.")
        sleep(0.25)


# ---------------------------------------------------------------- the project

def make_media(story):
    """Every media file the story names (`media`, then `unimported`, FV-59), in footage/: one
    that is missing is made by the story's `make` entry, else the build stops naming it."""
    FOOTAGE.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in list(story.get("media", [])) + list(story.get("unimported", [])):
        path = FOOTAGE / name
        if not path.exists():
            maker = story.get("make", {}).get(name)
            if not callable(maker):
                raise SystemExit(f"{path} is missing and the story has no make entry for it "
                                 "(footage lives outside the repository, in "
                                 "$FJ_DEMO_VIDEOS/footage)")
            take.log(f"making {name} (the story's make)")
            maker(path)
        paths.append(path)
    return paths


def media_seconds(paths):
    return sum(voice.duration(str(p)) for p in paths)


def display_index(display_id, main, active):
    """`record_screen`'s `display` index for the display `display_id` names: 0 for the main one
    (the recorder lists it first), 1 for the other of two; with three or more the recorder's
    order past the main display cannot be known here, so it is refused before recording."""
    if display_id == main:
        return 0
    if len(active) == 2 and display_id in active:
        return 1
    raise RuntimeError(f"the window is on display {display_id}, which is not the main display "
                       f"({main}) of {len(active)} active ({active}); the recorder's index for it "
                       "cannot be told here. Move the take's window to the main display.")


def launch_arguments(story, secrets, spend_folder):
    """The subject's launch arguments (FV-26)."""
    return (["-RCDevDemoDriver", "YES", "-RCSecretFolder", str(secrets),
             "-RCSpendFolder", str(spend_folder)] + list(story.get("launch", [])))


def _clone(name, media):
    """A footage file cloned (an APFS clone, else a copy) into `media`; answers the clone."""
    clone = media / name
    clone.unlink(missing_ok=True)
    if subprocess.run(["cp", "-c", str(FOOTAGE / name), str(clone)],
                      capture_output=True).returncode != 0:
        shutil.copy2(FOOTAGE / name, clone)
    return clone


def build_project(client, story, folder, exports):
    """The story's project as FV-26 builds it: media cloned into the take's folder and imported
    in order, the `unimported` files cloned beside them for an open answered ahead (FV-59), the
    story's `setup`, then saved, closed and opened again, so the undo stack starts empty; the
    reopened project is refused when it holds media outside `folder`. Answers the `take` the
    story's setup was handed."""
    media = Path(folder) / "media"
    media.mkdir(parents=True, exist_ok=True)
    Path(exports).mkdir(parents=True, exist_ok=True)
    project = Path(folder) / f"{story['slug']}.framejob"
    shutil.rmtree(project, ignore_errors=True)
    client.call_with("new_project", {"path": str(project)})
    ids = {}
    for name in story.get("media", []):
        clone = _clone(name, media)
        ids[name] = client.call_with("import_media", {"project": str(project),
                                                      "path": str(clone)})["media"]
    for name in story.get("unimported", []):
        _clone(name, media)
    info = {"media": ids, "project": str(project), "exports": Path(exports),
            "folder": Path(folder), "media_folder": media}
    if callable(story.get("setup")):
        story["setup"](client, info)
    client.call_with("save_project", {"project": str(project)})
    client.call_with("close_project", {"project": str(project)})
    client.call_with("open_project", {"path": str(project)})
    state = client.call_with("get_project", {"project": str(project)})["project"]
    outside = outside_media(state, folder)
    if outside:
        raise RuntimeError(f"the project holds media outside the take's folder: "
                           f"{', '.join(outside)}")
    return info


def outside_media(project, folder):
    """Every `path` string anywhere under `project["media"]` (a media's, its original's, its
    cursor file's) not inside `folder` (FV-59)."""
    found = []

    def walk(value):
        if isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for key, nested in value.items():
                if key == "path" and isinstance(nested, str):
                    try:
                        take.shown(nested, folder)
                    except ValueError:
                        found.append(nested)
                else:
                    walk(nested)

    walk(project.get("media", []))
    return found


def subject_paths(story, shown, exe, secrets, spend_folder, attempt_folder):
    """Every path a take hands its subject (FV-59), each inside the take's `shown` folder
    (`take.shown`, ValueError naming one that is not): the copy's bundle, the spend ledger's
    folder, and the attempt's home, project, media and Exports; each story `launch` value
    starting with "/" is checked too. The lent keys' folder must be outside it."""
    keys, root = Path(secrets).resolve(), Path(shown).resolve()
    if keys == root or root in keys.parents:
        raise ValueError(f"the lent keys' folder is inside the shown folder: {secrets}")
    attempt = Path(attempt_folder)
    paths = {"bundle": Path(exe).parents[2], "spend": Path(spend_folder),
             "home": attempt / "home", "project": attempt / f"{story['slug']}.framejob",
             "media": attempt / "media", "exports": attempt / "Exports"}
    answered = {key: take.shown(path, shown) for key, path in paths.items()}
    for value in story.get("launch", []):
        if isinstance(value, str) and value.startswith("/"):
            take.shown(value, shown)
    return answered


def run_steps(client, project, steps, start=None, bound=300):
    """One `demo_run` polled to its end; answers the last `demo_status`."""
    arguments = {"project": str(project), "steps": steps}
    if start:
        arguments["start"] = start
    run = client.call_with("demo_run", arguments)["run"]
    deadline = time.monotonic() + bound
    while True:
        status = client.call_with("demo_status", {"run": run})
        if status["state"] != "running":
            return status
        if time.monotonic() > deadline:
            raise RuntimeError(f"run {run} still running after {bound} s")
        time.sleep(0.1)


# ---------------------------------------------------------------- one attempt

class _Recording:
    """`record_screen` on a daemon thread, over a second client on the recorder's socket
    (`tools/proof/mcp.py` has no asynchronous call). `result` is the answer or the error."""

    def __init__(self, socket, arguments):
        self.client = mcp.MCP(socket, timeout=arguments["seconds"] + RECORD_FINISH + 60)
        self.result = None
        self.thread = threading.Thread(target=self._run, args=(arguments,), daemon=True)
        self.thread.start()

    def _run(self, arguments):
        try:
            self.result = self.client.call_with("record_screen", arguments)
        except Exception as error:  # surfaced by the caller after a join
            self.result = error


def record_once(story, beats, work, shown, folder, exe, recorder, takes, secrets, spend_folder,
                live, idle, idle_limit):
    """One attempt (FV-26, FV-23): launches the subject, builds the project, waits for the idle
    Mac, prepares the window, records while each beat runs, and reads back the history and the
    Exports folder. `shown` is the take's shown folder and `folder` the attempt's inside it;
    every path the subject is handed comes from `subject_paths` (FV-59). Answers the attempt, or
    raises. `live["subject"]` holds the subject while it runs, so `record`'s clean-up stops it
    whatever happens here."""
    paths = subject_paths(story, shown, exe, secrets, spend_folder, folder)
    exports, home = paths["exports"], paths["home"]
    subject = take.Instance(exe, launch_arguments(story, secrets, paths["spend"]), home,
                            work / "subject.log", timeout=300)
    live["subject"] = subject
    try:
        client = subject.client
        info = build_project(client, story, folder, exports)
        project = info["project"]
        content = tuple(story.get("content", take.CONTENT))
        wait_for_idle(idle, idle_limit)
        window = take.prepare(client, project, content)
        covering = windows.floating_over(window["content"], {subject.pid, recorder.pid})
        if covering:
            raise RuntimeError("another app's floating window is over the recorded content: "
                               + ", ".join(f"{w['owner']} {w['bounds']}" for w in covering))
        time.sleep(0.6)
        seconds = recorded_seconds(beats)
        display = display_index(window["screen"].get("display_id"), *take.displays())
        take.log(f"recording {seconds} s of display {display}")
        resets, sampling = [], [True]
        screen = window["screen"]["frame"]

        def sample():  # input that can reach the take; a pointer elsewhere does not count
            start, previous = time.monotonic(), take.take_input_seconds(screen)
            while sampling[0]:
                time.sleep(0.1)
                now = take.take_input_seconds(screen)
                if now < previous - 0.05:
                    resets.append(round(time.monotonic() - start, 1))
                previous = now

        sampler = threading.Thread(target=sample, daemon=True)
        sampler.start()
        recording = _Recording(recorder.socket, {
            "project": str(takes), "display": display, "size": "best", "rate": 60,
            "cursor": "separate", "show_clicks": True, "system_audio": True,
            "seconds": seconds, "path": str(work / "takes")})
        marks, entries, failure, pointer = [], [], None, None
        offset = None  # the app's host clock minus this process's CLOCK_UPTIME_RAW

        def host_now():
            return time.clock_gettime(time.CLOCK_UPTIME_RAW) + offset

        clean = False
        try:
            time.sleep(cues.WARMUP)
            for beat in beats:
                start, cursor = None, 0
                for cue, lead, steps in cues.segments(beat, exports, info["media_folder"]):
                    if cue is not None:
                        at, cursor = voice.word_time(beat["_wav"], beat["say"], beat["_vo"], cue,
                                                     cursor)
                        delay = start + cues.VOICE_LEAD + at - lead - host_now()
                        if delay > 0:
                            time.sleep(delay)
                    status = run_steps(client, project, steps, start=pointer)
                    if offset is None:
                        offset = status["host_now"] - time.clock_gettime(time.CLOCK_UPTIME_RAW)
                    if start is None:
                        start = status["started"]
                    entries.extend(status.get("log", []))
                    pointer = status.get("pointer")
                    if status["state"] != "done":
                        failure = f"{beat['name']}: {status.get('failure')}"
                        take.log(f"run failed: {failure}")
                        break
                if failure:
                    break
                rest = cues.beat_end(start, beat["_floor"], host_now(), beat) - host_now()
                if rest > 0:
                    time.sleep(rest)
                ended = host_now()
                marks.append({"name": beat["name"], "start": start, "end": ended})
                take.log(f"beat {beat['name']!r}: {ended - start:.1f} s")
            clean = True
        finally:
            sampling[0] = False
            if clean:  # never on a signal or an error: stopping the recorder ends it
                recording.thread.join(seconds + RECORD_FINISH + 60)
        if recording.thread.is_alive():
            raise RuntimeError("record_screen did not answer after its span and finish")
        if isinstance(recording.result, Exception):
            raise recording.result
        result = recording.result
        project_state = client.call_with("get_project", {"project": project})["project"]
        clips = project_state.get("clips", [])
        duration = max((c["start"] + c["duration"] for c in clips), default=0) / 600_000
        written = sorted(({"name": p.name, "bytes": p.stat().st_size}
                          for p in exports.glob("*") if p.is_file()), key=lambda e: e["name"])
        names = take.history(client, project)
        return {"window": window, "recording": result, "marks": marks, "log": entries,
                "failure": failure, "resets": resets, "history": names, "seconds": seconds,
                "exports": written, "content": list(content),
                "project": {"clips": len(clips), "duration": round(duration, 3)}}
    finally:
        live["subject"] = None
        subject.stop()


# ---------------------------------------------------------------- the take

def record(story, beats, work, idle, idle_limit, attempts, media_seconds=0.0):
    """The take (FV-22…FV-28): both copies, the keys lent, up to `attempts` attempts, and one
    `finally` that stops the subject, withdraws the keys, stops the recorder, forgets both
    copies and writes the ledger line, each step in its own `try`. Answers the saved take
    (`take.json`). `media_seconds` is what the reserve priced AssemblyAI from when the story
    names no `cloud_seconds`, and the ledger line prices it the same way."""
    for name in ("subject.log", "recorder.log", "run-log-failed.json"):
        (work / name).unlink(missing_ok=True)
    # Two folders (FV-59): what the subject can show, under the one presentable root, and the
    # private rest (the lent keys, the assembly copy, the recorder), per user and reaped by the
    # system if a SIGKILL leaves it.
    shown = take.demo_folder()
    folder = Path(tempfile.mkdtemp(prefix="fj-take-"))
    before = proof_defaults.snapshot(take.OWNER_DOMAIN)
    secrets, spend_folder = folder / "secrets", shown / "spend"
    spend_folder.mkdir(mode=0o700)
    providers = list(story.get("cloud", [])) + (["anthropic"] if story.get("assistant") else [])
    live = {"subject": None}
    subject_copy = assembly_copy = recorder = result = None
    made, history_of_resets = {"attempts": 0}, []
    spent = {}
    try:
        subject_copy, subject_exe = take.demo_copy(shown / "subject", "subject")
        assembly_copy, assembly_exe = take.demo_copy(folder / "assembly", "assembly")
        take.lend_keys(secrets, providers)
        quiet = folder / "recorder"
        (quiet / "secrets").mkdir(parents=True)
        (quiet / "spend").mkdir()
        recorder = take.Instance(assembly_exe, ["-RCSecretFolder", str(quiet / "secrets"),
                                                "-RCSpendFolder", str(quiet / "spend")],
                                 quiet / "home", work / "recorder.log")
        takes = work / "takes.framejob"
        shutil.rmtree(takes, ignore_errors=True)
        (work / "takes").mkdir(parents=True, exist_ok=True)
        recorder.client.call_with("new_project", {"path": str(takes)})
        for attempt in range(1, attempts + 1):
            made["attempts"] = attempt
            attempt_folder = shown / f"attempt-{attempt}"
            attempt_folder.mkdir()
            result = record_once(story, beats, work, shown, attempt_folder, subject_exe, recorder,
                                 takes, secrets, spend_folder, live, idle, idle_limit)
            result["attempt"] = attempt
            history_of_resets.append(result["resets"])
            if not result["resets"]:
                break
            take.log(f"take {attempt}: input at {result['resets']} s into the take; taking it "
                     "again")
        if result["resets"]:
            raise RuntimeError(f"every take had input during it; the last at {result['resets']} s")
        panels = cues.system_panels(result["log"])
        if panels:
            with open(work / "run-log-failed.json", "w") as f:
                json.dump(result["log"], f)
            raise RuntimeError(system_panel_refusal(panels))
        if result["failure"]:
            with open(work / "run-log-failed.json", "w") as f:
                json.dump(result["log"], f)
            raise RuntimeError(f"the run failed: {result['failure']}")
        recording = result["recording"]
        segment = recording["segments"][0]
        if not segment.get("cursor_path"):
            raise RuntimeError(f"the recorder wrote no cursor file: {segment.get('cursor_problem')}")
        with open(segment["cursor_path"]) as f:
            geometry = json.load(f)
        prepared = result["window"]["screen"].get("display_id")
        if geometry.get("source") == "display" and geometry.get("display_id") not in (None, prepared):
            raise RuntimeError(f"recorded display {geometry['display_id']}, but the window is on "
                               f"display {prepared}")
        ended = recording["duration"] / 600_000 + geometry["anchor_host_us"] / 1e6
        if result["marks"][-1]["end"] > ended:
            raise RuntimeError("the recording ended before the last beat; its length is guessed "
                               "from the steps (cues.step_seconds)")
        cropped = cues.crop(geometry, result["window"]["content"])
        first = result["marks"][0]
        middle = (first["start"] + first["end"]) / 2 - geometry["anchor_host_us"] / 1e6
        picture = take.flat_picture(recording["path"], (cropped["left"], cropped["top"],
                                                        cropped["width"], cropped["height"]),
                                    middle)
        keep_exports(attempt_folder / "Exports", work)
    finally:
        def stop_subject():
            if live["subject"] is not None:
                live["subject"].stop()

        def withdraw():
            take.withdraw_keys(secrets)

        def stop_recorder():
            if recorder is not None:
                recorder.stop()

        def forget_copies():
            try:
                take.forget_demo_copy(subject_copy)
            finally:
                take.forget_demo_copy(assembly_copy)

        def ledger():
            entry = spend.take_line(story, made["attempts"], media_seconds,
                                    spend.anthropic(spend_folder / "spend.jsonl"))
            spend.record(entry)
            spent.update(entry)
            take.log(f"spend: ${entry['dollars']:.2f} this take (AssemblyAI "
                     f"${entry['assemblyai']['dollars']:.2f}, Anthropic "
                     f"${entry['anthropic']['dollars']:.2f})")

        def remove_folder():
            try:
                shutil.rmtree(folder, ignore_errors=True)
            finally:
                shutil.rmtree(shown, ignore_errors=True)

        for step in (stop_subject, withdraw, stop_recorder, forget_copies, ledger, remove_folder):
            try:
                step()
            except Exception as error:  # noqa: BLE001 - one failing step skips none of the rest
                take.log(f"clean-up: {step.__name__} failed: {type(error).__name__}: {error}")
    after = proof_defaults.snapshot(take.OWNER_DOMAIN)
    segment = result["recording"]["segments"][0]
    saved = {"movie": result["recording"]["path"], "cursor_base": segment.get("cursor_path"),
             "cursor_problem": segment.get("cursor_problem"), "window": result["window"],
             "marks": result["marks"], "history": result["history"], "attempt": result["attempt"],
             "recorded_seconds": result["seconds"],
             "audio_tracks": result["recording"].get("audio_tracks"),
             "project": result["project"], "exports": result["exports"],
             "owner_prefs_changed": proof_defaults.moved(before, after),
             "launch": list(story.get("launch", [])), "content": result["content"],
             "picture": picture, "input_resets": history_of_resets,
             "spend": {"assemblyai": spent.get("assemblyai"), "anthropic": spent.get("anthropic"),
                       "dollars": spent.get("dollars")}}
    with open(work / "run-log.json", "w") as f:
        json.dump(result["log"], f)
    with open(work / "take.json", "w") as f:
        json.dump(saved, f, indent=1)
    return saved


def system_panel_refusal(panels):
    """The sentence a take that showed a system file panel is refused in (FV-59), naming the
    first."""
    first = panels[0]
    return (f"the take showed a system file panel ({first['controller']} {first['title']}): "
            "answer it ahead with a panel step; nothing was assembled")


def keep_exports(exports, work, copy=shutil.copytree):
    """The attempt's Exports folder copied to `work/exports`, replacing an older one, so a beat's
    `show` can place a file the take wrote (spec §11 FV-37): the take's own folder is removed
    when the take ends. The copy is made beside it, in `work/exports.new` (a leftover one
    removed first), and swapped in only once whole; a failed copy removes `exports.new`, leaves
    `work/exports` as it was and raises, so `take.json` never names files that are gone
    (FV-42). Answers the copy."""
    kept = Path(work) / "exports"
    fresh = Path(work) / "exports.new"
    shutil.rmtree(fresh, ignore_errors=True)
    try:
        if Path(exports).is_dir():
            copy(exports, fresh)
        else:
            fresh.mkdir(parents=True)
    except BaseException:
        shutil.rmtree(fresh, ignore_errors=True)
        raise
    shutil.rmtree(kept, ignore_errors=True)
    fresh.rename(kept)
    return kept


def flat(picture):
    """Whether a `take.flat_picture` answer is a flat (black or blank) capture."""
    return picture is None or picture["ymax"] - picture["ymin"] < FLAT


# ---------------------------------------------------------------- --check

def check(story, beats, work):
    """The background check (FV-34, DV-22): a tagged copy, never prepared, on the story's project
    built as FV-26; every beat's driver steps with a bogus last step must be refused naming that
    step, and every distinct target not on a `late` step is one `wait {until, timeout: 1}`.
    Prints a line per target; answers the exit status (1 on a parse refusal elsewhere or an
    unresolved target)."""
    folder = Path(tempfile.mkdtemp(prefix="fj-check-"))
    copy = instance = None
    problems = []
    try:
        make_media(story)
        copy, exe = take.demo_copy(folder / "subject", "subject", tag=f"check-{os.getpid()}")
        (folder / "secrets").mkdir(mode=0o700)
        (folder / "spend").mkdir(mode=0o700)
        instance = take.Instance(exe, launch_arguments(story, folder / "secrets",
                                                       folder / "spend"),
                                 folder / "home", work / "check.log", timeout=120)
        exports = folder / "Exports"
        info = build_project(instance.client, story, folder, exports)
        project = info["project"]
        for beat in beats:
            steps = cues.driver_steps(beat, exports, info["media_folder"]) + [{"action": "bogus"}]
            wanted = f"Step {len(steps) - 1}: bogus is not an action"
            try:
                answer = instance.client.call_with("demo_run", {"project": project,
                                                                "steps": steps})
                problems.append(f"beat {beat['name']!r}: the run started ({answer.get('run')})")
            except mcp.ToolError as error:
                if wanted in str(error):
                    print(f"  ok   parsed: beat {beat['name']!r}, {len(steps) - 1} steps",
                          flush=True)
                else:
                    problems.append(f"beat {beat['name']!r}: {error}")
                    print(f"  FAIL parsed: beat {beat['name']!r}: {error}", flush=True)
        for target in cues.targets(beats):
            status = run_steps(instance.client, project, [
                {"action": "wait", "until": target, "timeout": 1, "settle": 0}], bound=30)
            hit = next((e.get("hit") for e in status.get("log", []) if e.get("kind") == "step"),
                       None)
            done = status["state"] == "done"
            if not done:
                problems.append(f"{json.dumps(target)}: {status.get('failure')}")
            print(f"  {'ok  ' if done else 'FAIL'} {json.dumps(target)}: "
                  + (hit or status.get("failure") or status["state"]), flush=True)
    finally:
        try:
            if instance is not None:
                instance.stop()
        finally:
            take.forget_demo_copy(copy)
            shutil.rmtree(folder, ignore_errors=True)
    for problem in problems:
        print(f"check: {problem}", flush=True)
    late = sum(1 for b in beats for s in b["steps"] if s.get("late"))
    print(f"check: {len(cues.targets(beats))} targets, {len(beats)} beats parsed, {late} late "
          f"steps not resolved; {len(problems)} problems", flush=True)
    return 1 if problems else 0
