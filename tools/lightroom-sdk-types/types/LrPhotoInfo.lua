---@meta

---@class LrPhotoInfo
local LrPhotoInfo = {}

--- Retrieves the file attributes that describe a photo file at a given path.
---@param path string The path of a photo file in a format understood by Lightroom (RAW, DNG, TIFF, PSD, or JPEG). If it does not identify such a file, an error occurs.
---@return table<string, number> A set of file attributes containing:
---* **width**: Width of the photo in pixels
---* **height**: Height of the photo in pixels
---@since 2.0
function LrPhotoInfo.fileAttributes( path ) end

return LrPhotoInfo
