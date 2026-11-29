---@meta

---@class LrView
---@field viewFactory LrViewFactory
local LrView = {}

---@type LrViewFactory
LrView.viewFactory = {}

--- Declares a data property binding.
---@param binding string|table The data property name, or a table with entries like `key`, `bind_to_object`, `transform`.
---@return table
---@since 1.3
function LrView.bind( binding ) end

--- Defines a view that is only added to the layout if the condition is truthy.
---@param condition any Truthy (not nil or false) means the view is added.
---@param view any The view to add.
---@return any The view description, or `kIgnoredView`.
---@since 2.0
function LrView.conditionalItem( condition, view ) end

--- Generates a factory object for creating views and controls.
---@return LrViewFactory
---@since 1.3
function LrView.osFactory() end

--- Declares that attributes (usually size) are shared with other views.
---@param name string The name used for sharing.
---@return table
---@since 1.3
function LrView.share( name ) end

--- Defines a constant for an ignored view object.
LrView.kIgnoredView = {}

return LrView
