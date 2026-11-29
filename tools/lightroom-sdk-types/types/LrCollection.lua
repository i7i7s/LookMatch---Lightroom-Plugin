---@meta

---@class LrCollection: LrObject
local LrCollection = {}

--- Adds photos to this collection. Must be called from within a `withWriteAccessDo` gate.
---@param photos LrPhoto[]: Array of photo objects.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:addPhotos( photos ) end

--- Deletes this collection from the catalog. Must be called from within a `withWriteAccessDo` gate.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:delete() end

--- Retrieves the current name of this collection.
---@return string: Collection name.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollection:getName() end

--- Retrieves the parent collection set containing this collection, if any.
---@return LrCollectionSet?: Parent set object, or nil.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollection:getParent() end

--- Retrieves all photos in this collection.
---@return LrPhoto[]: Array of photo objects.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollection:getPhotos() end

--- Retrieves the search description for a smart collection.
---@return table: Table containing the search description.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 5.0
function LrCollection:getSearchDescription() end

--- Reports whether this collection is a smart collection.
---@return boolean: True if it is a smart collection.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCollection:isSmartCollection() end

--- Removes all photos from this collection. Must be called from within a `withWriteAccessDo` gate.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:removeAllPhotos() end

--- Removes specified photos from this collection. Must be called from within a `withWriteAccessDo` gate.
---@param photos LrPhoto[]: Array of photo objects to remove.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:removePhotos( photos ) end

--- Sets a new name for this collection. Must be called from within a `withWriteAccessDo` gate.
---@param name string: New name.
---@return boolean: True on success; false if a collection with the same name and parent already exists.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:setName( name ) end

--- Sets a new parent for this collection. Must be called from within a `withWriteAccessDo` gate.
---@param parent LrCollectionSet?: New parent collection set. Use nil to make it top-level.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:setParent( parent ) end

--- Sets the search description for a smart collection. Must be called from within a `withWriteAccessDo` gate.
---@param searchDesc table: Search descriptor table.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 3.0
function LrCollection:setSearchDescription( searchDesc ) end

--- Reports the type of this object ('LrCollection').
---@return string: 'LrCollection'.
---@since 3.0
function LrCollection:type() end

--- (Read-Only) The catalog object containing this collection.
---@return LrCatalog
---@since 3.0
LrCollection.catalog = nil

--- (Read-Only) Local identifier for this collection, unique within this catalog.
---@return number
---@since 3.0
LrCollection.localIdentifier = nil

return LrCollection
