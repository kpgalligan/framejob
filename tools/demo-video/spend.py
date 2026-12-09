"""What the feature videos spend on cloud calls, held to the owner's $20 (road map
"feature-videos" FV0, spec §11 FV-28).

The ledger is one JSON line per `record.record()` call, in
~/devel/framejob-videos/spend-ledger.jsonl whatever $FJ_DEMO_VIDEOS says:

    {"time", "slug", "attempts", "assemblyai": {"seconds", "dollars"},
     "anthropic": {"requests", "dollars", "unpriced"}, "dollars"}

A take's reserve is refused BEFORE any line is voiced when the ledger's total plus it would pass
`CAP` (`require_room`). AssemblyAI is priced by the audio seconds a take sends, at
`ASSEMBLYAI_PER_HOUR` (`AssemblyAIRates` in app/Sources/CloudEstimate.swift: Universal-3.5 Pro
plus speaker labels); Anthropic is summed from the take's own `spend.jsonl`, the ledger the app
writes in its `-RCSpendFolder` (one line per response, `dollars` null when it could not be
priced). ElevenLabs' narration is the owner's subscription and is not counted here.
"""

import datetime
import json
from pathlib import Path

LEDGER = Path("~/devel/framejob-videos/spend-ledger.jsonl").expanduser()
CAP = 20.0
ASSEMBLYAI_PER_HOUR = 0.23   # 0.21 + 0.02 speaker labels (AssemblyAIRates)
ASSISTANT_RESERVE = 1.0      # dollars an attempt with the Assistant, unless the story says


def total(ledger=LEDGER):
    """The ledger's dollars so far (0 for no ledger)."""
    path = Path(ledger)
    if not path.exists():
        return 0.0
    spent = 0.0
    for line in path.read_text().splitlines():
        if line.strip():
            spent += float(json.loads(line).get("dollars") or 0.0)
    return round(spent, 4)


def assemblyai(seconds):
    """Dollars for `seconds` of audio sent to AssemblyAI."""
    return round(seconds / 3600.0 * ASSEMBLYAI_PER_HOUR, 4)


def cloud_seconds(story, media_seconds):
    """The audio seconds one attempt of `story` sends to AssemblyAI: the story's
    `cloud_seconds`, else every media file's; 0 when the story names no AssemblyAI."""
    if "assemblyai" not in story.get("cloud", []):
        return 0.0
    return float(story.get("cloud_seconds", media_seconds))


def reserve(story, attempts, media_seconds):
    """The most a take of `story` may spend over `attempts`: each attempt's AssemblyAI seconds
    (`cloud_seconds`) and its Assistant budget."""
    dollars = 0.0
    if "assemblyai" in story.get("cloud", []):
        dollars += attempts * assemblyai(cloud_seconds(story, media_seconds))
    if story.get("assistant"):
        dollars += attempts * float(story.get("assistant_budget", ASSISTANT_RESERVE))
    return round(dollars, 4)


def require_room(reserve, ledger=LEDGER):
    """SystemExit when the ledger's total plus `reserve` passes `CAP`, naming all three."""
    spent = total(ledger)
    if spent + reserve > CAP + 1e-9:
        raise SystemExit(f"the take may spend ${reserve:.2f}, and the ledger already holds "
                         f"${spent:.2f} of the ${CAP:.2f} cap ({Path(ledger)}); nothing was "
                         "voiced or recorded")


def anthropic(spend_jsonl):
    """The take's own Anthropic spend: {"requests", "dollars", "unpriced"} from the app's
    `spend.jsonl` (a line whose `dollars` is null is counted, not priced)."""
    out = {"requests": 0, "dollars": 0.0, "unpriced": 0}
    path = Path(spend_jsonl)
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        out["requests"] += 1
        if isinstance(entry.get("dollars"), (int, float)) and not isinstance(entry["dollars"], bool):
            out["dollars"] += float(entry["dollars"])
        else:
            out["unpriced"] += 1
    out["dollars"] = round(out["dollars"], 4)
    return out


def line(slug, attempts, cloud_seconds, anthropic_spend):
    """A ledger line for one `record()` call."""
    cloud = {"seconds": round(cloud_seconds, 2), "dollars": assemblyai(cloud_seconds)}
    return {"time": datetime.datetime.now().isoformat(timespec="seconds"), "slug": slug,
            "attempts": attempts, "assemblyai": cloud, "anthropic": anthropic_spend,
            "dollars": round(cloud["dollars"] + anthropic_spend["dollars"], 4)}


def take_line(story, attempts, media_seconds, anthropic_spend):
    """The ledger line for one take of `story`: AssemblyAI priced from the same seconds as its
    reserve (`cloud_seconds`) for each attempt made."""
    return line(story["slug"], attempts, attempts * cloud_seconds(story, media_seconds),
                anthropic_spend)


def record(entry, ledger=LEDGER):
    """Appends one ledger line."""
    path = Path(ledger)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
