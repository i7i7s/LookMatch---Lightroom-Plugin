---@meta

---@class LrFunctionContext
local LrFunctionContext = {}

--- Calls the main function, then calls all of the cleanup handlers before returning control.
---@param name string A name for this context (used only for debugging).
---@param func function The main function to call.
---@param ... any Other parameters passed directly to the main function. The function-context instance is inserted in front of these parameters.
---@return any The call results; that is, whatever is returned from the main function.
---@since 1.3
---@note If called from an asynchronous task, uses `LrTasks.pcall()` to make a yield-safe call.
function LrFunctionContext.callWithContext(name, func, ...) end

--- Same as `callWithContext`, but calls the function in a fashion that disables `LrTasks.yield` from working. Use if you need to ensure that the called function is completed as an atomic unit.
---@param name string A name for this context (used only for debugging).
---@param func function The main function to call.
---@param ... any Other parameters passed directly to the main function. The function-context instance is inserted in front of these parameters.
---@return any The call results; that is, whatever is returned from the main function.
---@since 2.0
function LrFunctionContext.callWithContext_noyield(name, func, ...) end

--- Runs the main function in a known-safe function environment. Equivalent to `setfenv( func, {} ); return func( ... )`.
---@param func function The main function to call, with an empty environment.
---@param ... any Further arguments are passed through to the function.
---@return any The call results; that is, whatever is returned from the main function.
---@since 3.0
function LrFunctionContext.callWithEmptyEnvironment(func, ...) end

--- Runs the main function in a caller-provided function environment. Equivalent to `setfenv( func, env ); return func( ... )`.
---@param func function The main function to call.
---@param env table The function environment to use.
---@param ... any Further arguments are passed through to the function.
---@return any The call results; that is, whatever is returned from the main function.
---@since 3.0
function LrFunctionContext.callWithEnvironment(func, env, ...) end

--- Makes a protected call, like Lua's standard `pcall`, but calls all of the cleanup handlers before returning control.
---@param name string A name for this context (used only for debugging).
---@param func function The main function to call.
---@param ... any Other parameters passed directly to the main function. The function-context instance is inserted in front of these parameters.
---@return boolean, ... The pcall results; that is, a success/failure value, followed by any other return values of the called function.
---@since 1.3
---@note If called from an asynchronous task, uses `LrTasks.pcall()`. Cleanup handlers are deferred until the coroutine runs to completion or failure (not called when yielding).
function LrFunctionContext.pcallWithContext(name, func, ...) end

--- Same as `pcallWithContext`, but calls the function in a fashion that disables `LrTasks.yield` from working.
---@param name string A name for this context (used only for debugging).
---@param func function The main function to call.
---@param ... any Other parameters passed directly to the main function.
---@return boolean, ... The pcall results.
---@since 2.0
function LrFunctionContext.pcallWithContext_noyield(name, func, ...) end

--- Runs the main function in a known-safe function environment, catching any exceptions that occur. Equivalent to `setfenv( func, {} ); return pcall( func, ... )`.
---@param func function The main function to call, with an empty environment.
---@param ... any Further arguments are passed through.
---@return boolean, any True if the call succeeded, false if an error occurred; The call results.
---@since 3.0
function LrFunctionContext.pcallWithEmptyEnvironment(func, ...) end

--- Runs the main function in a caller-provided function environment, catching any exceptions that occur.
---@param func function The main function to call.
---@param env table The function environment to use.
---@param ... any Further arguments are passed through.
---@return boolean, any True if the call succeeded, false if an error occurred; The call results.
---@since 3.0
function LrFunctionContext.pcallWithEnvironment(func, env, ...) end

--- Runs the main function in an asynchronous/cooperative task, then calls any cleanup handlers.
---@param name string A name for this context (used only for debugging).
---@param func function The main function to run asynchronously. This function receives the `LrFunctionContext` object as its one and only parameter.
---@since 1.3
function LrFunctionContext.postAsyncTaskWithContext(name, func) end

--- Registers a cleanup handler in an instance. This function is called when the main function finishes or throws an error.
---@param func function The function to call upon completion of the main function. The parameters are the results from `pcall()`; that is, a success/failure value, followed by other results or the failure message.
---@since 1.3
function LrFunctionContext:addCleanupHandler(func) end

--- Registers a failure handler in an instance. This function is called only if the main function fails (throws an error).
---@param func function The function to call if the main function fails. The parameters are the results from `pcall()`; that is, `false` (failure) followed by the failure message.
---@since 1.3
function LrFunctionContext:addFailureHandler(func) end

--- Attaches a string to this function context to be shown in any error dialog triggered by `LrDialogs.attachErrorDialogToFunctionContext`.
---@param title string The descriptive string to be shown on error. Use the form "Unable to perform operation."
---@since 3.0
function LrFunctionContext:addOperationTitleForError(title) end

return LrFunctionContext
