---@meta

---@class LrDevelopPresetFolder
local LrDevelopPresetFolder = {}

--- 指定されたフォルダに含まれる開発プリセットを取得する
---@return LrDevelopPreset[]
---@since 3.0
function LrDevelopPresetFolder:getDevelopPresets() end

--- フォルダ名を取得する
---@return string
---@since 3.0
function LrDevelopPresetFolder:getName() end

--- フォルダのパスを取得する
---@return string
---@since 3.0
function LrDevelopPresetFolder:getPath() end

--- オブジェクトのタイプを報告する
---@return string 'LrDevelopPresetFolder'
---@since 4.1
function LrDevelopPresetFolder:type() end

return LrDevelopPresetFolder
