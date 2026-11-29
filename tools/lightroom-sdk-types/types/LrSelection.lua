---@meta

---@class LrSelection
local LrSelection = {}

--- Clears all color labels from the selection.
---@since 6.0
function LrSelection.clearLabels() end

--- Decreases the rating of the selection.
---@since 6.0
function LrSelection.decreaseRating() end

--- Removes the active photo from the selection.
---@since 6.0
function LrSelection.deselectActive() end

--- Deselects all photos except for the active photo.
---@since 6.0
function LrSelection.deselectOthers() end

--- Extends the existing selection, selecting more photos to its beginning or end. Behaves exactly like the Shift+Left/Right Arrow keys in Library grid.
---@param direction string either "left" or "right"
---@param amount number number of photos to add to the selection in that direction
---@since 6.0
function LrSelection.extendSelection(direction, amount) end

--- Sets the flag state of the selction to pick.
---@since 6.0
function LrSelection.flagAsPick() end

--- Sets the flag state of the selection to reject.
---@since 6.0
function LrSelection.flagAsReject() end

--- Returns the color label assigned to the active photo, one of: "red", "yellow", "green", "blue", "purple", "other", or "none". The underlying metadata values that these names map to will depend on the current Color Label Set. The default label set maps these names to "Red", "Yellow", "Green", "Blue", and "Purple". The return value "other" indicates that the photo has a label that does not match any values in the current set.
---@return string The current color label, one of: "red", "yellow", "green", "blue", "purple", "other", or "none".
---@since 6.0
function LrSelection.getColorLabel() end

--- Returns the pick flag state of the active photo as a number (-1 = reject, 0 = none, 1 = pick).
---@return number -1 = reject, 0 = none, 1 = pick
---@since 6.0
function LrSelection.getFlag() end

--- Returns the rating of the selection as a number (0-5).
---@return number 0-5
---@since 6.0
function LrSelection.getRating() end

--- Increases the rating of the selection.
---@since 6.0
function LrSelection.increaseRating() end

--- Advances the selection to the next photo in the filmstrip.
---@since 6.0
function LrSelection.nextPhoto() end

--- Advances the selection to the previous photo in the filmstrip.
---@since 6.0
function LrSelection.previousPhoto() end

--- Clears the flag state of the selection.
---@since 6.0
function LrSelection.removeFlag() end

--- Removes the selection from the catalog.
---@since 14.3
function LrSelection.removeFromCatalog() end

--- Selects all photos in the filmstrip.
---@since 6.0
function LrSelection.selectAll() end

--- Selects the first photo in the selection, or in the entire filmstrip if there is no selection.
---@since 6.0
function LrSelection.selectFirstPhoto() end

--- Inverts the selection in the filmstrip.
---@since 6.0
function LrSelection.selectInverse() end

--- Selects the last photo in the selection, or in the entire filmstrip if there is no selection.
---@since 6.0
function LrSelection.selectLastPhoto() end

--- Deselects all photos in the filmstrip.
---@since 6.0
function LrSelection.selectNone() end

--- Sets the color label of the selection, one of: "red", "yellow", "green", "blue", "purple", or "none". The underlying metadata values that these names map to will depend on the current Color Label Set. The default label set maps these names to "Red", "Yellow", "Green", "Blue", and "Purple".
---@param label string A color label name, one of: "red", "yellow", "green", "blue", "purple", or "none".
---@since 6.0
function LrSelection.setColorLabel(label) end

--- Sets the rating of the selection.
---@param rating number A number between 0 and 5.
---@since 6.0
function LrSelection.setRating(rating) end

--- Toggles the state of the Blue color label of the selection.
---@since 6.0
function LrSelection.toggleBlueLabel() end

--- Toggles the state of the Green color label of the selection.
---@since 6.0
function LrSelection.toggleGreenLabel() end

--- Toggles the state of the Purple color label of the selection.
---@since 6.0
function LrSelection.togglePurpleLabel() end

--- Toggles the state of the Red color label of the selection.
---@since 6.0
function LrSelection.toggleRedLabel() end

--- Toggles the state of the Yellow color label of the selection.
---@since 6.0
function LrSelection.toggleYellowLabel() end

return LrSelection
