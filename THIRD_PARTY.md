# Imported skills

This is a private snapshot of the user's installed engineering skills. Original instructions, resources and any supplied license files are retained. `skill-sources.json` identifies source groups and entrypoint hashes.

This repository does not grant a new license to imported content or claim authorship of it. Missing license files are not an assertion of redistribution rights. Keep the repository private; review provenance and licenses before publishing or distributing outside the account.

Codex's bundled system skills and remote/account plugin caches are not vendored. External packages are referenced by their normal package/marketplace identifiers and licenses.

## Superpowers verification skill

`verification-before-completion` is imported unchanged from `obra/superpowers` at commit `8ca22dba9a94f28898bbce59f2537ff4d87c747d` (`skills/verification-before-completion`). Copyright (c) 2025 Jesse Vincent; MIT license. The upstream license is retained beside its `SKILL.md`. The standalone verification and review-reception skills are included; the full Superpowers plugin is not installed.

## Additional debugging and review skills

- `diagnosing-bugs`: imported unchanged from `mattpocock/skills` at commit `d81f3a183412e71a5b1e84ca21bc1a35eea03a60`, path `skills/engineering/diagnosing-bugs`. Copyright (c) 2026 Matt Pocock; MIT license retained in the skill folder.
- `receiving-code-review`: imported unchanged from `obra/superpowers` at commit `8ca22dba9a94f28898bbce59f2537ff4d87c747d`, path `skills/receiving-code-review`. Copyright (c) 2025 Jesse Vincent; MIT license retained in the skill folder.

## Trail of Bits property-based testing

`property-based-testing` by Trail of Bits is imported from `trailofbits/skills` at commit `82fe8226252622fa807643bdca1710901198553a`, path `plugins/property-based-testing/skills/property-based-testing`, under CC-BY-SA-4.0. The license and attribution are retained in its `LICENSE` and `NOTICE.md`. The Codex adaptation removes only `effort: low` from the entrypoint; the unmodified original is retained as `UPSTREAM-SKILL.md`. The adaptation remains under CC-BY-SA-4.0. Other references and assets are unchanged.

## Anthropic MCP builder

`mcp-builder` is imported unchanged from `anthropics/skills` at commit `8a1541c4a3ffa5a20a5a91de0dcf3f0bab1d1ef4`, path `skills/mcp-builder`. Copyright 2026 Anthropic, PBC.; Apache-2.0. The upstream `LICENSE.txt`, reference documentation and optional evaluation helpers are retained. No full Anthropic plugin or credentials are included.

## Portable video profile

The separate `video/` profile records sources and modifications in `video/profile.json`, with MIT/Apache licenses in `video/licenses/` and the research toolkit’s retained `LICENSE-varg`. The Remotion skill source is not vendored: its pinned upstream archive URL and SHA-256 are in `video/external.json`, and the user installer fetches it directly. ChatCut account/plugin caches and creator project assets are not included. Do not interpret existing private-snapshot wording as a license to redistribute other content.

## ContentFries YouTube thumbnails

youtube-thumbnails is imported unchanged from https://github.com/ContentFries/skills at af591db4b143bb87032d6c7f23105da095826fdd; copyright 2026 ContentFries, MIT. The original LICENSE is retained beside SKILL.md.
