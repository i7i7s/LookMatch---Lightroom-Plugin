---@meta

---@class LrKeyword
local LrKeyword = {}

--- The catalog object that contains this keyword.
---@return LrCatalog
---@since 3.0
function LrKeyword.catalog() end

--- The local identifier of the keyword, unique within this catalog.
---@return number
---@since 3.0
function LrKeyword.localIdentifier() end

--- Reports the type of this object.
---@param _ unknown
---@return string 'LrKeyword'
---@since 3.0
function LrKeyword.type(_) end

--- Retrieves the attributes of this keyword.
---@return table
---@since 3.0
---@note As of Lightroom 6.0, a `keywordType` attribute may also be present. If the keyword is a face tag, this attribute will be present with the value "person".
function LrKeyword:getAttributes() end

--- Retrieves the children of this keyword, if any.
---@return LrKeyword[]
---@since 3.0
---@note This function must be called from within an asynchronous task started using `LrTasks`.
function LrKeyword:getChildren() end

--- Retrieves the name of this keyword.
---@return string
---@since 3.0
---@note This function must be called from within an asynchronous task started using `LrTasks`.
function LrKeyword:getName() end

--- Retrieves the parent of this keyword, if any.
---@return LrKeyword?
---@since 3.0
---@note This function must be called from within an asynchronous task started using `LrTasks`.
function LrKeyword:getParent() end

--- Retrieves the photos that have this keyword.
---@return LrPhoto[]
---@since 3.0
---@note This function must be called from within an asynchronous task started using `LrTasks`.
function LrKeyword:getPhotos() end

--- Retrieves the synonyms for this keyword.
---@return string[]
---@since 3.0
---@note This function must be called from within an asynchronous task started using `LrTasks`.
function LrKeyword:getSynonyms() end

--- Sets attributes for this keyword.
---@class LrKeywordInfo
---@field keywordName string The name of the keyword.
---@field synonyms table The names of synonyms.
---@field includeOnExport boolean True to include the keyword when the photo is exported.
---@field ignoreCase boolean True to ignore the case of the keywords when updating.
---@param keywordInfo LrKeywordInfo
---@return boolean
---@since 3.0
---@note Must be called from within one of the `catalog:with___WriteAccessDo` gates. This call can be used within the same `catalog:with___WriteAccessDo` call that created this keyword.
function LrKeyword:setAttributes(keywordInfo) end

--- Sets the parent of this keyword.
---@param parent LrKeyword? The new parent of the keyword, or nil to move the keyword to the top level.
---@since 13.0
---@note This function must be called from within an asynchronous task started using `LrTasks`.
function LrKeyword:setParent(parent) end

return LrKeyword
