---@meta

---@class LrBinding
local LrBinding = {}

---@class LrBindingKeySpec
---@field key string
---@field bind_to_object table?
---@field object table?

--- Creates a binding that determines if the values of all the source keys evaluate to true. The return value is placed in the bound view property, which must be Boolean.
---@param optObject table? If specified, overrides the default bound table.
---@param keys string|string[]|LrBindingKeySpec Additional arguments for the keys whose values are observed. An argument can be a simple string (a key name from the bound table), or a table that specifies a key from a different table, as a key-value pair:
---@return boolean True if all of the source values evaluate to true, false otherwise.
---@since 1.3
function LrBinding.andAllKeys( optObject, keys ) end

--- Creates a binding that determines if the source value is equal to a comparison value. The return value is placed in the bound view property, which must be Boolean.
---@param key string The key to bind to.
---@param compareValue any The key in the bound table whose value is observed.
---@param optObject table? If specified, overrides the default bound table.
---@return boolean True if the source value is equal to the comparison value, false otherwise.
---@since 1.3
function LrBinding.keyEquals( key, compareValue, optObject ) end

--- Creates a binding that determines if the source value is not present. The return value is placed in the bound view property, which must be Boolean.
---@param key string The key in the bound table whose value is observed.
---@param optObject table? If specified, overrides the default bound table.
---@return boolean True if the source value is nil, false otherwise.
---@since 1.3
function LrBinding.keyIsNil( key, optObject ) end

--- Creates a binding that determines if the source value is not equal to a comparison value. The return value is placed in the bound view property, which must be Boolean.
---@param key string The key in the bound table whose value is observed.
---@param compareValue any The value to compare against.
---@param optObject table? If specified, overrides the default bound table.
---@return boolean True if the source value is not equal to the comparison value, false otherwise.
---@since 1.3
function LrBinding.keyIsNot( key, compareValue, optObject ) end

--- Creates a binding that determines if the source value is present. The return value is placed in the bound view property, which must be Boolean.
---@param key string The key in the bound table whose value is observed.
---@param optObject table? If specified, overrides the default bound table.
---@return boolean True if the source value is not nil, false otherwise.
---@since 1.3
function LrBinding.keyIsNotNil( key, optObject ) end

--- Creates a table that automatically sends notifications whenever values in the table are changed. You can set this as the bound table for an `LrView` object, or pass it as the `optObject` to any of the `LrBinding` functions.
---@param functionContext LrFunctionContext The function-context object that manages the lifetime of this property table. All notifications are canceled automatically when the context exits.
---@return LrObservableTable The observable table.
---@since 1.3
function LrBinding.makePropertyTable( functionContext ) end

--- Creates a binding that negates the source value, if it is Boolean or numeric. For a value of any other type, the transformation returns nil. This is a two-way binding; changes in the view property also place the negated value in the bound table key.
---@param key string The key in the bound table whose value is observed.
---@param optObject table? If specified, overrides the default bound table.
---@return boolean|number True if the source value is false, false if it is true. The negation of a numeric value.
---@since 1.3
function LrBinding.negativeOfKey( key, optObject ) end

--- Creates a binding that determines if the values of any of the source keys evaluate to true. The return value is placed in the bound view property, which must be Boolean.
---@param optObject table? If specified, overrides the default bound table.
---@param keys string|string[]|LrBindingKeySpec The keys whose values are observed. Entries can be simple key names from the bound table, or you can specify a key in another table, using a key-value pair, in which the value part can be a table with these items:
---@return boolean True if any of the source values evaluate to true, false otherwise.
---@since 1.3
function LrBinding.orAllKeys( optObject, keys ) end

--- Your transformation function should return this value to indicate that the current direction is not supported by the transform.
---@type number
---@since 1.3
LrBinding.kUnsupportedDirection = nil

return LrBinding
