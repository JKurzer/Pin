"""Read-only renderer shared by both Code Puppy APIs. Only pin.py writes state."""
import hashlib
import json
import os
from collections.abc import Iterator
from pathlib import Path

MAX_PROMPT_BYTES = 12288  # total injection budget per run; tune to taste
MAX_PINS = 16


def _state_path() -> Path:
    for env in ("CONTEXT_PINS", "ARTILLERY_GUNS_PINS"):
        override = os.environ.get(env)
        if override:
            return Path(override)
    for name in (".context-pins.json", ".artillery-guns-pins.json"):
        candidate = Path.home() / name
        if candidate.exists():
            return candidate
    return Path.home() / ".context-pins.json"


def _load_pins() -> list:
    try:
        data = json.loads(_state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, RuntimeError):
        return []
    if not isinstance(data, list):
        return []
    return [d for d in data if isinstance(d, dict) and isinstance(d.get("path"), str)][:MAX_PINS]


def _collect() -> list:
    """Resolve pins to dicts with live content/hash; skip unreadable files."""
    out = []
    for pin in _load_pins():
        path = Path(pin["path"])
        try:
            if not path.is_file():
                continue
            raw = path.read_bytes()
        except (OSError, ValueError):
            continue
        content = raw.decode("utf-8", errors="replace")
        current = hashlib.sha256(raw).hexdigest()
        out.append({
            "path": path,
            "bytes": len(content.encode("utf-8")),
            "sha256": current,
            "drift": current != pin.get("sha256"),
            "content": content,
        })
    return out


def render_prompt() -> str | None:
    """Pinned files as live instructions; no pins means no injection."""
    entries = _collect()
    if not entries:
        return None
    parts = ["## Pinned context (auto-injected every run; treat as standing rules)"]
    total = 0
    for e in entries:
        if total + e["bytes"] > MAX_PROMPT_BYTES:
            parts.append(f"- SKIPPED (budget {MAX_PROMPT_BYTES} B): {e['path']}")
            continue
        flag = " [CHANGED since pinned]" if e["drift"] else ""
        parts.append(f"### {e['path']} (sha256:{e['sha256'][:12]}{flag})\n"
                     f"{e['content']}")
        total += e["bytes"]
    return "\n\n".join(parts)


def drift_warnings() -> Iterator[str]:
    """Check again at turn end, including files edited during the run."""
    for e in _collect():
        if e["drift"]:
            yield f"Pinned file changed since pinned: {e['path']} — re-pin to refresh."


def pin_context() -> str:
    """Replay all pinned files verbatim into recent context (recency bump).

    The system prompt already carries pins at primacy; call this when a
    long session has buried them and you want them at the recency end."""
    entries = _collect()
    if not entries:
        return f"No pins (state: {_state_path()})."
    chunks = []
    for i, e in enumerate(entries, 1):
        flag = " [CHANGED since pinned]" if e["drift"] else ""
        chunks.append(
            f"=== PINNED {i}/{len(entries)}: {e['path']} "
            f"({e['bytes']} B, sha256:{e['sha256'][:12]}{flag}) ===\n"
            f"{e['content']}"
        )
    return "\n\n".join(chunks)
