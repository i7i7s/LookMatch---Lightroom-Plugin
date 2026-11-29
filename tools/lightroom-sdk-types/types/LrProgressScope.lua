---@meta

---@class LrProgressScopeParams
---@field parent? LrProgressScope
---@field parentEndRange? number
---@field title? string
---@field caption? string
---@field functionContext? LrFunctionContext

---@class LrProgressScope
local LrProgressScope = setmetatable({}, {
    ---@param params LrProgressScopeParams
    ---@return LrProgressScope
    ---@since 1.3
    __call = function(_, params) end,
})

--- プログレススコープオブジェクトを作成します。

--- このプログレススコープを関数コンテキストにアタッチし、関数がどのように終了したかに関わらず、関数終了時にクリアされるようにします。
---@param context LrFunctionContext 関数コンテキスト。
---@since 1.3
function LrProgressScope:attachToFunctionContext(context) end

--- この操作をキャンセルすべきであることをシグナルします。ユーザーがカタログウィンドウのプログレスバーの右端にある「X」をクリックしたときに呼び出されます。これは即座に操作をキャンセルするわけではありません。タスクが `:isCanceled()` をポーリングし、結果が true の場合に操作を停止したときに発生します。
---@since 1.3
function LrProgressScope:cancel() end

--- このプログレススコープを完了としてマークします。
---@param dismissalStrategy? any
---@since 1.3
function LrProgressScope:done(dismissalStrategy) end

--- 親のプログレススコープがある場合、それを返します。
---@return LrProgressScope?
---@since 4.0
function LrProgressScope:getParentScope() end

--- 完了したとしてマークされたタスクの割合を取得します。
---@return number 完了した作業の割合。範囲は [0..totalAmount]。
---@since 1.3
function LrProgressScope:getPortionComplete() end

--- このプログレススコープがキャンセル可能かどうかを報告します。
---@return boolean キャンセル可能な場合は True。
---@since 1.3
function LrProgressScope:isCancelable() end

--- ユーザーによって操作がキャンセルされたかどうかを報告します。
---@return boolean `progressScope:cancel()` が呼び出された場合は True。
---@since 1.3
function LrProgressScope:isCanceled() end

--- このプログレススコープが完了したかどうかを報告します。
---@return boolean `done()` が呼び出された場合は True。
---@since 1.3
function LrProgressScope:isDone() end

--- このプログレススコープが不確定（indeterminate）かどうかを報告します。不確定な場合、タスクの残りの量を判断できません。その場合、`progressScope:getPortionComplete()` は -1 を返します。
---@return boolean `setIndeterminate()` が呼び出された場合は True、それ以外は False。
---@since 1.3
function LrProgressScope:isIndeterminate() end

--- このプログレススコープの UI 優先度が低いかどうかを報告します。
---@return boolean スコープの UI 優先度が低い場合は True。
---@since 8.4
function LrProgressScope:isLowUiPriority() end

--- このプログレススコープが一時停止可能かどうかを報告します。
---@return boolean スコープが一時停止可能な場合は True。
---@since 7.5
function LrProgressScope:isPausable() end

--- ユーザーによって操作が一時停止されたかどうかを報告します。
---@return boolean `progressScope:pause()` が呼び出された場合は True。
---@since 7.5
function LrProgressScope:isPaused() end

--- この操作を一時停止すべきであることをシグナルします。ユーザーがカタログウィンドウのプログレスバーの右端にある「||」をクリックしたときに呼び出されます。これは即座に操作を一時停止するわけではありません。タスクが `:isPaused()` をポーリングし、結果が true の場合に操作を一時停止したときに発生します。
---@since 7.5
function LrProgressScope:pause() end

--- ユーザーによるこのプログレススコープのキャンセルを許可または禁止します。
---@param cancelable boolean キャンセルを許可する場合は True、禁止する場合は False。
---@since 1.3
function LrProgressScope:setCancelable(cancelable) end

--- この子タスクを識別するキャプションを変更します。
---@param caption string 新しいキャプション。
---@since 1.3
function LrProgressScope:setCaption(caption) end

--- このプログレススコープを不確定にします。不確定な場合、タスクの残りの量を判断できません。`progressScope:getPortionComplete()` は -1 を返します。不確定なプログレススコープは `LrDialogs:showModalProgressDialog()` のコンテキストでのみ有用であり、Lightroom のカタログウィンドウでは正しく表示されません。
---@since 1.3
function LrProgressScope:setIndeterminate() end

--- このプログレススコープの UI 優先度をユーザーが変更できるかどうかを設定します。
---@param inPrior boolean UI 優先度を低く設定する場合は True、高く設定する場合は False。
---@since 8.4
function LrProgressScope:setLowUiPriority(inPrior) end

--- このプログレススコープをユーザーが一時停止できるかどうかを設定します。
---@param pausable any
---@param cancelable boolean 許可する場合は True、禁止する場合は False。
---@since 7.5
function LrProgressScope:setPausable(pausable, cancelable) end

--- このタスクの完了した割合を設定します。
---@param amountDone number 完了度。0 から totalAmount までの値。
---@param totalAmount? number 範囲の終了値。nil の場合はデフォルトの範囲 [0..1] が使用されます。
---@since 1.3
function LrProgressScope:setPortionComplete(amountDone, totalAmount) end

--- このオブジェクトの型を報告します。
---@return string 'LrProgressScope'。
---@since 4.1
function LrProgressScope:type() end

return LrProgressScope
