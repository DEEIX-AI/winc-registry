# Winc plugin specification v1

English · [简体中文](README.zh-CN.md) · [Registration guide](../../.github/CONTRIBUTING.md)

Winc Registry accepts declarative and code plugins. The [manifest schema](../../schemas/plugin.schema.json) defines the plugin’s metadata and contributions. The [registration schema](../../schemas/registration.schema.json) defines how the registry pins the source.

## Repository layout

Official and community repositories use one directory per plugin, even when the repository contains a single plugin.

```text
plugins/
└── example/
    ├── plugin.json
    ├── README.md
    ├── LICENSE
    ├── README.zh-CN.md   # optional
    ├── CHANGELOG.md      # optional
    └── locales/          # optional
```

Keep all referenced files inside the plugin directory. Each plugin has its own ID, version and license. The root README describes the repository. A plugin’s README describes its features, requirements and usage.

## Manifest

Write `plugin.json` as UTF-8 JSON with unique keys. All seven fields below are required.

```json
{
  "manifestVersion": 1,
  "type": "declarative",
  "id": "acme.example",
  "name": "Example",
  "version": "1.0.0",
  "winc": ">=0.2.713",
  "license": "MIT"
}
```

| Field | Rule |
| --- | --- |
| `manifestVersion` | Integer `1`. Registry rejects missing and unknown versions. |
| `type` | `declarative` or `code`. A declarative plugin declares features in `contributes` and omits top-level `main`. A code plugin requires `main` and follows the [code plugin rules](#code-plugins). |
| `id` | Globally unique. Use at least two dot-separated segments of lowercase letters, digits, `_` or `-`. The `winc.*` namespace belongs to official plugins. |
| `name` | Non-empty display name. |
| `version` | SemVer matching the registration exactly. |
| `winc` | Comma-separated version constraints. All must match. Use `>=`, `>`, `<=`, `<` or `=` with a full SemVer. A bare version requires an exact match. |
| `license` | Non-empty license declaration, at most 512 characters. Use an SPDX expression when available. |

Optional fields include `description`, `permissions`, `platforms`, `requires`, `categories` and `contributes`. Each contribution type must appear in the schema. Registry stores the original manifest in the plugin details. Winc filters plugins by the index’s `categories`. A plugin may belong to several categories. The index uses the manifest’s non-empty list first. When the list is missing or empty, the registration can supply fallback categories. The lists are never combined.

## Code plugins

A code plugin runs a prebuilt program on the user’s computer. `main.binaries` lists one ZIP archive for each supported system on `arm64` and `x64`, with its `url`, `sha256` and `size`.

- Publish the archives in a GitHub release of the registered repository.
- Keep the complete source of the program in the same repository and build the archives from it with GitHub Actions. Link the workflow run in the registration PR.
- Describe the data the program reads, stores and sends to other services in the README.

Community code plugins appear in the marketplace of Winc versions later than 0.4.0. They cannot be the `replacement` of another plugin.

## Terminal tab icons

Use a built-in icon such as `winc:code` to follow the theme, or a relative path to an SVG inside the plugin directory (up to 16 KiB) to keep its original colors.

**Automatic matching.** Declarative and code plugins can register icons in `plugin.json` without starting a plugin process.

```json
{
  "contributes": {
    "agentIcons": [
      { "names": ["pi", "pi-cli"], "icon": "icons/pi.svg" }
    ]
  }
}
```

Each entry takes 1 to 128 names of 1 to 32 ASCII letters, digits or `_.+-` characters. Winc ignores case and removes one trailing `.exe`, `.cmd` or `.ps1`. The resulting names must be nonempty and unique across the manifest. For example, `Pi.EXE` and `pi` conflict.

Winc checks the OSC 7501 `app`, the program launched by `winc/openTerminal`, the foreground process and the running shell command, in that order. For each name, the first enabled plugin with a usable icon takes precedence over Winc’s built-in mapping. Renaming the tab does not affect matching. The automatic icon clears when the agent exits.

**One terminal.** When `winc/initialize` reports `capabilities.revision` 49 or later, a code plugin can pass `icon` to `winc/openTerminal`. This request accepts SVG paths of up to 1024 UTF-8 bytes. The plugin still needs permission to run the program. By default, the terminal opens in the foreground, so the request must follow a user interaction with the plugin within 5 seconds.

```json
{ "argv": ["pi"], "title": "Review", "icon": "winc:code" }
```

An explicit icon overrides automatic matching and stays with the tab after the program exits. Omit `icon` or pass `null` for automatic matching. An invalid icon or unreadable SVG fails the request with error `-32602` for `icon`.

## Localized descriptions

Provide a default `README.md` in any language. Use `README.<locale>.md` for translations, such as `README.zh-CN.md` or `README.zh-Hant-TW.md`. Each file must contain non-empty UTF-8 text up to 1 MiB. Official plugins provide an English default and Simplified Chinese translation.

Clients select an exact locale match, then the language alone, then the default. Render Markdown as untrusted content. Registry details store these files under `readmes.default` and their locale keys. Interface translations use string maps in `locales/<locale>.json`.

## Licensing and credit

The registry uses the [MIT License](../../LICENSE). Each plugin includes its own non-empty UTF-8 `LICENSE` file of at most 1 MiB and all required third-party notices. Plugins in one repository can use different licenses. Keep the license text consistent with the manifest.

List authors explicitly in the registration. Repository ownership and commit history alone do not establish authorship.

## Identity and distribution

Each registration pins a directory to a full commit SHA. Published versions cannot change file contents. A repository rename preserves identity when both GitHub IDs match. A transfer requires proof of authorization, the previous IDs and a higher version. See [plugin status and ownership](../../.github/CONTRIBUTING.md#plugin-status-and-ownership) for withdrawals, revocations and restoration.

Winc reads a trusted `index.json` (16 MiB maximum), downloads the pinned GitHub source archive and verifies the [file digest](../publication.md#catalog-format) for `source.path`. Only that directory is installed. A declarative plugin needs no GitHub release or package upload. For a code plugin, Winc also downloads the program for the current system and verifies its size and SHA-256. Reject unsafe paths, duplicate files, links and digest mismatches. Verify `detailSha256` before using a separate detail file.

## Validation

- Registry checks repository identity, commit history, version consistency, manifest structure, required files, translations and references to themes, grammar fragments, snippets, interface languages, file icons, button icons and agent icons. It verifies catalog and file digests without running plugin commands.
- Maintainers review the source, license, commands, permissions, prebuilt programs and external dependencies.
- Winc checks runtime constraints, compatibility and local tools when loading a plugin.
