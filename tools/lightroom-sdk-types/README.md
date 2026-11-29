# lightroom-sdk-types

**LuaLS type stubs for the Lightroom Classic SDK**

Provides `---@meta` annotations for all 59 public modules of the Adobe Lightroom Classic SDK, enabling type checking and autocompletion in editors powered by [LuaLS (lua-language-server)](https://github.com/LuaLS/lua-language-server).

---

## Features

- Full coverage of the Lightroom Classic SDK (see [SDK Version](#sdk-version) below)
- 59 modules: `LrApplication`, `LrCatalog`, `LrPhoto`, `LrExportSession`, and more
- Lua 5.1 compatible (Adobe's embedded Lua runtime)
- Works with any LuaLS-powered editor (VS Code, Cursor, Windsurf, etc.)

---

## Installation

### Option A — VS Code Extension (recommended)

Search for **"lightroom-sdk-types"** in the Extensions panel and install.

LuaLS will automatically recognize the stubs — no configuration needed.

### Option B — Manual (`.luarc.json`)

1. Clone or download this repository
2. Add to your plugin's `.luarc.json`:

```json
{
  "workspace.library": [
    "/path/to/lightroom-sdk-types/types"
  ]
}
```

---

## Usage

Once installed, LuaLS provides full type information for all Lightroom SDK APIs:

```lua
local LrApplication = import 'LrApplication'
local LrPhoto       = import 'LrPhoto'

-- Autocompletion and type checking works for all SDK calls
local catalog = LrApplication.activeCatalog()
local photos  = catalog:getAllPhotos()

for _, photo in ipairs(photos) do
  local path = photo:getRawMetadata('path')  -- string
end
```

---

## Coverage

| Module | Description |
|---|---|
| `LrApplication` | Application-level functions |
| `LrCatalog` | Catalog access and write operations |
| `LrPhoto` | Photo metadata and operations |
| `LrExportSession` | Export session management |
| `LrExportRendition` | Per-photo rendition during export |
| `LrFilterContext` | Export filter provider context |
| `LrDialogs` | Modal dialogs |
| `LrView` | UI view construction |
| `LrPathUtils` | File path utilities |
| `LrTasks` | Async task management |
| `LrLogger` | Logging utilities |
| ... | 59 modules total |

Full list: [`types/`](./types/)

---

## For AI-assisted development

The `types/` stubs are compact (10–20× smaller than the original HTML docs) and can be passed directly to AI coding agents as API context:

```
# Pass only the stubs you need — saves context budget
types/LrPhoto.lua          (~50 lines)  vs  LrPhoto.html (~800 lines)
types/LrExportSession.lua  (~60 lines)  vs  LrExportSession.html (~1000 lines)
```

---

## SDK Version

Covers **Lightroom Classic SDK 6.0 – 15.3** (the range of `@since` versions annotated across `types/`).

Generated from the official Adobe Lightroom Classic SDK documentation.

---

## License

MIT

---

## Disclaimer

This project is an independent, community-maintained tool and is **not affiliated with or endorsed by Adobe Inc.**

Type annotations are derived from the public Lightroom Classic SDK API signatures. Short, factual descriptions (function names, parameter names, types, and brief one-line summaries) may overlap with Adobe's documentation, since there is often only one natural way to describe a given API element. Longer descriptive passages are paraphrased or summarized rather than reproduced verbatim.

Adobe, Lightroom, and related marks are trademarks of Adobe Inc.
