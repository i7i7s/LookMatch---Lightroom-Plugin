# Lightroom Classic SDK Reference

Adobe LrC 15.3 SDK. Lua 5.1.5 sandbox. Use-case organized deep reference for plugin development.

**Load this file when:** building export/publish services (including programmatic export via LrExportSession and the publish callback catalog), working with catalog/photo APIs, building plugin UIs, wiring develop-parameter observation, applying develop presets, or needing the full develop parameter list.

---

## 1. Building a Plugin

### Info.lua Manifest — Complete Field Reference

Every plugin requires an `Info.lua` file at the root of its `.lrdevplugin` directory. This file runs in a restricted environment — only `string` namespace, `LOC()`, `WIN_ENV`/`MAC_ENV`, and `_VERSION` are available. No `import` or `require`.

```lua
return {
  LrSdkVersion = 15.0,
  LrSdkMinimumVersion = 6.0,
  LrToolkitIdentifier = "com.example.myplugin",
  LrPluginName = "My Plugin",
  LrLibraryMenuItems = {
    { title = "My Plugin", file = "ShowDialog.lua" }
  },
  VERSION = { major=1, minor=0, revision=0, build="1" }
}
```

| Field | Type | Req | SDK | Notes |
|---|---|---|---|---|
| LrSdkVersion | number | yes | 1.3 | Target SDK version (e.g. 15.0) |
| LrSdkMinimumVersion | number | no | 1.3 | Minimum SDK the plugin supports |
| LrToolkitIdentifier | string | yes | 1.3 | Unique reverse-domain ID |
| LrPluginName | string | yes | 2.0 | Display name in Plugin Manager |
| LrPluginInfoProvider | string | no | 2.0 | Script for Plugin Manager dialog customization |
| LrPluginInfoUrl | string | no | 2.0 | URL shown in Plugin Manager |
| LrInitPlugin | string | no | 2.0 | Script run when plugin loads (on-demand or startup) |
| LrForceInitPlugin | boolean | no | 4.0 | If true, LrInitPlugin runs at app startup |
| LrShutdownPlugin | string | no | 3.0 | Script on user-initiated unload |
| LrShutdownApp | string | no | 4.0 | Script on app exit (shutdown proceeds after 10s without progress) |
| LrEnablePlugin | string | no | 3.0 | Script when plugin is re-enabled |
| LrDisablePlugin | string | no | 3.0 | Script when plugin is disabled |
| LrExportMenuItems | table | no | 1.3 | File > Plug-in Extras menu items |
| LrLibraryMenuItems | table | no | 1.3 | Library > Plug-in Extras menu items |
| LrHelpMenuItems | table | no | 3.0 | Help > Plug-in Extras menu items |
| LrExportServiceProvider | table | no | 1.3 | Export/publish service definitions |
| LrExportFilterProvider | table | no | 2.0 | Export filter (post-process) definitions |
| LrMetadataProvider | string | no | 2.0 | Custom metadata definition script |
| LrMetadataTagsetFactory | table | no | 2.0 | Custom metadata tagset(s) |
| URLHandler | string | no | 4.0 | Script file returning `{ URLHandler = function(url) ... }` for `lightroom://` URLs |
| VERSION | table | no | 2.0 | `{ major, minor, revision (numbers), build (string), display (string?) }` — optional `display` overrides the shown format |
| LrAlsoUseBuiltInTranslations | boolean | no | 3.0 | Fall back to SDK's built-in translations |
| LrLimitNumberOfTempRenditions | boolean | no | 5.0 | If true, LrC throttles temp rendition files on disk during export; plugin must delete each temp rendition when done |

### Plugin Lifecycle

**Loading sequence:**
1. `Info.lua` is evaluated (restricted environment)
2. If `LrForceInitPlugin = true`, `LrInitPlugin` script runs at app startup
3. Otherwise, `LrInitPlugin` runs on-demand when plugin is first needed
4. Menu item scripts run when user selects them

**Shutdown protocol:**
`LrShutdownApp` script must return a table:
```lua
return {
  LrShutdownFunction = function(doneFunction, progressFunction)
    -- perform cleanup; call progressFunction(percent 0..1, message) to report progress
    -- if 10s pass WITHOUT progress reported, LrC assumes the task hung and shutdown proceeds
    -- each progressFunction call extends the window; call doneFunction() when finished
    doneFunction()
  end
}
```
**Warning:** `LrDialogs` namespace is NOT available during `LrShutdownApp`. Do not attempt to show dialogs during shutdown.

**Enable/disable:** `LrEnablePlugin` and `LrDisablePlugin` scripts run when the user toggles the plugin in Plugin Manager. Use these to start/stop background tasks (e.g. socket listeners).

### Installation Paths

| Platform | Path |
|---|---|
| macOS (user) | `~/Library/Application Support/Adobe/Lightroom/Modules/` |
| macOS (all users) | `/Library/Application Support/Adobe/Lightroom/Modules/` |
| Windows (user) | `%APPDATA%\Adobe\Lightroom\Modules\` |
| Windows (all users) | `%PROGRAMFILES%\Adobe\Lightroom\Modules\` (not in official docs) |

Auto-loaded plugins (in Modules folder) cannot be removed via Plugin Manager, only disabled (the Remove button is dimmed). Auto-install locations suit installers that also ship a helper app.

### Packaging & Delivery

- Package `Info.lua` + all Lua scripts in a single folder with the suffix **`.lrplugin`** (e.g. `MyPluginName.lrplugin`). The folder can live anywhere on disk — users add it via Plugin Manager's **Add** button and enable/disable/reload/remove it from the same dialog.
- **macOS:** `.lrplugin` is treated as a package (looks like a single file in Finder). Use **`.lrdevplugin`** during development — LrC recognizes it but Finder keeps it browsable — then rename to `.lrplugin` for delivery.
- Plug-in Author Tools (in Plugin Manager): **Reload Plug-in**, plus a "Reload plug-in on each export" checkbox recommended for plugin authors.

### Lua 5.1.5 Sandbox

**Available globals:** assert, dofile, error, getmetatable, ipairs, load, loadfile, loadstring, next, pairs, pcall, rawequal, rawget, rawset, select, setmetatable, tonumber, tostring, type, unpack

**NOT available:** collectgarbage, gcinfo, getfenv, module, newproxy, package, setfenv

**Available namespaces:**
- `io` — full file I/O
- `math` — full math library
- `string` — full string library (also available in Info.lua)

**Partially available:**
- `os` — only `clock`, `date`, `time`, `tmpname`
- `table` — no `getn`, `setn`, `maxn`
- `coroutine` — only `canYield`, `running`
- `debug` — only `getinfo`

### SDK Version History

| SDK | LrC | Key Additions |
|---|---|---|
| 1.3 | Original | Core export, LrView, LrTasks, LrHttp |
| 2.0 | — | +filters, +metadata, +tagsets, +pluginInfo (LrFileUtils.readFile is 2.2) |
| 3.0 | — | +publish services, +enable/disable, +help menu |
| 4.0 | — | +LrShutdownApp, +LrForceInitPlugin, +URLHandler, +streaming uploads |
| 5.0 | — | +rendition throttling, +video filters |
| 6.0+ | — | +controller SDK (LrDevelopController, LrSocket, LrSelection) |
| 10.0 | — | +color grading views, +copy/pasteSettings (10.3) |
| 11.0 | — | +mask creation/management |
| 12.1 | — | +bitDepth in getRawMetadata, +addPhoto presets (12.5) |
| 13.2 | — | +altTextAccessibility, +point color, +revealPanel subPanelID |
| 13.3 | — | +lens blur, +updateAISettings |
| 14.1 | — | +spot editing, +goToEyeCorrection |
| 14.3 | — | +LrApplication.shutdown, +LrSelection.removeFromCatalog |
| 14.5 | — | +AI/enhance (toggleEnhance), +hasFilterWithName, +resetFilterWithName |
| 15.0 | — | +haptic observers |
| 15.3 | — | +setEnhance (replaces toggleEnhance), +isAvailableForEditing, +needsUpdateAISettings |

### Debugging

**LrLogger setup:**
```lua
local logger = import 'LrLogger'('MyPlugin')
logger:enable('print')  -- or 'logfile'
logger:info("Plugin loaded")
```

**Log file locations:**
- macOS: `~/Library/Logs/Adobe/Lightroom/LrClassicLogs/`
- Windows: `%LOCALAPPDATA%\Adobe\Lightroom\Logs\LrClassicLogs\`

**Deprecation tracking:** Set `sdkDeprecation.action = "throw"` (exception on each deprecated call) or `"log"` in `config.lua`. For `log`, also define `loggers.AgSdkDeprecation = { logLevel = "info", action = "logfile" }` — output goes to `~/Documents/AgSdkDeprecation.log` (Win: `My Documents`).

---

## 2. Building an Export/Publish Service

### 5-Stage Export Pipeline

1. **Deciding render settings** — `updateExportSettings(exportSettings)` called before rendering starts. Modify format, size, color space here.
2. **Filtering photos** — each filter's `shouldRenderPhoto(exportSettings, photo)` runs per-photo. Return false to skip.
3. **Requesting renditions** — `processRenderedPhotos(functionContext, exportContext)` — the main processing entry. Each filter runs in its own task. **Do NOT create your own task inside this function** — LrC already runs it in a task.
4. **Processing rendered photos** — `rendition:waitForRender()` blocks until upstream completes. Returns `success, pathOrMessage`.
5. **Error reporting and cleanup** — temp files cleaned automatically, error summary shown to user, "Previous Export" collection created.

### Export Service Provider

**Callbacks:** startDialog(propertyTable), endDialog(propertyTable, why) (why: 'ok'/'cancel'/'changedServiceProvider'), sectionsForTopOfDialog(viewFactory, propertyTable), sectionsForBottomOfDialog(viewFactory, propertyTable), updateExportSettings(exportSettings), processRenderedPhotos(functionContext, exportContext)

**Properties:** allowFileFormats (JPEG/PSD/PSB/TIFF/DNG/PNG/JXL/AVIF/ORIGINAL), allowColorSpaces, canExportVideo, exportPresetFields (`{ key, default }` pairs), hideSections/showSections, supportsIncrementalPublish

### Export Processing Loop

```lua
function exportServiceProvider.processRenderedPhotos(functionContext, exportContext)
  exportContext:configureProgress{
    title = "Exporting photos",
    renderPortion = 0.5,  -- optional [0..1]: progress reaches this fraction when all renditions are done
  }

  for i, rendition in exportContext:renditions{ stopIfCanceled = true } do
    local success, pathOrMessage = rendition:waitForRender()
    if success then
      -- pathOrMessage is the temp file path
      local photoId = uploadToService(pathOrMessage)
      rendition:recordPublishedPhotoId(photoId)
      rendition:recordPublishedPhotoUrl("https://example.com/photo/" .. photoId)
      LrFileUtils.delete(pathOrMessage)
    else
      rendition:uploadFailed(pathOrMessage)
    end
  end
end
```

### Programmatic Export — LrExportSession

Run an export without the Export dialog (the standard way to get freshly-rendered pixels for analysis pipelines):

```lua
local LrExportSession = import 'LrExportSession'

LrTasks.startAsyncTask(function()
  local session = LrExportSession {
    photosToExport = { photo },       -- required
    exportSettings = {                -- required; same LR_* keys the Export dialog produces
      LR_format = "JPEG",
      LR_jpeg_quality = 0.9,
      LR_export_colorSpace = "sRGB",
      LR_size_doConstrain = true,
      LR_size_resizeType = "wh",
      LR_size_maxWidth = 1024, LR_size_maxHeight = 1024,
      LR_export_destinationType = "specificFolder",
      LR_export_destinationPathPrefix = tempDir,
      LR_export_useSubfolder = false,
      LR_collisionHandling = "overwrite",
    },
  }
  for _, rendition in session:renditions() do
    local ok, pathOrMessage = rendition:waitForRender()
    if ok then processFile(pathOrMessage) end
  end
end)
```

- Constructor takes named arguments; **both are required**.
- `doExportOnCurrentTask()` blocks the calling async task until all renditions render; `doExportOnNewTask()` returns immediately; iterating `renditions()` yourself (above) gives per-file control.
- `renditions{ exportContext?, progressScope?, renderProgressPortion?, stopIfCanceled? }` — `stopIfCanceled` is ignored without a `progressScope`.
- Other members: `photosToExport()` iterator (snapshot taken at call time), `removePhoto(photo)` (unlike `rendition:skipRender()`, removed photos vanish from later iterations), `renditionsForFilter(params)` (SDK 2.0), `countRenditions()`, `session.catalog`.

### Export Property Keys

**Format:** LR_format (JPEG/PSD/PSB/TIFF/DNG/PNG/JXL/AVIF/ORIGINAL — the Guide PDF's JPEG/PSD/TIFF/DNG/ORIGINAL list is stale; LuaDoc has the full set), LR_export_colorSpace (sRGB/AdobeRGB/ProPhotoRGB), LR_export_bitDepth (8/16 — TIFF or PSD only), LR_jpeg_quality ([0..1], 1 = best), LR_jpeg_useLimitSize + LR_jpeg_limitSize (KB), LRtiff_compressionMethod (sic — no underscore after "LR"; compressionMethod_None/LZW/ZIP), LR_DNG_previewSize (none/medium/large), LR_DNG_compatability (sic), LR_DNG_conversionMethod (preserveRAW/convertToLinear), LR_DNG_embedRAW

**Sizing:** LR_size_doConstrain, LR_size_doNotEnlarge, LR_size_resizeType (wh/dimensions/longEdge/shortEdge/megapixels), LR_size_maxWidth / LR_size_maxHeight (in LR_size_units: inch/cm/pixels), LR_size_megapixels, LR_size_resolution + LR_size_resolutionUnits (inch/cm)

**Output:** LR_outputSharpeningOn, LR_outputSharpeningMedia (screen/matte/glossy), LR_outputSharpeningLevel (1-3), LR_useWatermark, LR_watermarking_id (existing preset ID — watermark presets cannot be created programmatically), LR_cantExportBecause (set to disable export with message; nil to re-enable)

**Destination:** LR_export_destinationType (chooseLater/desktop/documents/home/pictures/sourceFolder/specificFolder/tempFolder), LR_export_destinationPathPrefix (destination folder), LR_export_useSubfolder + LR_export_destinationPathSuffix (subfolder name; not with tempFolder), LR_collisionHandling (ask/rename/overwrite/skip), LR_reimportExportedPhoto ("Add to This Catalog"), LR_reimport_stackWithOriginal (only with sourceFolder and no subfolder)

**File naming:** LR_renamingTokensOn, LR_tokens ({{token}} template string), LR_tokenCustomString, LR_initialSequenceNumber, LR_extensionCase (uppercase/lowercase)

**Metadata & misc:** LR_embeddedMetadataOption (copyrightOnly/copyrightAndContactOnly/allExceptCameraInfo/all — supersedes LR_minimizeEmbeddedMetadata), LR_metadata_keywordOptions (lightroomHierarchical/flat), LR_removeLocationMetadata, LR_includeVideoFiles (requires canExportVideo = true), LR_exportFiltersFromThisPlugin (table: filterID → stack index)

**Publish-only (settings table):** LR_publish_connectionName, LR_isExportForPublish (read-only — true when running as publish), LR_editingExistingPublishConnection, LR_publishService; collection-settings dialog specials: LR_canSaveCollection, LR_liveName, LR_canEditName

### Publish Service Provider — Callback Catalog

Publish services are export services (declared via `LrExportServiceProvider`) with extra callbacks; all export-provider hooks also apply. Every callback receives `publishSettings` first. Publish services **cannot create presets**. "Blocking" callbacks run on the UI thread — keep them cheap.

**Publishing & deletion:**
- `processRenderedPhotos(functionContext, exportContext)` — the upload loop (shared with export)
- `deletePhotosFromPublishedCollection(publishSettings, arrayOfPhotoIds, deletedCallback, localCollectionId)` — call `deletedCallback(photoId)` for each confirmed remote deletion
- `deleteFirstOnPublish()` — return true to delete removed photos from the service *before* publishing new/updated ones (SDK 4.0)
- `shouldDeletePhotosFromServiceOnDeleteFromCatalog(publishSettings, nPhotos)` — return "ignore"/"cancel"/"delete"/nil (nil → built-in dialog); actual deletion still flows through deletePhotosFromPublishedCollection
- `imposeSortOrderOnPublishedCollection(publishSettings, info, remoteIdSequence)` — mirror "User Order" sorting to the service after each publish
- `shouldReverseSequenceForPublishedCollection(publishSettings, collectionInfo)` — return true to publish in reverse order

**Collections:**
- `getCollectionBehaviorInfo(publishSettings)` — return `{ defaultCollectionName ("untitled"), defaultCollectionCanBeDeleted (true), canAddCollection (true), maxCollectionSetDepth (0 = no collection sets) }`
- `viewForCollectionSettings(f, publishSettings, info)` / `viewForCollectionSetSettings(...)` (blocking) — add controls to the create/edit dialog; `info.collectionSettings` is an LrObservableTable persisted with the collection (numbers/strings/Booleans; specials LR_canSaveCollection, LR_liveName, LR_canEditName); return one view
- `updateCollectionSettings(publishSettings, info)` / `updateCollectionSetSettings(...)` — user committed collection settings; push them to the service (not called on cancel)
- `endDialogForCollectionSettings(publishSettings, info)` / `endDialogForCollectionSetSettings(...)` (blocking; why = "ok"/"cancel") — cleanup only; do server updates in updateCollectionSettings
- `validatePublishedCollectionName(proposedName)` (blocking) — return `(ok, reason)`; cheap local checks only
- `renamePublishedCollection(publishSettings, info)` / `reparentPublishedCollection(...)` / `deletePublishedCollection(...)` — mirror the change on the service; throw a Lua error to offer the user a revert
- `goToPublishedCollection(publishSettings, info)` / `goToPublishedPhoto(...)` — context-menu jumps; if absent, LrC opens the recorded remote URL

**Comments & ratings:**
- `canAddCommentsToService(publishSettings)` — return true when the connection is live (enables the comment UI)
- `addCommentToPublishedPhoto(publishSettings, remotePhotoId, commentText)` — return true on success
- `getCommentsFromPublishedCollection(publishSettings, arrayOfPhotoInfo, commentCallback)` — call `commentCallback{ publishedPhoto, comments = { { commentId, commentText, dateCreated (Cocoa epoch), username, realname } } }`
- `getRatingsFromPublishedCollection(publishSettings, arrayOfPhotoInfo, ratingCallback)` — call `ratingCallback{ publishedPhoto, rating }` (single number)

**Service lifecycle:**
- `didCreateNewPublishService(publishSettings, info{ connectionName, publishService })` — post-creation initialization
- `didUpdatePublishService(publishSettings, info{ connectionName, nPublishedPhotos, publishService, changedMoreThanName })` — after settings edited
- `shouldDeletePublishService(publishSettings, info)` — customize the confirm; return 'cancel'/'delete'/nil; don't tear down here
- `willDeletePublishService(publishSettings, info)` — after the user confirmed; last chance to remove private data (no UI here)
- `metadataThatTriggersRepublish(publishSettings)` — **callback returning a table** `{ default = bool, rating, title, caption, keywords (export-marked only), customMetadata, ["(plugin ID).*"], ["(plugin ID).(field ID)"] }` controlling "Modified Photos to Re-Publish"

**Properties:** `small_icon` (PNG, max 24px wide × 19px tall), `supportsCustomSortOrder`, `disableRenamePublishedCollection` / `disableRenamePublishedCollectionSet`, `publish_fallbackNameBinding`, `titleForGoToPublishedCollection` / `titleForGoToPublishedPhoto` (the string "disable" dims the item), `titleForPhotoRating`, `titleForPublishedCollection` / `titleForPublishedCollectionSet` / `titleForPublishedSmartCollection` (each with a `_standalone` variant)

### Export Filter Provider

Filters process renditions after the main export service. Each filter sees the output of the previous stage.

```lua
function filterProvider.postProcessRenderedPhotos(functionContext, filterContext)
  for sourceRendition, renditionToSatisfy in filterContext:renditions() do
    local success, pathOrMessage = sourceRendition:waitForRender()
    if success then
      -- pathOrMessage is the input file rendered by the upstream stage
      processFile(pathOrMessage, renditionToSatisfy.destinationPath)
      -- renditionIsDone(true) is called automatically by the iterator if you don't
    else
      renditionToSatisfy:renditionIsDone(false, pathOrMessage)
    end
  end
end
```

Key pattern: `sourceRendition` is the upstream rendition (wait on it, read its rendered file), `renditionToSatisfy.destinationPath` is where the filter must write its output in the exact format requested; report failures with `renditionToSatisfy:renditionIsDone(false, message)`.

---

## 3. Building a Live Develop Visualization

### Architecture — 5-Step Process

Given LrC's severe limitations, the only viable approach for pixel-based visualizations (scopes, histograms, etc.):

1. **Floating dialog** opened from Library/Export menu item
2. **External binary** (compiled C/C++/Rust) that receives image data, decodes it, computes the visualization, and renders to PNG/JPG
3. **`picture` control** in floating dialog displays the result file
4. **`addAdjustmentChangeObserver`** triggers re-export + re-render on slider changes
5. **`selectionChangeObserver`** on the floating dialog for active-photo changes (polling `catalog:getTargetPhoto()` via `LrTasks` is only needed outside floating dialogs)

### Key Challenges

- **Latency**: export -> external process -> render -> display loop adds delay
- **Stale thumbnails**: JPEG thumbnails from `requestJpegThumbnail` may not reflect current develop settings (cached previews)
- **No real-time pixel access**: unlike Photoshop UXP, there is no equivalent to `imaging.getPixels()`
- **Distribution complexity**: external binary adds installation/packaging burden per platform

### Memory Leak Prevention (Non-Negotiable)

LrC runs for hours in a long-lived process. These rules were hard-won through debugging a 40GB memory leak:

#### Rule 1: Frame alternation is mandatory

`f:picture` must receive a *different* file path each update. Writing to the same path causes Lightroom to cache every version internally without releasing.

```lua
local _frameIndex = 0
local function nextScopePath()
  _frameIndex = (_frameIndex + 1) % 2
  return scopeDir .. "/scope_" .. _frameIndex .. ".jpg"
end
```

#### Rule 2: Guard `requestJpegThumbnail` callbacks

Callbacks may fire more than once. After `done = true`, subsequent callbacks must return immediately. Nil out `jpegData` after writing so it can be GC'd. **Must hold a reference** to the returned request object or it may be garbage collected before the callback fires.

```lua
local done = false
local requestObj = photo:requestJpegThumbnail(w, h, function(jpegData, errorMsg)
  if done then return end
  if not jpegData then return end
  done = true
  LrFileUtils.writeFile(tempJpegPath, jpegData)
  jpegData = nil
end)
```

#### Rule 3: Debounce async tasks with a version counter

Without debouncing, slider drags spawn hundreds of coroutines. Use `_settleVersion` / `_adjustVersion` counters and drop stale callbacks:

```lua
local _settleVersion = 0

local function scheduleRerender()
  _settleVersion = _settleVersion + 1
  local myVersion = _settleVersion
  LrTasks.startAsyncTask(function()
    LrTasks.sleep(0.1)  -- settle window
    if myVersion ~= _settleVersion then return end
    -- ... do the work ...
  end)
end
```

Also coalesce with a busy-guard + pending flag so at most one render is queued:

```lua
local _busy = false
local _pending = false

local function maybeRender()
  if _busy then _pending = true; return end
  _busy = true
  LrTasks.startAsyncTask(function()
    repeat
      _pending = false
      renderOnce()          -- export + decode + render + display
    until not _pending
    _busy = false
  end)
end
```

#### Rule 4: No unbounded module-level state

Only fixed-size module-level vars: busy flag, frame index, pending flag, settings hash. Never accumulate items in a list or table at module scope.

#### Rule 5: Clean up temp files on dialog open

Stale temp files from previous runs should be cleared at entry:

```lua
local function cleanup()
  local dir = LrPathUtils.getStandardFilePath('temp') .. '/myplugin'
  if LrFileUtils.exists(dir) then
    LrFileUtils.delete(dir)
  end
  LrFileUtils.createAllDirectories(dir)
end
```

#### Rule 6: `collectgarbage` is unavailable

LrC sandbox blocks `collectgarbage`. There is no manual-GC escape hatch — rules 1-5 are the only defense.

### External Binary Bridge

For pixel-analysis plugins, ship a compiled binary and invoke via `LrTasks.execute()`.

**Platform detection and binary selection:**
```lua
local WIN_ENV = WIN_ENV or (LrShell.pathToMsdosPath ~= nil)
local arch = WIN_ENV and "win-x64"
  or (os.getenv("HOSTTYPE") == "x86_64" and "macos-x64" or "macos-arm64")
local binary = pluginDir .. "/bin/" .. arch .. "/processor" .. (WIN_ENV and ".exe" or "")
```

**Ship per-platform builds:**
- `bin/macos-arm64/processor`
- `bin/macos-x64/processor`
- `bin/win-x64/processor.exe`

**Typical CLI convention** (decode + render two-step):
```bash
# Step 1: Decode image to raw pixels
processor decode --input photo.jpg --output pixels.rgb --width 128 --height 128

# Step 2: Render visualization from raw pixels
processor render --input pixels.rgb --output scope.jpg \
  --width 128 --height 128 --size 512 --density bloom
```

The Lua side calls this via:
```lua
local cmd = string.format('"%s" decode --input "%s" --output "%s" --width %d --height %d',
  binary, inputPath, pixelPath, width, height)
local exitCode = LrTasks.execute(cmd)
```

---

## 4. Working with the Catalog

### LrCatalog — Write Gates

All catalog modifications must happen inside a write gate. Three types:

```lua
local catalog = LrApplication.activeCatalog()

-- Standard write access (creates undo entry)
catalog:withWriteAccessDo("Add keywords", function(context)
  photo:addKeyword(keyword)
end)

-- Private write access (no undo, for plugin-private metadata)
-- Signature: withPrivateWriteAccessDo(func, timeoutParams?) — NO action name
catalog:withPrivateWriteAccessDo(function(context)
  photo:setPropertyForPlugin(_PLUGIN, 'lastSync', os.time())
end)

-- Prolonged write access (long operations, blocks UI)
-- Signature: withProlongedWriteAccessDo(params, timeoutParams)
catalog:withProlongedWriteAccessDo({
  title = "Batch update",
  pluginName = "My Plugin",
  func = function(context, progress)
    -- long-running batch operations; yield periodically with LrTasks.yield()
  end,
}, { timeout = 30 })
```

**Gotchas:**
- On Mac, successive `withWriteAccessDo` calls without user interaction coalesce into a single undo event
- New objects created inside a write gate are not accessible until the gate returns
- `withPrivateWriteAccessDo` does not create undo entries and does not require user confirmation

### Batch Operations

For performance, use batch methods instead of per-photo loops:

```lua
local photos = catalog:getTargetPhotos()
local rawData = catalog:batchGetRawMetadata(photos, { 'path', 'rating', 'uuid' })
local fmtData = catalog:batchGetFormattedMetadata(photos, { 'fileName', 'shutterSpeed' })
local pluginData = catalog:batchGetPropertyForPlugin(photos, _PLUGIN, { 'lastSync' })

for _, photo in ipairs(photos) do
  local info = rawData[photo]
  logger:infof("Photo: %s, rating: %d", info.path, info.rating or 0)
end
```

### Finding Photos — searchDesc

`catalog:findPhotos{ searchDesc = desc }` uses a structured search descriptor:

```lua
local results = catalog:findPhotos{
  searchDesc = {
    {
      criteria = "rating",
      operation = ">=",
      value = 3,
    },
    {
      criteria = "fileFormat",
      operation = "==",
      value = "RAW",
    },
    combine = "intersect",  -- "union", "intersect", "exclude"
  }
}
```

**Plugin metadata search:** Use `sdktext:com.example.myplugin.fieldName` as criteria to search custom metadata fields.

**Tip:** Right-click a smart collection in the Collections panel and choose "Export Smart Collection Settings…" — the `value =` portion of the resulting `.lrsmcol` file is the exact `searchDesc` format LrC uses internally.

### LrCatalog — Method Inventory

**Selection & targets (SDK 3.0):** getTargetPhoto() (nil if none), getTargetPhotos() (selection, else whole filmstrip), getMultipleSelectedOrAllPhotos(), setSelectedPhotos(activePhoto, otherSelectedPhotos), getAllPhotos() (every photo in the catalog; call from an async task)

**Search:** findPhotos{ sort = "captureTime" (default) | "fileName" | "extension", ascending, searchDesc } (SDK 2.0), findPhotoByPath(path, caseSensitivity) (2.0), findPhotoByUuid(uuid) (2.0) — **Gotcha:** LuaDoc names the param `path` but it takes a UUID string — findPhotosWithProperty(pluginId, fieldName, optFieldVersion) (2.0; version 0 = unversioned old fields)

**Import:** addPhoto(path, stackWithPhoto, position 'above'|'below', metadataPresetUUID, developPresetUUID) (write gate; presetUUIDs SDK 12.5), triggerImportUI(path?) (4.0 — opens the import dialog), triggerImportFromPathWithPreviousSettings(path) (4.0 — silent import with last-used settings)

**Keywords (write gate):** createKeyword(keywordName, synonyms, includeOnExport, parent, returnExisting) (3.0; returns false if the keyword exists and returnExisting is false), getKeywords() (root-level keywords), getKeywordsByLocalId(ids) (4.1)

**Collections (write gate to create):** createCollection(name, parent, canReturnPrior), createCollectionSet(name, parent, canReturnPrior), createSmartCollection(name, searchDesc, parent, canReturnPrior), getChildCollections() / getChildCollectionSets() (top level only), getCollectionByLocalIdentifier(id), getPublishedCollectionByLocalIdentifier(id)

**Folders:** getFolders() (root folders), getFolderByPath(path) (no Windows short names)

**Publish:** getPublishServices(pluginId) (nil = all plugins)

**Sources & view:** getActiveSources() / setActiveSources(sources) — collections/sets or folders, never mixed; string constants `catalog.kAllPhotos`, `kQuickCollectionIdentifier`, `kPreviousImport`, `kTemporaryImages`, `kLastCatalogExport`, `kTargetCollection` (kTargetCollection only valid for setActiveSources). getCurrentViewFilter(), setViewFilter(presetIdOrFilterTable) (returns true if the filter changed)

**Batch develop/AI (async task + write gate):** applyDevelopPreset(photos, preset, plugin, presetAmount, updateAISettings), pasteSettings(photos, updateAISettings) (15.3), updateAISettings(photos) (13.3), buildSmartPreviews(photos) (5.0 — returns {created, existed, failed}; may stop early on failure/cancel), deleteAllEmptyMasks(photos) (14.0), getPhotosAvailableForEditing(photos) (15.3 — partitions into available vs. locked-by-background-AI), createVirtualCopies(copyName) (5.0 — copies current selection; new copies become the selection)

**Catalog-level plugin data (3.0):** getPropertyForPlugin(plugin, fieldId), setPropertyForPlugin(plugin, fieldId, value) (write gate; value must be nil/number/string/Boolean; needs no schema declaration) — catalog-wide, distinct from the per-photo variants

**Write-gate assertions (2.0):** assertHasWriteAccess(funcName), assertHasPrivateWriteAccess(funcName) (throw when not inside the corresponding gate); read-only properties `catalog.hasWriteAccess` / `catalog.hasPrivateWriteAccess`

**Misc:** getPath() (absolute path of the .lrcat), getLabelMapToColorName(), type()

### LrPhoto — Core Methods

**Metadata:** getRawMetadata(key), getFormattedMetadata(key), setRawMetadata(key, value) (requires write gate), getPropertyForPlugin(plugin, key), setPropertyForPlugin(plugin, key, value, version) (works from any catalog write gate, including withPrivateWriteAccessDo)

**Develop:** getDevelopSettings() (experimental), applyDevelopPreset(preset, plugin, presetAmount, updateAISettings) (presetAmount 0-200; pass `_PLUGIN` when the preset came from `getDevelopPresetsForPlugin`), applyDevelopSettings(settings, optHistoryName, optFlattenAutoNow) (experimental), copySettings() / pasteSettings(updateAISettings) (SDK 10.3+; the parameter is a boolean, default false — not an options table), quick-develop methods (no `quickDevelopAdjustValue` or `quickDevelopAdjustCrop` — the real methods are `quickDevelopAdjustImage(settingName, size)`, `quickDevelopAdjustWhiteBalance(settingName, amount)`, `quickDevelopSetWhiteBalance(value)`, `quickDevelopSetTreatment(value)`, `quickDevelopCropAspect(aspectRatio)`; LuaDoc also keeps a deprecated typo alias `quickDevelopSetWhiteBalacne`)

**Thumbnails:** requestJpegThumbnail(width, height, callback) — returns request object (hold reference!), buildSmartPreview(), deleteSmartPreview()

**Other:** rotateLeft/rotateRight(), addKeyword/removeKeyword(keyword) (requires write gate), isAvailableForEditing() (SDK 15.3), needsUpdateAISettings() (SDK 15.3), updateAISettings() (SDK 13.3)

### getDevelopSettings — Typo Warnings

The official API has these typos in returned keys. Use exactly as shown:
- `HueAdjustmentMagenha` (not Magenta)
- `LuminanceAdjustmentAque` (not Aqua)
- `Parametriclights` (not ParametricLights — lowercase L)

### getRawMetadata Key Reference

| Key | Type | Notes |
|---|---|---|
| path | string | Current (or last known) file path (SDK 3.0) |
| uuid | string | Persistent photo ID (SDK 3.0) |
| isVirtualCopy | boolean | |
| masterPhoto | LrPhoto | Master photo if virtual copy |
| countVirtualCopies / virtualCopies | number / table | 0 / — if this photo is itself a virtual copy |
| rating | number | nil or number of stars |
| colorNameForLabel | string | red/yellow/green/blue/purple/none |
| pickStatus | number | 1=picked, 0=not set, -1=rejected (SDK 4.0) |
| fileFormat | string | RAW, DNG, JPG, TIFF, PSD, VIDEO |
| width / height | number | Pixel dimensions (uncropped) |
| dimensions / croppedDimensions | table | `{ width, height }` |
| aspectRatio | number | width/height |
| isCropped | boolean | |
| bitDepth | number | SDK 12.1 |
| fileSize | number | Bytes (smart preview size if file offline) |
| shutterSpeed / aperture / isoSpeedRating | number | EXIF capture values |
| focalLength / focalLength35mm / exposureBias | number | EXIF capture values |
| flash | boolean | nil = unknown |
| dateTimeOriginal | number | **Cocoa epoch** — seconds since Jan 1 2001, NOT Unix |
| dateTimeDigitized / dateTime | number | Cocoa epoch |
| dateTimeOriginalISO8601 / dateTimeDigitizedISO8601 / dateTimeISO8601 | string | ISO 8601 — more reliable than Cocoa stamps |
| gps | table | `{ latitude, longitude }` only, or nil — altitude is the separate `gpsAltitude` key |
| gpsAltitude | number | Meters |
| gpsImgDirection | number | Degrees (SDK 6.0) |
| keywords | table | Array of LrKeyword objects (SDK 3.0) |
| isVideo | boolean | SDK 3.0 |
| isInStackInFolder | boolean | |
| stackPositionInFolder | number | |
| stackInFolderIsCollapsed | boolean | |
| countStackInFolderMembers | number | Size of this photo's stack |
| stackInFolderMembers | table | LrPhotos in this photo's stack |
| topOfStackInFolderContainingPhoto | LrPhoto | Top photo of the stack |
| durationInSeconds | number | Video duration (SDK 3.0) |
| trimmedDurationInSeconds | number | Trimmed video duration (SDK 4.1) |
| durationRatio / trimmedDurationRatio | table | Video duration detail (SDK 4.1) |
| smartPreviewInfo | table | `{ smartPreviewPath, smartPreviewSize }` (SDK 5.0) |
| customMetadata | table | All plugin metadata (SDK 3.0) |
| altTextAccessibility / extDescrAccessibility | string | Alt text (SDK 13.2) |
| lastEditTime | number | Cocoa epoch |
| editCount | number | Not an absolute counter — rapid edits coalesce |
| copyrightState | string | unknown/copyrighted/public domain |
| locationIsPrivate | boolean | SDK 4.1 (read-only here) |
| isExported | boolean | SDK 13.3 |

**Not getRawMetadata keys** (common mistakes): `fileName`, `copyName`, `keywordTags`, `keywordTagsForExport` are getFormattedMetadata keys; collections via `photo:getContainedCollections()`; develop settings via `photo:getDevelopSettings()`; no `isRawFile` — test `fileFormat == 'RAW'`; no `orientation`/`croppedWidth`/`croppedHeight` — use `croppedDimensions`.

### getFormattedMetadata Key Reference

Returns human-readable strings. Grouped by category:

**File info:** fileName, preservedFileName, copyName, folderName, fileSize, fileType, dateCreated, dimensions, croppedDimensions

**Ratings & labels:** rating, label

**Dates:** dateTimeOriginal, dateTimeDigitized, dateTime

**GPS:** gps, gpsAltitude, gpsImgDirection

**Exposure:** exposure, shutterSpeed, aperture, isoSpeedRating, focalLength, focalLength35mm, exposureBias, flash, meteringMode, exposureProgram, brightnessValue, subjectDistance, lens

**Camera:** cameraMake, cameraModel, cameraSerialNumber, artist, software

**IPTC Contact:** creator, creatorJobTitle, creatorAddress, creatorCity, creatorStateProvince, creatorPostalCode, creatorCountry, creatorPhone, creatorEmail, creatorUrl

**IPTC Content:** title, headline, caption, iptcSubjectCode, descriptionWriter, intellectualGenre, scene, iptcCategory, iptcOtherCategories

**Location:** location, city, stateProvince, country, isoCountryCode, jobIdentifier, instructions, provider, source

**Copyright:** copyright, copyrightState, rightsUsageTerms, copyrightInfoUrl

**IPTC Extension/PLUS:** personShown, nameOfOrgShown, codeOfOrgShown, event, additionalModelInfo, modelAge, modelReleaseStatus, modelReleaseID, imageSupplier, imageSupplierImageId, registryId, maxAvailWidth, maxAvailHeight, sourceType, copyrightOwner, licensor, minorModelAge, propertyReleaseID, propertyReleaseStatus, artworksShown, locationCreated, locationShown, imageCreator, digImageGUID, plusVersion

**Video:** duration, trimmedDuration, frameRate

**Accessibility (SDK 13.2):** altTextAccessibility, extDescrAccessibility

### setRawMetadata — Writable Keys

These keys can be set via `photo:setRawMetadata(key, value)` inside a write gate:

`rating`, `label`, `colorNameForLabel`, `pickStatus`, `gps` (table with latitude/longitude; nil to unset), `gpsAltitude`, `gpsImgDirection`, `title`, `caption`, `copyName`, `copyright`, `copyrightState`, `creator`, `headline`, `altTextAccessibility`, `extDescrAccessibility`, plus the IPTC contact/content/location and IPTC Extension/PLUS fields. **Not settable:** `dateTimeOriginal`, `locationIsPrivate`.

### Custom Metadata

**Definition script** (referenced by `LrMetadataProvider` in Info.lua):

```lua
return {
  schemaVersion = 1,
  updateFromEarlierSchemaVersion = function(catalog, previousSchemaVersion)
    -- migration logic
  end,

  metadataFieldsForPhotos = {
    {
      id = 'lastSync',
      title = "Last Sync Time",
      dataType = 'string',      -- 'string', 'enum', 'url'
      searchable = true,
      browsable = true,
    },
    {
      id = 'status',
      title = "Sync Status",
      dataType = 'enum',
      values = {
        { value = 'pending', title = "Pending" },
        { value = 'synced', title = "Synced" },
      },
    },
  },
}
```

**Reading/writing custom metadata:**
```lua
-- Read
local value = photo:getPropertyForPlugin(_PLUGIN, 'lastSync')

-- Write (any write gate works; private gate avoids undo entries; no action name arg)
catalog:withPrivateWriteAccessDo(function()
  photo:setPropertyForPlugin(_PLUGIN, 'lastSync', tostring(os.time()))
end)
```

**Tagsets** — expose custom metadata in the Metadata panel:
```lua
-- In a tagset factory script
return {
  title = "My Plugin Metadata",
  id = 'myPluginTagset',
  items = {
    'com.adobe.label',           -- built-in fields
    'com.adobe.rating',
    _PLUGIN.id .. '.*',          -- wildcard: all fields from this plugin
  },
}
```

---

## 5. Building UIs

### LrView Factory Methods

**Containers:**
- `column { ... }` — vertical stack
- `row { ... }` — horizontal stack
- `view { ... }` — generic container
- `group_box { title = "...", ... }` — titled group
- `tab_view { ... }` — tabbed container
- `tab_view_item { title = "...", identifier = "...", ... }` — individual tab
- `scrolled_view { width, height, ... }` — scrollable area

**Controls:**
- `checkbox { title, value = bind('key') }` — boolean toggle
- `color_well { value = bind('color') }` — color picker
- `combo_box { value = bind('key'), items = {...} }` — editable dropdown
- `edit_field { value = bind('key'), width_in_chars = 20 }` — text input
- `password_field { value = bind('key') }` — masked input
- `picture { value = bind('path'), width, height }` — image display from file
- `popup_menu { value = bind('key'), items = {{title, value}, ...} }` — dropdown
- `push_button { title = "...", action = function() end }` — button
- `radio_button { title = "...", value = bind('key'), checked_value = "..." }` — radio option
- `slider { value = bind('key'), min, max, integral }` — numeric slider
- `simple_list { items = {...}, allows_multiple_selection }` — list view
- `static_text { title = "..." }` — label
- `catalog_photo { photo = lrPhoto, width, height }` — photo thumbnail

**Layout helpers:**
- `separator { fill_horizontal = 1 }` — horizontal line
- `spacer { height = 10 }` — empty space
- `control_spacing()` — standard control gap
- `dialog_spacing()` — standard dialog gap
- `label_spacing()` — standard label gap

### Property Categories

**View properties:** `bind_to_object` (override binding target), `tooltip`, `visible` (hidden items still affect layout)

**Control properties:** `enabled`, `font` (canonical names: `<system>`, `<system/small>`, `<system/bold>`, `<system/small/bold>`), `size` ('mini', 'small', 'regular')

**Text properties:** `height_in_lines`, `width_in_chars`, `width_in_digits`

**Edit field properties:** `immediate` (update on every keystroke), `validate` (function returning true/false + value), `precision` (decimal places), `min`/`max`, `placeholder_string`, `string_to_value`/`value_to_string` (custom conversion)

**Node layout:** `fill`/`fill_horizontal`/`fill_vertical` (0..1 proportion), `width`/`height` (fixed pixels), `place_horizontal`/`place_vertical` (number [0..1] — fraction of the parent's free space placed before/above the node; 0.5 centers)

**Child layout:** `margin`/`margin_horizontal`/`margin_vertical`/`margin_left`/`margin_right`/`margin_top`/`margin_bottom`, `place` ('vertical'/'horizontal'/'overlapping'), `spacing`

### Data Binding Patterns

**Basic binding:**
```lua
local props = LrBinding.makePropertyTable(context)
props.name = "default"

f:edit_field { value = LrView.bind('name') }
```

**Transform binding:**
```lua
f:static_text {
  title = LrView.bind {
    key = 'count',
    transform = function(value) return string.format("%d items", value or 0) end,
  },
}
```

**Multi-key computed binding:**
```lua
f:static_text {
  title = LrView.bind {
    keys = { 'width', 'height' },
    operation = function(binder, values, fromTable)
      return string.format("%dx%d", values.width or 0, values.height or 0)
    end,
  },
}
```

**LrBinding helpers:**
- `LrBinding.keyEquals(key, value)` — true when key equals value
- `LrBinding.keyIsNil(key)` / `LrBinding.keyIsNotNil(key)`
- `LrBinding.keyIsNot(key, value)` — true when key does not equal value
- `LrBinding.negativeOfKey(key)` — boolean negation
- `LrBinding.andAllKeys(key1, key2, ...)` — logical AND
- `LrBinding.orAllKeys(key1, key2, ...)` — logical OR

**Cross-table binding:**
```lua
f:edit_field {
  bind_to_object = otherTable,  -- override default binding target
  value = LrView.bind('otherKey'),
}
```

**Observer pattern:**
```lua
props:addObserver('selectedFormat', function(properties, key, newValue)
  -- respond to changes
end)

-- Watch ALL keys
props:addObserver('ALL', function(properties, key, newValue)
  -- fires on any change — use guard flags to prevent loops
end)
```

### LrDialogs — All 14 Functions

| Function | Purpose |
|---|---|
| presentModalDialog(args) | Modal dialog. `cancelVerb = "< exclude >"` hides cancel button. `accessoryView` mutually exclusive with `otherVerb`. |
| presentFloatingDialog(plugin, args) | Modeless floating window. First arg is `_PLUGIN`. `blockTask = true` to keep task alive for observers. `selectionChangeObserver`, `sourceChangeObserver`, `windowWillClose` callbacks. |
| confirm(message, info, actionVerb, cancelVerb, otherVerb) | Returns `'ok'`/`'cancel'`/`'other'` |
| message(message, info, style) | Simple message dialog |
| messageWithDoNotShow(args) | Message with "don't show again" checkbox |
| showError(errorString) | Error dialog. Handles LrErrors strings. |
| showBezel(message, fadeDelay) | Toast notification. Only one at a time. |
| showModalProgressDialog(params) | Progress dialog with cancel support |
| stopModalWithResult(dialog, result) | Dismiss modal from within |
| runOpenPanel(args) | File/folder open dialog |
| runSavePanel(args) | File save dialog |
| attachErrorDialogToFunctionContext(context) | Auto-show errors on context failure |
| resetDoNotShowFlag(actionPrefKey) | Reset "don't show again" flags |
| promptForActionWithDoNotShow(args) | Dialog with "don't show again" checkbox |

### View Layout Patterns

**Shared widths** for aligned labels:
```lua
local labelWidth = LrView.share('label_width')
f:row {
  f:static_text { title = "Name:", width = labelWidth },
  f:edit_field { value = LrView.bind('name'), fill_horizontal = 1 },
}
f:row {
  f:static_text { title = "Description:", width = labelWidth },
  f:edit_field { value = LrView.bind('desc'), fill_horizontal = 1 },
}
```

**Overlapping placement** for conditional visibility:
```lua
f:view {
  place = 'overlapping',
  f:static_text { title = "Loading...", visible = LrBinding.negativeOfKey('loaded') },
  f:picture { value = LrView.bind('imagePath'), visible = LrView.bind('loaded') },
}
```

**Conditional view with `LrView.conditionalItem`:**
```lua
f:column {
  LrView.conditionalItem(showAdvanced, f:group_box { title = "Advanced", ... }),
}
-- returns the view if the condition is true, else LrView.kIgnoredView (skipped at layout)
```

**Early return in non-function context** — use `repeat...until true`:
```lua
repeat
  if not condition then break end
  -- main logic
until true
```

---

## 6. External Communication

### LrSocket

```lua
local sender = LrSocket.bind {
  functionContext = context,
  plugin = _PLUGIN,
  port = 0,           -- 0 = auto-assign
  mode = 'send',      -- or 'receive'
  onConnecting = function(socket, port) end,
  onConnected = function(socket, port) end,
  onMessage = function(socket, message) end,
  onClosed = function(socket) end,
  onError = function(socket, err) end,
}
sender:send("key=value\n")
sender:close()
```

Sockets are auto-closed if the plugin is disabled.

### Controller SDK Architecture

Two-component system: LrC plugin establishes sockets, external driver communicates via TCP on localhost using a simple `key=value` text protocol.

```lua
-- Main loop pattern
_G.running = true
while _G.running do
  -- process messages from external controller
  LrTasks.sleep(1/2)  -- yield to keep LrC responsive
end
```

### LrHttp

```lua
-- GET
local body, headers = LrHttp.get(url, requestHeaders, timeout)

-- POST
local body, headers = LrHttp.post(url, postBody, requestHeaders, method, timeout)

-- Multipart
local body, headers = LrHttp.postMultipart(url, content, requestHeaders)
```

Must be called from an async task. Error handling: returns `nil, { error = { errorCode = "..." } }`. Error codes: `cancelled`, `badURL`, `timedOut`, `cannotFindHost`, `cannotConnectToHost`, `resourceUnavailable`, `networkConnectionLost`, `redirectError`, `badServerResponse`, `authenticationError`, `securityError`, `serverCertificateHasBadDate`, `serverCertificateHasUnknownRoot`.

Set `Content-Type = 'skip'` to omit the Content-Type header. Streaming uploads via callback functions (SDK 4.0+).

### LrTasks.execute and LrShell

```lua
-- Shell command (blocks only the calling task)
local exitCode = LrTasks.execute(cmd)

-- Reveal file in Finder/Explorer
LrShell.revealInShell(path)

-- Open with app
LrShell.openFilesInApp({ path1, path2 }, appPath)

-- Open paths via command line
LrShell.openPathsViaCommandLine(paths, appPath)
-- Mac: sequential execution due to fork
-- Windows: command lines >1500 chars are split into multiple calls
```

**Mac App Store sandbox caveat:** `LrTasks.execute` may be restricted in App Store builds.

---

## 7. Develop Parameter Reference

### Complete Parameter List by Panel

The SDK does not publish a single total count; the full global list (sum across panels below) is the canonical enumeration.

```
adjustPanel: Temperature, Tint, Exposure, Highlights, Shadows, Brightness, Contrast,
  Whites, Blacks, Texture, Clarity, Dehaze, Vibrance, Saturation, PresetAmount, ProfileAmount

tonePanel: ParametricDarks, ParametricLights, ParametricShadows, ParametricHighlights,
  ParametricShadowSplit, ParametricMidtoneSplit, ParametricHighlightSplit, ToneCurve,
  ToneCurvePV2012, ToneCurvePV2012Red, ToneCurvePV2012Blue, ToneCurvePV2012Green,
  CurveRefineSaturation

mixerPanel: SaturationAdjustmentRed, SaturationAdjustmentOrange, SaturationAdjustmentYellow,
  SaturationAdjustmentGreen, SaturationAdjustmentAqua, SaturationAdjustmentBlue,
  SaturationAdjustmentPurple, SaturationAdjustmentMagenta,
  HueAdjustmentRed, HueAdjustmentOrange, HueAdjustmentYellow, HueAdjustmentGreen,
  HueAdjustmentAqua, HueAdjustmentBlue, HueAdjustmentPurple, HueAdjustmentMagenta,
  LuminanceAdjustmentRed, LuminanceAdjustmentOrange, LuminanceAdjustmentYellow,
  LuminanceAdjustmentGreen, LuminanceAdjustmentAqua, LuminanceAdjustmentBlue,
  LuminanceAdjustmentPurple, LuminanceAdjustmentMagenta,
  PointColors, GrayMixerRed, GrayMixerOrange, GrayMixerYellow, GrayMixerGreen,
  GrayMixerAqua, GrayMixerBlue, GrayMixerPurple, GrayMixerMagenta

colorGradingPanel: SplitToningShadowHue, SplitToningShadowSaturation, ColorGradeShadowLum,
  SplitToningHighlightHue, SplitToningHighlightSaturation, ColorGradeHighlightLum,
  ColorGradeMidtoneHue, ColorGradeMidtoneSat, ColorGradeMidtoneLum,
  ColorGradeGlobalHue, ColorGradeGlobalSat, ColorGradeGlobalLum,
  SplitToningBalance, ColorGradeBlending

detailPanel: Sharpness, SharpenRadius, SharpenDetail, SharpenEdgeMasking,
  LuminanceSmoothing, LuminanceNoiseReductionDetail, LuminanceNoiseReductionContrast,
  ColorNoiseReduction, ColorNoiseReductionDetail, ColorNoiseReductionSmoothness

effectsPanel: PostCropVignetteAmount, PostCropVignetteMidpoint, PostCropVignetteFeather,
  PostCropVignetteRoundness, PostCropVignetteStyle, PostCropVignetteHighlightContrast,
  GrainAmount, GrainSize, GrainFrequency

lensCorrectionsPanel: AutoLateralCA, LensProfileEnable, LensProfileDistortionScale,
  LensProfileVignettingScale, LensManualDistortionAmount,
  DefringePurpleAmount, DefringePurpleHueLo, DefringePurpleHueHi,
  DefringeGreenAmount, DefringeGreenHueLo, DefringeGreenHueHi,
  VignetteAmount, VignetteMidpoint,
  PerspectiveVertical, PerspectiveHorizontal, PerspectiveRotate, PerspectiveScale,
  PerspectiveAspect, PerspectiveX, PerspectiveY, PerspectiveUpright

calibratePanel: ShadowTint, RedHue, RedSaturation, GreenHue, GreenSaturation,
  BlueHue, BlueSaturation

lensBlurPanel: LensBlurActive, LensBlurAmount, LensBlurCatEye, LensBlurHighlightsBoost,
  LensBlurFocalRange

Other: straightenAngle
```

### Local Adjustment Parameters by Process Version

| Process Version | Parameters |
|---|---|
| v2 (8 params) | local_Exposure, local_Contrast, local_Clarity, local_Saturation, local_Sharpness, local_ToningLuminance, local_ToningHue, local_ToningSaturation |
| v3/v4 (18 params) | local_Temperature, local_Tint, local_Exposure, local_Contrast, local_Highlights, local_Shadows, local_Clarity, local_Saturation, local_ToningHue, local_ToningSaturation, local_Sharpness, local_LuminanceNoise, local_Moire, local_Defringe, local_Blacks, local_Whites, local_Dehaze, local_PointColors |
| v5 (25 params) | v3/v4 + local_Texture, local_Hue, local_Amount, local_Maincurve, local_Redcurve, local_Greencurve, local_Bluecurve |
| v6 (27 params) | v5 + local_Grain, local_RefineSaturation |

### Plugin Develop Presets

Plugin-owned presets live in a hidden "Plugin Develop Presets" folder — they never appear in the Develop presets panel, and `developPresetByUuid` cannot retrieve them.

```lua
local preset = LrApplication.addDevelopPresetForPlugin(_PLUGIN, "My Look", settingsTable)  -- SDK 3.0
LrTasks.startAsyncTask(function()
  catalog:withWriteAccessDo("Apply look", function()
    photo:applyDevelopPreset(preset, _PLUGIN)  -- plugin arg required for plugin-owned presets
  end)
end)
```

- `LrApplication.getDevelopPresetsForPlugin(plugin, uuid)` — array of the plugin's presets, or one by UUID. `LrApplication.developPresetFolders()` → LrDevelopPresetFolder array (`folder:getDevelopPresets()`, `getName()`, `getPath()`). User-visible presets: `LrApplication.developPresetByUuid(uuid)` (does not see plugin-owned ones).
- `LrDevelopPreset`: `getName()`, `getUuid()`, `getFile()`, `getParent()`, `getSetting()` — **experimental**; returns legacy *pluralized* keys (`SaturationAdjustmentReds`, `GrayMixerReds`, `HueAdjustmentMagenhas` — note the typo, `ToneDarks`, …) that differ from `photo:getDevelopSettings()` keys.
- Batch apply: `catalog:applyDevelopPreset(photos, preset, plugin, presetAmount, updateAISettings)`.
- **Doc trap:** LuaDoc says "use LrPhoto:applyDevelopPresetFromPlugin" — no such method exists. Use `photo:applyDevelopPreset(preset, plugin, ...)`.

### LrDevelopController Functions — Complete (95 functions in SDK 15.3)

**Get/Set (12):**
getValue(param), setValue(param, value, withClippingOn?), getRange(param), increment(param, withClippingOn?), decrement(param, withClippingOn?), resetToDefault(param), resetAllDevelopAdjustments(), startTracking(param), stopTracking(isLocalParam?), setTrackingDelay(seconds), setMultipleAdjustmentThreshold(seconds) (default 0.5), addAdjustmentChangeObserver(context, observer, callback)

**Tools (11):**
selectTool(tool), getSelectedTool(), goToRemove(spotType?, whichFeature?) (whichFeature: `manualRemove`/`reflectionRemoval`/`distractingPeopleRemoval`, default `manualRemove`), goToMasking(), goToEyeCorrection(eyeCorrectionType?), editInPhotoshop(), hasFilterWithName(name). Deprecated: goToHealing(), goToSpotRemoval(), goToDevelopGraduatedFilter(), goToDevelopRadialFilter().
Tool names (selectTool): `loupe`, `crop`, `dust`, `redeye`, `masking`, `upright`, `point_color`, `local_point_color`, `depth_refinement`. Note: `getSelectedTool()` does not return `upright`.
Eye correction types: `"red_eye"`, `"pet_eye"`.

**Masks (SDK 11.0+, 17):**
createNewMask(maskType, maskSubtype?), addToCurrentMask(maskType, maskSubtype?), subtractFromCurrentMask(maskType, maskSubtype?), intersectWithCurrentMask(maskType, maskSubtype?), getAllMasks(), getSelectedMask(), selectMask(id, param), deleteMask(id, param), invertMask(id, param), duplicateAndInvertMask(id, param), toggleHideMask(id, param), toggleOverlay(), selectMaskTool(id, param), getSelectedMaskTool(), deleteMaskTool(id, param), toggleHideMaskTool(id, param), toggleInvertMaskTool(id, param)
Versions: toggleOverlay is SDK 7.4; invertMask and duplicateAndInvertMask are 11.4; the rest 11.0.
Mask types: `brush`, `gradient`, `radialGradient`, `rangeMask`, `aiSelection`
Mask subtypes (only with rangeMask or aiSelection): `color`, `luminance`, `depth`, `subject`, `sky`, `background`, `objects`, `people`, `landscape`

**Spots (SDK 14.1+, 14):**
countAllSpots(), getAllSpots(), getSelectedSpotIndex(), getSelectedSpotParams(), getSelectedSpotType(), setSelectedSpotIndex(idx), setSelectedSpotParams(params), setSelectedSpotType(spotType, useGenAI), moveSelectedSpot(leftOrRight, upOrDown, horizontalUnits, verticalUnits, shouldMoveSourceArea) (leftOrRight `"left"`/`"right"`, upOrDown `"up"`/`"down"`, units numeric default 1), deleteSelectedSpot(), deleteSelectedVariation(), refreshSelectedSpot(), gotoNextVariation(), gotoPreviousVariation()
Spot types: `"heal_patchmatch"`, `"heal"`, `"clone"`. Many spot functions take an optional `whichFeature` argument.

**AI/Enhance (SDK 14.5+, 10):**
setEnhance(paramName, value, denoiseAmount) (SDK 15.3 — `paramName ∈ "denoise"|"rawDetails"|"superRes"`, `value` boolean, `denoiseAmount` optional number 1-100), toggleEnhance(paramName, denoiseAmount, callback, callbackFuncArgTable) (deprecated, use setEnhance), changeDenoiseAmount(amount) (absolute 1-100, not a delta), getEnhancePanelState(), toggleReflectionRemoval(amount?, quality?, callback?, callbackFuncArgTable?), changeReflectionRemovalAmount(amount) (absolute -100..100), changeReflectionRemovalQuality(quality, callback?, callbackFuncArgTable?) (quality: `"preview"`/`"standard"`/`"best"`), getReflectionRemovalPanelState(), detectDistractingPeople(), applyRemovalOnDetectedDistractingPeople(callback?, callbackFuncArgTable?)

**Point Color (SDK 13.2+, 6):**
addPointColorSwatch(swatchTable, isForMasking) (swatchTable required: SrcHue 0-6, SrcSat/SrcLum 0-1; optional HueShift/SatScale/LumScale/Variance -1..1, RangeAmount 0-1, Hue/Sat/LumRange tables), deletePointColorSwatch(deleteAll, deleteAtIndex, isForMasking), selectPointColorSwatch(value, isForMasking) (value 1-8), updateSelectedPointColorSwatch(colorSwatchTable, isForMasking), getSelectedPointColorSwatchIndex(isForMasking), togglePointColorRangeVisualization(isForMasking)

**Lens Blur (SDK 13.3+, 3):**
setLensBlurBokeh(type), getSelectedLensBlurBokeh(), toggleLensBlurDepthVisualization(). LensBlur params (Active, Amount, CatEye, HighlightsBoost, FocalRange) via getValue/setValue.
Bokeh types: `Circle`, `SoapBubble`, `Blade`, `Ring`, `Anamorphic`

**Color Grading (SDK 10.0+, 2):**
setActiveColorGradingView(view), getActiveColorGradingView()
Views: `3-way`, `shadow`, `midtone`, `highlight`, `global`

**Process Version (2):**
getProcessVersion(), setProcessVersion(version)
Versions: `"Version 1"` through `"Version 6"`

**Remove Panel (2):**
getRemovePanelPreferences(), setRemovePanelPreferences(prefs)

**Navigation and Reset (16):**
revealPanel(paramOrPanelID, subPanelID?), revealPanelIfVisible(paramOrPanelID, subPanelID?) (SDK 8.1; subPanelID 13.2), revealAdjustedControls(reveal) (boolean), showClipping() (no args), setAutoTone(), setAutoWhiteBalance(), resetCrop(), resetTransforms(), resetMasking(), resetRedeye(), resetHealing(), resetFilterWithName(name). Deprecated: resetBrushing(), resetCircularGradient(), resetGradient(), resetSpotRemoval().
Panel IDs: `adjustPanel`, `tonePanel`, `mixerPanel`, `colorGradingPanel`, `detailPanel`, `effectsPanel`, `lensCorrectionsPanel`, `calibratePanel`, `lensBlurPanel`. Mixer sub-panels (`subPanelID` on `revealPanel`, SDK 13.2+): `hslColorPanel`, `pointColorPanel`.

### Enumerated Values Summary

| Category | Values |
|---|---|
| Panel IDs | adjustPanel, tonePanel, mixerPanel, colorGradingPanel, detailPanel, effectsPanel, lensCorrectionsPanel, calibratePanel, lensBlurPanel |
| Mixer sub-panel IDs (revealPanel) | hslColorPanel, pointColorPanel |
| Tool names (selectTool) | loupe, crop, dust, redeye, masking, upright, point_color, local_point_color, depth_refinement |
| Mask types | brush, gradient, radialGradient, rangeMask, aiSelection |
| Mask subtypes | color, luminance, depth, subject, sky, background, objects, people, landscape |
| Spot types | heal_patchmatch, heal, clone |
| Bokeh types | Circle, SoapBubble, Blade, Ring, Anamorphic |
| Color grading views | 3-way, shadow, midtone, highlight, global |
| Process versions | Version 1 through Version 6 |
| Filter names (hasFilterWithName, resetFilterWithName) | enhance, dereflect, remove_people |
| Eye correction types | red_eye, pet_eye |
| Enhance param names (setEnhance) | denoise, rawDetails, superRes |

---

## 8. Module Quick Reference

**LrApplication** — activeCatalog(), versionTable, addHapticObserver(functionContext, observer, callback) (SDK 15.0), shutdown() (SDK 14.3), developPresetFolders(), developPresetByUuid(uuid), addDevelopPresetForPlugin(plugin, presetName, presetValue), getDevelopPresetsForPlugin(plugin, uuid), filenamePresets(), purchaseSource(), backupAtNextShutdown(pluginId), appStoreReceiptHash()

**LrApplicationView** — switchToModule(name), showView(viewName), getCurrentModuleName(), toggleZoom(), zoomToOneToOne() (SDK 10.0), showSecondaryView(viewType)

**LrSelection** — 27 functions: setRating(0-5), setColorLabel(color), flagAsPick(), flagAsReject(), removeFlag(), getRating(), getColorLabel(), getFlag(), selectAll(), selectNone(), selectInverse(), selectFirstPhoto(), selectLastPhoto(), nextPhoto(), previousPhoto(), extendSelection(), removeFromCatalog() (SDK 14.3)

**LrTasks** — startAsyncTask(func), startAsyncTaskWithoutErrorHandler(func), sleep(seconds), execute(cmd), pcall(func), canYield(), yield()

**LrFunctionContext** — Module functions: callWithContext(name, func), postAsyncTaskWithContext(name, func), callWithEmptyEnvironment(func). Instance methods on the `context` object: `context:addCleanupHandler(func)`, `context:addFailureHandler(func)`

**LrBinding** — makePropertyTable(context), keyEquals(key, value), keyIsNil(key), keyIsNotNil(key), keyIsNot(key, value), negativeOfKey(key), andAllKeys(...), orAllKeys(...), kUnsupportedDirection

**LrObservableTable** — addObserver(key, func) (simple form; key='ALL' for all changes) or addObserver(key, table, func), removeObserver(key, table) (only works when the 3-arg addObserver form was used), pairs()

**LrExportSession** — constructor `LrExportSession{ photosToExport, exportSettings }` (both required; see §2 Programmatic Export), countRenditions(), renditions(params), renditionsForFilter(params), photosToExport(), removePhoto(photo), doExportOnCurrentTask() (blocks the task), doExportOnNewTask() (returns immediately), recordRemoteCollectionId(id), recordRemoteCollectionUrl(url), .catalog

**LrExportRendition** — waitForRender(), recordPublishedPhotoId(id), recordPublishedPhotoUrl(url), renditionIsDone(), skipRender(), uploadFailed(msg). Properties: destinationPath, photo, publishedPhotoId, wasSkipped

**LrExportContext** — configureProgress(opts), renditions(opts), startRendering(). Properties: exportSession, propertyTable, publishService, publishedCollection

**LrExportSettings** — extensionForFormat(format). Formats: ORIGINAL, JPEG, JXL, AVIF, PNG, TIFF, PSD, PSB, DNG. addVideoExportPresets(), supportableVideoExportFormats()

**LrColor** — constructors: LrColor(), LrColor(r,g,b,a), LrColor(name), LrColor(name,a). Named colors: black, white, gray, light gray, dark gray, red, green, blue, cyan, yellow, magenta, orange, purple, brown. Methods: red(), green(), blue(), alpha()

**LrDate** — currentTime(), timeFromComponents(...), timestampToComponents(time). **Cocoa epoch: seconds since Jan 1 2001**, NOT Unix epoch. formatShortDate/MediumDate/LongDate(time), timeToW3CDate(time), timeFromPosixDate(posix), timeToPosixDate(cocoa)

**LrFileUtils** — exists(path) returns `'file'`/`'directory'`/`false`. readFile(path) (SDK 2.2), copy(src,dst), move(src,dst), createAllDirectories(path), delete(path), moveToTrash(path), directoryEntries(path), files(path), recursiveFiles(path). **Do NOT use `break` in directoryEntries/files/recursiveFiles loops.** chooseUniqueFileName(path), fileAttributes(path)

**LrPathUtils** — child(parent, name), parent(path) (returns nil for root since SDK 2.0), extension(path), addExtension/removeExtension/replaceExtension(path, ext), standardizePath(path), getStandardFilePath(key). Keys: `home`, `temp`, `desktop`, `appPrefs`, `pictures`, `documents`, `appData`

**LrHttp** — get(url, headers, timeout), post(url, postBody, headers, method, timeout, totalSize), postMultipart(url, content, headers), openUrlInBrowser(url), parseCookie(headerValue). Error codes: `cancelled`, `badURL`, `timedOut`, `cannotFindHost`, `cannotConnectToHost`, `resourceUnavailable`, `networkConnectionLost`, `redirectError`, `badServerResponse`, `authenticationError`, `securityError`, `serverCertificateHasBadDate`, `serverCertificateHasUnknownRoot`

**LrSocket** — bind(opts) with mode `'send'`/`'receive'`

**LrShell** — revealInShell(path), openFilesInApp(paths, app), openPathsViaCommandLine(paths, app)

**LrLogger** — constructor: LrLogger(name). enable('print'/'logfile'). Levels: trace, debug, info, warn, error, fatal + `f` variants (tracef, debugf, etc.). quickf(levelNames...) returns optimized format-logging functions for tight loops: `local warnf = logger:quickf('warn'); warnf('bad: %s', x)` (quick is SDK 1.3, quickf 2.0)

**LrPrefs** — prefsForPlugin() returns prefs table. **Deep table gotcha:** reassign the top-level key to trigger save (modifying nested tables does not auto-save). Use `prefs:pairs()` not Lua `pairs(prefs)`.

**LrStringUtils** — trimWhitespace(s), lower(s)/upper(s) (Unicode-aware), encodeBase64(s)/decodeBase64(s), truncate(s, len) (UTF-8-safe), compareStrings(a,b), numberToStringWithSeparators(n)

**LrDigest** — SHA256(data), SHA512(data). Factory pattern: init(), update(chunk), digest(). Deprecated: MD4, MD5, SHA1 since LrC 13.5

**LrMD5** — digest(data). Still works but LrDigest preferred.

**LrMath** — bitAnd(a, b), bitOr(a, b), bitXor(a, b)

**LrDevelopPreset** — getName(), getUuid(), getFile(), getParent(), getSetting() (experimental; legacy pluralized keys — see §7 Plugin Develop Presets). **LrDevelopPresetFolder** — getDevelopPresets(), getName(), getPath()

**LrXml** — createXmlBuilder(): beginBlock(tag), endBlock(), tag(name, attrs), text(str), serialize(). parseXml(str): childAtIndex(i), childCount(), name(), text(), attributes(), transform(). Platform whitespace differences in output.

**LrErrors** — throwUserError(msg), throwCanceled(), isCanceledError(err)

**LrRecursionGuard** — `LrRecursionGuard(name)` constructor. Instance: `guard:performWithGuard(func, ...)` — runs `func` only if not already active on this guard.

**LrProgressScope** — constructor(opts), setPortionComplete(n, total), isCanceled(), done(), setCaption(str), setIndeterminate() (no args — only works inside showModalProgressDialog)

**LrSystemInfo** — appWindowSize(), numCPUs(), memSize(), is64Bit(), architecture(), osVersion(), ipAddress(), displayInfo()

**LrLocalization** — LOC(zstring, ...) with ^1-^9 substitution. currentLanguage(). ZString escapes: ^r=CR, ^n=LF, ^B=bullet. Languages: de, en, es, fr, it, ja, ko, nl, pt, ru, sv, th, zh_cn, zh_tw

**LrPasswords** — store(keystring, password, salt?, pluginId?), retrieve(keystring, salt?, pluginId?). Uses OS keychain; scoped by plugin ID (default salt is the plugin ID).

**LrFtp** — create(params, autoNegotiate?) with protocol `'ftp'`/`'sftp'`. putFile(localPath, remotePath), exists(remotePath), makeDirectory(remotePath), disconnect(). makeFtpPresetPopup(params) — single table: factory, properties, valueBinding, itemsBinding

**LrTether** — startTether() (no args), stopTether(), triggerCapture(), triggerCaptureBlocking(), isTetherActive()

**LrSounds** — getSystemSounds(), playSystemSound(name). Both require async task. **LrUndo** — undo/redo(), canUndo/canRedo(). **LrSlideshow** — startSlideshow/stopSlideshow()

**LrPlugin** — `_PLUGIN` global: enabled, id, path, hasResource(name), resourceId(name)

**LrPhotoInfo** — fileAttributes(path) returns `{ width, height }` for any supported photo file (not necessarily in catalog)

**LrVideoExportPreset** — extension, formatID, name, presetPath

**LrFilterContext** — renditions() alias. Properties: propertyTable, renditionsToSatisfy, sourceExportSession

**LrWebViewFactory** — specialized factory for web-engine plugins: panel_content(), slider_row(), checkbox_row(), labeled_text_input(), identity_plate()

**LrPublishService** — createPublishedCollection(name, parent), createPublishedCollectionSet(name, parent, canReturnExisting), createPublishedSmartCollection(name, searchDesc, parent, canReturnExisting), getChildCollections(), getChildCollectionSets(), getPublishSettings(), getName(), localIdentifier, getPluginId() (may have ".N" suffix)

**LrPublishedCollection** — getPublishedPhotos(), addPhotoByRemoteId(photo, remoteID, remoteUrl, published), addPhotos(photos) / addPublishedPhotos(...), publishNow(doneCallback), setRemoteId/Url(id/url), getCollectionInfoSummary(), setCollectionSettings(settings), getService(), removeAllPhotos(), setName(name), setParent(set), delete()

**LrPublishedCollectionSet** — getChildCollections(), getChildCollectionSets(), getCollectionSetInfoSummary(), getRemoteId()/getRemoteUrl(), setRemoteId()/setRemoteUrl(), getService(), parent/child operations mirror LrPublishedCollection

**LrPublishedPhoto** — getEditedFlag(), getPhoto(), getRemoteId/Url(), setEditedFlag(flag), getPublishCount()

**LrCollection** — addPhotos/removePhotos(photos), getPhotos(), getName(), setSearchDescription(desc) (smart collections)

**LrCollectionSet** — getChildCollections/Sets(), delete(). **LrFolder** — getPhotos(opts) (includeChildren), getPath()

**LrKeyword** — getAttributes() (keywordType="person" for face tags, SDK 6.0), getChildren(), getName(), getSynonyms()

---

## 9. LrC vs. Photoshop UXP — Comparison

| Capability | Photoshop UXP | Lightroom Classic |
|---|---|---|
| Language | JavaScript (HTML/CSS/JS) | Lua |
| Pixel Access | Full read/write via Imaging API | None — rendered export only |
| UI Framework | HTML/CSS/JS + Spectrum components | `LrView` declarative widgets |
| Canvas/Drawing | Limited 2D canvas; SVG + generated images work | No drawing primitives at all |
| WebView | Panels since UXP 6.4, local HTML since 8.0 | `LrWebViewFactory` — limited |
| Color Data | Full pixel arrays, color space conversion, profiling | `LrColor` for develop settings only |
| Event System | Rich notification listeners (218 action events) | `LrObservableTable:addObserver`, `LrDevelopController.addAdjustmentChangeObserver`, floating-dialog `selectionChangeObserver`/`sourceChangeObserver` |
| Native Code | Hybrid plugins (C++ bridge) | External tool launched via `LrTasks.execute` |
| Develop Control | Direct pixel manipulation, `batchPlay` | `LrDevelopController` for sliders only |
| Document Model | Full DOM (Document, Layer, Channel, Path, Selection, History) | Catalog-centric (LrCatalog, LrPhoto, LrCollection) |
| Plugin Types | Panel, Command | Export, Publish, Metadata, Web Gallery, Filter |
| File Access | Sandboxed with permissions | Full Lua file I/O |

**Key architectural consequence:** Photoshop UXP can directly read pixel data from the active document or any layer via `imaging.getPixels()`. Lightroom Classic SDK has **no equivalent**. Plugins cannot read pixels from Lua. The workaround is: export rendered JPEG/TIFF via `LrExportRendition` or `photo:requestJpegThumbnail`, then decode in an external binary. This makes any pixel-analysis LrC plugin fundamentally a two-process architecture.
