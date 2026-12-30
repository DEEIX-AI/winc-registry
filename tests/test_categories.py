"""Category fallback must not change the pinned plugin or its original manifest."""

import json
import tomllib
import unittest

from registry import SCHEMA, VALIDATOR, community
from registry.catalog import describe
from registry.manifest import SCHEMA as MANIFEST_SCHEMA
from registry.release import check_versions

REGISTRATION = f"""
repository = "acme/examples"
owner_id = 10
repository_id = 20
path = "plugins/example"
version = "1.0.0"
commit = "{'a' * 40}"
"""


def build(manifest_categories=None, fallback=None):
    manifest = {
        "manifestVersion": 1,
        "type": "declarative",
        "id": "acme.example",
        "name": "Example",
        "version": "1.0.0",
        "winc": ">=0.4.0",
        "license": "MIT",
    }
    if manifest_categories is not None:
        manifest["categories"] = manifest_categories
    registration = REGISTRATION
    if fallback is not None:
        registration += f"categories = {json.dumps(fallback)}\n"
    files = {"plugin.json": json.dumps(manifest).encode(), "LICENSE": b"MIT", "README.md": b"Example"}
    item, data = describe(registration, files, "2026-12-28T00:00:00Z")
    return item, json.loads(data)


class CategoryTests(unittest.TestCase):
    def test_registration_follows_manifest_vocabulary(self):
        field = SCHEMA["properties"]["categories"]
        self.assertEqual(field["items"], MANIFEST_SCHEMA["properties"]["categories"]["items"])
        reg = tomllib.loads(REGISTRATION)
        for invalid in ("tools", [], ["unknown"], ["tools", "tools"], ["tools", 3]):
            with self.subTest(invalid=invalid):
                self.assertFalse(VALIDATOR.is_valid(reg | {"categories": invalid}))

    def test_manifest_wins_without_combining_lists(self):
        item, detail = build(["viewers", "tools"], ["themes"])
        self.assertEqual(item["categories"], ["viewers", "tools"])
        self.assertEqual(item["categories"], detail["manifest"]["categories"])

    def test_fallback_preserves_missing_and_empty_source_fields(self):
        for original in (None, []):
            with self.subTest(original=original):
                old, old_detail = build(original)
                if original is None:
                    self.assertNotIn("categories", old)
                else:
                    self.assertEqual(old["categories"], [])
                new, new_detail = build(original, ["languages", "snippets"])
                self.assertEqual(new["categories"], ["languages", "snippets"])
                self.assertEqual(old_detail["manifest"], new_detail["manifest"])
                self.assertEqual(old["download"], new["download"])
                self.assertNotEqual(old["registrationSha256"], new["registrationSha256"])
                check_versions({old["id"]: old}, [new], ())
                rows, _, errors = community.compare(
                    {old["id"]: tomllib.loads(old_detail["registration"])},
                    {new["id"]: tomllib.loads(new_detail["registration"])},
                )
                self.assertFalse(errors)
                self.assertIn("Fallback categories", rows[0])
