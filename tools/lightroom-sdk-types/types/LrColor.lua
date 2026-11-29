---@meta

---@class LrColor
local LrColor = setmetatable({}, {
    ---@param ... any variety of parameters
    ---@return LrColor
    ---@since 1.3
    __call = function(_, ...) end,
})

--- Creates an `LrColor` object. Set the color values using a number in the range [0..1]. For red, green, and blue, 1 is saturation. For alpha (transparency), 0 is fully transparent and 1 is fully opaque. For a grayscale value, 0 is white and 1 is black. You can also specify a color by name.

--- Retrieves the alpha (transparency) value of this color.
---@return number
---@since 1.3
function LrColor:alpha() end

--- Retrieves the blue value of this color.
---@return number
---@since 1.3
function LrColor:blue() end

--- Retrieves the green value of this color.
---@return number
---@since 1.3
function LrColor:green() end

--- Retrieves the red value of this color.
---@return number
---@since 1.3
function LrColor:red() end

--- Reports the type of this object.
---@return string
---@since 4.1
function LrColor:type() end

return LrColor
