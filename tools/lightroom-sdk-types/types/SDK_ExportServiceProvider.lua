---@meta

---@class SDK_ExportServiceProvider: LrObject
local SDK_ExportServiceProvider = {}

--- (optional) This plug-in defined callback function is called when the user chooses a different export service provider in the Export or Publish dialog or closes the dialog.
---@param propertyTable table An observable table that contains the most recent settings for your export or publish plug-in, including both settings that you have defined and Lightroom-defined export settings.
---@param why string The reason this function was called. One of 'ok', 'cancel', or 'changedServiceProvider'.
---@since 1.3
function SDK_ExportServiceProvider.endDialog( propertyTable, why ) end

--- (optional) This plug-in defined callback function is called for each exported photo after it is rendered by Lightroom and after all post-process actions have been applied to it.
---@note LrTasks.startAsyncTask 内で使用します。
---@param functionContext LrFunctionContext Function context that you can use to attach clean-up behaviors to this process; this function context terminates as soon as your function exits.
---@param exportContext LrExportContext Information about your export settings and the photos to be published.
---@since 1.3
function SDK_ExportServiceProvider.processRenderedPhotos( functionContext, exportContext ) end

--- (optional) This plug-in defined callback function is called when the user chooses this export service provider in the Export or Publish dialog. It can create new sections that appear below all of the built-in sections in the dialog.
---@param f LrViewFactory A view factory object.
---@param propertyTable table An observable table that contains the most recent settings for your export or publish plug-in, including both settings that you have defined and Lightroom-defined export settings.
---@return table[] An array of dialog sections.
---@since 1.3
function SDK_ExportServiceProvider.sectionsForBottomOfDialog( f, propertyTable ) end

--- (optional) This plug-in defined callback function is called when the user chooses this export service provider in the Export or Publish dialog. It can create new sections that appear above all of the built-in sections in the dialog.
---@param f LrViewFactory A view factory object.
---@param propertyTable table An observable table that contains the most recent settings for your export or publish plug-in, including both settings that you have defined and Lightroom-defined export settings.
---@return table[] An array of dialog sections.
---@since 1.3
function SDK_ExportServiceProvider.sectionsForTopOfDialog( f, propertyTable ) end

--- (optional) This plug-in defined callback function is called when the user chooses this export service provider in the Export or Publish dialog, or when the destination is already selected when the dialog is invoked.
---@param propertyTable table An observable table that contains the most recent settings for your export or publish plug-in, including both settings that you have defined and Lightroom-defined export settings.
---@since 1.3
function SDK_ExportServiceProvider.startDialog( propertyTable ) end

--- (optional) This plug-in defined callback function is called at the beginning of each export and publish session before the rendition objects are generated.
---@param exportSettings table The current export settings.
---@since 2.0
function SDK_ExportServiceProvider.updateExportSettings( exportSettings ) end

--- (optional) restricts the available color spaces choices in the Export or Publish dialogs to those named.
---@return string[]
---@since 1.3
function SDK_ExportServiceProvider.allowColorSpaces() end

--- (optional) restricts the available file format choices in the Export or Publish dialogs to those named.
---@return string[]
---@since 1.3
function SDK_ExportServiceProvider.allowFileFormats() end

--- (optional) restricts the available video export preset choices in the Export or Publish dialogs to those named.
---@return table[]
---@since 4.0
function SDK_ExportServiceProvider.allowVideoExportPresets() end

--- (optional, Boolean) controls whether the item "Temporary folder" is available in the exportLocation section.
---@return boolean?
---@since unknown
function SDK_ExportServiceProvider.canExportToTemporaryLocation() end

--- (optional, Boolean or String) defines if video and/or still photos can be exported through this plug-in.
---@return boolean|string?
---@since 3.0
function SDK_ExportServiceProvider.canExportVideo() end

--- (optional) suppresses the named color spaces from the list of available color space choices.
---@return string[]
---@since 1.3
function SDK_ExportServiceProvider.disallowColorSpaces() end

--- (optional) suppresses the named file formats from the list of available file format choices.
---@return string[]
---@since 1.3
function SDK_ExportServiceProvider.disallowFileFormats() end

--- (optional) suppresses the named video export preset choices from the Export or Publish dialogs.
---@return table[]
---@since 4.0
function SDK_ExportServiceProvider.disallowVideoExportPresets() end

--- (optional) declares which fields in your property table should be saved as part of an export preset or a publish service connection.
---@return table[]
---@since 1.3
function SDK_ExportServiceProvider.exportPresetFields() end

--- (optional, Boolean) true to hide print resolution controls in the Image Sizing section.
---@return boolean?
---@since 1.3
function SDK_ExportServiceProvider.hidePrintResolution() end

--- (optional) suppresses the display of the named sections in the Export or Publish dialogs.
---@return string[]
---@since 1.3
function SDK_ExportServiceProvider.hideSections() end

--- (optional) restricts the display of sections in the Export or Publish dialog to those named.
---@return string[]
---@since 1.3
function SDK_ExportServiceProvider.showSections() end

--- (optional) declares whether this plug-in supports the Lightroom publish feature.
---@return boolean?
---@since unknown
function SDK_ExportServiceProvider.supportsIncrementalPublish() end

return SDK_ExportServiceProvider
