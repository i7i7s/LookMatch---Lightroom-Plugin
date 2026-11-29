---@meta

---@class LrFolder
local LrFolder = {}

--- Retrieves immediate subfolders of this folder. Does not go into subfolders.
---@return LrFolder[]
---@since 3.0
function LrFolder:getChildren() end

--- Retrieves the name of this folder.
---@return string
---@since 3.0
function LrFolder:getName() end

--- Retrieves the parent of this folder.
---@return LrFolder
---@since 3.0
function LrFolder:getParent() end

--- Retrieves the path of this folder.
---@return string
---@since 3.0
function LrFolder:getPath() end

--- Retrieves the photos contained in this folder.
---@param includeChildren boolean True to include photos in subfolders in the returned set.
---@return LrPhoto[]
---@since 3.0
function LrFolder:getPhotos(includeChildren) end

--- Reports the type of this object.
---@return string 'LrFolder'
---@since 3.0
function LrFolder:type() end

--- The catalog object that contains this folder.
---@since 3.0
LrFolder.catalog = nil

return LrFolder
