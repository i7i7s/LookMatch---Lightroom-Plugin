---@meta

---@class LrWebViewFactory
local LrWebViewFactory = {}

--- Webモジュールパネルのセクション内に、チェックボックス、ラベル、およびカラーウェル（色選択）を含む行を作成します。
---@param args table: `title` (string), `color` (LrColor), `enabled` (boolean)
---@return LrView
---@since 2.0
function LrWebViewFactory:checkbox_and_color_row(args) end

--- Webモジュールパネルのセクション内にあるカラムコンテナの中に、ラベルとチェックボックスを含む行を作成します。
---@param args table: `title` (string), `value` (boolean)
---@return LrView
---@since 2.0
function LrWebViewFactory:checkbox_row(args) end

--- Webモジュールパネルのセクション内に、カラー見本用のコンテナを作成します。カラムレイアウト（place='vertical'）を持ち、label_and_color_row 要素を適切に配置するための間隔とマージンが設定されています。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:color_content_column(args) end

--- Webモジュールパネルのセクション内に、汎用的なコンテナを作成します。カラムレイアウトを持ち、ラベルやチェックボックスなどを適切に配置するための間隔とマージンが設定されています。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:content_column(args) end

--- Webモジュールパネルのセクション内に、汎用的なカラムレイアウトコンテナを作成します。これには、追加のインデントを必要としないチェックボックスやその他のラベルを含めることができます。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:content_section(args) end

--- Webモジュールパネルのヘッダーセクション内に、汎用的な行レイアウト（row-layout）コンテナを作成します。追加のインデントを必要としないチェックボックスやその他のラベルを含めることができ、セクションの最初の要素として使用されます。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
function LrWebViewFactory:header_section(args) end

--- セクションヘッダーとして使用するために、適切な色、フォント、サイズ、およびマージンを持つラベルを作成します。subdivided_sections ビューの直接の子である必要があります。
---@param args table: `title` (string)
---@return LrView
---@since 2.0
function LrWebViewFactory:header_section_label(args) end

--- アイデンティティプレートコントロールを作成します。Webモジュールパネル内の subdivided_sections コンテナの直接の子である必要があります。
---@param args table: `title` (string), `value` (string), `enabled` (boolean)
---@return LrView
---@since 2.0
function LrWebViewFactory:identity_plate(args) end

--- Webモジュールパネルのセクション内にある color_content_column の中に、ラベルとカラーウェルを含む行を作成します。
---@param args table: `title` (string), `color` (LrColor)
---@return LrView
---@since 2.0
function LrWebViewFactory:label_and_color_row(args) end

--- ラベルとエディットテキスト（編集可能なテキスト）、およびオプションで最近使用した項目（MRU）メニューを含む行を作成します。
---@param args table: `title` (string), `wraps` (boolean?), `value` (string), `tracking` (string?), `preference_key` (string?), `include_mru` (boolean?)
---@return LrView
---@since 2.0
function LrWebViewFactory:labeled_text_input(args) end

--- Webモジュールパネルのセクション内に、メタデータモードの選択肢を含むポップアップメニューの行を作成します。
---@param args table: `value` (string), `title` (string)
---@return LrView
function LrWebViewFactory:metadataModeControl(args) end

--- トップレベルのWebモジュールパネルを作成します。包含の最上位レベルでのみ使用してください。直接の子要素は subdivided_sections() で作成されます。このコンテナ内の各子セクションは、太い黒の区切り線で区切られます。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:panel_content(args) end

--- popup_menu コントロール用の行コンテナを作成します。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:popup_row(args) end

--- Webモジュールパネルのセクション内に、適切な間隔と水平方向の塗りつぶし（fill）を持つ汎用的な行レイアウトコンテナを作成します。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:row(args) end

--- グリッド内の行数と列数を選択するためのコントロールを作成します。
---@param args table: `rows` (number), `columns` (number), `max_rows` (number), `max_columns` (number), `min_rows` (number), `min_columns` (number)
---@return LrView
---@since 2.0
function LrWebViewFactory:row_column_picker(args) end

--- Webモジュールパネルのセクション内に、slider_row ビュー用のコンテナを作成します。カラムレイアウト（place='vertical'）を持ち、slider_row コントロールを適切に配置するための間隔とマージンが設定されています。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:slider_content_column(args) end

--- Webモジュールパネルのセクション内にある slider_content_column の中に、ラベル、スライダー、およびエディットテキストを含む行を作成します。
---@param args table: `title` (string), `value` (number), `tracking` (number?), `tracking_value` (number), `unit` (string?), `min` (number), `max` (number), `width_in_digits` (number), `precision` (number?)
---@return LrView
---@since 2.0
function LrWebViewFactory:slider_row(args) end

--- panel_content() によって作成されたWebモジュールパネル内にセクションを作成します。このコンテナ内の各子ビューは、細いグレーの区切り線で区切られます。このコンテナは、ヘッダーやチェックボックスを整列させるための適切なマージンを設定します。その子は行、列、および見出しコンテナです。
---@param args table: 子レイアウトプロパティ、ノードレイアウトプロパティ
---@return LrView
---@since 2.0
function LrWebViewFactory:subdivided_sections(args) end

--- 特定のプロパティ値についてユーザーに警告するために表示される小さなシンボルを作成します。
---@param args table: `visibility` (table), `tooltip` (string)
---@return LrView
function LrWebViewFactory:warning_icon(args) end

return LrWebViewFactory
