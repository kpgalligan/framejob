#!/usr/bin/env python3
"""Runs a command while holding the Mac's one screen lock (road map "feature-videos" FV0, spec
§11 FV-24, FV-25).

    python3 tools/demo-video/screen_lock.py make app
    python3 tools/demo-video/screen_lock.py make gate
    python3 tools/demo-video/screen_lock.py python3 tools/proof/demo_targets_proof.py --only TB2

A take records the screen for a minute or more while the demo driver works the app, and a build
beside it (`make app`, `make gate`, a probe compile) takes every core: the recorder falls behind
and drops frames, and the app answers the driver late, so the movie stutters and the pointer
drawn from the log no longer meets the paint. Every build and every foreground run while videos
are being made therefore goes through this script. It takes the lock `take.take_lock` holds (an
`flock` on ~/devel/doctored-videos/.take.lock, Doctored's file, one per Mac), waiting while a
take holds it, runs the command with `FJ_SCREEN_LOCK_HELD` set (so a `build.py` under it does
not wait for itself), and exits with the command's status.

A SIGTERM or SIGHUP sent to this script is passed on: the child is terminated (never killed)
and waited for, so a wrapped build's own clean-up runs (FV-25).
"""

import os
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import take  # noqa: E402


def main():
    take.on_signals()
    command = sys.argv[1:]
    if not command or command[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if command else 2
    with take.take_lock(waiting="screen_lock: a take holds the screen; waiting for it to end "
                                "before running " + " ".join(command)):
        child = subprocess.Popen(command, env=dict(os.environ, **{take.LOCK_HELD: "1"}))
        try:
            return child.wait()
        except SystemExit:
            if child.poll() is None:
                child.send_signal(signal.SIGTERM)
                child.wait()
            raise


if __name__ == "__main__":
    sys.exit(main())
