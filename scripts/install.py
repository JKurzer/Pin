#!/usr/bin/env python3
"""Install the context-pins skill (and optionally the code-puppy adapter).

    python scripts/install.py                      # skill + Code Puppy 1.x adapter
    python scripts/install.py --legacy             # use the 0.0.x callback adapter instead
    python scripts/install.py --dest <dir>         # use a custom agent home (testing)
    python scripts/install.py --vendor <proj-dir>  # drop tools/pin/scripts/pin.py into a project

Idempotent: files are copied when they differ; existing identical files are
left alone and reported as such. Stdlib only, like everything else here.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Iterable
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL_FILES = ("SKILL.md", "scripts/pin.py")
ADAPTER_SRC = REPO / "pinning" / "adapters" / "code-puppy"


def copy_files(files: Iterable[tuple[Path, Path]]) -> tuple[int, int]:
    """Copy source/target pairs. Returns (written, unchanged) counts."""
    pairs = list(files)
    for src, _ in pairs:
        if not src.is_file():
            sys.exit(f"error: {src} missing -- run from the Pin repo (scripts/install.py)")
    written = unchanged = 0
    for src, target in pairs:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() == src.read_bytes():
            unchanged += 1
            continue
        shutil.copyfile(src, target)
        written += 1
        print(f"  wrote {target}")
    return written, unchanged


def install_adapter(dst: Path, legacy: bool) -> None:
    native = ADAPTER_SRC / "context_pins"
    entry = ADAPTER_SRC / "legacy" if legacy else native
    sources = [native / "render.py", entry / "__init__.py"]
    if legacy:
        sources.append(entry / "register_callbacks.py")
    w, u = copy_files((src, dst / src.name) for src in sources)

    # Code Puppy 1.x skips the entire package if this legacy marker exists.
    # Preserve customized callbacks and any previous backups during upgrades.
    marker = dst / "register_callbacks.py"
    if not legacy and marker.is_file():
        backup = dst / "register_callbacks.py.bak"
        i = 0
        while backup.exists():
            i += 1
            backup = dst / f"register_callbacks.py.bak.{i}"
        marker.rename(backup)
        print(f"  backed up legacy callbacks to {backup}")
    print(f"adapter installed at {dst} ({w} written, {u} already current)")
    print("Restart Code Puppy to load the adapter.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dest", default="~/.code_puppy", help="agent home (default ~/.code_puppy)")
    ap.add_argument("--vendor", metavar="DIR", help="vendor pin.py into a project at tools/pin/scripts/")
    adapter = ap.add_mutually_exclusive_group()
    adapter.add_argument("--no-adapter", action="store_true", help="skill only, skip the code-puppy adapter")
    adapter.add_argument("--legacy", action="store_true", help="install the Code Puppy 0.0.x adapter instead of 1.x")
    args = ap.parse_args()

    if args.vendor:
        proj = Path(args.vendor).resolve()
        dst = proj / "tools" / "pin" / "scripts"
        src = REPO / "scripts"
        w, u = copy_files((p, dst / p.relative_to(src)) for p in src.rglob("*") if p.is_file())
        print(f"vendored pin.py into {dst} ({w} written, {u} already current)")
        print(f"re-pin footer for this project's card: `python tools/pin/scripts/pin.py pin RULES.md`")
        return

    home = Path(args.dest).expanduser().resolve()
    skill_dir = home / "skills" / "context-pins"
    w, u = copy_files((REPO / rel, skill_dir / rel) for rel in SKILL_FILES)
    print(f"skill installed at {skill_dir} ({w} written, {u} already current)")

    if not args.no_adapter:
        install_adapter(home / "plugins" / "context_pins", args.legacy)

    print("\nper project, pin a rules card once:")
    print(f"  python {skill_dir / 'scripts' / 'pin.py'} pin RULES.md")
    if not args.no_adapter:
        print("then forget about it -- the adapter injects the floor every run.")


if __name__ == "__main__":
    main()
