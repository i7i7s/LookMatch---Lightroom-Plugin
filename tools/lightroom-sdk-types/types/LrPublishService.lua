---@meta

---@class LrPublishService
local LrPublishService = {}

--- Creates a new published collection in this publish service.
---@param name string The name of the new published collection.
---@param parent LrPublishedCollectionSet? The parent of the new collection, or nil to create at the top level.
---@param canReturnExisting boolean? True to return an existing published collection with this name.
---@return LrPublishedCollection On success, the new published collection object. If a collection with this name already exists, nil (if canReturnExisting is false) or that collection object.
---@note Must be called from within one of the catalog:with___WriteAccessDo gates.
---@since 3.0
function LrPublishService:createPublishedCollection( name, parent, canReturnExisting ) end

--- Creates a new collection set in this publish service.
---@param name string The name of the new collection set.
---@param parent LrPublishedCollectionSet? The parent of the new collection set, or nil to create at the top level.
---@param canReturnExisting boolean? True to return an existing published collection set with this name.
---@return LrPublishedCollectionSet On success, the new published collection set object. If a collection set with this name already exists, nil (if canReturnExisting is false) or that collection set object.
---@note Must be called from within one of the catalog:with___WriteAccessDo gates.
---@since 3.0
function LrPublishService:createPublishedCollectionSet( name, parent, canReturnExisting ) end

--- Creates a new published smart collection in this publish service.
---@param name string The name of the new published smart collection.
---@param searchDesc table A search descriptor that defines what metadata fields to search, and how to match against a given value.
---@param parent LrPublishedCollectionSet? The parent of the new collection, or nil to create at the top level.
---@param canReturnExisting boolean? True to return an existing published collection with this name.
---@return LrPublishedCollection On success, the new published collection object. If a collection with this name already exists, nil (if canReturnExisting is false) or that collection object.
---@note Must be called from within one of the catalog:with___WriteAccessDo gates.
---@since 3.0
function LrPublishService:createPublishedSmartCollection( name, searchDesc, parent, canReturnExisting ) end

--- Retrieves the photo collection sets that are immediate children of this service.
---@return LrPublishedCollectionSet[] The contained collection-set objects.
---@note This function must be called from within an asynchronous task started using LrTasks.
---@since 3.0
function LrPublishService:getChildCollectionSets() end

--- Retrieves the photo collections that are immediate children of this service. Does not recurse into collection sets.
---@return LrPublishedCollection[] The contained collection objects.
---@note This function must be called from within an asynchronous task started using LrTasks.
---@since 3.0
function LrPublishService:getChildCollections() end

--- Retrieves the current name of the publish service.
---@return string The name.
---@note This function must be called from within an asynchronous task started using LrTasks.
---@since 3.0
function LrPublishService:getName() end

--- Retrieves the unique identifier for the plug-in to which this service belongs.
---@return string The plug-in ID.
---@note This function must be called from within an asynchronous task started using LrTasks.
---@since 3.0
function LrPublishService:getPluginId() end

--- Retrieves the current plug-in defined settings for the publish service.
---@return table The settings.
---@note This function must be called from within an asynchronous task started using LrTasks.
---@since 3.0
function LrPublishService:getPublishSettings() end

--- Reports the type of this object.
---@return string 'LrPublishService'.
---@since 3.0
function LrPublishService:type() end

--- (Read-Only) The catalog object that contains this publish service.
---@return LrCatalog
---@since 3.0
function LrPublishService:catalog() end

--- (Read-Only) The local identifier of the publish service, unique within the catalog.
---@return number
---@since 3.0
function LrPublishService:localIdentifier() end

return LrPublishService
