"""Code Puppy 0.0.x adapter. Install with scripts/install.py --legacy."""
from code_puppy.callbacks import register_callback
from code_puppy.messaging import emit_warning

from .render import drift_warnings, pin_context, render_prompt


def _on_agent_run_end(*args, **kwargs):
    for message in drift_warnings():
        emit_warning(message)


def _register_pin_context_tool(agent):
    agent.tool_plain(pin_context)


def _register_tools():
    return [{"name": "pin_context", "register_func": _register_pin_context_tool}]


def _advertise_pin_context(agent_name=None):
    return ["pin_context"]


register_callback("load_prompt", render_prompt)
register_callback("agent_run_end", _on_agent_run_end)
register_callback("register_tools", _register_tools)
register_callback("register_agent_tools", _advertise_pin_context)
