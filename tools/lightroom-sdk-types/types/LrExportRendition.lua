---@meta

---@class LrExportRendition: LrObject
local LrExportRendition = {}

--- 公開サービスが割り当てた写真の一意識別子を記録します。公開時のみ使用してください。この呼び出しにより、写真が「新規公開写真」または「再公開する変更済み写真」から「公開済み写真」セクションへ移動されます（ユーザーが公開操作開始後に写真に変更を加えていない場合）。
---@param publishedId string|number サービスが割り当てた写真の一意識別子。
---@since 3.0
function LrExportRendition:recordPublishedPhotoId( publishedId ) end

--- 公開サービスが割り当てた写真のURLを記録します。公開時のみ使用してください。この呼び出しは、写真が公開フラグを持っているかどうかに影響しません。この呼び出しは `recordPublishedPhotoId()` の最初の呼び出しの後に続く必要があります。
---@param publishedUrl string サービスが割り当てた写真のURL。
---@since 3.0
function LrExportRendition:recordPublishedPhotoUrl( publishedUrl ) end

--- エクスポートフィルタプロバイダがフィルタリングされたレンダリングを完了したことをLightroomに通知します。
---@param success boolean レンダリングが成功したかどうか。
---@param message string 失敗した場合に表示するための情報メッセージ。
---@since 2.0
function LrExportRendition:renditionIsDone( success, message ) end

--- エクスポートタスクがこのレンダリングをスキップするようにします。レンダリングは `exportSession:renditions()` ループに表示されますが、ファイルはレンダリングされません。このレンダリングがスキップされたかどうかを判断するには `exportRendition.wasSkipped` を確認してください。エクスポートセッションがレンダリングループを開始する前に呼び出す必要があります。
---@since 3.0
function LrExportRendition:skipRender() end

--- このオブジェクトのタイプを報告します。
---@return string 'LrExportRendition'
---@since 4.1
function LrExportRendition:type() end

--- このレンダリングのアップロード失敗を通知します。
---@param message string 失敗メッセージ。
---@since 2.0
function LrExportRendition:uploadFailed( message ) end

--- このレンダリングが完全に生成されるまで、他のタスクに時間を yield します。この関数はレンダリング操作が終了し、ファイルが宛先パスに書き込まれるまで返りません。この間、Lightroomの他の部分が進行できます。注: 事前にこのレンダリングに対して `skipRender()` を呼び出した場合、この呼び出しは直ちに `true` を返しますが、ファイルは存在しません。
---@return boolean レンダリングが成功したかどうか。
---@return string 成功時は写真のパス、失敗時は表示用の情報メッセージ。
---@since 1.3
function LrExportRendition:waitForRender() end

--- レンダリングされた写真への絶対パス。レンダリング操作がまだ完了していない場合、このパスにファイルが存在しない可能性があります。
---@return string
---@since 1.3
function LrExportRendition:destinationPath() end

--- この操作でレンダリングされる写真。
---@return LrPhoto
---@since 1.3
function LrExportRendition:photo() end

--- このエクスポートセッションが公開用であり、この写真が以前に公開されたことがある場合、公開サービスによって提供された一意識別子を返します。
---@return string|number
---@since 3.0
function LrExportRendition:publishedPhotoId() end

--- このレンダリングがスキップされたかどうか。
---@return boolean
---@since 3.0
function LrExportRendition:wasSkipped() end

return LrExportRendition
