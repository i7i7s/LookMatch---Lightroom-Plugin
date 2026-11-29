---@meta

---@class LrPublishedCollectionSet
local LrPublishedCollectionSet = {}

--- Removes this published-collection set from the catalog.
---@since 3.0
function LrPublishedCollectionSet:delete() end

--- Retrieves the published collection sets that are immediate children of this set, if any.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishedCollectionSet[] The published-collection set objects, or an empty array.
---@since 3.0
function LrPublishedCollectionSet:getChildCollectionSets() end

--- Retrieves the published collections that are immediate children of this set. Does not go into nested sets.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishedCollection[] The published-collection objects.
---@since 3.0
function LrPublishedCollectionSet:getChildCollections() end

--- Retrieves all immediate members of this set, both published collections and collection sets.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishedCollection[]|LrPublishedCollectionSet[] The collection and set objects.
---@since 3.0
function LrPublishedCollectionSet:getChildren() end

--- Retrieves an information summary about this published collection set.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return table A table with the following information:
---  - name: Name of the published collection set.
---  - localIdentifier: Internal ID number of the collection set (the local identifier).
---  - remoteId: The ID of the collection set on the remote service.
---  - remoteUrl: URL of the collection set (if applicable) as published.
---  - isDefaultCollection: (Boolean) True if this is the default collection.
---  - parents: (array of tables) Information about any published collection sets that contain this collection. An array of tables, each containing `name`, `localCollectionId`, `remoteCollectionId`, and `publishedUrl`.
---  - collectionSettings: (table) Any collection-specific settings that have been stored by the plug-in.
---  - publishSettings: (table) Publish settings for this plug-in.
---@since 3.0
function LrPublishedCollectionSet:getCollectionSetInfoSummary() end

--- Retrieves the current name of this set.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return string The name.
---@since 3.0
function LrPublishedCollectionSet:getName() end

--- Retrieves the parent set, if any of this published-collection set.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishedCollectionSet? The parent set, or nil.
---@since 3.0
function LrPublishedCollectionSet:getParent() end

--- Retrieves the remote service's unique identifier for this published collection set, as previously recorded by the plug-in.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return string|number The remote ID.
---@since 3.0
function LrPublishedCollectionSet:getRemoteId() end

--- Retrieves the URL for this published collection set, as assigned by the remote service and previously recorded by the plug-in.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return string? The remote URL.
---@since 3.0
function LrPublishedCollectionSet:getRemoteUrl() end

--- Retrieves the publish service that this set belongs to.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishService The publish-service object.
---@since 3.0
function LrPublishedCollectionSet:getService() end

--- Sets the plug-in-specific settings for this published collection set.
---@param settings table The table of settings; contents are defined by the plug-in.
---@since 3.0
function LrPublishedCollectionSet:setCollectionSetSettings(settings) end

--- Sets a new name for this published collection set.
---@param name string The new name.
---@return boolean True on success, false if there is already a published collection or collection set with the same name and parent.
---@since 3.0
function LrPublishedCollectionSet:setName(name) end

--- Sets a new parent for this published collection set.
---@param parent LrPublishedCollectionSet? The new parent set in the same LrPublishService, or nil to make this an immediate child of the service that contains it.
---@since 3.0
function LrPublishedCollectionSet:setParent(parent) end

--- Sets the unique identifier for this published collection set as understood by the remote service.
---@param remoteId string|number The new remote ID.
---@since 3.0
function LrPublishedCollectionSet:setRemoteId(remoteId) end

--- Sets the URL for this published collection set, as provided by the remote service.
---@param url string The URL.
---@since 3.0
function LrPublishedCollectionSet:setRemoteUrl(url) end

--- Reports the type of this object.
---@return string 'LrPublishedCollectionSet'.
---@since 3.0
function LrPublishedCollectionSet:type() end

--- (Read-Only) The catalog object that contains this published-collection set.
---@return LrCatalog
---@since 3.0
function LrPublishedCollectionSet:catalog() end

--- (Read-Only) The local identifier of the published collection, unique within the catalog.
---@note Must not be called from within the same catalog:with___WriteAccessDo gate in which the collection object was created.
---@return number
---@since 3.0
function LrPublishedCollectionSet:localIdentifier() end

return LrPublishedCollectionSet
