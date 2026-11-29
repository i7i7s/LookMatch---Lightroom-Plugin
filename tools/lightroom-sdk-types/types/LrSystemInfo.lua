---@meta

---@class LrSystemInfo
local LrSystemInfo = {}

--- Lightroom のメインアプリケーションウィンドウのサイズを報告します。
---@return number width メインウィンドウの幅（ピクセル）。
---@return number height メインウィンドウの高さ（ピクセル）。
---@since ?
function LrSystemInfo.appWindowSize() end

--- ホストコンピュータの CPU アーキテクチャを報告します。
---@return string 'x86', 'x64', 'ppc', 'ppc64' のいずれか。
---@since ?
function LrSystemInfo.architecture() end

--- システムで利用可能なディスプレイに関する情報を報告します。
---@return table[] 各ディスプレイの情報を含むテーブルの配列。
---  - `width` (number): ディスプレイの幅（ピクセル）。
---  - `height` (number): ディスプレイの高さ（ピクセル）。
---  - `isMain` (boolean): メインシステムディスプレイであれば true。
---  - `hasAppMain` (boolean): Lightroom メインウィンドウがこのディスプレイに表示されていれば true。
---@since ?
function LrSystemInfo.displayInfo() end

--- Lightroom が実行されているシステムの IP アドレスを取得します。
---@return string
---@since 6.0
function LrSystemInfo.ipAddress() end

--- ホストが 64 ビットオペレーティングシステムを実行しているかどうかを報告します。
---@return boolean
---@since ?
function LrSystemInfo.is64Bit() end

--- GC 最適化が有効かどうかを報告します。
---@return boolean
---@since ?
function LrSystemInfo.isGCOptimizationEnabled() end

--- 同期が有効かどうかを報告します。
---@return boolean 同期が有効であれば true。無効または一時停止中であれば false。
---@since ?
function LrSystemInfo.isSyncEnabled() end

--- ホストコンピュータにインストールされている物理 RAM の量を報告します。
---@return number 物理メモリのサイズ（バイト）。
---@since ?
function LrSystemInfo.memSize() end

--- ホストコンピュータシステムの CPU 数を報告します。通常、マルチコアシステムの各コアをカウントします。
---@return number CPU または CPU コアの数。
---@since ?
function LrSystemInfo.numCPUs() end

--- 現在のオペレーティングシステムのバージョンを報告します。レポート目的のみに使用し、この文字列をパースしないでください。
---@return string OS バージョンの説明文字列（例: "Microsoft Windows XP Professional Service Pack 3 (Build 2600)"）。
---@since ?
function LrSystemInfo.osVersion() end

--- システム情報の概要を返します。レポート目的のみに使用し、この文字列をパースしないでください。
---@return string システム情報の概要文字列。
---@since ?
function LrSystemInfo.summaryString() end

return LrSystemInfo
