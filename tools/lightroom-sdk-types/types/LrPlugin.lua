---@meta

---@alias _PLUGIN LrPlugin

---@class LrPlugin
local LrPlugin = {}

--- Reports whether a resource exists in this plug-in. Typically this is a file in the plug-in folder.
---@param name string The name of the resource, with no path information included.
---@return boolean True if the resource exists; false if not.
---@since 1.3
function LrPlugin:hasResource(name) end

--- Retrieves a reference to a resource in this plug-in. Typically this is a file in the plug-in folder.
---@param name string The name of the resource, with no path information included.
---@return string A reference to the resource, which can be passed to an `LrView` picture control, for example.
---@since 1.3
function LrPlugin:resourceId(name) end

--- Reports the type of this object.
---@return string 'LrPlugin'.
---@since 4.1
function LrPlugin:type() end

--- Reports whether the plug-in is enabled.
---@type boolean
---@since 3.0
LrPlugin.enabled = nil

--- Retrieves the unique identifier of this plug-in.
---@type string
---@since 1.3
LrPlugin.id = nil

--- Retrieves the absolute path of the plug-in folder or package.
---@type string
---@since 1.3
LrPlugin.path = nil

return LrPlugin
