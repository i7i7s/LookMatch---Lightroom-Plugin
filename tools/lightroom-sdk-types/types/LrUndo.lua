---@meta

---@class LrUndo
local LrUndo = {}

--- Returns true if the redo command is currently enabled.
---@return boolean
---@since 6.0
function LrUndo.canRedo() end

--- Returns true if the undo command is currently enabled.
---@return boolean
---@since 6.0
function LrUndo.canUndo() end

--- Redoes the last undone history state.
---@since 6.0
function LrUndo.redo() end

--- Undoes the last history state.
---@since 6.0
function LrUndo.undo() end

return LrUndo
