---@meta

---@class LrExportSettings
local LrExportSettings = {}

--- 書き出し/公開ダイアログのビデオセクションにある「形式」および「品質」ポップアップメニューに、
--- ビデオ書き出し用の追加プリセットを追加します。
---@param definition table ビデオ書き出しプリセット情報を指定するテーブル。
---@param pluginObject LrPlugin プラグインのインスタンス（通常は `_PLUGIN`）。
---@return LrVideoExportPreset[] 追加されたプリセットの `LrVideoExportPreset` オブジェクトを含む配列。
---@since 4.0
function LrExportSettings.addVideoExportPresets( definition, pluginObject ) end

--- 指定されたビデオ書き出しプリセットを `exportSettings` プロパティテーブルに適用します。
--- 通常、`LrExportSession` インスタンス化のためのプロパティ構築時に使用されます。
---@param exportSettings table 書き出し設定を含むプロパティテーブル。
---@param preset LrVideoExportPreset 適用するビデオ書き出しプリセット。
---@since 4.0
function LrExportSettings.applyVideoExportPreset( exportSettings, preset ) end

--- ファイル形式に使用する適切なファイル拡張子を取得します。
---@param format string|LrVideoExportPreset 書き出し設定で使用されるファイル形式文字列
---（'ORIGINAL', 'JPEG', 'JXL', 'AVIF', 'PNG', 'TIFF', 'PSD', 'PSB', 'DNG' のいずれか）、
---または `LrVideoExportPreset` オブジェクト。
---@return string 使用されるファイル拡張子（'jpg', 'png', 'mp4' など）。
---@since 1.3
function LrExportSettings.extensionForFormat( format ) end

--- `addVideoExportPresets` を介して追加されたカスタムビデオ書き出しプリセットを削除します。
---@param presetObject LrVideoExportPreset|string 削除するプリセットオブジェクト、
---またはすべてのカスタムプリセットを削除する場合は文字列 'ALL'。
---@param pluginObject LrPlugin プラグインのインスタンス（通常は `_PLUGIN`）。
---@return boolean 成功した場合は true、失敗した場合は false。
---@since 4.0
function LrExportSettings.removeVideoExportPreset( presetObject, pluginObject ) end

--- ビデオ書き出しにサポート可能な形式を記述したテーブルの配列を取得します。
---@return table[] 各テーブルが `extension` (string) と `formatName` (string) を含む配列。
---@since 4.0
function LrExportSettings.supportableVideoExportFormats() end

--- ビデオ書き出しに使用可能なプリセットに関連付けられた `LrVideoExportPreset` オブジェクトを取得します。
---@return LrVideoExportPreset[] `LrVideoExportPreset` オブジェクトの配列。
---@since 4.0
function LrExportSettings.videoExportPresets() end

--- `addVideoExportPresets` を介して追加されたカスタムビデオ書き出しプリセットのリストを返します。
---@param pluginObject LrPlugin プラグインのインスタンス（通常は `_PLUGIN`）。
---@return LrVideoExportPreset[] `LrVideoExportPreset` オブジェクトの配列。
---@since 4.0
function LrExportSettings.videoExportPresetsForPlugin( pluginObject ) end

return LrExportSettings
