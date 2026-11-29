---@meta

---@class LrXml
local LrXml = {}

--- Creates an XML builder object for constructing an XML document.
---@param omitDeclaration boolean True to omit the XML declaration when this document is serialized to a string.
---@return builderInstance A new XML builder object.
---@since 1.3
function LrXml.createXmlBuilder( omitDeclaration ) end

--- Parses a string containing valid XML to create and return a read-only XML DOM object.
---@param xmlString string A string containing XML.
---@return xmlDomInstance The root node of the XML node tree.
---@since 1.3
function LrXml.parseXml( xmlString ) end

---

---@class builderInstance
local builderInstance = {}

--- Appends all the XML in another builderInstance to this one at the current point.
---@param otherXmlBuilder builderInstance Another XML builder object.
---@since 1.3
function builderInstance:append( otherXmlBuilder ) end

--- Adds an XML opening tag to this XML document. Must be closed by endBlock().
---@param name string The name of the tag.
---@param attributes? table A set of attribute names and values.
---@since 1.3
function builderInstance:beginBlock( name, attributes ) end

--- Appends an XML comment to this XML document.
---@param contents string The text of the new XML comment.
---@since 1.3
function builderInstance:comment( contents ) end

--- Adds an XML closing tag to this XML document.
---@since 1.3
function builderInstance:endBlock() end

--- Retrieves the complete XML document as a string.
---@return string The serialized XML document.
---@since 1.3
function builderInstance:serialize() end

--- Adds a single tag to this XML document, with an optional text child node.
---@param name string The name of the new XML element.
---@param value? string The text content of the new element.
---@param attributes? table A set of attribute names and values.
---@since 1.3
function builderInstance:tag( name, value, attributes ) end

--- Adds a text node to this XML document.
---@param value string The text content of the new element.
---@since 1.3
function builderInstance:text( value ) end

---

---@class xmlDomInstance
local xmlDomInstance = {}

--- Retrieves the attributes of this element node.
---@return table? The attributes as a table, keyed by attribute name. Returns nil if not an element node.
---@since 1.3
function xmlDomInstance:attributes() end

--- Retrieves a child of this element node by index.
---@param index number The index of the child.
---@return xmlDomInstance? The child node, or nil if not found or not an element node.
---@since 1.3
function xmlDomInstance:childAtIndex( index ) end

--- Reports the number of children of this element node.
---@return number? The number of children, or nil if not an element node.
---@since 1.3
function xmlDomInstance:childCount() end

--- Retrieves the name and namespace of the XML node.
---@return string name The name of the xml node.
---@return string namespace The namespace of the xml node.
---@since 1.3
function xmlDomInstance:name() end

--- Converts the XML encapsulated by this object into its string representation.
---@return string The XML as a string (does not include XML declaration).
---@since 1.3
function xmlDomInstance:serialize() end

--- Retrieves the text of the XML node.
---@return string The text of the xml node.
---@since 3.0
function xmlDomInstance:text() end

--- Transforms this XML into string output by applying an XSLT transformation.
---@param xsltString string A valid XSLT style sheet, as a string.
---@return string The output of the XSLT transformation.
---@since 1.3
function xmlDomInstance:transform( xsltString ) end

--- Retrieves the type of the XML node.
---@return string The node type, one of: "element", "text", "comment", "processinginstruction".
---@since 1.3
function xmlDomInstance:type() end

return LrXml
