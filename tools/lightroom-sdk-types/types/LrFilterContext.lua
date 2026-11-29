---@meta

---@class LrFilterContextRenditionsParams
---@field plugin _PLUGIN?
---@field renditionsToSatisfy LrExportRendition[]?
---@field filterSettings function?

---@class LrFilterContext: LrObject
local LrFilterContext = setmetatable({}, {
    ---@return LrFilterContext
    ---@since 2.0
    __call = function(_) end,
})

--- エクスポートダイアログでユーザーが選択した内容と、エクスポートされる写真のリストにアクセスします。

--- エクスポートフィルタのレンダリングを満たすリストを歩くために使用できるイテレータを作成します。
---@param params LrFilterContextRenditionsParams? 引数を名前付き引数構文で指定します。
---@return LrExportRendition sourceRendition, LrExportRendition renditionToSatisfy
---@since 2.0
function LrFilterContext:renditions( params ) end

--- エクスポート設定のテーブル。プラグインで定義された設定と、除外しない組み込みLightroomエクスポート設定が含まれます。
---@return table
---@since 2.0
function LrFilterContext:propertyTable() end

--- 次のフィルタ（または最終的な宛先プラグイン）によって要求されたレンダリングのリスト。
---@return LrExportRendition[]
---@since 2.0
function LrFilterContext:renditionsToSatisfy() end

--- このフィルタのソースとして使用するべきエクスポートセッション（元のレンダリングまたは前のフィルタの結果）。
---@return LrExportSession
---@since 2.0
function LrFilterContext:sourceExportSession() end

return LrFilterContext
