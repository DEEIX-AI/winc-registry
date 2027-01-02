"""Validate the plugin metadata required by Winc Registry."""

import json

from jsonschema import Draft202012Validator

from . import ROOT

SCHEMA = json.loads((ROOT / "schemas/plugin.schema.json").read_bytes())
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA)


def parse_manifest(data):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate manifest key — {key}")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f"Invalid JSON value — {value}")

    return json.loads(data, object_pairs_hook=unique_keys, parse_constant=invalid_constant)


def ensure_supported(manifest):
    if not isinstance(manifest, dict):
        raise TypeError("Invalid plugin manifest")
    if type(manifest.get("manifestVersion")) is not int or manifest["manifestVersion"] != 1:
        raise ValueError("Unsupported manifest version")
    kind = manifest.get("type")
    if kind not in ("declarative", "code"):
        raise ValueError("Invalid plugin type")
    if kind == "code":
        if "main" not in manifest:
            raise ValueError("Code plugin requires main")
    elif "main" in manifest:
        raise ValueError("Declarative plugin cannot declare main")


def validate_programs(manifest, repository):
    main = manifest["main"]
    releases = f"https://github.com/{repository}/releases/download/".casefold()
    if any(not item["url"].casefold().startswith(releases) for item in main["binaries"].values()):
        raise ValueError(f"Prebuilt programs must come from a release of {repository}")
    platforms = main.get("platforms") or manifest.get("platforms") or ("macos", "linux", "windows")
    expected = {f"{platform}-{arch}" for platform in platforms for arch in ("arm64", "x64")}
    if missing := sorted(expected - main["binaries"].keys()):
        raise ValueError("Missing prebuilt programs — " + ", ".join(missing))


def validate_agent_names(entries):
    """Winc matches aliases across entries after folding case and removing one launcher suffix."""
    seen = set()
    for entry in entries:
        for name in entry["names"]:
            key = name.lower()
            if key.endswith((".exe", ".cmd", ".ps1")):
                key = key.rsplit(".", 1)[0]
            if key in seen:
                raise ValueError(f"Duplicate agent name — {name}")
            seen.add(key)


def validate_manifest(manifest, *, repository=None):
    ensure_supported(manifest)
    error = next(VALIDATOR.iter_errors(manifest), None)
    if error:
        raise ValueError(f"Invalid plugin manifest — {error.json_path}: {error.message}")
    validate_agent_names(manifest.get("contributes", {}).get("agentIcons", []))
    if manifest["type"] == "code":
        validate_programs(manifest, repository)


def program_rows(plugin, old, new):
    before, after = (item.get("main", {}).get("binaries", {}) for item in (old, new))
    rows = []
    for target in sorted(before.keys() | after.keys()):
        if before.get(target) != after.get(target):
            cells = [
                f"{item['url']}<br>`{item['sha256']}`" if item else "—"
                for item in (before.get(target), after.get(target))
            ]
            rows.append(f"| `{plugin}` | {target} | {' | '.join(cells)} |")
    return rows
