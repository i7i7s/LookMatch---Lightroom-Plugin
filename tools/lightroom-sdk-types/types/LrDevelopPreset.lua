---@meta

---@class LrDevelopPreset
local LrDevelopPreset = {}

--- プリセットのファイルパスを取得します。
---@return string
---@since 3.0
function LrDevelopPreset:getFile() end

--- プリセットの名前を取得します。
---@return string
---@since 3.0
function LrDevelopPreset:getName() end

--- プリセットの親フォルダを取得します。
---@return LrDevelopPresetFolder
---@since 3.0
function LrDevelopPreset:getParent() end

--- プリセットの設定を取得します。
---@return table
---@since 3.0
function LrDevelopPreset:getSetting() end

--- プリセットの一意の識別子（UUID）を取得します。
---@return string
---@since 3.0
function LrDevelopPreset:getUuid() end

--- オブジェクトのタイプを報告します。
---@return string 'LrDevelopPreset'
---@since 4.1
function LrDevelopPreset:type() end

return LrDevelopPreset
