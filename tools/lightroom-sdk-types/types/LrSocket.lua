---@meta

---@class LrSocket
local LrSocket = {}

---@class LrSocketBindParams
---@field functionContext LrFunctionContext
---@field plugin _PLUGIN
---@field port number
---@field mode string
---@field onConnecting fun(socket: table, port: number)
---@field onConnected fun(socket: table, port: number)
---@field onError fun(socket: table, error: string)
---@field onMessage fun(socket: table, message: string)
---@field onClosed fun(socket: table)

---@class socket
local socket = {}

--- 読み取りまたは書き込み操作のために、localhost 上でソケット接続を開きます。
---@param params LrSocketBindParams: 以下のパラメータを含むテーブル
---@return table: 以下のメソッドを持つコントローラーオブジェクト
---@since 6.0
function LrSocket.bind( params ) end

--- ソケット接続を閉じます。
---@param self socket: ソケットオブジェクト。
---@since 6.0
function socket:close() end

--- ソケットに接続の再確立を要求します。
---@param self socket: ソケットオブジェクト。
---@since 6.0
function socket:reconnect() end

--- "send" モードのソケット経由でメッセージを送信します。
---@param self socket: ソケットオブジェクト。
---@param message string: 送信するメッセージ。
---@since 6.0
function socket:send( message ) end

--- このオブジェクトの型を報告します。
---@param self socket: ソケットオブジェクト。
---@return string: 'LrSocket'
---@since 6.0
function socket:type() end

return LrSocket
