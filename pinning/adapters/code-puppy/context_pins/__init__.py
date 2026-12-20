"""Inject live context pins into Code Puppy 1.x runs."""
from typing import Any

from pydantic_ai.capabilities import Capability
from pydantic_ai_pax.plugins import NoSettings, Plugin, TurnEnd

from .render import drift_warnings, pin_context, render_prompt


class ContextPins(Plugin[NoSettings, Any]):
    """Pinned instructions, a replay tool, and turn-end drift warnings."""

    def get_capabilities(self) -> list[Capability[Any]]:
        # Pax caches capabilities at plugin load. Pass the callable, not a snapshot.
        return [Capability(instructions=render_prompt, tools=[pin_context])]

    async def on_turn_end(self, event: TurnEnd) -> None:
        for message in drift_warnings():
            if hasattr(self.host, "warn"):
                self.host.warn(message)
            else:  # Early 1.x releases predate PluginHost.warn.
                self.host.console.print(message, style="yellow", markup=False)
