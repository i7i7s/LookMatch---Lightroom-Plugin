---@meta

---@class LrExportSessionCreateParams
---@field photosToExport LrPhoto[]
---@field exportSettings table

---@class LrExportSessionRenditionsParams
---@field exportContext LrExportContext?
---@field progressScope LrProgressScope?
---@field renderProgressPortion number?
---@field stopIfCanceled boolean?

---@class LrExportSessionFilterParams
---@field plugin _PLUGIN
---@field renditionsToSatisfy LrExportRendition[]
---@field filterSettings function?

---@class LrExportSession: LrObject
local LrExportSession = setmetatable({}, {
    ---@param params LrExportSessionCreateParams
    ---@return LrExportSession
    ---@since 1.3
    __call = function(_, params) end,
})

--- エクスポートセッションを作成します。このセッションは、エクスポートダイアログでセッションを開始した場合と同様に、特定の写真セットと設定を使用します。

--- このセッションで生成されるレンダリングの数を報告します。
---@return number レンダリングの数
---@since 1.3
function LrExportSession:countRenditions() end

--- このエクスポートセッションで指定されたすべてのレンダリングを作成します。この関数は非同期タスクから呼び出す必要があります。このタスクはすべてのレンダリングが作成されるまでブロックされます。
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 1.3
function LrExportSession:doExportOnCurrentTask() end

--- 新しい非同期タスクで写真のレンダリングを開始します。タスク内かどうかにかかわらず、この関数を安全に呼び出すことができます。この関数は即座に返され、レンダリングが完了するのを待機しません。
---@note Creates a new `LrTasks` managed task.
---@since 1.3
function LrExportSession:doExportOnNewTask() end

--- エクスポートする写真のリストを歩くために使用できるイテレータを作成します。各プロセスを処理するループ内で使用します。
---@return LrPhoto[] 写真のイテレータ
---@since 1.3
function LrExportSession:photosToExport() end

--- 公開コレクションに割り当てられた一意識別子を記録します。公開時にのみ使用してください。この ID は、コレクションを更新する必要があるときにプラグインに返されます。
---@param remoteId string|number サービスが割り当てたコレクションの一意識別子。
---@since 3.0
function LrExportSession:recordRemoteCollectionId( remoteId ) end

--- 公開コレクションに割り当てられた URL を記録します。Lightroom の「公開コレクションへ移動」コマンドで使用されます。Web ベースでないサービスには使用しないでください。
---@param remoteUrl string|number コレクションの URL。サービスが割り当てたもの。
---@since 3.0
function LrExportSession:recordRemoteCollectionUrl( remoteUrl ) end

--- エクスポートセッションから写真のすべてのレンダリングを削除します。`photosToExport()` イテレータを使用中にこの関数を呼び出すことは安全です。ただし、`photosToExport()` は呼び出しの開始時にエクスポートされる写真のスナップショットを作成し、そのリストを `removePhoto` に応じて更新しないことに注意してください。したがって、イテレータでまだ表示されていない写真を削除すると、その写真もイテレータに報告されます。
---@param photo LrPhoto 削除する写真。
---@since 1.3
function LrExportSession:removePhoto( photo ) end

--- このセッションの写真に対して生成されるレンダリングのリストを歩くために使用できるイテレータを作成します。FOR ループ内で使用し、その中で `LrExportRendition` オブジェクトに対する操作を行います。
---@param params LrExportSessionRenditionsParams? 引数を名前付き引数構文で指定します。すべてオプションです。
---@return LrExportRendition[] レンダリングのイテレータ
---@since 1.3
function LrExportSession:renditions( params ) end

--- エクスポートフィルタのレンダリングを満たすリストを歩くために使用できるイテレータを作成します。この関数は、フィルタの適用前にこのエクスポートセッションからレンダリングを生成し、それをフィルタによって満たされるべき対応するレンダリングと一致させます。
---@param params LrExportSessionFilterParams 引数を名前付き引数構文で指定します。
---@return LrExportRendition sourceRendition, LrExportRendition renditionToSatisfy
---@since 2.0
function LrExportSession:renditionsForFilter( params ) end

--- このオブジェクトのタイプを報告します。
---@return string 'LrExportSession'
---@since 4.1
function LrExportSession:type() end

--- このエクスポートセッションのカタログオブジェクト。
---@return LrCatalog
---@since 1.3
function LrExportSession:catalog() end

return LrExportSession
