---@meta

---@class LrPhoto: LrObject
local LrPhoto = {}

--- アクティブなカタログを返す。
---@return LrCatalog
---@since 1.3
function LrPhoto:catalog() end

--- カタログ内で一意の写真のローカル識別子。
---@return number
---@since 4.0
function LrPhoto:localIdentifier() end

--- キーワードを追加する。
---@param keyword LrKeyword 追加するキーワードオブジェクト
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrPhoto:addKeyword( keyword ) end

--- ターゲットコレクションに追加/削除する。
---@param include_selected boolean? `true` の場合、現在選択されているすべての画像をターゲットコレクションに追加/削除します。
---@since 7.4
function LrPhoto:addOrRemoveFromTargetCollection( include_selected ) end

--- 現像プリセットを適用する。
---@param preset LrDevelopPreset 適用するプリセット
---@param plugin _PLUGIN? プリセットに関連付けられたプラグイン
---@param presetAmount integer? プリセットの適用量（0〜200）
---@param updateAISettings boolean? 適用後に AI 設定を自動更新するかどうか
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrPhoto:applyDevelopPreset( preset, plugin, presetAmount, updateAISettings ) end

--- 現像設定を適用する。
---@param settings table 適用する設定のテーブル
---@param optHistoryName string? 履歴ステップの名前
---@param optFlattenAutoNow boolean? `true` の場合、この呼び出し内で Auto 設定を同期的に解決します
---@since 6.0
function LrPhoto:applyDevelopSettings( settings, optHistoryName, optFlattenAutoNow ) end

--- 現像スナップショットを適用する。
---@param id string 適用するスナップショットの ID
---@since 3.2
function LrPhoto:applyDevelopSnapshot( id ) end

--- メタデータプリセットを適用する。
---@param presetId string メタデータプリセットの識別子
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrPhoto:applyMetadataPreset( presetId ) end

--- スマートプレビューをビルドする。
---@return string 結果を示す文字列（'created', 'existed', 'failed'）
---@note Must be called from within an asynchronous task started using `LrTasks`. ビデオには効果がありません。
---@since 5.0
function LrPhoto:buildSmartPreview() end

--- ファイルがディスク上に存在するかどうかを確認する。
---@return boolean ファイルがディスク上に存在すると推定される場合は `true`
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 2.0
function LrPhoto:checkPhotoAvailability() end

--- 設定をコピーする。
---@return boolean コピーに成功した場合は `true`
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 10.3
function LrPhoto:copySettings() end

--- 新しい現像スナップショットを作成する。
---@param snapshotName string 新しいスナップショットの名前
---@param updateInPlace boolean 同名のスナップショットがある場合に更新するかどうか
---@return boolean 成功した場合は `true`
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrPhoto:createDevelopSnapshot( snapshotName, updateInPlace ) end

--- 現像スナップショットを削除する。
---@param id string 削除するスナップショットの ID
---@since 5.0
function LrPhoto:deleteDevelopSnapshot( id ) end

--- スマートプレビューを削除する。
---@return string 結果を示す文字列（'deleted', 'failed'）
---@note ブロッキングコールです。
---@since 5.0
function LrPhoto:deleteSmartPreview() end

--- この写真が含まれる標準コレクションのリストを取得する。
---@return LrCollection[] 標準コレクションのリスト
---@note Must be called from within an asynchronous task started using `LrTasks`. スマートコレクションは含まれません。
---@since 3.0
function LrPhoto:getContainedCollections() end

--- この写真が含まれる公開コレクションのリストを取得する。
---@return LrPublishedCollection[] 公開コレクションのリスト
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrPhoto:getContainedPublishedCollections() end

--- 現在の現像設定を取得する。
---@return table 現在の現像設定のテーブル
---@note Must be called from within an asynchronous task started using `LrTasks`. この API は実験的であり、将来の互換性は保証されません。
---@since 3.0
function LrPhoto:getDevelopSettings() end

--- スナップショット情報を取得する。
---@return table スナップショット情報のテーブルのテーブル
---@since 3.2
function LrPhoto:getDevelopSnapshots() end

--- フォーマットされたメタデータを取得する。
---@param key string? 取得するメタデータ項目。`nil` の場合は利用可能なすべてのフィールドをテーブルで返します。
---@return string|table フォーマットされたメタデータ値
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 1.3
function LrPhoto:getFormattedMetadata( key ) end

--- ファイル名プリセットを使用して新しい名前を生成する。
---@param filenamePresetId string ファイル名プリセットの ID
---@param customString string カスタム文字列
---@param sequenceNumber number シーケンス番号
---@return string 新しい名前
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrPhoto:getNameViaPreset( filenamePresetId, customString, sequenceNumber ) end

--- プラグイン固有のメタデータを取得する。
---@param plugin string|_PLUGIN プラグインオブジェクトまたは ID
---@param fieldId string メタデータフィールドのキー
---@param optVersion number? フィールドのバージョン
---@param noThrow boolean? `true` の場合、エラー時に例外を投げず `nil` とエラーメッセージを返します
---@return any プロパティの値
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 2.0
function LrPhoto:getPropertyForPlugin( plugin, fieldId, optVersion, noThrow ) end

--- フォーマットされていないメタデータを取得する。
---@param key string? 取得するメタデータ項目。`nil` の場合は利用可能なすべてのフィールドをテーブルで返します。
---@return any フォーマットされていないメタデータ値
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 1.3
function LrPhoto:getRawMetadata( key ) end

--- 写真が編集可能かどうかを確認する。
---@return boolean 写真が編集可能な場合は `true`
---@since 15.3
function LrPhoto:isAvailableForEditing() end

--- AI Settings の更新が必要かどうかを確認する。
---@return boolean AI Settings の更新が必要な場合は `true`
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 15.3
function LrPhoto:needsUpdateAISettings() end

--- エクスポートダイアログを開く。
---@since 7.4
function LrPhoto:openExportDialog() end

--- 前回のエクスポート設定でダイアログを開く。
---@since 7.4
function LrPhoto:openExportWithPreviousDialog() end

--- 設定をペーストする。
---@param updateAISettings boolean? AI 設定を自動更新するかどうか
---@return boolean 成功した場合は `true`
---@since 10.3
function LrPhoto:pasteSettings( updateAISettings ) end

--- 画像をクイック develop 調整する。
---@param settingName string 設定名 ("Exposure", "Contrast", etc.)
---@param size string|number "small", "large" または数値
---@since 7.4
function LrPhoto:quickDevelopAdjustImage( settingName, size ) end

--- 白平衡をクイック develop 調整する。
---@param settingName string "Temperature" または "Tint"
---@param amount number 増分値
---@since 7.4
function LrPhoto:quickDevelopAdjustWhiteBalance( settingName, amount ) end

--- クロップアスペクト比を設定する。
---@param aspectRatio string|table "original", "asshot" または `w`, `h` を含むテーブル
---@since 7.4
function LrPhoto:quickDevelopCropAspect( aspectRatio ) end

--- 画像処理をグレースケールに設定する。
---@param value string "color" または "grayscale"
---@since 7.4
function LrPhoto:quickDevelopSetTreatment( value ) end

--- 白平衡を設定する。
---@param value string "Auto", "Daylight", etc.
---@since 7.4
function LrPhoto:quickDevelopSetWhiteBalance( value ) end

--- キーワードを削除する。
---@param keyword LrKeyword 削除するキーワードオブジェクト
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrPhoto:removeKeyword( keyword ) end

--- JPEG サムネイルを要求する。
---@param width number? 要求する幅
---@param height number? 要求する高さ
---@param callback function サムネイル準備完了時に呼ばれる関数
---@return any リクエストオブジェクト
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 5.0
function LrPhoto:requestJpegThumbnail( width, height, callback ) end

--- 左に回転する。
---@since 7.4
function LrPhoto:rotateLeft() end

--- 右に回転する。
---@since 7.4
function LrPhoto:rotateRight() end

--- プラグイン固有のメタデータを設定する。
---@param plugin _PLUGIN プラグインオブジェクト
---@param fieldId string フィールド名
---@param value any 新しい値
---@param optVersion number? バージョン番号
---@note Must be called from within a `withWriteAccessDo` gate.
---@since 2.0
function LrPhoto:setPropertyForPlugin( plugin, fieldId, value, optVersion ) end

--- メタデータを設定する。
---@param key string 設定するメタデータ項目
---@param value any 設定する値
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 2.0
function LrPhoto:setRawMetadata( key, value ) end

--- オブジェクトのタイプを返す。
---@return string 'LrPhoto'
---@since 4.1
function LrPhoto:type() end

--- AI 設定を更新する。
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 13.3
function LrPhoto:updateAISettings() end

return LrPhoto
