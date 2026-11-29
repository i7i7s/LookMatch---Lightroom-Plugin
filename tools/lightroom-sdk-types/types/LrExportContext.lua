---@meta

---@class LrExportContext: LrObject
local LrExportContext = {}

---@class LrExportContextConfigureProgressArgs
---@field title string
---@field renderPortion? number

---@class LrExportContextRenditionsArgs
---@field exportContext LrExportContext
---@field progessScope LrProgressScope
---@field renderProgressPortion number
---@field stopIfCanceled boolean

--- エクスポートレンダリングシーケンス用の進捗スコープを設定します。新しい LrProgressScope オブジェクトを作成する代わりにこれを使用し、renditions() を呼び出す前にこの関数を呼び出してください。この関数により、ファイル名とサムネイルが適切に更新されるようになります。
---@param args LrExportContextConfigureProgressArgs 引数を名前付き引数構文で指定します。
---@return LrProgressScope エクスポートレンダリングパイプラインに特化した進捗スコープ。
---@since 1.3
function LrExportContext:configureProgress( args ) end

--- このエクスポートのすべてのレンダリングに対するイテレータを作成します。LrExportContext.exportSession:renditions() の代わりに使用してください。必要に応じて exportContext:startRendering() を呼び出し、進捗スコープを適切に更新します。
---@note 必ずこのオブジェクトで renditions() を呼び出す前に configureProgress() を呼び出してください。
---@param args LrExportContextRenditionsArgs 引数を名前付き引数構文で指定します。
---@return LrExportRendition[] エクスポートレンダリングのイテレータ。
---@since 1.3
function LrExportContext:renditions( args ) end

--- 別のタスクでレンダリングプロセスを開始します。
---@since 1.3
function LrExportContext:startRendering() end

--- (Read-Only) このセッションでエクスポートされる写真とレンダリングのリスト。
---@return table
---@since 1.3
function LrExportContext.exportSession() end

--- (Read-Only) プラグイン用に定義されたエクスポート設定と、除外しなかったすべてのビルトイン Lightroom エクスポート設定を含むプロパティテーブル。設定には、エクスポートダイアログでユーザーが選択した値が含まれます。
---@return table
---@since 1.3
function LrExportContext.propertyTable() end

--- (Read-Only) 公開時のみ。公開サービスオブジェクト。
---@return LrPublishService
---@since 1.3
function LrExportContext.publishService() end

--- (Read-Only) 公開時のみ。公開コレクションオブジェクト。
---@return LrPublishedCollection
---@since 1.3
function LrExportContext.publishedCollection() end

--- (Read-Only) 公開時のみ。公開コレクションに関する情報。
---@return table
---@since 1.3
function LrExportContext.publishedCollectionInfo() end

return LrExportContext
