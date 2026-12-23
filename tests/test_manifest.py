"""Validate shortcut targets through the same entry point as catalog builds."""

import unittest

from registry.manifest import validate_manifest


class KeybindingTests(unittest.TestCase):
    def validate(self, **target):
        validate_manifest({
            "manifestVersion": 1,
            "type": "declarative",
            "id": "acme.example",
            "name": "Example",
            "version": "1.0.0",
            "winc": ">=0.3.1030",
            "license": "MIT",
            "contributes": {"keybindings": [{"key": "alt+l", **target}]},
        })

    def test_editor_steps(self):
        self.validate(steps=[{"command": "copyReference"}])
        self.validate(steps=[
            {"command": "cursorLineEnd"},
            {"snippet": ";"},
            {"snippet": ["first", "second"]},
            {"command": "snippet:acme.example.name"},
        ])

    def test_invalid_steps(self):
        for steps in (
            [], "copy", [None], [{}], [{"command": ""}], [{"snippet": [42]}],
            [{"command": "copy", "snippet": "x"}], [{"command": "copy", "key": "a"}],
            [{"steps": [{"command": "copy"}]}], [{"command": "acme.example.run"}],
            [{"command": "dialog:acme.example.pick"}],
        ):
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                self.validate(steps=steps)

    def test_exactly_one_target(self):
        self.validate(command="acme.example.run")
        self.validate(snippet="x")
        for other in ({"command": "copy"}, {"snippet": "x"}):
            with self.subTest(other=other), self.assertRaises(ValueError):
                self.validate(steps=[{"command": "copy"}], **other)
