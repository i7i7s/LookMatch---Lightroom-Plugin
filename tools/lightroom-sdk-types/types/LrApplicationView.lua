---@meta

---@class LrApplicationView
local LrApplicationView = {}

--- Loupe View Info スタイルを切り替えます。Library モジュールと Develop モジュールでのみ動作します。
---@since 7.4
function LrApplicationView.cycleLoupeViewInfo() end

--- スクリーンモードを [Full Screen] かつ [Hide Panels] に変更します。
---@since 7.4
function LrApplicationView.fullscreenHidePanels() end

--- スクリーンモードを [Full Screen Preview] に変更します。
---@since 7.4
function LrApplicationView.fullscreenPreview() end

--- 現在アクティブなモジュール名を返します。
---@return string moduleName モジュール名（"library" | "develop" | "map" | "book" | "slideshow" | "print" | "web"）
---@since 6.0
function LrApplicationView.getCurrentModuleName() end

--- セカンダリディスプレイに表示されているビュー名を返します。セカンダリディスプレイが OFF の場合は nil を返します。
---@return string? viewName セカンダリビュー名（"loupe" | "live_loupe" | "locked_loupe" | "grid" | "compare" | "survey" | "slideshow"）または nil
---@since 6.0
function LrApplicationView.getSecondaryViewName() end

--- グリッドビューを開きます。
---@since 7.4
function LrApplicationView.gridView() end

--- グリッドビューのスタイルを変更します。
---@since 7.4
function LrApplicationView.gridViewStyle() end

--- セカンダリウィンドウが ON かどうかを返します。
---@return boolean
---@since 6.0
function LrApplicationView.isSecondaryDisplayOn() end

--- スクリーンモードを切り替えます。
---@since 7.4
function LrApplicationView.nextScreenMode() end

--- セカンダリディスプレイに指定されたビューを表示します。すでに同じビューが表示されている場合はセカンダリウィンドウを隠します。
---@param viewName string 表示するセカンダリビュー名（"loupe" | "live_loupe" | "locked_loupe" | "grid" | "compare" | "survey" | "slideshow"）
---@since 6.0
function LrApplicationView.showSecondaryView(viewName) end

--- アプリケーションのビューモードを切り替えます。
---@param viewName string 表示するビュー名（"loupe" | "grid" | "compare" | "survey" | "people" | "develop_loupe" | "develop_before_after_horiz" | "develop_before_after_vert" | "develop_before" | "develop_reference_horiz" | "develop_reference_vert"）
---@since 6.0
function LrApplicationView.showView(viewName) end

--- 指定されたモジュールに切り替えます。
---@param moduleName string モジュール名（"library" | "develop" | "map" | "book" | "slideshow" | "print" | "web"）
---@since 6.0
function LrApplicationView.switchToModule(moduleName) end

--- Library モジュールで Loupe ビューをトグルします。
---@since 7.4
function LrApplicationView.toggleLoupe() end

--- セカンダリウィンドウを ON/OFF トグルします。
---@since 6.0
function LrApplicationView.toggleSecondaryDisplay() end

--- セカンダリウィンドウのフルスクリーンモードをトグルします。
---@since 6.0
function LrApplicationView.toggleSecondaryDisplayFullscreen() end

--- Library モジュールと Develop モジュールでズームの ON/OFF をトグルします。
---@since 6.0
function LrApplicationView.toggleZoom() end

--- 次のズームレベルにズームインします。Library モジュールと Develop モジュールでのみ動作します。
---@since 6.0
function LrApplicationView.zoomIn() end

--- 少しズームインします。1つの小さなステップでズームインします。
---@note 非推奨 API。既存プラグインの互換性を維持するために残されています。
---@since 6.0
function LrApplicationView.zoomInSome() end

--- 次のズームレベルにズームアウトします。Library モジュールと Develop モジュールでのみ動作します。
---@since 6.0
function LrApplicationView.zoomOut() end

--- 少しズームアウトします。1つの小さなステップでズームアウトします。
---@note 非推奨 API。既存プラグインの互換性を維持するために残されています。
---@since 6.0
function LrApplicationView.zoomOutSome() end

--- 100% ズームに設定します。Library モジュールと Develop モジュールでのみ動作します。
---@since 10.0
function LrApplicationView.zoomToOneToOne() end

return LrApplicationView
