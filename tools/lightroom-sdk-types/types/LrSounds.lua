---@meta

---@class LrSounds
local LrSounds = {}

--- Returns an array of system sounds that can be played via playSystemSound.
---@return table[]
---@since 6.0
---@note This function must be called from within an asynchronous task started using LrTasks.
function LrSounds.getSystemSounds() end

--- Plays a specified system sound.
---@param systemSound table One of the sound objects returned by getSystemSounds().
---@since 6.0
---@note This function must be called from within an asynchronous task started using LrTasks.
function LrSounds.playSystemSound(systemSound) end

return LrSounds
