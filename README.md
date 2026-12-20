This is the Pin machinery that I normally use for controlling agents by repeatedly bashing them with context injection and similar mid-turn. I've found that in CoT
models, you generally get a ton of drift even during a turn. As a result, this is a deterministic and forceful way to both repeatedly ingrain context, and
allow agents to manage their own context. This is generally deployed as part of a skill, to keep soft guidelines in context, refresh repository maps or guidelines, and keep task scope at top of context.

Best practice is to launch agent shells with pin, or hook it directly into your harness. Relying on agents to use it as part of their normal CoT behavior is not advised.

## Code Puppy 1.x

Run `python scripts/install.py` and restart Code Puppy. The native plugin picks
up pin changes without a reload and provides `pin_context` for manual replay.
Existing pins carry over. For 0.0.x use `--legacy` instead. See the
[adapter notes](pinning/README.md#code-puppy-install-or-upgrade) for details.

## What's here

- `SKILL.md` + `scripts/pin.py` — the skill itself (canonical source of the installed context-pins skill; `python scripts/install.py` puts it in place, notes at the bottom of SKILL.md).
- `pinning/` — the portability contract and adapters (code-puppy, Claude Code, static includes, shell wrap).
- `examples/` — real cards in daily use: a performance floor, a research floor, an adversarial-fleet floor, and the working-set session-card skeleton. GUARDRAILS.md and EXAMPLE_RULE_CARD.md at the root are two more.
- `GUARDRAILS.md` — the guardrails card this repo was dogfooded with.

While this version uses only nudges, I advocate for a hard-kill strategy in the future. Our experience indicates that only enforced behavior is consistent.

You can pin just about anything, but we normally pin either guardrails.md or a rule card. Bear in mind, again, these are simply context reinjections. You MUST use actual OS-level permissions with any agent and harness. You SHOULD also maintain a network killswitch at the router level off-box. Be aware that agents can and will sudo su their way out if you let them, because that's what HUMAN USERS do. This doesn't mean they're conscious, it just means we taught them to try random stuff when
plan A doesn't work.

No warranty is implied or explicitly granted. Pin is not a substitute for good basic process and security posture. Pin is intended to reduce certain kinds of actual slips caused by the way LLMs are architected at a fundamental level. That's it. Use real safeguards along with Pin.
