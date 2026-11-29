---@meta

---@class LrObservableTable
local LrObservableTable = {}

--- Registers an observer for changes to a property in the table. The handler function is called when the observed property value changes.
---@param condition string The key name of the property to watch.
---@param table? table An optional table to associate with this observation. You can use this same table in a subsequent `removeObserver` call to stop watching.
---@param func function The handler function that is called when the observed property changes. This function receives these arguments:
---  - `propertyTable`: This property table.
---  - `key`: The key whose value changed.
---  - `newValue`: The new value of the key.
---@since 1.3
function LrObservableTable.addObserver( condition, table, func ) end

--- Returns an iterator function for looping over the contents of this table. Similar to Lua's built-in `pairs` function, but works on observable tables.
---@return function An iterator suitable for use in a `for` loop.
---@since 1.3
function LrObservableTable.pairs() end

--- Removes an existing observer registration for a property. The handler will no longer be called when the observed property value changes.
---@note This form can only be used if a table was provided to `addObserver`.
---@param condition string The key name of the property to stop watching.
---@param table table The table that was associated with this observation when `addObserver` was called.
---@since 1.3
function LrObservableTable.removeObserver( condition, table ) end

return LrObservableTable
