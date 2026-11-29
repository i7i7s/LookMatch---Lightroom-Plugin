---@meta

---@class LrCollectionSet: LrObject
local LrCollectionSet = {}

--- Removes this collection set from the catalog. Must be called from within a `withWriteAccessDo` gate.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollectionSet:delete() end

--- Retrieves the collection sets that are immediate children of this set, if any. Does not go into nested sets.
---@return LrCollectionSet[]: Array of collection set objects, or an empty array.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollectionSet:getChildCollectionSets() end

--- Retrieves the collections that are immediate children of this set. Does not go into nested sets.
---@return LrCollection[]: Array of collection objects.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollectionSet:getChildCollections() end

--- Retrieves all immediate members of this set, both collections and collection sets.
---@return (LrCollection|LrCollectionSet)[]: Array of collection and set objects.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollectionSet:getChildren() end

--- Retrieves the current name of this set.
---@return string: The name.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollectionSet:getName() end

--- Retrieves the parent set, if any, of this collection set.
---@return LrCollectionSet?: The parent set, or nil.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollectionSet:getParent() end

--- Sets a new name for this collection set. Must be called from within a `withWriteAccessDo` gate.
---@param name string: The new name.
---@return boolean: True on success; false if there is already a collection or collection set with the same name and parent.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollectionSet:setName( name ) end

--- Sets a new parent for the collection set. Must be called from within a `withWriteAccessDo` gate.
---@param parent LrCollectionSet?: The new parent set. Use nil to make this a top-level collection set.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollectionSet:setParent( parent ) end

--- Reports the type of this object ('LrCollectionSet').
---@return string: 'LrCollectionSet'.
---@since 3.0
function LrCollectionSet:type() end

--- (Read-Only) The catalog object that contains this collection set.
---@return LrCatalog
---@since 3.0
LrCollectionSet.catalog = nil

--- (Read-Only) The local identifier of this collection set.
---@return number
---@since 3.0
LrCollectionSet.localIdentifier = nil

return LrCollectionSet
