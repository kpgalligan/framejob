"""The take's machinery (road map "feature-videos" FV0, spec §11 FV-22…FV-27): the screen lock,
the idle and input clocks, the signal handlers, the renamed copies of the Release app, an
instance's launch and stop, key lending, `prepare`, the Screen Recording grant, the flat-picture
and band-level measures, and the undo walk that reads a take's history.

Ported from Doctored's `scripts/demo-video/take.py` (its ADR `designs/demo-video-driver.md`,
DV-1…DV-25). What Frame Job's shape changes:

- **Two copies** (FV-22): a take's subject is `com.kgalligan.FrameJob.demo-video` and the
  instance that records it and assembles the cut is `com.kgalligan.FrameJob.demo-assembly`,
  each a clone of the tree's Release app under its own identifier, signed ad hoc, its domain
  cleared before every launch and deleted after it, so nothing reaches the owner's
  `com.kgalligan.FrameJob`. A background check passes a `tag` and gets
  `…demo-video.<tag>`, a domain of its own.
- **One launcher** (FV-26): `Instance` goes through `tools/proof/mcp.py`'s `launch`, whose
  defaults guard records each copy's domain at the launch and compares it at `remove_scratch`;
  `Instance.stop` terminates the app, clears the domain, then removes the socket, so the
  compare finds nothing.
- **Keys lent as copies** (FV-27): `lend_keys` copies the owner's `assemblyai-key` or
  `anthropic-key`, file to file, into the take's `-RCSecretFolder`; nothing is printed, and
  nothing is written under the owner's folder.
- **Stopped by a signal** (FV-25): `on_signals` turns the first SIGTERM or SIGHUP into a
  `SystemExit` in the main thread, so every `finally` runs; SIGKILL runs none of it.
- **What a take can show** (FV-59): `demo_folder` empties `DEMO_ROOT`, the same path on every
  Mac and naming no account, for the subject copy, the ledger and each attempt's home, media,
  Exports and project; `shown` holds every path handed to the subject inside it, and
  `private_reason` refuses a root under a home folder, the temporary folder or the system's.
"""

import contextlib
import ctypes
import fcntl
import os
import plistlib
import pwd
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROOF = REPO / "tools" / "proof"
if str(PROOF) not in sys.path:
    sys.path.insert(0, str(PROOF))
if str(PROOF / "graphics_spike") not in sys.path:
    sys.path.insert(0, str(PROOF / "graphics_spike"))

import mcp  # noqa: E402
import proof_app  # noqa: E402
import proof_defaults  # noqa: E402

REAL_HOME = Path(pwd.getpwuid(os.getuid()).pw_dir)
# Footage, voices and takes live outside the repository. The screen lock guards the SCREEN, one
# per Mac, shared with Doctored's pipeline (FV-24), so it stays in Doctored's folder whatever
# $FJ_DEMO_VIDEOS says.
VIDEOS = Path(os.environ.get("FJ_DEMO_VIDEOS", "~/devel/framejob-videos")).expanduser()
TAKE_LOCK = Path("~/devel/doctored-videos/.take.lock").expanduser()
LOCK_HELD = "FJ_SCREEN_LOCK_HELD"

SUBJECT_ID = "com.kgalligan.FrameJob.demo-video"
ASSEMBLY_ID = "com.kgalligan.FrameJob.demo-assembly"
OWNER_DOMAIN = "com.kgalligan.FrameJob"
OWNER_SUPPORT = REAL_HOME / "Library" / "Application Support" / "Frame Job"
CONTENT = (1280, 720)  # the recorded content, 16:9, in points
RELEASE_APP = REPO / "build" / "Build" / "Products" / "Release" / "Frame Job.app"
LSREGISTER = mcp.LSREGISTER
# Taken out of every launch's environment (FV-27): a take reads no key but a lent one and
# reaches no stand-in server.
SCRUBBED = ("RC_ASSEMBLYAI_KEY", "ANTHROPIC_API_KEY", "RC_ASSISTANT_BASE_URL")
KEY_FILES = {"assemblyai": "assemblyai-key", "anthropic": "anthropic-key"}
TAG = re.compile(r"[A-Za-z0-9-]{1,40}")
# The one folder a take's subject is handed paths in (FV-59): what the take can show, the same
# path on every Mac. The lent keys never go here.
DEMO_ROOT = Path("/Users/Shared/Frame Job Demo")
SYSTEM_PREFIXES = ("/private", "/var", "/tmp")


def log(*parts):
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


# ---------------------------------------------------------------- the screen lock

@contextlib.contextmanager
def take_lock(waiting="another take or a build holds the screen; waiting for it to end"):
    """One take at a time on this Mac, and no build during one (FV-24): an exclusive `flock` on
    Doctored's lock file, waited for. A no-op under `screen_lock.py`, which already holds it and
    says so in `FJ_SCREEN_LOCK_HELD`."""
    if os.environ.get(LOCK_HELD):
        yield
        return
    TAKE_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(TAKE_LOCK, "w") as held:
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log(waiting)
            fcntl.flock(held, fcntl.LOCK_EX)
        yield


# ---------------------------------------------------------------- signals

def on_signals():
    """SIGTERM and SIGHUP end the process through its clean-up (FV-25): the first of either sets
    both to ignored, so a second cannot cut the clean-up short, and raises
    `SystemExit(128 + signum)` in the main thread, where Python runs signal handlers, so every
    `finally` and `atexit` handler runs and the exit status is the shell's for that signal."""

    def handler(signum, frame):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, handler)
    signal.signal(signal.SIGHUP, handler)


# ---------------------------------------------------------------- the idle and input clocks

_CG = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
_CG.CGEventSourceSecondsSinceLastEventType.restype = ctypes.c_double
_CG.CGEventSourceSecondsSinceLastEventType.argtypes = [ctypes.c_int32, ctypes.c_uint32]
_CG.CGPreflightScreenCaptureAccess.restype = ctypes.c_bool
_CG.CGPreflightScreenCaptureAccess.argtypes = []
_CF = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
_CF.CFRelease.argtypes = [ctypes.c_void_p]


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


_CG.CGEventCreate.restype = ctypes.c_void_p
_CG.CGEventCreate.argtypes = [ctypes.c_void_p]
_CG.CGEventGetLocation.restype = _Point
_CG.CGEventGetLocation.argtypes = [ctypes.c_void_p]

# CGEventType numbers that reach the front app wherever the pointer is: every button's press,
# release and drag, keys, modifier changes and scrolls. A bare move (5) is judged by place.
_REACHING = (1, 2, 3, 4, 6, 7, 10, 11, 12, 22, 25, 26, 27)
_MOVED = 5


def idle_seconds():
    """Seconds since the last HARDWARE input (the HID state, which a run's own events, posted
    inside Frame Job, never reach)."""
    return _CG.CGEventSourceSecondsSinceLastEventType(1, 0xFFFFFFFF)


def pointer():
    """The real pointer's global point: top-left origin, y down, as the run logs its own."""
    event = _CG.CGEventCreate(None)
    try:
        point = _CG.CGEventGetLocation(event)
    finally:
        _CF.CFRelease(event)
    return point.x, point.y


def take_input_seconds(screen):
    """Seconds since the last hardware input that can spoil a take recorded on `screen` (its
    global frame, [x, y, w, h], as `demo_prepare`'s `screen.frame` gives it): any key, press,
    release, drag or scroll, and a bare pointer move while the pointer is on that screen. A move
    elsewhere is not in the movie (the take records `cursor: separate`) and reaches no window of
    the take's (DV-21)."""
    seconds = min(_CG.CGEventSourceSecondsSinceLastEventType(1, t) for t in _REACHING)
    x, y = pointer()
    left, top, width, height = screen
    if left <= x < left + width and top <= y < top + height:
        seconds = min(seconds, _CG.CGEventSourceSecondsSinceLastEventType(1, _MOVED))
    return seconds


def screen_recording_granted():
    """Whether this process holds the Screen Recording grant (`CGPreflightScreenCaptureAccess`),
    which the recorder copy, launched from it, records under (FV-23)."""
    return bool(_CG.CGPreflightScreenCaptureAccess())


def output_muted(run=subprocess.run):
    """Whether the Mac's sound output is muted, read (never changed) from Standard Additions'
    `get volume settings`: a muted output records the system audio as digital silence, so a
    listen beat cannot be heard (FV-30). False when it cannot be read or the device has no
    mute (`missing value`)."""
    answer = run(["osascript", "-e", "output muted of (get volume settings)"],
                 capture_output=True, text=True)
    return answer.returncode == 0 and answer.stdout.strip() == "true"


_CG.CGMainDisplayID.restype = ctypes.c_uint32
_CG.CGMainDisplayID.argtypes = []
_CG.CGGetActiveDisplayList.restype = ctypes.c_int32
_CG.CGGetActiveDisplayList.argtypes = [ctypes.c_uint32, ctypes.c_void_p,
                                       ctypes.POINTER(ctypes.c_uint32)]


def displays():
    """The main display's id and every active display's id (CoreGraphics)."""
    count = ctypes.c_uint32(0)
    _CG.CGGetActiveDisplayList(0, None, ctypes.byref(count))
    ids = (ctypes.c_uint32 * max(count.value, 1))()
    _CG.CGGetActiveDisplayList(count.value, ids, ctypes.byref(count))
    return int(_CG.CGMainDisplayID()), [int(ids[i]) for i in range(count.value)]


# ---------------------------------------------------------------- the renamed copies

def _identifier(kind, tag):
    if kind == "assembly":
        if tag is not None:
            raise ValueError("an assembly copy takes no tag")
        return ASSEMBLY_ID
    if kind != "subject":
        raise ValueError(f"demo_copy kind {kind!r}: \"subject\" or \"assembly\"")
    if tag is None:
        return SUBJECT_ID
    if not TAG.fullmatch(str(tag)):
        raise ValueError(f"demo_copy tag {tag!r}: letters, digits and hyphens, at most 40")
    return f"{SUBJECT_ID}.{tag}"


def allowed_domain(identifier):
    """Whether `identifier` is one `clear_domain` may delete: the two copies' and a tagged
    subject's, never the owner's or any other."""
    if identifier in (SUBJECT_ID, ASSEMBLY_ID):
        return True
    prefix = SUBJECT_ID + "."
    return identifier.startswith(prefix) and bool(TAG.fullmatch(identifier[len(prefix):]))


def clear_domain(identifier, preferences=None, run=None):
    """Deletes a copy's preferences domain (FV-22): `defaults delete` in
    `proof_defaults.read_env()` (no `CFFIXED_USER_HOME`), then its plist under the real
    `~/Library/Preferences` unlinked. Refuses (ValueError) any identifier `allowed_domain` does
    not take; `proof_defaults.remove_domain` refuses the whole com.kgalligan.FrameJob namespace,
    so this runs the delete itself."""
    if not isinstance(identifier, str) or not allowed_domain(identifier):
        raise ValueError(f"clear_domain refuses {identifier!r}: only {SUBJECT_ID}, "
                         f"{ASSEMBLY_ID} and {SUBJECT_ID}.<tag>")
    (run or subprocess.run)(["defaults", "delete", identifier], capture_output=True,
                            env=proof_defaults.read_env())
    folder = Path(preferences) if preferences else Path(proof_defaults.REAL_PREFERENCES)
    (folder / f"{identifier}.plist").unlink(missing_ok=True)


def demo_copy(folder, kind="subject", tag=None):
    """The tree's Release app copied (an APFS clone) into `folder` under its own identifier and
    signed ad hoc (FV-22): answers (bundle, executable). Refuses a build older than its inputs
    (`proof_app.require_fresh`, naming the input and `make app`). The copy's domain is cleared
    here, and again before every launch (`Instance`)."""
    identifier = _identifier(kind, tag)
    executable = RELEASE_APP / "Contents" / "MacOS" / "Frame Job"
    if not executable.exists():
        raise SystemExit(f"{executable} is missing: build it with `make app` (through "
                         "tools/demo-video/screen_lock.py)")
    proof_app.require_fresh(str(executable))
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    copy = folder / RELEASE_APP.name
    if copy.exists():
        shutil.rmtree(copy)
    if subprocess.run(["cp", "-c", "-R", str(RELEASE_APP), str(copy)],
                      capture_output=True).returncode != 0:
        shutil.rmtree(copy, ignore_errors=True)
        subprocess.run(["cp", "-R", str(RELEASE_APP), str(copy)], check=True)
    subprocess.run(["plutil", "-replace", "CFBundleIdentifier", "-string", identifier,
                    str(copy / "Contents" / "Info.plist")], check=True)
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(copy)], check=True,
                   capture_output=True)
    clear_domain(identifier)
    return copy, copy / "Contents" / "MacOS" / executable.name


def copy_identifier(bundle):
    """The identifier a copy's Info.plist names, or None."""
    try:
        with open(Path(bundle) / "Contents" / "Info.plist", "rb") as f:
            named = plistlib.load(f).get("CFBundleIdentifier")
    except (OSError, plistlib.InvalidFileException):
        return None
    return named if isinstance(named, str) else None


def forget_demo_copy(bundle):
    """Deletes the copy's own domain (the identifier its Info.plist names, when `clear_domain`
    takes it) and unregisters the copy from Launch Services. Never another copy's domain."""
    if bundle is None:
        return
    identifier = copy_identifier(bundle)
    if identifier and allowed_domain(identifier):
        clear_domain(identifier)
    subprocess.run([LSREGISTER, "-u", str(bundle)], capture_output=True)


# ---------------------------------------------------------------- what a take can show

def _under(path, folder):
    """Whether `path` is `folder` or inside it, as written or once both are resolved."""
    path, folder = Path(path), Path(folder)
    if path == folder or folder in path.parents:
        return True
    resolved, root = path.resolve(), folder.resolve()
    return resolved == root or root in resolved.parents


def private_reason(path, home=REAL_HOME, temp=None, system=SYSTEM_PREFIXES):
    """Why `path` could put a machine path or a home folder on a take's screen (FV-59), or None:
    under the home folder, under the temporary folder (`tempfile.gettempdir()` when `temp` is
    None), or under one of `system`, each as written or resolved."""
    path = Path(path).absolute()
    if _under(path, home):
        return f"it is under the home folder {home}"
    temp = Path(tempfile.gettempdir()) if temp is None else Path(temp)
    if _under(path, temp):
        return f"it is under the temporary folder {temp}"
    for prefix in system:  # as written first, so /var/x names /var and not /private
        if path == Path(prefix) or Path(prefix) in path.parents:
            return f"it is under {prefix}"
    for prefix in system:
        if _under(path, prefix):
            return f"it is under {prefix}"
    return None


def demo_folder(root=DEMO_ROOT, home=REAL_HOME, temp=None, system=SYSTEM_PREFIXES):
    """The take's shown folder (FV-59): `root`, emptied and made 0700, after refusing, in order, a
    symlink, a folder another user owns and a path `private_reason` names."""
    root = Path(root)
    why = None
    if root.is_symlink():
        why = "it is a symlink"
    elif root.exists() and root.stat().st_uid != os.getuid():
        why = "another user owns it"
    else:
        why = private_reason(root, home, temp, system)
    if why:
        raise SystemExit(f"{root} cannot hold a take: {why}")
    if root.exists():
        for child in root.iterdir():
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
    else:
        root.mkdir(parents=True)
    os.chmod(root, 0o700)
    return root


def shown(path, folder):
    """`path` resolved when it is inside `folder` (resolved; a sibling sharing its prefix is
    not), else ValueError naming it (FV-59)."""
    resolved, inside = Path(path).resolve(), Path(folder).resolve()
    if resolved != inside and inside not in resolved.parents:
        raise ValueError(f"{path} is outside the take's shown folder {folder}")
    return resolved


# ---------------------------------------------------------------- an instance

def launch_env(home):
    """A launch's environment: this process's less the scrubbed keys (FV-27), on a private
    home (`CFFIXED_USER_HOME`)."""
    env = mcp._child_env()
    for name in SCRUBBED:
        env.pop(name, None)
    env["CFFIXED_USER_HOME"] = str(home)
    return env


class Instance:
    """One launch of a copy (FV-26): its domain cleared first, `mcp.launch` on a scratch socket
    with a private home, logging to `log_path`. `.client` is an `mcp.MCP`; `.pid`, `.socket`."""

    def __init__(self, executable, arguments, home, log_path, timeout=600, seconds=60):
        self.executable = Path(executable)
        self.identifier = proof_defaults.bundle_domain(str(executable))
        if self.identifier is None or not allowed_domain(self.identifier):
            raise ValueError(f"{executable} is not a demo copy ({self.identifier!r})")
        clear_domain(self.identifier)
        Path(home).mkdir(parents=True, exist_ok=True)
        self.launched = mcp.launch(str(executable), list(arguments), env=launch_env(home),
                                   log_path=str(log_path), seconds=seconds, timeout=timeout)
        self.socket = self.launched.socket_path
        self.pid = self.launched.child.pid
        self.client = self.launched.client
        self.log_path = Path(log_path)
        self.stopped = False
        if self.client is None:
            self.stop()
            raise RuntimeError(f"{executable.name} did not listen within {seconds} s; see "
                               f"{log_path}")

    def stop(self):
        """Terminate (killed after 15 s), clear the copy's domain, then remove the socket, whose
        defaults compare then finds nothing. Each step is tried whatever the last did."""
        if self.stopped:
            return
        self.stopped = True
        try:
            self.launched.stop(grace=15)
        finally:
            try:
                clear_domain(self.identifier)
            finally:
                mcp.remove_scratch(self.socket)


# ---------------------------------------------------------------- keys

def lend_keys(secrets, providers, owner=OWNER_SUPPORT):
    """Copies each named provider's key file from the owner's folder into `secrets` (made 0700),
    each copy 0600 (FV-27): file to file, never read into a log, an argument or the
    environment. A missing key fails naming the provider and where to save it."""
    secrets = Path(secrets)
    secrets.mkdir(parents=True, exist_ok=True)
    os.chmod(secrets, 0o700)
    for provider in providers:
        if provider not in KEY_FILES:
            raise SystemExit(f"no key is lent for {provider!r}: {', '.join(sorted(KEY_FILES))}")
        source = Path(owner) / KEY_FILES[provider]
        if not source.is_file():
            raise SystemExit(f"the story needs {provider}: save its key in Frame Job's Settings "
                             f"first (it is read from {KEY_FILES[provider]} in Frame Job's "
                             "Application Support folder)")
        target = secrets / KEY_FILES[provider]
        target.unlink(missing_ok=True)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with open(source, "rb") as reading, os.fdopen(descriptor, "wb") as writing:
            shutil.copyfileobj(reading, writing)


def withdraw_keys(secrets):
    """Deletes every key copy `lend_keys` put in `secrets`."""
    for name in KEY_FILES.values():
        (Path(secrets) / name).unlink(missing_ok=True)


# ---------------------------------------------------------------- the window

def prepare(client, project, size=CONTENT):
    """Sizes and fronts the project's window (`demo_prepare`), then waits until the app is
    active and the window key; answers that `demo_prepare` answer."""
    window = None
    for _ in range(25):
        window = client.call_with("demo_prepare", {"project": str(project), "width": size[0],
                                                   "height": size[1]})
        if window.get("active") and window.get("key"):
            return window
        time.sleep(0.2)
    raise RuntimeError(f"the window did not become key in an active app: {window}")


def history(client, project):
    """The take's history, oldest first: the `undo` tool's `undone` names until it can undo no
    more (the undo stack started empty, FV-26)."""
    names = []
    for _ in range(500):
        try:
            answer = client.call_with("undo", {"project": str(project)})
        except mcp.ToolError:
            break
        names.append(answer.get("undone", "Edit"))
        if not answer.get("can_undo"):
            break
    return list(reversed(names))


# ---------------------------------------------------------------- measures

def flat_picture(movie, crop_px, at_seconds):
    """One frame of `movie` at `at_seconds`, cropped to `crop_px` ([x, y, w, h] in the movie's
    pixels), through ffmpeg's `signalstats`: {"ymin", "ymax"}, or None when it could not be read.
    A black or blank capture reads ymax − ymin near 0 (FV-23)."""
    x, y, w, h = (int(round(v)) for v in crop_px)
    done = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, at_seconds):.3f}", "-i", str(movie),
         "-frames:v", "1", "-vf", f"crop={w}:{h}:{x}:{y},signalstats,metadata=mode=print:file=-",
         "-f", "null", "-"], capture_output=True, text=True)
    found = dict(re.findall(r"lavfi\.signalstats\.(YMIN|YMAX)=(\d+(?:\.\d+)?)", done.stdout))
    if "YMIN" not in found or "YMAX" not in found:
        return None
    return {"ymin": float(found["YMIN"]), "ymax": float(found["YMAX"])}


def band_db(movie, hz, start, end):
    """The level of `movie`'s audio at `hz` over [start, end] seconds, in dB (FV-30): two
    `bandpass=f=<hz>:width_type=h:w=20` in series, then `volumedetect`'s `mean_volume`. None for
    an empty span or an unreadable answer."""
    if end - start <= 0.05:
        return None
    band = f"bandpass=f={hz}:width_type=h:w=20"
    done = subprocess.run(
        ["ffmpeg", "-v", "info", "-nostats", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}",
         "-i", str(movie), "-vn", "-af", f"{band},{band},volumedetect", "-f", "null", "-"],
        capture_output=True, text=True)
    found = re.search(r"mean_volume:\s*(-?(?:\d+(?:\.\d+)?|inf))\s*dB", done.stderr)
    if not found:
        return None
    return float(found.group(1))


def export_settings(fps=30):
    """Frame Job export arguments for a 1080p movie: HEVC 10-bit, because 8-bit H.264 banded the
    backdrop's gradient (the owner's choice, 2026-12-05), at the export sheet's "Maximum"
    quality. Frame Job's sheet computes that tier as 0.193 bits per pixel per frame at 30 fps,
    times 1.5 above 30.5 fps and 0.6 for HEVC, rounded to 100 kbps, with 320 kbps audio
    (ExportSheetOptions.QualityTier); the tool takes exact rates, so they are worked out here."""
    bits = 1920 * 1080 * 30 * 0.193 * (1.5 if fps > 30.5 else 1.0) * 0.6
    return {"preset": "hevc_10bit", "size": "1080p", "audio_bitrate": 320_000,
            "video_bitrate": max(100_000, round(bits / 100_000) * 100_000)}
