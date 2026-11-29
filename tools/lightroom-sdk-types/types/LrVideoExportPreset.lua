---@meta

---@class LrVideoExportPreset
local LrVideoExportPreset = {}

--- This function returns the target extension for the video format associated with this video export preset.
---@return string
---@since 4.0
function LrVideoExportPreset:extension() end

--- This function returns the identifier of the format corresponding to this video export preset.
---@return string
---@since 4.0
function LrVideoExportPreset:formatID() end

--- This function returns the name of the video export preset.
---@return string
---@since 4.0
function LrVideoExportPreset:name() end

--- For a preset provided by a plug-in, this function returns the path to the preset file associated with this video export preset. For any of the default presets, this function will return nil.
---@return string?
---@since 4.0
function LrVideoExportPreset:presetPath() end

--- This function returns the string which appears in the 'Target' information of the Video section in the Export Dialog when this video export preset is selected. In the case of custom video export preset, this is the string supplied for 'targetInfo' when the preset was added via the `LrExportSettings.addVideoExportPresets` API. Note that for some of the default (built-in) presets, the target info is generated dynamically based on certain properties of the source video. For such presets, this function returns nil.
---@return string?
---@since 4.0
function LrVideoExportPreset:targetInfo() end

--- Reports the type of this object.
---@return string
---@since 4.1
function LrVideoExportPreset:type() end

return LrVideoExportPreset
