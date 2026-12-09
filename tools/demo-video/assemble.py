"""The cut of a feature video, assembled in the assembly copy (road map "feature-videos" FV0,
spec §11 FV-29…FV-31): the title, the explainer on its backdrop, the recording cropped to the
window's content with the pointer, clicks and zooms drawn from the run's log, the listen beats'
own sound, chips, the narration ducking the bed, the caption bar, the outro; then the export
(HEVC 10-bit at the sheet's Maximum, −14 LUFS), each listen tone measured in it, the stills and
the sidecars.

Cut from Doctored's `scripts/demo-video/build.py` (`assemble`) and changed for Frame Job: the
assembler is a renamed copy of the tree's Release app launched for this assembly alone, the
graphics are the `fj-*` modules, captions are `fj-caption` clips on a `Captions` track under
`Cards`, a listen beat's span is copied onto a `Take audio` track and every screen piece muted
(FV-30), and the sidecar is `<slug>.meta.json`.
"""

import json
import shutil
import tempfile
import time
from pathlib import Path

import cues
import fjcursor
import music
import take
import voice

HERE = Path(__file__).resolve().parent
GRAPHICS = HERE / "graphics"
TICKS = 600_000  # Frame Job's time unit: ticks per second
CHIP = {"x": 96, "y": 190, "align": "left"}  # 1080-line units: over the canvas, top left
TONE_MARGIN_DB = 6.0
LISTEN_FADE = 0.15
EXPORT_BOUND = 1800


def ticks(seconds):
    return int(round(seconds * TICKS))


def new_id(result, key):
    return result[key][0]


def tone_measure(movie, span, seconds):
    """A listen beat's tone in the exported movie (FV-30): the band level inside its span, less
    0.5 s at each end, against the louder of the spans before and after it."""
    hz = span["hz"]
    inside = take.band_db(movie, hz, span["from"] + 0.5, span["to"] - 0.5)
    outside = [v for v in (take.band_db(movie, hz, 0.0, span["from"] - 0.5),
                           take.band_db(movie, hz, span["to"] + 0.5, seconds)) if v is not None]
    return {"hz": hz, "inside_db": inside, "outside_db": max(outside) if outside else None}


def assemble(story, beats, saved, work, out):
    """Builds the cut from a saved take and exports it. Answers the report's assembly keys."""
    slug = story["slug"]
    chip_base = dict(CHIP, **story.get("chip_at", {}))
    intro, explain = story["_intro_len"], story["_explain_len"]
    marks = saved["marks"]
    with open(work / "run-log.json") as f:
        run_log = json.load(f)
    with open(saved["cursor_base"]) as f:
        geometry = json.load(f)
    anchor = geometry["anchor_host_us"] / 1e6
    first = marks[0]["start"]
    app_at = intro + explain  # where the first app beat lands on the timeline
    cuts = cues.wait_cuts(beats, marks, run_log)

    def on_timeline(host):
        return cues.on_timeline(host, cuts, app_at, first)

    app_end = on_timeline(marks[-1]["end"])
    outro_at = app_end - cues.CARD_OVERLAP
    total = outro_at + story["_outro_len"]
    spans = cues.listen_spans(beats, marks, on_timeline)
    warnings = []

    folder = Path(tempfile.mkdtemp(prefix="fj-assembly-"))
    copy = instance = None
    log_path = work / "assembler.log"
    log_path.unlink(missing_ok=True)
    try:
        copy, exe = take.demo_copy(folder / "assembly", "assembly")
        (folder / "secrets").mkdir(mode=0o700)
        (folder / "spend").mkdir(mode=0o700)
        instance = take.Instance(exe, ["-RCSecretFolder", str(folder / "secrets"),
                                       "-RCSpendFolder", str(folder / "spend")],
                                 folder / "home", log_path)
        client = instance.client
        package = work / f"{slug}.framejob"
        shutil.rmtree(package, ignore_errors=True)
        client.call_with("new_project", {"path": str(package)})

        def call(tool, **arguments):
            return client.call_with(tool, {"project": str(package), **arguments})

        for source in sorted(GRAPHICS.glob("fj-*.js")):
            written = call("write_graphic", name=source.stem, source=source.read_text())
            if not written.get("ok"):
                raise RuntimeError(f"{source.name}: {written.get('diagnostics')}")
            for diagnostic in written.get("diagnostics") or []:
                warnings.append(("graphic-warning", f"{source.name}: {diagnostic}"))

        project = call("get_project")["project"]
        screen = project["tracks"][0]["id"]
        call("set_track", track=screen, name="Screen")

        def track(name, index=None):
            arguments = {"name": name} if index is None else {"name": name, "index": index}
            return new_id(call("add_track", **arguments), "new_tracks")

        backdrop, overlays, chips = track("Backdrop"), track("Overlays"), track("Chips")
        captions_track, cards = track("Captions"), track("Cards")
        take_audio = track("Take audio", 0)
        voices, bed = track("Voice", 0), track("Music", 0)

        def graphic(on, name, at, seconds, props, fade_out=None):
            clip = new_id(call("add_graphic_clip", track=on, name=name, at=ticks(at),
                               duration=ticks(at + seconds) - ticks(at), props=props),
                          "new_clips")
            if fade_out:
                call("set_video", clips=[clip], patch={
                    "motion": {"out": {"kind": "fade", "duration": ticks(fade_out)}}})
            return clip

        def sound(on, path, at):
            media = call("import_media", path=str(path))["media"]
            return new_id(call("add_clip", track=on, media=media, at=ticks(at)), "new_clips")

        # The recording, with the pointer drawn from the run's log instead of the real one.
        made = str(Path(saved["cursor_base"]).with_suffix(".demo.fjcursor"))
        landed = fjcursor.from_run(saved["cursor_base"], run_log, made)
        media = call("import_media", path=saved["movie"])["media"]
        call("set_media_cursor", media=media, cursor={"path": made, "in_picture": False})
        clip_at = app_at - (first - anchor)
        if clip_at < 0:
            raise RuntimeError(f"the first beat is {first - anchor:.1f} s into the recording, "
                               f"later than the {app_at:.1f} s of cards before it")
        clip = new_id(call("add_clip", track=screen, media=media, at=ticks(clip_at)),
                      "new_clips")
        removed = sum(b - a for a, b, _, _ in cuts)
        call("trim_start", clip=clip, to=ticks(app_at - cues.CARD_OVERLAP))
        call("trim_end", clip=clip, to=ticks(outro_at + removed + cues.CARD_OVERLAP + 0.3))
        shown = cues.crop(geometry, saved["window"]["content"])
        call("set_video", clips=[clip], patch=dict(shown["patch"], cursor={
            "style": "arrow", "clicks": "ripple", "smoothing": 0.3}))
        # A cut wait comes out of the recording before anything else is placed, so nothing but
        # the screen clip moves; every later placement reads the cut timeline (on_timeline).
        if cuts:
            uncut = [[ticks(app_at + a - first), ticks(app_at + b - first)] for a, b, _, _ in cuts]
            call("ripple_delete_ranges", ranges=uncut)

        def screen_pieces():
            return [c for c in call("get_project")["project"].get("clips", [])
                    if c.get("track") == screen]

        pieces = screen_pieces() or [{"id": clip}]
        # A listen beat's own sound (FV-30): its span copied onto Take audio, which ducks every
        # other clip, then every screen piece muted.
        for span in spans:
            a, b = ticks(span["from"]), ticks(span["to"])
            holder = next((p for p in pieces if p["start"] <= a and p["start"] + p["duration"] >= b),
                          None)
            if holder is None:
                raise RuntimeError(f"listen beat {span['beat']!r}: no screen piece holds "
                                   f"{span['from']:.2f}-{span['to']:.2f} s")
            before = {c["id"] for c in call("get_project")["project"].get("clips", [])}
            call("copy_pieces", clip=holder["id"], track=take_audio, ranges=[[a, b]],
                 video=False, audio=True)
            copied = [c["id"] for c in call("get_project")["project"].get("clips", [])
                      if c["id"] not in before]
            call("set_audio", clips=copied, patch={
                "duck": {"level": 0.1, "attack": ticks(0.25), "release": ticks(0.6)},
                "fade_in": ticks(LISTEN_FADE), "fade_out": ticks(LISTEN_FADE)})
        call("set_audio", clips=[p["id"] for p in pieces], patch={"muted": True})
        piece_ids = [p["id"] for p in pieces]

        # Zooms planned from the clicks, only over the beats that want them.
        ranges = []
        for beat, mark in zip(beats, marks):
            if beat.get("zoom", True):
                start, end = on_timeline(mark["start"]), on_timeline(mark["end"])
                if ranges and start - ranges[-1][1] < 0.05:
                    ranges[-1][1] = end
                else:
                    ranges.append([start, end])
        zooms = {"visits": 0, "added": 0, "focus": 0}
        for start, end in ranges:
            planned = call("auto_zoom", clips=piece_ids, stay=1.2,
                           **{"from": ticks(start), "to": ticks(end)})
            for key in ("visits", "added"):
                zooms[key] += planned.get(key) or 0
        # A beat's `focus` zooms on its drags (or its moves' rests, or its presses), holds and
        # zooms back out.
        clip_start = app_at - cues.CARD_OVERLAP  # trim_start above: clip time 0
        middle = (shown["left"] + shown["width"] / 2, shown["top"] + shown["height"] / 2)
        focus_out = {}
        for index, (beat, mark) in enumerate(zip(beats, marks)):
            focus = beat.get("focus")
            if not focus:
                continue
            end = marks[index + focus.get("beats", 1) - 1]["end"]
            on_moves, presses = focus.get("on") == "moves", focus.get("on") == "presses"
            points = [((x - shown["sx"]) * shown["ppp"], (y - shown["sy"]) * shown["ppp"])
                      for x, y in cues.focus_points(run_log, mark["start"], end, on_moves, presses)]
            if not points:
                raise RuntimeError(f"beat {beat['name']!r} has a focus but nothing to center on")
            xs, ys = [p[0] for p in points], [p[1] for p in points]
            width, height = shown["width"] / focus["scale"], shown["height"] / focus["scale"]
            reach_x, reach_y = (shown["width"] - width) / 2, (shown["height"] - height) / 2
            region = {"x": max(-reach_x, min(reach_x, (min(xs) + max(xs)) / 2 - middle[0])),
                      "y": max(-reach_y, min(reach_y, (min(ys) + max(ys)) / 2 - middle[1])),
                      "width": width, "height": height}
            ease = 0.7
            call("add_zoom_action", clip=clip, region=region, duration=ticks(ease),
                 at=ticks(on_timeline(mark["start"]) + 0.2 - clip_start))
            call("add_zoom_action", clip=clip, region=None, duration=ticks(ease),
                 at=ticks(on_timeline(end) - ease - clip_start))
            focus_out[index + focus.get("beats", 1) - 1] = on_timeline(end) - ease
            zooms["focus"] += 1

        # Cards and the explainer.
        graphic(cards, "fj-title", 0, intro, story["title"])
        graphic(cards, "fj-outro", outro_at, story["_outro_len"],
                {"next": story["outro"].get("next", "")})
        if story["explain"]:
            graphic(backdrop, "fj-backdrop", intro - cues.CARD_OVERLAP,
                    explain + cues.CARD_OVERLAP * 2, {}, fade_out=cues.CARD_OVERLAP)
        for beat in story["explain"]:
            for overlay in beat.get("overlays", []):
                start = overlay.get("at", 0)
                seconds = overlay.get("duration", beat["_len"] - start)
                props = dict(overlay["props"])
                if overlay.get("mark_words"):
                    props["marks"] = cues.mark_fractions(beat, overlay["mark_words"], start,
                                                         seconds)
                graphic(overlays, overlay["name"], intro + beat["_start"] + start, seconds, props)

        # Chips: the beat's own, one for every menu the take chose, a key's, a panel's and any
        # other step's `chip`, and a cut wait's. Each chip ends before the next begins.
        planned = []
        for beat, mark in zip(beats, marks):
            if beat.get("chip"):
                label, text = beat["chip"]
                planned.append((on_timeline(mark["start"]) + 0.15,
                                mark["end"] - mark["start"] - 0.4,
                                dict(chip_base, label=label, text=text)))
            inside = [e for e in run_log if mark["start"] <= e["t"] <= mark["end"]]
            menu_steps = [s for s in beat["steps"] if s.get("action") == "menu"]
            for entry, step in zip([e for e in inside if e["kind"] == "menu"], menu_steps):
                props = dict(chip_base, label="MENU", text=" ▸ ".join(entry["path"]))
                props.update(step.get("chip", {}))
                planned.append((on_timeline(entry["t"]) - 0.1, 3.0, props))
            for kind, action in (("key", "key"), ("panel", "panel")):
                chosen = [s for s in beat["steps"] if s.get("action") == action]
                for entry, step in zip([e for e in inside if e["kind"] == kind], chosen):
                    if step.get("chip"):
                        props = dict(chip_base, label="KEY")
                        props.update(step["chip"])
                        planned.append((on_timeline(entry["t"]) - 0.1, 2.6, props))
            for action in sorted({s.get("action") for s in beat["steps"] if s.get("chip")}
                                 - {"menu", "key", "panel", "wait", None}):
                chosen = [s for s in beat["steps"] if s.get("action") == action]
                begun = [e for e in inside if e["kind"] == "step" and e.get("action") == action]
                for entry, step in zip(begun, chosen):
                    if not step.get("chip"):
                        continue
                    press = next((e["t"] for e in run_log if e["kind"] == "down"
                                  and entry["t"] <= e["t"] <= mark["end"]), entry["t"])
                    props = dict(chip_base, label=action.upper())
                    props.update(step["chip"])
                    planned.append((on_timeline(press) - 0.1, 2.6, props))
        for a, b, waited, step in cuts:
            label, text = step["cut"].get("chip", ("WAIT", "{seconds:.0f} s shortened"))
            planned.append((on_timeline(a) - 0.8, 2.6,
                            dict(chip_base, label=label, text=text.format(seconds=waited))))
        planned.sort(key=lambda chip: chip[0])
        for i, (at, seconds, props) in enumerate(planned):
            if i + 1 < len(planned):
                seconds = max(0.5, min(seconds, planned[i + 1][0] - at - 0.15))
            graphic(chips, "fj-chip", at, seconds, props)

        # Sound: narration ducks the bed; a listen beat has no voice clip and no caption.
        lines = [(0.0, story["intro"], story["_intro_wav"], voice.duration(story["_intro_wav"]))]
        spoken = [sound(voices, story["_intro_wav"], cues.VOICE_LEAD)]
        for beat in story["explain"]:
            spoken.append(sound(voices, beat["_wav"], intro + beat["_start"] + cues.VOICE_LEAD))
            lines.append((intro + beat["_start"], beat["say"], beat["_wav"], beat["_vo"]))
        caption_beats = []
        for beat, mark in zip(beats, marks):
            if beat.get("listen"):
                continue
            at = on_timeline(mark["start"])
            spoken.append(sound(voices, beat["_wav"], at + cues.VOICE_LEAD))
            lines.append((at, beat["say"], beat["_wav"], beat["_vo"]))
            caption_beats.append((at, on_timeline(mark["end"]), beat.get("caption")))
        outro_voice = outro_at + cues.CARD_OVERLAP
        spoken.append(sound(voices, story["_outro_wav"], outro_voice + cues.VOICE_LEAD))
        lines.append((outro_voice, story["outro"]["say"], story["_outro_wav"],
                      voice.duration(story["_outro_wav"])))
        call("set_audio", clips=spoken,
             patch={"duck": {"level": 0.35, "attack": ticks(0.25), "release": ticks(0.6)}})
        bed_path = story.get("music") or music.bed(str(work / "bed.wav"), total + 1)
        bed_clip = sound(bed, bed_path, 0)
        call("trim_end", clip=bed_clip, to=ticks(total))
        call("set_audio", clips=[bed_clip], patch={
            "volume": story.get("music_volume", 1.5), "fade_in": ticks(1.0),
            "fade_out": ticks(2.5)})
        caption_cues = cues.caption_cues(lines)
        srt = cues.srt(caption_cues, out / f"{slug}.srt")
        if story.get("captions"):
            for a, b, text in caption_cues:
                props = {"text": text}
                for start, end, where in caption_beats:
                    if where and start <= a < end:
                        props.update({k: where[k] for k in ("x", "y", "width") if k in where})
                graphic(captions_track, "fj-caption", a, b - a, props)
        call("save_project")

        stills = out / "stills"
        shutil.rmtree(stills, ignore_errors=True)
        stills.mkdir()
        checks = [("title", min(2.5, intro - 0.3)), ("outro", outro_at + 2.5)]
        for i, beat in enumerate(story["explain"], 1):
            checks.append((f"explain{i}", intro + beat["_start"] + beat["_len"] * 0.8))
        with open(package / "project.json") as f:
            clips = json.load(f).get("clips", [])
        moves = sorted((clip_start + a["start"] / TICKS,
                        clip_start + (a["start"] + a["duration"]) / TICKS)
                       for c in clips if c.get("id") == clip for a in c.get("actions") or [])

        def settled(at, late):
            for a, b in (reversed(moves) if late else moves):
                if a - 0.05 <= at <= b + 0.05:
                    at = a - 0.1 if late else b + 0.1
            return min(at, outro_at - 0.1)

        for i, mark in enumerate(marks, 1):
            begun, ended = on_timeline(mark["start"]), on_timeline(mark["end"])
            for share, suffix in ((0.5, "a"), (0.95, "b")):
                at = begun + (ended - begun) * share
                if suffix == "b":
                    if i - 1 in focus_out:
                        at = min(at, focus_out[i - 1] - 0.15)
                    if i == len(marks):
                        at = min(at, outro_at - 0.15)
                checks.append((f"beat{i:02d}{suffix}", settled(at, suffix == "b")))
        for name, at in checks:
            call("render_frame", t=ticks(at), path=str(stills / f"{name}.png"), max_width=1920)
        shutil.copy(stills / "title.png", out / f"{slug}.thumbnail.png")

        movie = out / f"{slug}.mp4"
        movie.unlink(missing_ok=True)
        job = call("export", path=str(movie), loudness_lufs=-14, **take.export_settings())
        began = time.monotonic()
        while True:
            state = client.call_with("export_status", {"export_id": job["export_id"]})
            if state.get("status") in ("done", "failed", "cancelled"):
                break
            if time.monotonic() - began > EXPORT_BOUND:
                raise RuntimeError(f"the export is still {state.get('status')} after "
                                   f"{EXPORT_BOUND} s")
            time.sleep(0.5)
        export_seconds = round(time.monotonic() - began, 1)
        if state.get("status") != "done":
            raise RuntimeError(f"the export {state.get('status')}: {state.get('reason')}")
        for warning in state.get("warnings") or []:
            warnings.append(("export-warning", str(warning)))
        call("save_project")
    finally:
        try:
            if instance is not None:
                instance.stop()
        finally:
            take.forget_demo_copy(copy)
            shutil.rmtree(folder, ignore_errors=True)

    listens = []
    for span in spans:
        row = {"beat": span["beat"], "from": span["from"], "to": span["to"]}
        if span["hz"] is not None:
            row["tone"] = tone_measure(movie, span, total)
        listens.append(row)

    chapters = [{"at": 0, "name": "Intro"}]
    chapters += [{"at": round(intro + b["_start"]), "name": b["name"]} for b in story["explain"]]
    chapters += [{"at": round(on_timeline(m["start"])), "name": m["name"]} for m in marks]
    about = story["about"]
    with open(out / f"{slug}.meta.json", "w") as f:
        json.dump({
            "title": about["title"],
            "description": about["description"] + "\n\n" + "\n".join(
                "%d:%02d %s" % (c["at"] // 60, c["at"] % 60, c["name"]) for c in chapters),
            "tags": about["tags"], "chapters": chapters, "seconds": round(total, 2),
            "captions": srt.name, "thumbnail": f"{slug}.thumbnail.png",
            "format": story["format"],
        }, f, indent=1)
    return {"movie": str(movie), "export": state, "export_seconds": export_seconds,
            "seconds": round(total, 2), "cursor": landed, "zooms": zooms, "chips": len(planned),
            "cuts": [{"waited": round(w, 2), "removed": round(b - a, 2)} for a, b, w, _ in cuts],
            "listens": listens, "warnings": warnings,
            "stills": sorted(str(p) for p in stills.glob("*.png"))}
