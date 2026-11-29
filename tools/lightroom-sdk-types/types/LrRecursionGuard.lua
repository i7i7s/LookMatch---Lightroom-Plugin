---@meta

---@class LrRecursionGuard
local LrRecursionGuard = setmetatable({}, {
    ---@param name string?
    ---@return LrRecursionGuard
    ---@since 2.0
    __call = function(_, name) end,
})

--- Creates a new recursion guard.

--- Calls a function, but only if we are not already inside a call that has been guarded by this guard.
--- If `recursionGuard.active == true`, does nothing.
---@param func function The function to call.
---@param ... any Any additional parameters are passed through to the function being called.
---@since 2.0
function LrRecursionGuard:performWithGuard(func, ...) end

--- (Boolean) True if this recursion guard is currently active; that is, currently inside a call to `recursionGuard:performWithGuard()`.
---@since 2.0
LrRecursionGuard.active = nil

return LrRecursionGuard
