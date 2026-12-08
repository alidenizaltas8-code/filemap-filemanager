"""Metin girisi tus yonlendirmesi icin regresyon testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from filemanager import FileManagerUI  # noqa: E402


def make_prompt_ui() -> FileManagerUI:
    ui = object.__new__(FileManagerUI)
    ui.prompt_active = True
    ui.prompt_input = ""
    ui.prompt_callback = None
    return ui


class PromptInputTests(unittest.TestCase):
    def test_letters_are_not_treated_as_shortcuts(self) -> None:
        ui = make_prompt_ui()
        for ch in "hello lqH L":
            ui._handle_prompt(ch)
        self.assertTrue(ui.prompt_active)
        self.assertEqual(ui.prompt_input, "hello lqH L")

    def test_backspace_only_removes_characters(self) -> None:
        ui = make_prompt_ui()
        ui._handle_prompt("a")
        ui._handle_prompt("\x7f")
        self.assertEqual(ui.prompt_input, "")
        ui._handle_prompt("h")
        ui._handle_prompt("\b")
        self.assertEqual(ui.prompt_input, "")

    def test_enter_submits_input(self) -> None:
        ui = make_prompt_ui()
        received: list[str] = []
        ui.prompt_callback = received.append
        for ch in "readme":
            ui._handle_prompt(ch)
        ui._handle_prompt("\n")
        self.assertFalse(ui.prompt_active)
        self.assertEqual(received, ["readme"])

    def test_escape_cancels_without_callback(self) -> None:
        ui = make_prompt_ui()
        received: list[str] = []
        ui.prompt_callback = received.append
        ui._handle_prompt("abc")
        ui._handle_prompt("\x1b")
        self.assertFalse(ui.prompt_active)
        self.assertEqual(received, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
