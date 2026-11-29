---@meta

---@class LrLogger
local LrLogger = setmetatable({}, {
    ---@param name string?
    ---@return LrLogger
    ---@since 1.3
    __call = function(_, name) end,
})

--- Creates a new logger or finds and returns an existing one. Loggers are silent until configured with `LrLogger:enable()`.

--- Feeds log output through the action function defined for 'debug' messages.
---@param ... any Data to be printed, of any type; `tostring()` is called on all values.
---@since 1.3
function LrLogger:debug( ... ) end

--- Feeds log output through the action function defined for 'debug' messages, using string.format to prepare the output.
---@param format string formatting instructions (see Lua's string.format for details)
---@param ... any Arguments to string.format required by format string
---@since 2.0
function LrLogger:debugf( format, ... ) end

--- Disables all log output from this logger. Equivalent to `logger:enable( false )`.
---@since 1.3
function LrLogger:disable() end

--- Enables specific log output from this logger.
---@param actions string|table What action to take for each log action type. For each of the action types, this must be either a function that takes a string (the log message), or one of the following strings:
---    *   `print`: print to console log
---    *   `traceback`: print to console log with stack traceback
---    *   `logfile`: print to a log file named for the logger.
---@since 1.3
function LrLogger:enable( actions ) end

--- Feeds log output through the action function defined for 'error' messages.
---@param ... any Data to be printed, of any type; `tostring()` is called on all values.
---@since 1.3
function LrLogger:error( ... ) end

--- Feeds log output through the action function defined for 'error' messages, using string.format to prepare the output.
---@param format string formatting instructions (see Lua's string.format for details)
---@param ... any Arguments to string.format required by format string
---@since 2.0
function LrLogger:errorf( format, ... ) end

--- Feeds log output through the action function defined for 'fatal' messages.
---@param ... any Data to be printed, of any type; `tostring()` is called on all values.
---@since 1.3
function LrLogger:fatal( ... ) end

--- Feeds log output through the action function defined for 'fatal' messages, using string.format to prepare the output.
---@param format string formatting instructions (see Lua's string.format for details)
---@param ... any Arguments to string.format required by format string
---@since 2.0
function LrLogger:fatalf( format, ... ) end

--- Feeds log output through the action function defined for 'info' messages.
---@param ... any Data to be printed, of any type; `tostring()` is called on all values.
---@since 1.3
function LrLogger:info( ... ) end

--- Feeds log output through the action function defined for 'info' messages, using string.format to prepare the output.
---@param format string formatting instructions (see Lua's string.format for details)
---@param ... any Arguments to string.format required by format string
---@since 2.0
function LrLogger:infof( format, ... ) end

--- Creates optimized versions of specified log functions for use in tight loops. This version avoids the overhead of the method lookup, and is reduced to a no-op function when logging is disabled.
---@param ... string The names of log functions to optimize.
---@return ...
---@since 1.3
function LrLogger:quick( ... ) end

--- Creates optimized versions of specified log functions for use in tight loops. This version avoids the overhead of the method lookup, and is reduced to a no-op function when logging is disabled. Unlike the functions returned by `logger:quick`, these functions take `string.format` instructions.
---@param ... string The names of log functions to optimize.
---@return ...
---@since 2.0
function LrLogger:quickf( ... ) end

--- Feeds log output through the action function defined for 'trace' messages.
---@param ... any Data to be printed, of any type; `tostring()` is called on all values.
---@since 1.3
function LrLogger:trace( ... ) end

--- Feeds log output through the action function defined for 'trace' messages, using string.format to prepare the output.
---@param format string formatting instructions (see Lua's string.format for details)
---@param ... any Arguments to string.format required by format string
---@since 2.0
function LrLogger:tracef( format, ... ) end

--- Reports the type of this object.
---@return string 'LrLogger'.
---@since 4.1
function LrLogger:type() end

--- Feeds log output through the action function defined for 'warn' messages.
---@param ... any Data to be printed, of any type; `tostring()` is called on all values.
---@since 1.3
function LrLogger:warn( ... ) end

--- Feeds log output through the action function defined for 'warn' messages, using string.format to prepare the output.
---@param format string formatting instructions (see Lua's string.format for details)
---@param ... any Arguments to string.format required by format string
---@since 2.0
function LrLogger:warnf( format, ... ) end

return LrLogger
