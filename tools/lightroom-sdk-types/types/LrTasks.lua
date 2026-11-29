---@meta

---@class LrTasks
local LrTasks = {}

--- Reports whether a cooperative task is currently running; that is, a task that was started with `LrTasks.startAsyncTask()` or similar.
---@return boolean
---@since 1.3
function LrTasks.canYield() end

--- Similar to Lua's built-in `os.execute()` function, but blocks only the task that calls it, instead of blocking the entire application.
---@param cmd string A command to pass to the command line of the OS shell.
---@return number The exit status of the OS shell.
---@since 1.3
---@note Sandbox restrictions apply for version 5.0 and higher when purchased from the Mac App Store.
function LrTasks.execute(cmd) end

--- Simulates Lua's standard `pcall()`, but in a way that allows a call to `LrTasks.yield()` to occur inside it.
---@param func function The function to call.
---@param ... any Parameters that are passed through to the function.
---@return boolean, ... Success (true) or failure (false) + the return values from the function.
---@since 1.3
function LrTasks.pcall(func, ...) end

--- Temporarily stops this task and allows other tasks on Lightroom's main user interface thread to proceed. This task will resume no earlier than the given number of seconds later.
---@param delay number The number of seconds to delay. Fractional values are allowed.
---@since 2.0
function LrTasks.sleep(delay) end

--- Starts a function that will run as a cooperative task on Lightroom's main thread. If an error is thrown, it shows a standard error dialog.
---@param func function The function to start.
---@param optName string? A name to assign to the task (debugging only).
---@since 1.3
---@note For integration with function contexts, see `LrFunctionContext.postAsyncTaskWithContext`.
function LrTasks.startAsyncTask(func, optName) end

--- Starts a function that will run as a cooperative task on Lightroom's main thread. This version does not automatically show an error dialog on failure.
---@param func function The function to start.
---@param optName string? A name to assign to the task (debugging only).
---@since 1.3
function LrTasks.startAsyncTaskWithoutErrorHandler(func, optName) end

--- Temporarily stops this task and allows other tasks on Lightroom's main user interface thread to proceed. This task will resume at an unspecified time in the relatively near future (usually well under a second).
---@since 1.3
function LrTasks.yield() end

return LrTasks
