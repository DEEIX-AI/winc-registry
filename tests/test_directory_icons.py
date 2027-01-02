"""Check folder icon manifests and referenced assets through catalog generation."""

import json
import unittest

from registry.catalog import describe


class DirectoryIconTests(unittest.TestCase):
    def test_directory_icons_require_referenced_svg(self):
        registration = f"""
repository = "acme/examples"
owner_id = 10
repository_id = 20
path = "plugins/example"
version = "1.0.0"
commit = "{'a' * 40}"
"""
        manifest = {
            "manifestVersion": 1,
            "type": "declarative",
            "id": "acme.example",
            "name": "Example",
            "version": "1.0.0",
            "winc": ">=0.4.1",
            "license": "MIT",
            "contributes": {
                "directoryIcons": [{"icon": "icons/folder.svg", "directoryNames": ["src", "tests"]}],
            },
        }
        files = {
            "plugin.json": json.dumps(manifest).encode(),
            "LICENSE": b"MIT",
            "README.md": b"Example",
            "icons/folder.svg": b'<svg xmlns="http://www.w3.org/2000/svg"/>',
        }
        _, detail = describe(registration, files, "2026-12-29T00:00:00Z")
        self.assertEqual(json.loads(detail)["manifest"], manifest)

        del files["icons/folder.svg"]
        with self.assertRaisesRegex(ValueError, "Missing referenced file — icons/folder.svg"):
            describe(registration, files, "2026-12-29T00:00:00Z")
