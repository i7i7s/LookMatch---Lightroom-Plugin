---@meta

---@class LrApplication
local LrApplication = {}

--- アクティブなカタログを返す。
---@return LrCatalog
---@since 1.3
function LrApplication.activeCatalog() end

--- プラグイン固有の現像プリセットを追加する。
---@param plugin any Your plug-in object.
---@param presetName string The preset's name.
---@param presetValue table The setting values for the preset.
---@return LrDevelopPreset
---@since 3.0
function LrApplication.addDevelopPresetForPlugin(plugin, presetName, presetValue) end

--- ハプティックフィードバックのオブザーバーを登録する。
---@param functionContext LrFunctionContext The function context that retains the observation.
---@param observer any An object that uniquely identifies the observer.
---@param callback fun(observer: any, message: string) The function called when application events occur.
---@since 15.0
---@note LrFunctionContextとの連携が必要です。
function LrApplication.addHapticObserver(functionContext, observer, callback) end

--- Mac App Storeのレシートに基づく一意の識別子を取得する。
---@return string?
---@since 4.1
function LrApplication.appStoreReceiptHash() end

--- 次回終了時にカタログのバックアップを要求する。
---@param pluginId string The plugin identifier (_PLUGIN.id).
---@since 4.0
function LrApplication.backupAtNextShutdown(pluginId) end

--- UUIDから現像プリセットを取得する。
---@param uuid string The unique identifier.
---@return LrDevelopPreset
---@since 3.0
function LrApplication.developPresetByUuid(uuid) end

--- 定義されているすべての現像プリセットフォルダを取得する。
---@return LrDevelopPresetFolder[]
---@since 3.0
function LrApplication.developPresetFolders() end

--- 利用可能なファイル命名プリセットを報告する。
---@return table<string, string>
---@since 3.0
function LrApplication.filenamePresets() end

--- プラグインに関連付けられた特定の現像プリセット、またはすべての現像プリセットを取得する。
---@param plugin any Your plug-in object.
---@param uuid string? Optional, the unique identifier of a preset.
---@return LrDevelopPreset|LrDevelopPreset[]
---@since 3.0
function LrApplication.getDevelopPresetsForPlugin(plugin, uuid) end

--- システムのMACアドレスに基づく一意の識別子を取得する。
---@return string
---@since 4.1
function LrApplication.macAddressHash() end

--- 利用可能なメタデータプリセットを報告する。
---@return table<string, string>
---@since 3.0
function LrApplication.metadataPresets() end

--- Lightroomの入手方法を識別する文字列を返す。
---@return string 'retail', 'MAS', or 'CC'.
---@since 4.1
function LrApplication.purchaseSource() end

--- Lightroomのシリアル番号に基づく一意の識別子を取得する。
---@return string The unique ID, "trial", or empty string.
---@since 3.0
function LrApplication.serialNumberHash() end

--- Lightroomアプリケーションを終了する。
---@since 14.3
function LrApplication.shutdown() end

--- アプリケーションの現在のバージョンをユーザー表示可能な文字列で取得する。
---@return string
---@since 2.0
function LrApplication.versionString() end

--- アプリケーションの現在のバージョンを解析可能なテーブルとして取得する。
---@return {major:integer, minor:integer, revision:integer, build:integer, build_version:string, publicBeta:boolean}
---@since 2.0
function LrApplication.versionTable() end

--- 利用可能な表示フィルタプリセットを報告する。
---@return table<string, string>, string?
---@since 3.0
function LrApplication.viewFilterPresets() end

return LrApplication
