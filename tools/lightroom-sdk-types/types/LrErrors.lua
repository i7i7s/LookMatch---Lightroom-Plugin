---@meta

---@class LrErrors
local LrErrors = {}

--- Reports whether an error string returned from a protected call (pcall) represents a user cancellation.
---@param errorString string The error message returned from pcall.
---@return boolean True if the message represents a user cancellation.
---@since 1.3
function LrErrors.isCanceledError( errorString ) end

--- Throws an error indicating that a task was canceled by the user.
---@since 1.3
function LrErrors.throwCanceled() end

--- Throws an error with a given message. Use the function `LrDialogs.attachErrorDialogToFunctionContext()` to show a standard error dialog that displays this text.
---@param text string The user-visible error message.
---@since 1.3
function LrErrors.throwUserError( text ) end

return LrErrors
