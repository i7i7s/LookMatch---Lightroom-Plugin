---@meta

---@class LrCatalog: LrObject
local LrCatalog = {}

---@type LrApplication
LrApplication = LrApplication or {}

--- Retrieves the active catalog. Must be called within an asynchronous task.
---@return LrCatalog
---@since 1.3
function LrApplication.activeCatalog() end

--- Adds one photo to the catalog. Equivalent to "Add photo without moving".
---@param path string: Absolute path to the photo.
---@param stackWithPhoto LrPhoto?: Existing photo to stack with.
---@param position string?: 'above' or 'below' (default). Supported since version 3.0.
---@param metadataPresetUUID string?: UUID of metadata preset. Supported since version 12.5.
---@param developPresetUUID string?: UUID of Develop preset. Supported since version 12.5.
---@return LrPhoto: The added photo. Throws error on failure.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 2.0
function LrCatalog:addPhoto( path, stackWithPhoto, position, metadataPresetUUID, developPresetUUID ) end

--- Applies a Develop preset to a set of photos.
---@param photos LrPhoto[]: Target photos.
---@param preset LrDevelopPreset: The preset to apply.
---@param plugin _PLUGIN?: The plug-in associated with the preset.
---@param presetAmount integer?: The amount of the preset to apply (0-200).
---@param updateAISettings boolean?: Whether to automatically update AI settings after applying.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate and from within an asynchronous task started using `LrTasks`.
---@since 15.3
function LrCatalog:applyDevelopPreset( photos, preset, plugin, presetAmount, updateAISettings ) end

--- Throws an error if the catalog does not have at least private write access.
---@param funcName string: Function name for the error message.
---@since 2.0
function LrCatalog:assertHasPrivateWriteAccess( funcName ) end

--- Throws an error if the catalog does not have write access.
---@param funcName string: Function name for the error message.
---@since 2.0
function LrCatalog:assertHasWriteAccess( funcName ) end

--- Retrieves display-formatted metadata for multiple photos.
---@param photos LrPhoto[]: Photos to inspect.
---@param keys string[]?: Metadata items to retrieve (or nil for all).
---@return table: Result table indexed by photo objects.
---@since 3.0
function LrCatalog:batchGetFormattedMetadata( photos, keys ) end

--- Retrieves plug-in metadata for multiple photos.
---@param photos LrPhoto[]: Photos to inspect.
---@param plugin string|_PLUGIN: Plug-in object or identifier.
---@param fieldIds string[]: Metadata items to retrieve.
---@return table: Result table indexed by photo objects.
---@since 3.0
function LrCatalog:batchGetPropertyForPlugin( photos, plugin, fieldIds ) end

--- Retrieves unformatted metadata for multiple photos.
---@param photos LrPhoto[]: Photos to inspect.
---@param keys string[]?: Metadata items to retrieve (or nil for all).
---@return table: Result table indexed by photo objects.
---@since 3.0
function LrCatalog:batchGetRawMetadata( photos, keys ) end

--- Builds smart previews for a set of photos.
---@param photos LrPhoto[]: Photos to process.
---@return table: Sub-arrays: 'created', 'existed', 'failed'.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 5.0
function LrCatalog:buildSmartPreviews( photos ) end

--- Pastes settings to a set of photos.
---@param photos LrPhoto[]: Target photos.
---@param updateAISettings boolean?: Whether to automatically update AI settings after pasting.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate and from within an asynchronous task started using `LrTasks`.
---@since 15.3
function LrCatalog:pasteSettings( photos, updateAISettings ) end

--- Creates a new collection.
---@param name string: Collection name.
---@param parent LrCollectionSet?: Parent set.
---@param canReturnPrior boolean?: True to return existing collection if name matches.
---@return LrCollection: New or existing collection object, or nil.
---@note Must be called from within one of the `with__WriteAccessDo` gates.
---@since 3.0
function LrCatalog:createCollection( name, parent, canReturnPrior ) end

--- Creates a new collection set.
---@param name string: Collection set name.
---@param parent LrCollectionSet?: Parent set.
---@param canReturnPrior boolean?: True to return existing set if name matches.
---@return LrCollectionSet: New or existing set object, or nil.
---@note Must be called from within one of the `with__WriteAccessDo` gates.
---@since 3.0
function LrCatalog:createCollectionSet( name, parent, canReturnPrior ) end

--- Creates a keyword.
---@param keywordName string: Keyword name.
---@param synonyms table: Array of synonym names.
---@param includeOnExport boolean: Inclusion flag.
---@param parent LrKeyword?: Parent keyword.
---@param returnExisting boolean?: True to return existing keyword. Supported since 4.0.
---@return LrKeyword: New or existing keyword object, or false/nil.
---@note Must be called from within one of the `with__WriteAccessDo` gates.
---@since 3.0
function LrCatalog:createKeyword( keywordName, synonyms, includeOnExport, parent, returnExisting ) end

--- Creates a new smart collection.
---@param name string: Collection name.
---@param searchDesc table: Search descriptor (criteria/operation/value).
---@param parent LrCollectionSet?: Parent set.
---@param canReturnPrior boolean?: True to return existing.
---@return LrCollection: New or existing object, or nil.
---@note Must be called from within one of the `with__WriteAccessDo` gates.
---@since 3.0
function LrCatalog:createSmartCollection( name, searchDesc, parent, canReturnPrior ) end

--- Creates a virtual copy for each currently selected photo/video.
---@param copyName string?: Name for copies.
---@return LrPhoto[]: New virtual copies.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 5.0
function LrCatalog:createVirtualCopies( copyName ) end

--- Deletes all empty masks for a set of photos.
---@param photos LrPhoto[]: Target photos.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 14.0
function LrCatalog:deleteAllEmptyMasks( photos ) end

--- Searches for a photo by its absolute path.
---@param path string: Absolute path.
---@param caseSensitivity any: (Not specified in summary but listed).
---@return LrPhoto?: Photo object or nil.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 2.0
function LrCatalog:findPhotoByPath( path, caseSensitivity ) end

--- Searches for a photo by its unique identifier (UUID).
---@param path string: UUID.
---@return LrPhoto?: Photo object or nil.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 2.0
function LrCatalog:findPhotoByUuid( path ) end

--- Searches for photos by arbitrary criteria.
---@param args table: `sort`, `ascending`, `searchDesc` (criteria/operation/value).
---@return LrPhoto[]: Matching photos.
---@note Must be called from within a task started using `LrTasks`.
---@since 2.0
function LrCatalog:findPhotos( args ) end

--- Searches for photos with a specific plug-in property.
---@param pluginId string: Plug-in ID.
---@param fieldName string: Field ID.
---@param optFieldVersion number?: Field version.
---@return LrPhoto[]: Matching photos.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 2.0
function LrCatalog:findPhotosWithProperty( pluginId, fieldName, optFieldVersion ) end

--- Retrieves currently viewed collections, sets, or folders.
---@return table: Array of `LrCollection`, `LrFolder`, or string constants.
---@since 3.0
function LrCatalog:getActiveSources() end

--- Retrieves all photos in the catalog.
---@return LrPhoto[]: All photos.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getAllPhotos() end

--- Retrieves top-level collection sets.
---@return LrCollectionSet[]: Top-level sets.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getChildCollectionSets() end

--- Retrieves all top-level collections.
---@return LrCollection[]: Top-level collections.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getChildCollections() end

--- Retrieves a collection or set by its local ID.
---@param id number: Local identifier.
---@return LrCollection|LrCollectionSet: The object.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getCollectionByLocalIdentifier( id ) end

--- Retrieves the current library view filter.
---@return table: Filter settings (including rating, flag, color, text, metadata, exposure, filetype, lens, camera, location, alt, captureTime, editTime, sort, locked, search, lockPhoto, export, stack fields).
---@return string?: Preset name or nil.
---@note export (string, one of "all","exported","notexported") and stack (string, one of "all","stacked","notstacked") fields added since 15.3.
---@since 3.0
function LrCatalog:getCurrentViewFilter() end

--- Retrieves the folder object for a given path.
---@param path string: Folder path.
---@return LrFolder: Folder object.
---@note Must be called from a context allowing `LrTasks.yield()`.
---@since 3.0
function LrCatalog:getFolderByPath( path ) end

--- Retrieves root folders.
---@return LrFolder[]: Root folders.
---@since 3.0
function LrCatalog:getFolders() end

--- Retrieves root keywords.
---@return LrKeyword[]: Root keywords.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getKeywords() end

--- Retrieves keywords by local IDs.
---@param ids table: Array of local IDs.
---@return LrKeyword[]: Found keywords.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 4.1
function LrCatalog:getKeywordsByLocalId( ids ) end

--- Reports color label mappings (red, yellow, green, blue, purple).
---@return table: Map of color names to labels.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getLabelMapToColorName() end

--- Retrieves multiple selected photos or all visible if <= 1 selected.
---@return LrPhoto[]: Photos.
---@since 3.0
function LrCatalog:getMultipleSelectedOrAllPhotos() end

--- Retrieves absolute path of the `.lrcat` file.
---@return string: Catalog path.
---@since 3.0
function LrCatalog:getPath() end

--- Retrieves plug-in-specific catalog data.
---@param plugin string|_PLUGIN: Plug-in identifier.
---@param fieldId string: Field identifier.
---@return string?: Field value or nil.
---@since 3.0
function LrCatalog:getPropertyForPlugin( plugin, fieldId ) end

--- Retrieves publish services.
---@param pluginId string?: Plug-in ID or nil for all.
---@return LrPublishService[]: Service objects.
---@note Must be called from within an asynchronous task started using `LrTasks`.
---@since 3.0
function LrCatalog:getPublishServices( pluginId ) end

--- Retrieves a publish collection or set by local ID.
---@param id number: Local ID.
---@return LrPublishedCollection|LrPublishedCollectionSet: The object.
---@since 3.0
function LrCatalog:getPublishedCollectionByLocalIdentifier( id ) end

--- Retrieves the active ("most selected") photo.
---@return LrPhoto?: Active photo or nil.
---@since 3.0
function LrCatalog:getTargetPhoto() end

--- Retrieves photos affected by processing commands (selection or filmstrip).
---@return LrPhoto[]: Target photos.
---@since 3.0
function LrCatalog:getTargetPhotos() end

--- Returns two arrays of photos: photos available for editing and photos locked for background operation.
---@param photos LrPhoto[]: Photos to check.
---@return LrPhoto[]: Photos available for editing.
---@return LrPhoto[]: Photos locked for background operation.
---@since 15.3
function LrCatalog:getPhotosAvailableForEditing( photos ) end

--- Sets the library source (collections, folders, or constants).
---@param sources string|table: Array of objects or string constant.
---@return boolean: Success flag.
---@since 3.0
function LrCatalog:setActiveSources( sources ) end

--- Sets a plug-in-specific metadata value for the catalog.
---@param plugin _PLUGIN: Plug-in object.
---@param fieldId string: Field identifier.
---@param value nil|number|string|boolean: Value.
---@note Must be called from within one of the `with___WriteAccessDo` gates.
---@since 3.0
function LrCatalog:setPropertyForPlugin( plugin, fieldId, value ) end

--- Sets the photo selection programmatically.
---@param activePhoto LrPhoto: Brightest selected photo.
---@param otherSelectedPhotos table of LrPhoto: Additional photos.
---@since 3.0
function LrCatalog:setSelectedPhotos( activePhoto, otherSelectedPhotos ) end

--- Sets the library view filter programmatically.
---@param filter string|table: Preset name or value table.
---@return boolean: True if changed.
---@since 3.0
function LrCatalog:setViewFilter( filter ) end

--- Triggers import bypassing dialog using previous settings.
---@param path string: Source directory.
---@since 4.0
function LrCatalog:triggerImportFromPathWithPreviousSettings( path ) end

--- Triggers import via the import dialog.
---@param path string?: Initial source directory.
---@since 4.0
function LrCatalog:triggerImportUI( path ) end

--- Reports the type of the object ('LrCatalog').
---@return string: 'LrCatalog'.
---@since 4.1
function LrCatalog:type() end

--- Updates AI Settings for a set of photos.
---@param photos LrPhoto[]: Target photos.
---@note Must be called from within a `withWriteAccessDo` or `withProlongedWriteAccessDo` gate.
---@since 13.3
function LrCatalog:updateAISettings( photos ) end

--- Provides write access to plug-in custom fields (no undo stack).
---@param func function: Function with catalog access.
---@param timeoutParams table?: `timeout`, `callback`, `asynchronous`. Supported since 4.0.
---@return string: "executed", "queued", or "aborted".
---@note Callback receives `LrFunctionContext`. Must be called from a context allowing `LrTasks.yield()`.
---@since 2.0
function LrCatalog:withPrivateWriteAccessDo( func, timeoutParams ) end

--- Provides extended read/write access with a modal progress dialog.
---@param params table: `title`, `caption`, `pluginName`, `optionalMessage`, `func`.
---@param timeoutParams table?: `timeout`, `callback`, `asynchronous`. Supported since 4.0.
---@return boolean, string: `true` if proceeded; status string since 4.0.
---@note Callback receives `LrFunctionContext` and `LrProgressScope`. Periodic `LrTasks.yield()` required.
---@since 2.0
function LrCatalog:withProlongedWriteAccessDo( params, timeoutParams ) end

--- Provides read/write access to the catalog (with undo stack).
---@param actionName string: Undo menu name.
---@param func function: Function with catalog access.
---@param timeoutParams table?: `timeout`, `callback`, `asynchronous`. Supported since 4.0.
---@return string: "executed", "queued", or "aborted".
---@note Callback receives `LrFunctionContext`. Must be called from a context allowing `LrTasks.yield()`.
---@since 2.0
function LrCatalog:withWriteAccessDo( actionName, func, timeoutParams ) end

--- Reports whether execution is inside `withPrivateWriteAccessDo()` or `withWriteAccessDo()`.
---@return boolean: Read-only.
---@since 2.0
LrCatalog.hasPrivateWriteAccess = true

--- Reports whether execution is inside `withWriteAccessDo()`.
---@return boolean: Read-only.
---@since 2.0
LrCatalog.hasWriteAccess = true

--- (string) "All Photographs" collection constant.
---@since 3.0
LrCatalog.kAllPhotos = ""

--- (string) "Last catalog export" collection constant.
---@since 3.0
LrCatalog.kLastCatalogExport = ""

--- (string) "Previous import" collection constant.
---@since 3.0
LrCatalog.kPreviousImport = ""

--- (string) "Quick collection" constant.
---@since 3.0
LrCatalog.kQuickCollectionIdentifier = ""

--- (string) Target collection constant.
---@since 3.0
LrCatalog.kTargetCollection = ""

--- (string) "Temporary Images" constant (e.g., "Photos That Failed to Export").
---@since 3.0
LrCatalog.kTemporaryImages = ""

return LrCatalog
