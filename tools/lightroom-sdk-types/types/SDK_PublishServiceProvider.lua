---@meta

---@class SDK_PublishServiceProvider
local SDK_PublishServiceProvider = {}

--- Optional callback invoked when the user adds a comment to a published photo in the Library module's Comments panel. The implementation should relay the comment to the publish service.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param remotePhotoId string
---@param commentText string
---@since 3.0
function SDK_PublishServiceProvider.addCommentToPublishedPhoto(publishSettings, remotePhotoId, commentText) end

--- Optional callback invoked when a published photo is selected in the Library module. Return `true` if commenting is currently available for this service (e.g. the connection is up). If unimplemented, the Comments panel stays enabled at all times for photos published through this service.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@return boolean?
---@since 3.0
function SDK_PublishServiceProvider.canAddCommentsToService(publishSettings) end

--- Optional callback invoked when publishing starts. Return `true` to delete removed photos from the service before publishing or updating others, or `false` to defer deletion until the end of the operation (the default behavior).
---@return boolean?
---@since 4.0
function SDK_PublishServiceProvider.deleteFirstOnPublish() end

--- Callback invoked when one or more photos are removed from a published collection and must be deleted from the service. Call `deletedCallback` after each successful deletion so Lightroom can clear the photo from the "Delete Photos to Remove" group in the Library grid.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param arrayOfPhotoIds string[]
---@param deletedCallback function
---@param localCollectionId string?
---@since 3.0
function SDK_PublishServiceProvider.deletePhotosFromPublishedCollection(publishSettings, arrayOfPhotoIds, deletedCallback, localCollectionId) end

--- Callback invoked when the user deletes a published collection from the Publish Services panel and confirms removal of its photos; the plug-in should make the corresponding change on the service. Throw a Lua error (via `error()`) on failure so Lightroom can offer to revert or proceed with the local change only. Not called if the user chooses to leave the photos in place.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.deletePublishedCollection(publishSettings, info) end

--- Optional callback invoked after the user creates a new publish service via the Publish Manager dialog, for additional plug-in initialization.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.didCreateNewPublishService(publishSettings, info) end

--- Optional callback invoked after the user edits an existing publish service's settings via the Publish Manager dialog, for additional plug-in initialization.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.didUpdatePublishService(publishSettings, info) end

--- Optional callback invoked when the dialog for creating or editing a published collection set closes (requires `viewForCollectionSetSettings` to be provided). Use it to clean up any tasks or state started while the dialog was open. Do not update the server from here — use `updateCollectionSetSettings` instead, since this callback does not run again if the change is later undone.
---@note Blocking. If you need to start a long-running task (e.g. network access), create one via `LrTasks`.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.endDialogForCollectionSetSettings(publishSettings, info) end

--- Optional callback invoked when the dialog for creating or editing a published collection closes (requires `viewForCollectionSettings` to be provided). Use it to clean up any tasks or state started while the dialog was open. Do not update the server from here — use `updateCollectionSettings` instead, since this callback does not run again if the change is later undone.
---@note Blocking. If you need to start a long-running task (e.g. network access), create one via `LrTasks`.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.endDialogForCollectionSettings(publishSettings, info) end

--- Optional callback that supplies configuration for this service's built-in default collection, created automatically (if one doesn't already exist) and shown in italics at the top of the published-collections list. All fields of the returned table are optional and fall back to defaults.
---@param publishSettings table
---@return table?
---@since 3.0
function SDK_PublishServiceProvider.getCollectionBehaviorInfo(publishSettings) end

--- Optional callback invoked to fetch remote comments for a published collection: once per photo whenever any photo in the collection is (re-)published, when the user clicks Refresh in the Library module's Comments panel, or after a new comment is added there. Not called for unpublished photos or for collections containing no published photos. For each entry in `arrayOfPhotoInfo`, fetch its comments from the service, convert them to Lightroom's comment table format (`commentId`, `commentText`, `dateCreated`, `username`, `realname`), and report them by calling `commentCallback` with `{ publishedPhoto = photoInfo, comments = commentList }`.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param arrayOfPhotoInfo table[]
---@param commentCallback function
---@since 3.0
function SDK_PublishServiceProvider.getCommentsFromPublishedCollection(publishSettings, arrayOfPhotoInfo, commentCallback) end

--- Optional callback invoked to fetch remote ratings for a published collection, on the same triggers as `getCommentsFromPublishedCollection`. For each entry in `arrayOfPhotoInfo`, fetch its rating from the service and report it by calling `ratingCallback` with `{ publishedPhoto = photoInfo, rating = rating }`. The rating must be a single number; Lightroom displays it in the Comments panel but does not otherwise interpret it.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param arrayOfPhotoInfo table[]
---@param ratingCallback function
---@since 3.0
function SDK_PublishServiceProvider.getRatingsFromPublishedCollection(publishSettings, arrayOfPhotoInfo, ratingCallback) end

--- Optional callback invoked when the user chooses the "Go to Published Collection" context-menu item. If not provided, Lightroom instead opens the URL recorded via `exportSession:recordRemoteCollectionUrl`.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.goToPublishedCollection(publishSettings, info) end

--- Optional callback invoked when the user chooses the "Go to Published Photo" context-menu item. If not provided, Lightroom instead opens the URL recorded via `exportRendition:recordPublishedPhotoUrl`.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.goToPublishedPhoto(publishSettings, info) end

--- Optional callback invoked after photos are published through this service, when the published collection's sort is set to "User Order". The plug-in should arrange the photos in the given sequence on the service.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@param remoteIdSequence string[]
---@since N/A
function SDK_PublishServiceProvider.imposeSortOrderOnPublishedCollection(publishSettings, info, remoteIdSequence) end

--- Optional callback invoked whenever a publish service is created or its settings change, letting the plug-in choose which metadata fields should mark a published photo as needing republish.
---@note Blocking.
---@param publishSettings table
---@return table?
---@since N/A
function SDK_PublishServiceProvider.metadataThatTriggersRepublish(publishSettings) end

--- Callback invoked when the user renames a published collection from the Publish Services panel; the plug-in should apply the corresponding change on the service. Throw a Lua error (via `error()`) on failure so Lightroom can offer to revert or proceed with the local change only.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.renamePublishedCollection(publishSettings, info) end

--- Callback invoked when the user moves a published collection to a different parent from the Publish Services panel; the plug-in should apply the corresponding change on the service. Throw a Lua error (via `error()`) on failure so Lightroom can offer to revert or proceed with the local change only.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.reparentPublishedCollection(publishSettings, info) end

--- Optional callback invoked when the user attempts to delete published photos from the Lightroom catalog, to let the plug-in customize the confirmation dialog. Does not itself delete anything on the service — once the user confirms, Lightroom calls `deletePhotosFromPublishedCollection` for that.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param nPhotos number
---@return boolean?
---@since 3.0
function SDK_PublishServiceProvider.shouldDeletePhotosFromServiceOnDeleteFromCatalog(publishSettings, nPhotos) end

--- Optional callback invoked when the user attempts to delete the publish service, to let the plug-in customize the confirmation dialog. Does not itself tear down the service — use `willDeletePublishService` for that.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@return boolean?
---@since 3.0
function SDK_PublishServiceProvider.shouldDeletePublishService(publishSettings, info) end

--- Optional callback invoked when the user attempts to delete one or more of this plug-in's published collections, to let the plug-in customize the confirmation dialog. Does not itself tear down the collection(s) — use `deletePublishedCollection` for that.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@return boolean?
---@since 3.0
function SDK_PublishServiceProvider.shouldDeletePublishedCollection(publishSettings, info) end

--- Optional callback invoked before new or updated photos are published to the service, letting the plug-in reverse the user-specified sort order for that service. (The bundled Flickr sample plug-in uses this so the Photostream order matches the library grid.)
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param collectionInfo table
---@return boolean?
---@since N/A
function SDK_PublishServiceProvider.shouldReverseSequenceForPublishedCollection(publishSettings, collectionInfo) end

--- Optional callback invoked when the user changes per-collection-set settings exposed via `viewForCollectionSetSettings`; update the corresponding settings on the service here rather than in the dialog's end callback. Not called if the user cancels the dialog.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.updateCollectionSetSettings(publishSettings, info) end

--- Optional callback invoked when the user changes per-collection settings exposed via `viewForCollectionSettings`; update the corresponding settings on the service here rather than in the dialog's end callback. Not called if the user cancels the dialog.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.updateCollectionSettings(publishSettings, info) end

--- Callback invoked to validate a proposed collection name for this service. Check only easily-verified rules (e.g. illegal characters) here; defer checks that require the server (e.g. duplicate names) to the point of the server-side operation.
---@note Blocking.
---@param proposedName string
---@return boolean?
---@since N/A
function SDK_PublishServiceProvider.validatePublishedCollectionName(proposedName) end

--- Optional callback that supplies additional dialog controls for creating or editing a published collection set, to configure set-specific behavior (e.g. privacy, appearance on the service).
---@note Blocking. If you need to start a long-running task (e.g. network access), create one via `LrTasks`.
---@param f function
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.viewForCollectionSetSettings(f, publishSettings, info) end

--- Optional callback that supplies additional dialog controls for creating or editing a published collection, to configure collection-specific behavior (e.g. privacy, appearance on the service).
---@note Blocking. If you need to start a long-running task (e.g. network access), create one via `LrTasks`.
---@param f function
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.viewForCollectionSettings(f, publishSettings, info) end

--- Optional callback invoked after the user confirms deleting the publish service, as a final chance to remove private data immediately before it is removed from the catalog. Avoid showing UI here beyond progress — use `shouldDeletePublishService` to customize the confirmation itself.
---@note Non-blocking. Runs inside an LrTasks task; you should not normally need to start your own task here.
---@param publishSettings table
---@param info table
---@since 3.0
function SDK_PublishServiceProvider.willDeletePublishService(publishSettings, info) end

return SDK_PublishServiceProvider
