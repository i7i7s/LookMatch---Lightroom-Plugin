# Agent skills for this project

| Skill | Source | License | Purpose |
|---|---|---|---|
| `adobe-plugin-development` | [kevinkiklee/adobe-plugin-skills](https://github.com/kevinkiklee/adobe-plugin-skills) | MIT | Lightroom Classic SDK reference (Lua 5.1, Info.lua, LrExportSession, LrDevelopController, develop parameter catalog, pitfalls) |
| `raw-photo-lightroom-preset` | [Automaat/lightroom-mcp](https://github.com/Automaat/lightroom-mcp) (`skills/`) | MIT | Closed-loop editing discipline and a validated `.xmp` preset generator |
| `lookmatch-engine` | written for this repo | – | Engine contract, slider ranges, and analysis conventions from `PRD.md` |

Vendored on 2026-11-28 from each repo's default branch. To update, re-copy from the source repo. Only `SKILL.md` and its referenced files are kept.

Also vendored: `tools/lightroom-sdk-types` ([syrup-murayama/lightroom-sdk-types](https://github.com/syrup-murayama/lightroom-sdk-types), MIT). These are LuaLS type stubs for autocomplete and are wired up in `.luarc.json`.
