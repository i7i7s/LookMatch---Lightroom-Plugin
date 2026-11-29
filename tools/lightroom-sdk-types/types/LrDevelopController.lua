---@meta

---@class LrDevelopController: LrObject
local LrDevelopController = {}

--- Registers a callback to be called any time the adjustments in the Develop module change.
---@param functionContext LrFunctionContext The function context that retains the observation.
---@param observer table An object that uniquely identifies the observer.
---@param callback function( observer ) Function that will be called.
---@since 6.0
function LrDevelopController.addAdjustmentChangeObserver( functionContext, observer, callback ) end

--- Adds a new Point Color Swatch.
---@param swatchTable table Table containing source color values (`SrcHue`, `SrcSat`, `SrcLum`) and optional shifts/ranges.
---@param isForMasking boolean? Set to true if targeting point colors in masking.
---@return boolean, string Returns true if successful, or false with an error message.
---@since 13.2
function LrDevelopController.addPointColorSwatch( swatchTable, isForMasking ) end

--- Adds a tool to the current mask.
---@param maskType string "brush", "gradient", "radialGradient", "rangeMask", "aiSelection".
---@param maskSubtype string "color", "luminance", "depth", "subject", "sky", "background", "objects", "people", "landscape".
---@since 11.0
function LrDevelopController.addToCurrentMask( maskType, maskSubtype ) end

--- Applies 'Remove' on detected distracting people.
---@since 14.5
function LrDevelopController.applyRemovalOnDetectedDistractingPeople( callback, callbackFuncArgTable ) end

--- Changes the Denoise amount (1-100).
---@param amount number Denoise amount (1-100).
---@since 14.5
function LrDevelopController.changeDenoiseAmount( amount ) end

--- Changes the Reflection Removal amount (-100 to 100).
---@param amount number Reflection Removal amount (-100 to 100).
---@since 14.5
function LrDevelopController.changeReflectionRemovalAmount( amount ) end

--- Changes the quality of Reflection Removal ("preview", "standard", "best").
---@param quality string "preview", "standard", or "best".
---@since 14.5
function LrDevelopController.changeReflectionRemovalQuality( quality, callback, callbackFuncArgTable ) end

--- Counts all spots on an image for the specified feature ("manualRemove", "distractingPeopleRemoval").
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.countAllSpots( whichFeature ) end

--- Creates a new mask.
---@param maskType string "brush", "gradient", "radialGradient", "rangeMask", "aiSelection".
---@param maskSubtype string "color", "luminance", "depth", "subject", "sky", "background", "objects", "people", "landscape".
---@since 11.0
function LrDevelopController.createNewMask( maskType, maskSubtype ) end

--- Decrements the value of a Develop adjustment.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@param withClippingOn boolean?
---@since 6.0
function LrDevelopController.decrement( param, withClippingOn ) end

--- Deletes a mask by ID.
---@param id string Mask ID.
---@param param string?
---@since 11.0
function LrDevelopController.deleteMask( id, param ) end

--- Deletes a mask tool from the current mask.
---@param id string Mask tool ID.
---@param param string?
---@since 11.0
function LrDevelopController.deleteMaskTool( id, param ) end

--- Deletes Point Color Swatch(es).
---@param deleteAll boolean?
---@param deleteAtIndex number?
---@param isForMasking boolean?
---@since 13.2
function LrDevelopController.deletePointColorSwatch( deleteAll, deleteAtIndex, isForMasking ) end

--- Deletes the selected spot.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.deleteSelectedSpot( whichFeature ) end

--- Deletes the selected variation (for generative AI spots).
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.deleteSelectedVariation( whichFeature ) end

--- Triggers detection of distracting people.
---@since 14.5
function LrDevelopController.detectDistractingPeople() end

--- Duplicates and inverts a mask.
---@param id string Mask ID.
---@param param string?
---@return boolean True if successful.
---@since 11.4
function LrDevelopController.duplicateAndInvertMask( id, param ) end

--- Edits the current photo in Photoshop.
---@since 7.4
function LrDevelopController.editInPhotoshop() end

--- Returns the active Color Grading view.
---@return string "3-way", "shadow", "midtone", "highlight", or "global".
---@since 10.0
function LrDevelopController.getActiveColorGradingView() end

--- Returns a table of all masks and their tools.
---@return table Table of masks.
---@since 11.0
function LrDevelopController.getAllMasks() end

--- Returns a list of all spots on the image.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@return table[] List of spots.
---@since 14.1
function LrDevelopController.getAllSpots( whichFeature ) end

--- Returns the state of the Enhance panel (Denoise, Raw Details, Super Resolution).
---@return table Enhance panel state.
---@since 14.5
function LrDevelopController.getEnhancePanelState() end

--- Returns the process version of the current photo.
---@return string Process version (e.g., "Version 6").
---@since 6.0
function LrDevelopController.getProcessVersion() end

--- Gets the min and max value of a Develop adjustment.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@return number, number Min and max values.
---@since 6.0
function LrDevelopController.getRange( param ) end

--- Returns the state of the Reflection Removal panel.
---@return table Reflection Removal panel state.
---@since 14.5
function LrDevelopController.getReflectionRemovalPanelState() end

--- Returns UI preferences for the Remove panel.
---@return table Remove panel preferences.
---@since 14.1
function LrDevelopController.getRemovePanelPreferences() end

--- Returns the selected Lens Blur Bokeh name.
---@return string Bokeh name ("Circle", "SoapBubble", "Blade", "Ring", "Anamorphic").
---@since 13.3
function LrDevelopController.getSelectedLensBlurBokeh() end

--- Returns the ID of the selected mask.
---@return string? Mask ID or nil if no mask is selected.
---@since 11.0
function LrDevelopController.getSelectedMask() end

--- Returns the ID of the selected mask tool.
---@return string? Mask tool ID or nil if no tool is selected.
---@since 11.0
function LrDevelopController.getSelectedMaskTool() end

--- Returns the index of the selected Point Color swatch.
---@param isForMasking boolean?
---@return number? Swatch index (1-8) or nil if no swatch is selected.
---@since 13.2
function LrDevelopController.getSelectedPointColorSwatchIndex( isForMasking ) end

--- Returns the index of the selected spot.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@return number? Spot index or nil if no spot is selected.
---@since 14.1
function LrDevelopController.getSelectedSpotIndex( whichFeature ) end

--- Returns the parameters of the selected spot.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@return table? Spot parameters or nil if no spot is selected.
---@since 14.1
function LrDevelopController.getSelectedSpotParams( whichFeature ) end

--- Returns the selected spot type ("heal_patchmatch", "heal", "clone") and whether it uses generative AI.
---@return string, boolean Spot type and useGenAI flag.
---@since 14.1
function LrDevelopController.getSelectedSpotType() end

--- Reports the active tool mode ("loupe", "crop", "masking", etc.).
---@return string Tool mode.
---@since 6.0
function LrDevelopController.getSelectedTool() end

--- Gets the current value of a Develop adjustment.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@since 6.0
function LrDevelopController.getValue( param ) end

--- **Deprecated.** Opens Graduated Filter.
---@since 7.4
function LrDevelopController.goToDevelopGraduatedFilter() end

--- **Deprecated.** Opens Radial Filter.
---@since 7.4
function LrDevelopController.goToDevelopRadialFilter() end

--- Opens the Eye Correction tool ("red_eye", "pet_eye").
---@param eyeCorrectionType string "red_eye" or "pet_eye".
---@since 14.1
function LrDevelopController.goToEyeCorrection( eyeCorrectionType ) end

--- **Deprecated.** Opens Healing tool. Use `goToRemove`.
---@since 12.0
function LrDevelopController.goToHealing() end

--- Opens Masking tool.
---@since 11.0
function LrDevelopController.goToMasking() end

--- Opens the Remove tool.
---@param spotType string? Spot type ("heal", "clone").
---@param whichFeature string? "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.goToRemove( spotType, whichFeature ) end

--- **Deprecated.** Opens Spot Removal.
---@since 7.4
function LrDevelopController.goToSpotRemoval() end

--- Goes to the next variation for generative AI spots.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.gotoNextVariation( whichFeature ) end

--- Goes to the previous variation for generative AI spots.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.gotoPreviousVariation( whichFeature ) end

--- Checks if a filter with the given name exists ("enhance", "dereflect", "remove_people").
---@param name string Filter name.
---@since 14.5
function LrDevelopController.hasFilterWithName( name ) end

--- Increments the value of a Develop adjustment.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@param withClippingOn boolean?
---@since 6.0
function LrDevelopController.increment( param, withClippingOn ) end

--- Intersects a new tool with the current mask.
---@param maskType string "brush", "gradient", "radialGradient", "rangeMask", "aiSelection".
---@param maskSubtype string "color", "luminance", "depth", "subject", "sky", "background", "objects", "people", "landscape".
---@since 11.0
function LrDevelopController.intersectWithCurrentMask( maskType, maskSubtype ) end

--- Inverts a mask.
---@param id string Mask ID.
---@param param string?
---@since 11.4
function LrDevelopController.invertMask( id, param ) end

--- Moves the selected spot.
---@param leftOrRight number?
---@param upOrDown number?
---@param horizontalUnits number?
---@param verticalUnits number?
---@param shouldMoveSourceArea boolean?
---@since 14.1
function LrDevelopController.moveSelectedSpot( leftOrRight, upOrDown, horizontalUnits, verticalUnits, shouldMoveSourceArea ) end

--- Refreshes the selected spot.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.refreshSelectedSpot( whichFeature ) end

--- Resets all Develop adjustments.
---@since 6.0
function LrDevelopController.resetAllDevelopAdjustments() end

--- **Deprecated.** Clears localized adjustment brushing.
---@since 6.0
function LrDevelopController.resetBrushing() end

--- **Deprecated.** Clears radial filter adjustments.
---@since 6.0
function LrDevelopController.resetCircularGradient() end

--- Resets crop angle and frame.
---@since 6.0
function LrDevelopController.resetCrop() end

--- Resets the filter with the given name.
---@param name string Filter name ("enhance", "dereflect", "remove_people").
---@since 14.5
function LrDevelopController.resetFilterWithName( name ) end

--- **Deprecated.** Clears graduated filter adjustments.
---@since 6.0
function LrDevelopController.resetGradient() end

--- Clears healing adjustments.
---@since 12.0
function LrDevelopController.resetHealing() end

--- Clears all masks.
---@since 11.0
function LrDevelopController.resetMasking() end

--- Clears redeye removal adjustments.
---@since 6.0
function LrDevelopController.resetRedeye() end

--- **Deprecated.** Clears spot removal adjustments.
---@since 6.0
function LrDevelopController.resetSpotRemoval() end

--- Resets a single Develop adjustment.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@since 6.0
function LrDevelopController.resetToDefault( param ) end

--- Clears all transforms.
---@since 6.6
function LrDevelopController.resetTransforms() end

--- Enables automatic panel revealing when a parameter is adjusted.
---@param reveal boolean?
---@since 6.0
function LrDevelopController.revealAdjustedControls( reveal ) end

--- Expands and scrolls a panel into view.
---@param paramOrPanelID string Parameter name or panel ID.
---@param subPanelID string? Sub-panel ID.
---@since 6.0
function LrDevelopController.revealPanel( paramOrPanelID, subPanelID ) end

--- Reveals a panel only if the right panel is visible.
---@param paramOrPanelID string Parameter name or panel ID.
---@param subPanelID string? Sub-panel ID.
---@since 8.1
function LrDevelopController.revealPanelIfVisible( paramOrPanelID, subPanelID ) end

--- Selects a mask by ID.
---@param id string Mask ID.
---@param param string?
---@since 11.0
function LrDevelopController.selectMask( id, param ) end

--- Selects a mask tool by ID.
---@param id string Mask tool ID.
---@param param string?
---@since 11.0
function LrDevelopController.selectMaskTool( id, param ) end

--- Selects a Point Color swatch index (1-8).
---@param value number Swatch index (1-8).
---@param isForMasking boolean?
---@since 13.2
function LrDevelopController.selectPointColorSwatch( value, isForMasking ) end

--- Selects a tool mode ("loupe", "crop", "masking", etc.).
---@param tool string Tool mode.
---@since 6.0
function LrDevelopController.selectTool( tool ) end

--- Sets the active Color Grading view ("3-way", "shadow", "midtone", "highlight", "global").
---@param value string Color Grading view.
---@since 10.0
function LrDevelopController.setActiveColorGradingView( value ) end

--- Sets Auto Tone.
---@since 7.4
function LrDevelopController.setAutoTone() end

--- Sets Auto White Balance.
---@since 7.4
function LrDevelopController.setAutoWhiteBalance() end

--- Sets the Lens Blur Bokeh ("Circle", "SoapBubble", "Blade", "Ring", "Anamorphic").
---@param bokeh string Bokeh name.
---@since 13.3
function LrDevelopController.setLensBlurBokeh( bokeh ) end

--- Sets the threshold for grouping adjustments into history states.
---@param seconds number Threshold in seconds.
---@since 6.0
function LrDevelopController.setMultipleAdjustmentThreshold( seconds ) end

--- Sets the process version ("Version 1" through "Version 6").
---@param value string Process version.
---@since 6.0
function LrDevelopController.setProcessVersion( value ) end

--- Sets UI preferences for the Remove panel.
---@param preferencesTable table Remove panel preferences.
---@since 14.1
function LrDevelopController.setRemovePanelPreferences( preferencesTable ) end

--- Sets the selected spot index.
---@param spotIndex number Spot index.
---@param whichFeature string "manualRemove" or "distractingPeopleRemoval".
---@since 14.1
function LrDevelopController.setSelectedSpotIndex( spotIndex, whichFeature ) end

--- Sets parameters for the selected spot.
---@param spotParams table Spot parameters.
---@since 14.1
function LrDevelopController.setSelectedSpotParams( spotParams ) end

--- Sets the selected spot type.
---@param spotType string Spot type ("heal_patchmatch", "heal", "clone").
---@param useGenAI boolean?
---@since 14.1
function LrDevelopController.setSelectedSpotType( spotType, useGenAI ) end

--- Sets the tracking delay (default 2s).
---@param seconds number Tracking delay in seconds.
---@since 6.0
function LrDevelopController.setTrackingDelay( seconds ) end

--- Sets the value of a Develop adjustment.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@param value number Value to set.
---@param withClippingOn boolean?
---@since 6.0
function LrDevelopController.setValue( param, value, withClippingOn ) end

--- Sets or unsets an Enhance feature.
---@param paramName string Enhancement feature name ("denoise", "rawDetails", or "superRes").
---@param value boolean True to enable, false to disable.
---@param denoiseAmount number? Denoise amount (1-100), applicable only when paramName is "denoise".
---@note Must be called from within the Develop module and from within an asynchronous task started using `LrTasks`.
---@since 15.3
function LrDevelopController.setEnhance( paramName, value, denoiseAmount ) end

--- Shows clipping overlay.
---@since 7.4
function LrDevelopController.showClipping() end

--- Starts tracking for faster redraw.
---@param param string Parameter name (e.g., "Exposure", "Contrast").
---@since 6.0
function LrDevelopController.startTracking( param ) end

--- Stops tracking and creates a history state.
---@param isLocalParam boolean?
---@since 6.0
function LrDevelopController.stopTracking( isLocalParam ) end

--- Subtracts a tool from the current mask.
---@param maskType string "brush", "gradient", "radialGradient", "rangeMask", "aiSelection".
---@param maskSubtype string "color", "luminance", "depth", "subject", "sky", "background", "objects", "people", "landscape".
---@since 11.0
function LrDevelopController.subtractFromCurrentMask( maskType, maskSubtype ) end

--- Toggles an Enhance feature ("denoise", "rawDetails", "superRes").
---@param paramName string Enhancement feature name.
---@param denoiseAmount number? Denoise amount (1-100).
---@since 14.5
function LrDevelopController.toggleEnhance( paramName, denoiseAmount, callback, callbackFuncArgTable ) end

--- Toggles mask visibility.
---@param id string Mask ID.
---@param param string?
---@since 11.0
function LrDevelopController.toggleHideMask( id, param ) end

--- Toggles mask tool visibility.
---@param id string Mask tool ID.
---@param param string?
---@since 11.0
function LrDevelopController.toggleHideMaskTool( id, param ) end

--- Toggles the invert state of a mask tool.
---@param id string Mask tool ID.
---@param param string?
---@since 11.0
function LrDevelopController.toggleInvertMaskTool( id, param ) end

--- Toggles depth visualization in Lens Blur.
---@since 13.3
function LrDevelopController.toggleLensBlurDepthVisualization() end

--- Toggles the mask overlay.
---@since 7.4
function LrDevelopController.toggleOverlay() end

--- Toggles range visualization in Point Color.
---@param isForMasking boolean?
---@since 13.2
function LrDevelopController.togglePointColorRangeVisualization( isForMasking ) end

--- Toggles the Reflection Removal 'Apply' checkbox.
---@param amount number?
---@param quality string? "preview", "standard", or "best".
---@since 14.5
function LrDevelopController.toggleReflectionRemoval( amount, quality, callback, callbackFuncArgTable ) end

--- Updates the selected Point Color swatch.
---@param colorSwatchTable table Swatch table with updated values.
---@param isForMasking boolean?
---@since 13.2
function LrDevelopController.updateSelectedPointColorSwatch( colorSwatchTable, isForMasking ) end

return LrDevelopController
