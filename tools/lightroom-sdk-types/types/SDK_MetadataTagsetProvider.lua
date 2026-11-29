---@meta

---@class SDK_MetadataTagsetProvider: LrObject
local SDK_MetadataTagsetProvider = {}

--- This table member defines an identifier for this tagset that is unique within this plug-in.
--- The name must conform to the same naming conventions as Lua variables; that is, it must start with a letter, followed by letters or numbers. Case is significant.
---@type string
---@since 2.0
SDK_MetadataTagsetProvider.id = nil

--- This table member defines an array of metadata fields that appear in this tagset, in order of appearance.
--- Each entry in the items array identifies a field to be included in the Metadata menu.
--- It can be a simple string specifying the field name, or an array that specifies the field name and additional information about that field.
---@type table
---@since 2.0
SDK_MetadataTagsetProvider.items = nil

--- This table member defines the localizable display name of the tagset, which appears in the popup menu for the Metadata panel.
---@type string
---@since 2.0
SDK_MetadataTagsetProvider.title = nil

return SDK_MetadataTagsetProvider
