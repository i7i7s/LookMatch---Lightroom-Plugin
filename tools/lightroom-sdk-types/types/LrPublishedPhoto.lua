---@meta

---@class LrPublishedPhoto
local LrPublishedPhoto = {}

--- Reports whether the associated photo has been edited since last published.
---@return boolean
---@since 3.0
function LrPublishedPhoto:getEditedFlag() end

--- Retrieves the photo associated with this publishing data.
---@return LrPhoto
---@since 3.0
function LrPublishedPhoto:getPhoto() end

--- Reports the number of times the associated photo has been published by a publish service.
---@return number
---@since 3.0
function LrPublishedPhoto:getPublishCount() end

--- Retrieves the unique identifier for the associated photo, as assigned by the remote service.
---@return string|number
---@since 3.0
function LrPublishedPhoto:getRemoteId() end

--- Retrieves the URL for the associated photo, assigned by the remote service.
---@return string
---@since 3.0
function LrPublishedPhoto:getRemoteUrl() end

--- Marks the associated photo as edited since last published, or unchanged since publishing.
---@param edited boolean True if the photo has been edited, false to mark as unchanged.
---@note Must be called from within one of the `catalog:with___WriteAccessDo` gates (including `withPrivateWriteAccessDo`).
---@since 3.0
function LrPublishedPhoto:setEditedFlag(edited) end

--- Updates the remote service's unique identifier associated with the published photo.
---@param remoteID string|number The new ID assigned by the remote service.
---@note Must be called from within one of the `catalog:with___WriteAccessDo` gates (including `withPrivateWriteAccessDo`).
---@since 3.0
function LrPublishedPhoto:setRemoteId(remoteID) end

--- Updates the URL for the associated photo.
---@param url string The new URL assigned by the remote service.
---@note Must be called from within one of the `catalog:with___WriteAccessDo` gates (including `withPrivateWriteAccessDo`).
---@since 3.0
function LrPublishedPhoto:setRemoteUrl(url) end

--- Reports the type of this object.
---@return string 'LrPublishedPhoto'.
---@since 4.1
function LrPublishedPhoto:type() end

--- (LrCatalog) The catalog object that contains this publishing-data object and the associated photo.
---@return LrCatalog
---@since 3.0
function LrPublishedPhoto.catalog() end

return LrPublishedPhoto
