---@meta

---@class LrDialogs
local LrDialogs = {}

---@class LrDialogsMessageWithDoNotShowArgs
---@field message string
---@field info string?
---@field actionPrefKey string

---@class LrDialogsFloatingDialogArgs
---@field title string
---@field contents LrView
---@field blockTask boolean?
---@field save_frame string?
---@field onShow function?
---@field windowWillClose function?
---@field selectionChangeObserver function?
---@field sourceChangeObserver function?

---@class LrDialogsModalDialogArgs
---@field title string
---@field resizable boolean|string
---@field contents LrView
---@field accessoryView LrView?
---@field actionVerb string?
---@field actionBinding table?
---@field cancelVerb string?
---@field otherVerb string?
---@field save_frame string?

---@class LrDialogsPromptForActionArgs
---@field message string
---@field info string?
---@field actionPrefKey string
---@field verbBtns table[]

---@class LrDialogsOpenPanelArgs
---@field title string
---@field prompt string
---@field canChooseFiles boolean
---@field canChooseDirectories boolean
---@field canCreateDirectories boolean
---@field allowsMultipleSelection boolean
---@field fileTypes string|string[]
---@field accessoryView LrView
---@field initialDirectory string?

---@class LrDialogsSavePanelArgs
---@field title string
---@field prompt string
---@field requiredFileType string
---@field canCreateDirectories boolean
---@field accessoryView LrView

---@class LrDialogsProgressDialogParams
---@field title string
---@field caption string?
---@field width number?
---@field cannotCancel boolean?
---@field functionContext LrFunctionContext

--- Invokes an error dialog if an error results from the execution of a function in a given context.
---@param context LrFunctionContext The function-context object for the function.
---@since 1.3
function LrDialogs.attachErrorDialogToFunctionContext( context ) end

--- Invokes a modal dialog for confirmation with an action button, a cancel button, and optionally one other button.
---@param message string The main alert message string (title of the dialog).
---@param info string? A secondary message string shown in a smaller font below the main message.
---@param actionVerb string? Label for the action button. Default is "OK".
---@param cancelVerb string? Label for the cancel button. Default is "Cancel".
---@param otherVerb string? Label for an optional third button.
---@return string The button used to dismiss the dialog: "ok", "cancel", or "other".
---@since 1.3
function LrDialogs.confirm( message, info, actionVerb, cancelVerb, otherVerb ) end

--- Invokes a modal dialog to display a message with a single "OK" button.
---@param message string The main message to display.
---@param info string? A secondary message to display.
---@param style string? The visual style: "warning" (default), "info", or "critical".
---@since 1.3
function LrDialogs.message( message, info, style ) end

--- Invokes a message dialog that prompts for an action and includes a "Do not show" checkbox.
---@param args LrDialogsMessageWithDoNotShowArgs
---@since 1.3
function LrDialogs.messageWithDoNotShow( args ) end

--- Invokes a custom dialog box as a floating dialog.
---@param plugin _PLUGIN Your plug-in object.
---@param args LrDialogsFloatingDialogArgs
---@since 5.0
function LrDialogs.presentFloatingDialog( plugin, args ) end

--- Invokes a custom dialog box as a modal dialog using an LrView hierarchy.
---@param args LrDialogsModalDialogArgs
---@return string The unique return value of the button used: "ok", "cancel", or "other".
---@since 1.3
function LrDialogs.presentModalDialog( args ) end

--- Invokes a dialog that prompts for an action and includes a "Do not show" checkbox.
---@param args LrDialogsPromptForActionArgs
---@return string? Selected action identifier, or nil if cancelled.
---@since 1.3
function LrDialogs.promptForActionWithDoNotShow( args ) end

--- Resets "Do not show" flags.
---@param actionPrefKey string? Name of the key to reset. If nil, all keys for the plug-in are reset.
---@since 3.0
function LrDialogs.resetDoNotShowFlag( actionPrefKey ) end

--- Invokes the platform Open File dialog.
---@param args LrDialogsOpenPanelArgs
---@return string[] Array of path names or nil if cancelled.
---@since 1.3
function LrDialogs.runOpenPanel( args ) end

--- Invokes the platform Save File dialog.
---@param args LrDialogsSavePanelArgs
---@return string? Path of the saved file or nil if cancelled.
---@since 1.3
function LrDialogs.runSavePanel( args ) end

--- Shows a message in a window that quickly fades away.
---@param message string The message to display.
---@param fadeDelay number? Seconds to show message (default 1.2).
---@since 5.0
function LrDialogs.showBezel( message, fadeDelay ) end

--- Invokes a modal dialog that displays an error message.
---@param errorString string The error string to display.
---@since 1.3
function LrDialogs.showError( errorString ) end

--- Shows a modal progress dialog that blocks the UI until the task is complete.
---@param params LrDialogsProgressDialogParams
---@return LrProgressScope
---@since 2.0
function LrDialogs.showModalProgressDialog( params ) end

--- Dismisses a currently displayed modal dialog.
---@param dialog LrView The dialog to dismiss or any element within it.
---@param result string Value to return from the invocation function (e.g., "ok", "cancel").
---@since 1.3
function LrDialogs.stopModalWithResult( dialog, result ) end

return LrDialogs
