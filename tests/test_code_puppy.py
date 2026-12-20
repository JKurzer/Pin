"""Offline adapter regressions. Run with `python -m unittest discover -s tests`."""
import asyncio
import io
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class CodePuppyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.plugin = self.home / "plugins" / "context_pins"
        self.state = self.home / "state.json"
        env = patch.dict(os.environ, CONTEXT_PINS=str(self.state))
        env.start()
        self.addCleanup(env.stop)

    def cli(self, name, *args):
        return subprocess.check_output([sys.executable, SCRIPTS / name, *args], text=True)

    def install(self, *args):
        return self.cli("install.py", "--dest", self.home, *args)

    def test_upgrade_retires_legacy_marker_once(self):
        self.install("--legacy")
        marker = self.plugin / "register_callbacks.py"
        self.assertTrue(marker.is_file())
        marker.write_bytes(b"custom callbacks")
        backup = self.plugin / "register_callbacks.py.bak"
        backup.write_bytes(b"older backup")
        self.install("--no-adapter")
        self.assertTrue(marker.is_file())
        self.install()
        self.assertFalse(marker.exists())
        self.assertEqual(backup.read_bytes(), b"older backup")
        self.assertEqual((self.plugin / "register_callbacks.py.bak.1").read_bytes(), b"custom callbacks")
        self.assertNotIn("wrote ", self.install())
        self.assertFalse(self.state.exists())

    def test_prompt_budget_and_unreadable_pins(self):
        self.install()
        prompt = runpy.run_path(str(self.plugin / "render.py"))["render_prompt"]
        big = self.home / "big.txt"
        small = self.home / "small.txt"
        big.write_bytes(b"x" * 12289)
        small.write_bytes(b"keep this rule")
        self.cli("pin.py", "pin", big, small)
        text = prompt()
        self.assertIn("SKIPPED", text)
        self.assertNotIn("xxxxxxxx", text)
        self.assertIn("keep this rule", text)
        big.unlink()
        self.assertNotIn("SKIPPED", prompt())
        self.state.write_bytes(b"invalid JSON")
        self.assertIsNone(prompt())
        self.assertEqual(self.state.read_bytes(), b"invalid JSON")

    @unittest.skipUnless(find_spec("pydantic_ai_pax") and find_spec("code_puppy"), "needs Code Puppy 1.x")
    def test_native_plugin_reads_live_pins_without_reloading(self):
        from code_puppy.distribution import is_legacy_plugin
        from pydantic_ai import Agent
        from pydantic_ai.models.test import TestModel
        from pydantic_ai_pax.config import PluginSettings
        from pydantic_ai_pax.plugins import PluginHost, TurnEnd, factories
        from rich.console import Console

        self.install()
        entry = self.plugin / "__init__.py"
        self.assertFalse(is_legacy_plugin(entry))
        messages = io.StringIO()
        name = self.plugin.name
        host = PluginHost(name=name, settings={}, console=Console(file=messages, width=200))
        module = factories.import_file(name, entry)
        plugin = factories.build(module, PluginSettings(id=name, factory=name), host)
        agent = Agent(TestModel(call_tools=["pin_context"]), capabilities=plugin.get_capabilities())

        card = self.home / "rules.md"
        card.write_text("original rule", encoding="utf-8")
        self.cli("pin.py", "pin", card)
        saved = self.state.read_bytes()
        first = agent.run_sync("replay")
        self.assertIn("original rule", first.new_messages()[0].instructions)
        self.assertIn("original rule", first.output)

        card.write_text("updated rule", encoding="utf-8")
        event = TurnEnd(text="replay", outcome="completed", result=first)
        asyncio.run(plugin.on_turn_end(event))
        self.assertIn("Pinned file changed", messages.getvalue())
        second = agent.run_sync("replay")
        for text in (second.new_messages()[0].instructions, second.output):
            self.assertIn("updated rule", text)
            self.assertIn("CHANGED since pinned", text)
            self.assertNotIn("original rule", text)
        self.assertEqual(self.state.read_bytes(), saved)

        self.cli("pin.py", "clear")
        empty = agent.run_sync("replay")
        self.assertFalse(empty.new_messages()[0].instructions)
        self.assertIn("No pins", empty.output)


if __name__ == "__main__":
    unittest.main()
