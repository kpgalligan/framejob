#!/usr/bin/env python3
"""The demo-driver proofs' wait for an idle, unlocked Mac (road map "feature-videos" FV3d, spec
§11 FV-46).

    python3 tools/proof/demo_idle.py [--selftest]

Before each row proof's foreground tier (`demo_driver_proof.py`, `demo_targets_proof.py`,
`demo_lane_proof.py`) and before each soak launch's `prepare` (`demo_click_soak.py`), the Mac must
have had 60 s without keyboard or mouse input (FV-25's `--idle`), waited for at most 300 s
(`--idle-limit`), on the clock `tools/demo-video/take.py`'s `idle_seconds` reads. Before each idle
reading the console's lock is read (`IOConsoleLocked`); a locked console refuses at once. The two
refusals:

- "the idle wait: the console is locked; nothing was posted. Run it again with the Mac unlocked."
- "the idle wait: no 60 s without keyboard or mouse input in 300 s; nothing was posted. Run it
  again when the Mac is free."

`gate` fails every selected foreground row by name with the sentence (never a skip) and records
it in `refused`, which a `--mutant` run's `main` reads to end with exit 2 before any verdict.
`record.wait_for_idle` is not reused: its sentence says "nothing was recorded" and it raises
`SystemExit`.

`--selftest` runs I1–I7 on stand-in clocks, sleeps, logs, locks and checks: no real input is read,
no `ioreg` runs and no app starts. With no argument it prints the idle seconds and the lock.
"""

import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Appended, not inserted: no `tools/proof` module is shadowed by one in `tools/demo-video`.
sys.path.append(str(ROOT / "tools" / "demo-video"))
import take  # noqa: E402

IDLE: float = 60.0     # FV-25's --idle default
LIMIT: float = 300.0   # FV-25's --idle-limit default
POLL = 0.25
LOCKED: str = ("the idle wait: the console is locked; nothing was posted. Run it again with the "
               "Mac unlocked.")
# The last refusal `gate` answered; read by a --mutant run's `main`.
refused: "str | None" = None


def refusal(seconds: float, limit: float) -> str:
    return (f"the idle wait: no {seconds:g} s without keyboard or mouse input in {limit:g} s; "
            "nothing was posted. Run it again when the Mac is free.")


def locked_in(plist_text: str) -> bool:
    """`IOConsoleLocked` followed within 60 characters by `<true/>` in `ioreg -n Root -d1 -a`'s
    text (the parse of `insert_flash_probe.py`'s `console_locked`)."""
    marker = plist_text.find("<key>IOConsoleLocked</key>")
    return marker >= 0 and plist_text[marker:marker + 60].find("<true/>") >= 0


def console_locked() -> bool:
    """The console's lock, read from the registry; a failed or timed-out read answers False."""
    try:
        done = subprocess.run(["ioreg", "-n", "Root", "-d1", "-a"], capture_output=True,
                              text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    if done.returncode != 0:
        return False
    return locked_in(done.stdout or "")


def wait_for_idle(seconds: float = IDLE, limit: float = LIMIT,
                  clock: "Callable[[], float] | None" = None,
                  now: Callable[[], float] = time.monotonic,
                  sleep: Callable[[float], None] = time.sleep,
                  log: "Callable[[str], None] | None" = None,
                  locked: "Callable[[], bool] | None" = None) -> "str | None":
    """None once the Mac has had `seconds` without hardware input; the lock's sentence the moment
    the console reads locked; `refusal(...)` once `limit` seconds have passed. Never raises."""
    clock = clock or take.idle_seconds
    locked = locked or console_locked
    deadline = now() + limit
    logged = False
    while True:
        try:
            if locked():
                return LOCKED
            idle = clock()
        except Exception:  # noqa: BLE001 — a reading that fails counts as input, never a raise
            idle = 0.0
        if idle >= seconds:
            return None
        if now() >= deadline:
            return refusal(seconds, limit)
        if not logged:
            (log or take.log)(f"waiting for {seconds:g} s without keyboard or mouse input (at "
                              f"most {limit:g} s)")
            logged = True
        sleep(POLL)


def input_since(start: float, clock: "Callable[[], float] | None" = None,
                now: Callable[[], float] = time.monotonic) -> bool:
    """True when hardware input fell after the monotonic time `start`."""
    clock = clock or take.idle_seconds
    return clock() < now() - start


def gate(rows: "list[str]", selected: "set[str]", check: "Callable[[str, bool, str], None]",
         wait: "Callable[[], str | None] | None" = None) -> "str | None":
    """The wait before a foreground tier: on a refusal, every selected row in `rows` fails with
    its sentence, `refused` holds it and it is answered; otherwise None and nothing is called."""
    global refused
    sentence = (wait or wait_for_idle)()
    if sentence is None:
        return None
    refused = sentence
    for row in rows:
        if row in selected:
            check(row, False, sentence)
    return sentence


# ---- the selftest ---------------------------------------------------------------

class Stand:
    """A stand-in time: `now` reads it, `sleep` advances it."""

    def __init__(self):
        self.t = 0.0
        self.sleeps = 0

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps += 1
        self.t += s


def selftest() -> int:
    global refused
    results = []

    def row(name, ok, detail):
        results.append(ok)
        print(f"{name} {'PASS' if ok else 'FAIL'} {detail}", flush=True)

    unlocked = lambda: False  # noqa: E731

    # I1: never idle: the bound's sentence, the stand-in time in [300, 301), one log line.
    s, lines = Stand(), []
    got = wait_for_idle(60, 300, clock=lambda: 0.0, now=s.now, sleep=s.sleep, log=lines.append,
                        locked=unlocked)
    row("I1", got == refusal(60, 300) and 300 <= s.t < 301 and len(lines) == 1,
        f"bound: {got!r}, advanced {s.t:g} s, {len(lines)} log line(s)")

    # I2: idle already: None, no log, no sleep.
    s, lines = Stand(), []
    got = wait_for_idle(60, 300, clock=lambda: 61.0, now=s.now, sleep=s.sleep, log=lines.append,
                        locked=unlocked)
    row("I2", got is None and not lines and s.sleeps == 0,
        f"at once: {got!r}, {len(lines)} log line(s), {s.sleeps} sleep(s)")

    # I3: a clock that reaches 60 partway: None before the limit.
    s, lines = Stand(), []
    got = wait_for_idle(60, 300, clock=lambda: 50.0 + s.t, now=s.now, sleep=s.sleep,
                        log=lines.append, locked=unlocked)
    row("I3", got is None and 10 <= s.t < 300 and len(lines) == 1,
        f"partway: {got!r} at {s.t:g} s, {len(lines)} log line(s)")

    # I4: input since a time.
    since = input_since(100, clock=lambda: 2.0, now=lambda: 105.0)
    before = input_since(100, clock=lambda: 6.0, now=lambda: 105.0)
    row("I4", since is True and before is False,
        f"input 2 s ago, 5 s after start: {since}; 6 s ago: {before}")

    # I5: locked from the start: the lock's sentence, no sleep; locked after two polls: the lock's
    # sentence before the limit.
    s, lines = Stand(), []
    first = wait_for_idle(60, 300, clock=lambda: 0.0, now=s.now, sleep=s.sleep, log=lines.append,
                          locked=lambda: True)
    first_sleeps = s.sleeps
    s, lines = Stand(), []
    polls = {"n": 0}

    def later():
        polls["n"] += 1
        return polls["n"] > 2
    second = wait_for_idle(60, 300, clock=lambda: 0.0, now=s.now, sleep=s.sleep, log=lines.append,
                           locked=later)
    row("I5", first == LOCKED and first_sleeps == 0 and second == LOCKED and s.t < 300,
        f"locked at once: {first == LOCKED}, {first_sleeps} sleep(s); locked after two polls: "
        f"{second == LOCKED} at {s.t:g} s")

    # I6: the gate fails exactly the selected rows of its tier, and records the sentence.
    refused = None
    recorded = []
    got = gate(["F1", "F2", "F3"], {"F1", "F3", "Z1"},
               lambda name, ok, detail: recorded.append((name, ok, detail)), wait=lambda: "s")
    failed_ok = (recorded == [("F1", False, "s"), ("F3", False, "s")] and got == "s"
                 and refused == "s")
    refused = None
    recorded_none = []
    got_none = gate(["F1", "F2", "F3"], {"F1", "F3", "Z1"},
                    lambda name, ok, detail: recorded_none.append((name, ok, detail)),
                    wait=lambda: None)
    row("I6", failed_ok and not recorded_none and got_none is None and refused is None,
        f"refused: {recorded}; idle: {recorded_none}, {got_none!r}, refused {refused!r}")

    # I7: the lock's parse.
    plist = ('<?xml version="1.0"?><plist><dict><key>IOConsoleLocked</key>\n{}\n'
             '<key>IOConsoleUsers</key></dict></plist>')
    yes = locked_in(plist.format("<true/>"))
    no = locked_in(plist.format("<false/>"))
    absent = locked_in(re.sub(r"<key>IOConsoleLocked</key>\n<true/>\n", "",
                              plist.format("<true/>")))
    row("I7", yes is True and no is False and absent is False,
        f"<true/>: {yes}; <false/>: {no}; absent: {absent}")

    refused = None
    passed = sum(results)
    print(f"{passed}/{len(results)} rows passed", flush=True)
    return 0 if passed == len(results) else 1


def main() -> int:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    if sys.argv[1:]:
        print("usage: demo_idle.py [--selftest]")
        return 2
    print(f"idle {take.idle_seconds():.1f} s; console {'locked' if console_locked() else 'unlocked'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
