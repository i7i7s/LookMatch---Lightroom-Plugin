---@meta

---@class LrViewFactory
local LrViewFactory = {}

--- Factory method: Creates a view that displays a photo from the catalog.
---@param args table Table containing view properties plus `photo`, `width`, `height`, `frame_width`, `frame_color`, `background_color`, `mouse_down`.
---@since 4.0
function LrViewFactory:catalog_photo( args ) end

--- Factory method: Creates a checkbox control.
---@param args table Table containing View, Control, and Text properties plus `title`, `value`, `checked_value`, `unchecked_value`.
---@since 1.3
function LrViewFactory:checkbox( args ) end

--- Factory method: Creates a color well control.
---@param args table Table containing View and Control properties plus `value` (LrColor).
---@since 1.3
function LrViewFactory:color_well( args ) end

--- Factory method: Creates a column container that arranges children vertically.
---@param args table Table containing Child layout and Node layout properties.
---@since 1.3
function LrViewFactory:column( args ) end

--- Factory method: Creates a combo box control.
---@param args table Table containing View, Control, Text, and Editable text properties plus `items`.
---@since 1.3
function LrViewFactory:combo_box( args ) end

--- Factory method: Gets an appropriate spacing value for control groups.
---@return number
---@since 1.3
function LrViewFactory:control_spacing() end

--- Factory method: Gets an appropriate spacing value for dialog top-level elements.
---@return number
---@since 1.3
function LrViewFactory:dialog_spacing() end

--- Factory method: Creates an edit field (text input) control.
---@param args table Table containing View, Control, Text, and Editable text properties.
---@since 1.3
function LrViewFactory:edit_field( args ) end

--- Factory method: Creates a group box container.
---@param args table Table containing View, Child layout, and Node layout properties plus `font`, `title`, `show_title`.
---@since 1.3
function LrViewFactory:group_box( args ) end

--- Factory method: Gets an appropriate spacing value for labels and related items.
---@return number
---@since 1.3
function LrViewFactory:label_spacing() end

--- Factory method: Creates a password field control.
---@param args table Table containing View, Control, Text, and Editable text properties.
---@since 1.3
function LrViewFactory:password_field( args ) end

--- Factory method: Creates a picture control that displays static images or icons.
---@param args table Table containing View and Control properties plus `value` (resource path), `frame_width`, `frame_color`.
---@since 1.3
function LrViewFactory:picture( args ) end

--- Factory method: Creates a popup menu control.
---@param args table Table containing View, Control, and Text properties plus `value`, `items`, `value_equal`.
---@since 1.3
function LrViewFactory:popup_menu( args ) end

--- Factory method: Creates a push button control.
---@param args table Table containing View, Control, and Text properties plus `title`, `action`.
---@since 1.3
function LrViewFactory:push_button( args ) end

--- Factory method: Creates a radio button control.
---@param args table Table containing View, Control, and Text properties plus `title`, `value`, `checked_value`.
---@since 1.3
function LrViewFactory:radio_button( args ) end

--- Factory method: Creates a row container that arranges children horizontally.
---@param args table Table containing Child layout and Node layout properties.
---@since 1.3
function LrViewFactory:row( args ) end

--- Factory method: Creates a scrolled view container with scrollbars.
---@param args table Table containing View and Child layout properties plus `width`, `height`, `background_color`, `horizontal_scroller`, `vertical_scroller`.
---@since 4.0
function LrViewFactory:scrolled_view( args ) end

--- Factory method: Creates a separator (divider line).
---@param args table Table containing `fill_horizontal`, `fill_vertical`.
---@since 1.3
function LrViewFactory:separator( args ) end

--- Factory method: Creates a simple scrollable list control.
---@param args table Table containing View and Control properties plus `width`, `height`, `value`, `items`, `allows_multiple_selection`, `value_equal`.
---@since 4.0
function LrViewFactory:simple_list( args ) end

--- Factory method: Creates a slider control.
---@param args table Table containing View and Control properties plus `value`, `min`, `max`, `integral`.
---@since 1.3
function LrViewFactory:slider( args ) end

--- Factory method: Creates an empty view for layout adjustment.
---@param args table Table containing `width`, `height`.
---@since 1.3
function LrViewFactory:spacer( args ) end

--- Factory method: Creates a static text (label) control.
---@param args table Table containing View, Control, and Text properties plus `title`, `truncation`, `selectable`, `alignment`, `text_color`, `mouse_down`.
---@since 1.3
function LrViewFactory:static_text( args ) end

--- Factory method: Creates a tabbed page container.
---@param args table Table containing View, Child layout, and Node layout properties plus `font`, `size`, `value`.
---@since 1.3
function LrViewFactory:tab_view( args ) end

--- Factory method: Creates an individual page within a tab view.
---@param args table Table containing View, Child layout, and Node layout properties plus `title`, `identifier`.
---@since 1.3
function LrViewFactory:tab_view_item( args ) end

--- Factory method: Creates a basic container frame.
---@param args table Table containing View, Child layout, and Node layout properties.
---@since 1.3
function LrViewFactory:view( args ) end

return LrViewFactory
