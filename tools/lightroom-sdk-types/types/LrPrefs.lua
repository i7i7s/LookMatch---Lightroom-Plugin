---@meta

---@class LrPrefs
local LrPrefs = {}

--- Retrieves the preferences table for a plug-in.
---@param pluginId string? The toolkit ID of the plug-in, or `nil` for the currently running plug-in.
---@return LrObservableTable The preferences table for the plug-in.
---@since 1.3
function LrPrefs.prefsForPlugin( pluginId ) end

return LrPrefs
