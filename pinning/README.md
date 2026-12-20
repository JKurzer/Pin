# Context pinning — portable nudge mechanism

Model attention over context is U-shaped: primacy and recency survive, the
middle decays. A markdown instruction like "re-read RULES.md every turn" is
itself middle-context and decays with everything else. Fleet testing
confirmed agents never invoke voluntary reminders organically.

The fix: **deterministic injection by the harness, not voluntary recall by
the model.** This directory is the framework-portable version of that idea.

## The portability contract

Two pieces, that's all:

1. **State schema** — a JSON array at a well-known location:
   `$CONTEXT_PINS` > `$ARTILLERY_GUNS_PINS` (legacy) > `~/.context-pins.json`
   > `~/.artillery-guns-pins.json` (legacy). First match wins.
   ```json
   [{"path": "C:/abs/path/GUARDRAILS.md", "sha256": "<hex-at-pin-time>", "bytes": 2401}]
   ```
2. **Render contract** — read state, read each live file, emit:
   a header line, then per file `### <abspath> (sha256:<first12> [CHANGED since pinned])`
   followed by verbatim content. Skip missing files. Cap total bytes
   (the shipped adapters use 12 KB; GUARDRAILS + one source header fits).
   Hash drift flagging is the whole point — it makes stale
   pins visible instead of silently wrong.

**State is written only by the core** (`scripts/pin.py`: pin/unpin/clear —
stdlib-only, no framework deps). **Adapters only render.** Any framework
adapter is ~40 lines against this contract; if yours isn't, you're adding
features, not porting.

## Adapters

| Framework | Adapter | Injection point |
|---|---|---|
| Code Puppy 1.x | `adapters/code-puppy/context_pins/` | Native Pax `Plugin`: dynamic instructions on every run, `on_turn_end` drift warnings, `pin_context` replay tool |
| Code Puppy 0.0.x | `scripts/install.py --legacy` | `load_prompt`, `agent_run_end` and tool callbacks using the same renderer |
| Claude Code | `adapters/claude-code/` | `UserPromptSubmit` hook → `additionalContext` on every prompt |
| Anything with an always-include file | `adapters/static/` | `python pin.py emit --quiet > PINNED.md`, `@`-include it from CLAUDE.md / AGENTS.md / .cursor/rules |
| Shell-command harnesses | `adapters/shell/` | `python pin.py wrap -- <cmd>` replays pins then runs the command, exit code passes through. `psh`/`psh.bat`/`psh.ps1` shims give it a bare name. Involuntary injection for agents that only get a shell; file-tool reads still bypass it (that takes a harness hook, e.g. the code-puppy adapter) |

### Code Puppy install or upgrade

Run `python scripts/install.py` from the repo root and restart Code Puppy.
The 1.x plugin reads the current state and file contents when instructions are
built, not just at plugin load. No pins means no injected text. `pin_context`
is available without loading the legacy tools. Check `/plugins list` for
`context_pins` after restarting.

For a manual install, copy `adapters/code-puppy/context_pins/` to
`~/.code_puppy/plugins/context_pins/`. If `XDG_CONFIG_HOME` is set, use
`python scripts/install.py --dest "$XDG_CONFIG_HOME/code_puppy"` instead.
**Don't leave `register_callbacks.py` in the 1.x package**: Code Puppy treats
its presence as a legacy plugin and skips native discovery. The installer
backs it up as `register_callbacks.py.bak` (numbered if needed) and leaves
pin state alone. Only use `--legacy` for Code Puppy 0.0.x.

The plugin works independently of skill discovery. To make the installed
skill visible to the 1.x Coder plugin too, include `~/.code_puppy/skills`
(or `<dest>/skills`) in its `skill_folders` setting.

## Core usage

```
python scripts/pin.py pin GUARDRAILS.md     # write state (only the core does this)
python scripts/pin.py emit                  # render (recency bump, manual)
python scripts/pin.py emit --quiet          # render for static includes (no summary line)
python scripts/pin.py check --extract f.md  # claim fidelity vs pinned corpus (needs rapidfuzz)
python scripts/pin.py wrap -- <command>     # pinned shell: replay pins, run command, keep exit code
```

## Rules cards (human notes)

A rules card is the cost knob: a distilled <=20-line file of the rules agents
actually violate (~500 tokens), pinned INSTEAD of full docs. See
../EXAMPLE_RULE_CARD.md for a bare example and ../examples/ for real
cards in daily use (performance, research, adversarial fleet, and the
working-set session pattern).

- Floor + working-set model: the human seeds the pin set (the card - the
  involuntary floor). The agent MAY add pins for its subtask
  (`python pin.py pin <file>`); they stay until someone unpins. The floor
  cannot be diluted, only appended to. Why the floor is read-only for
  agents: ../Dogel.md (goal-content integrity -- drift, then cascade).
  To adopt Dogel.md as a pinned floor: `python scripts/pin.py pin Dogel.md`
  -- deliberately NOT default; adoption is a human decision.
- With a shell-only agent: hand it the pinned shell - "run every command as
  `psh <cmd>`". One sentence of explanation; the mechanism is four lines you
  can audit.
- Card hygiene: one line per rule; only rules that have bitten someone; full
  docs by reference. If a rule needs a paragraph it lives in the long docs and
  the card points at it. Re-derive the card from incident reviews, not from
  the docs' table of contents.

## Sizing

GUARDRAILS-scale pins (~2.4 KB) cost ~600 tokens per injection. Keep pins to short hot-loop
rule files plus at most one ground-truth source file. The mechanism exists to
defeat drift on *rules* and kill docs-citing-docs hearsay; it is not a
document-retrieval system.

## Additional Notes
Pin can be set up using hooks to fire with each step in a sub-turn, or attached to specific
commands. That's outside the scope of this, but it's not particularly difficult. Most users
will end up heavily customizing Pin, so I figured keeping this brief was best.
