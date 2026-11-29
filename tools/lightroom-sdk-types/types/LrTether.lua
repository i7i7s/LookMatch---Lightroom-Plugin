---@meta

---@class LrTether
local LrTether = {}

--- Returns boolean indicating whether or not each new tethered capture photo is selected.
---@return boolean
---@since 6.0
function LrTether.getAdvanceSelectionOnTetheredCapture() end

--- Returns boolean indicating if a tethered capture session is running.
---@return boolean
---@since 6.0
function LrTether.isTetherActive() end

--- Returns the number of photos currently being downloaded from the tethered camera.
---@return number
---@since 6.0
function LrTether.numDownloadsPending() end

--- Sets the preference controlling whether or not each new tethered capture photo is selected.
---@param advance boolean
---@since 6.0
function LrTether.setAdvanceSelectionOnTetheredCapture(advance) end

--- Starts a tethered capture session.
---@since 6.0
function LrTether.startTether() end

--- Stops a tethered capture session.
---@since 6.1
function LrTether.stopTether() end

--- Triggers a tethered capture. Does nothing if a tether session is not active.
---@since 6.0
function LrTether.triggerCapture() end

--- Triggers a tethered capture, blocking until finished.
--- This function must be called from within an asynchronous task started using LrTasks.
---@return boolean
---@since 6.0
function LrTether.triggerCaptureBlocking() end

return LrTether
