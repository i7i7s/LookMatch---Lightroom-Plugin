---@meta

---@class LrPublishedCollection
local LrPublishedCollection = {}

--- Adds a photo with a remote ID and URL to this collection, if it is not a smart collection. If the photo exists in the collection, replaces the old remote ID and URL with the new values. Throws an exception if this is a smart collection and the photo is not already included. (For a smart collection, a reason to call this function would be to update the 'published' status of a photo.)
---@param photo LrPhoto The photo object.
---@param remoteID string|number The new remote unique identifier.
---@param remoteUrl string? The new URL, or nil.
---@param published boolean True to mark the photo as "already published", false to mark as "need to publish".
---@since 3.0
function LrPublishedCollection:addPhotoByRemoteId(photo, remoteID, remoteUrl, published) end

--- Adds photos to this collection, if it is not a smart collection. Throws an exception if this is a smart collection.
---@param photos LrPhoto[] The photo objects.
---@since 3.0
function LrPublishedCollection:addPhotos(photos) end

--- Adds a set of published photos, along with their publication data, to this collection, if it is not a smart collection. Throws an exception if this is a smart collection.
---@param publishedPhotos LrPublishedPhoto[] The publication-data objects. These point to the photo objects to be added.
---@since 3.0
function LrPublishedCollection:addPublishedPhotos(publishedPhotos) end

--- Removes this collection from the containing catalog.
---@since 3.0
function LrPublishedCollection:delete() end

--- Retrieves an information summary about this published collection.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return table A table with the following information:
---  - name: Name of the published collection
---  - localIdentifier: Internal ID number of the collection (the local identifier).
---  - remoteId: The ID of the collection on the remote service.
---  - remoteUrl: URL of the collection (if applicable) as published.
---  - isDefaultCollection: (Boolean) True if this is the default collection.
---  - parents: (array of tables) Information about any published collection sets that contain this collection. An array of tables, each containing `name`, `localCollectionId`, `remoteCollectionId`, and `publishedUrl`.
---  - collectionSettings: (table) Any collection-specific settings that have been stored by the plug-in.
---  - publishSettings: (table) Publish settings for this plug-in.
---@since 3.0
function LrPublishedCollection:getCollectionInfoSummary() end

--- Retrieves the current name of this collection.
---@note Must be called from within an asynchronous task started using LrTasks. Must not be called from within the same catalog:with___WriteAccessDo gate in which the collection object was created.
---@return string The name.
---@since 3.0
function LrPublishedCollection:getName() end

--- Retrieves the parent collection set, if any, that contains this collection.
---@note Must be called from within an asynchronous task started using LrTasks. Must not be called from within the same catalog:with___WriteAccessDo gate in which the collection object was created.
---@return LrPublishedCollectionSet? The parent set object or nil.
---@since 3.0
function LrPublishedCollection:getParent() end

--- Retrieves all of the photos in this collection.
---@note Must be called from within an asynchronous task started using LrTasks. Must not be called from within the same catalog:with___WriteAccessDo gate in which the collection object was created.
---@return LrPhoto[] An array of photo objects.
---@since 3.0
function LrPublishedCollection:getPhotos() end

--- Retrieves the publication data for photos in this collection.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishedPhoto[] An array of publication-data objects.
---@since 3.0
function LrPublishedCollection:getPublishedPhotos() end

--- Retrieves the remote service's unique identifier for this published collection, as previously recorded by the plug-in.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return string|number The remote ID.
---@since 3.0
function LrPublishedCollection:getRemoteId() end

--- Retrieves the URL for this published collection, as assigned by the remote service and previously recorded by the plug-in.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return string? The remote URL.
---@since 3.0
function LrPublishedCollection:getRemoteUrl() end

--- Retrieves the search description for a smart collection. Throws an exception if this is not a smart collection.
---@return table Table containing the search description.
---@since 5.0
function LrPublishedCollection:getSearchDescription() end

--- Retrieves the service that this collection belongs to.
---@note Must be called from within an asynchronous task started using LrTasks.
---@return LrPublishService The parent publish service object.
---@since 3.0
function LrPublishedCollection:getService() end

--- Reports whether this collection is a smart collection.
---@note Must be called from within an asynchronous task started using LrTasks. Must not be called from within the same catalog:with___WriteAccessDo gate in which the collection object was created.
---@return boolean True if this is a smart collection.
---@since 3.0
function LrPublishedCollection:isSmartCollection() end

--- Initiates a publish operation for this collection. It is strongly recommended that plug-ins make any auto-publishing behavior opt-in via the Lightroom Publishing Manager.
---@param doneCallback function? A function which will be called when the publish operation has been completed.
---@since 4.0
function LrPublishedCollection:publishNow(doneCallback) end

--- Removes all photos from this collection if it is not a smart collection. Throws an exception if this is a smart collection.
---@since 3.0
function LrPublishedCollection:removeAllPhotos() end

--- Removes photos from this collection if it is not a smart collection. Throws an exception if this is a smart collection.
---@param photos LrPhoto[] The photo objects.
---@since 3.0
function LrPublishedCollection:removePhotos(photos) end

--- Sets the plug-in-specific settings for this published collection. This is the same block of data that can be edited via the user interface if your plug-in implements the `viewForCollectionSettings` hook.
---@param settings table The table of settings; contents are defined by the plug-in.
---@since 3.0
function LrPublishedCollection:setCollectionSettings(settings) end

--- Sets a new name for this published collection.
---@param name string The new name.
---@return boolean True on success, false if there is already a published collection or collection set with the same name and parent.
---@since 3.0
function LrPublishedCollection:setName(name) end

--- Sets a new parent for this published collection. This function does not enforce any restrictions on collection-set depth, nor does it call the plug-in's `reparentPublishedCollection` callback. The plug-in is responsible for ensuring synchronization with the publication site.
---@note It is an error to set a parent that belongs to a different LrPublishService, or even to a different publish-service connection.
---@param parent LrPublishedCollectionSet? The new parent set in the same LrPublishService, or nil to make this an immediate child of the service that contains it.
---@since 3.0
function LrPublishedCollection:setParent(parent) end

--- Sets the unique identifier for this published collection as understood by the remote service.
---@param remoteId string|number The new remote ID.
---@since 3.0
function LrPublishedCollection:setRemoteId(remoteId) end

--- Sets the URL for this published collection, as provided by the remote service. It is not required to have a URL on record with Lightroom. If one is provided, it is displayed in the publish header in the Library grid and used to enable the "Go to Published Collection" command in the collection context menu.
---@param url string The URL.
---@since 3.0
function LrPublishedCollection:setRemoteUrl(url) end

--- Sets the search description for this smart collection. Throws an exception if this is not a smart collection.
---@param searchDesc table A search descriptor that defines what metadata fields to search, and how to match against a given value.
---@since 3.0
function LrPublishedCollection:setSearchDescription(searchDesc) end

--- Reports the type of this object.
---@return string 'LrPublishedCollection'.
---@since 3.0
function LrPublishedCollection:type() end

--- (Read-Only) The catalog object that contains this collection.
---@return LrCatalog
---@since 3.0
function LrPublishedCollection:catalog() end

--- (Read-Only) The local identifier of the published collection, unique within the catalog.
---@note Must not be called from within the same catalog:with___WriteAccessDo gate in which the collection object was created.
---@return number
---@since 3.0
function LrPublishedCollection:localIdentifier() end

return LrPublishedCollection
