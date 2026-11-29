--[[
    PluginInfoProvider.lua
    Panel informasi & diagnostik LookMatch di Lightroom Classic Plug-in Manager
    (File > Plug-in Manager > LookMatch).
    Menampilkan versi plugin, platform, tautan panduan, tombol buka folder log,
    dan tombol "Tes Engine" untuk memverifikasi binary engine secara langsung.
]]

local LrDialogs = import 'LrDialogs'
local LrFileUtils = import 'LrFileUtils'
local LrHttp = import 'LrHttp'
local LrPathUtils = import 'LrPathUtils'
local LrShell = import 'LrShell'
local LrSystemInfo = import 'LrSystemInfo'
local LrTasks = import 'LrTasks'
local LrView = import 'LrView'

local Engine = dofile(LrPathUtils.child(_PLUGIN.path, 'Engine.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local DOCS_URL = 'https://github.com/i7i7s/LookMatch---Lightroom-Plugin/blob/main/docs/user-guide.md'
local REPO_URL = 'https://github.com/i7i7s/LookMatch---Lightroom-Plugin'
local RELEASES_URL = 'https://github.com/i7i7s/LookMatch---Lightroom-Plugin/releases'

local PLUGIN_VERSION_STR = '1.5.0'

-- Tentukan lokasi folder log LrClassicLogs sesuai OS
local function getLogDirectory()
    local home = LrPathUtils.getStandardFilePath('home') or ''
    if WIN_ENV then
        local localAppData = LrPathUtils.child(LrPathUtils.child(home, 'AppData'), 'Local')
        local adobe = LrPathUtils.child(localAppData, 'Adobe')
        local lr = LrPathUtils.child(adobe, 'Lightroom')
        local logs = LrPathUtils.child(lr, 'Logs')
        return LrPathUtils.child(logs, 'LrClassicLogs')
    else
        local lib = LrPathUtils.child(home, 'Library')
        local logs = LrPathUtils.child(lib, 'Logs')
        local adobe = LrPathUtils.child(logs, 'Adobe')
        local lr = LrPathUtils.child(adobe, 'Lightroom')
        return LrPathUtils.child(lr, 'LrClassicLogs')
    end
end

local function openLogFolder()
    -- Tulis satu baris log agar folder & file LookMatch.log pasti ada
    logger:info('Membuka folder log dari Plug-in Manager (LookMatch v' .. PLUGIN_VERSION_STR .. ').')
    local logDir = getLogDirectory()
    local logFile = LrPathUtils.child(logDir, 'LookMatch.log')

    if LrFileUtils.exists(logFile) == 'file' then
        LrShell.revealInShell(logFile)
        return
    end

    if LrFileUtils.exists(logDir) ~= 'directory' then
        pcall(LrFileUtils.createAllDirectories, logDir)
    end

    if LrFileUtils.exists(logDir) == 'directory' then
        LrShell.revealInShell(logDir)
    else
        LrDialogs.message(
            'Folder Log LookMatch',
            'Lokasi file log LookMatch:\n' .. tostring(logDir),
            'info'
        )
    end
end

local function getPlatformSummary()
    local osName = WIN_ENV and 'Windows' or 'macOS'
    local okArch, arch = pcall(LrSystemInfo.architecture)
    if okArch and type(arch) == 'string' and arch ~= '' then
        return osName .. ' (' .. arch .. ')'
    end
    return osName
end

local function runEngineHealthCheck(propertyTable)
    if propertyTable.testingEngine then
        return
    end
    propertyTable.testingEngine = true
    propertyTable.engineStatus = 'Menguji engine...'

    LrTasks.startAsyncTask(function()
        local okCall, okEngine, infoOrErr = LrTasks.pcall(Engine.testEngine)
        if not okCall then
            propertyTable.engineStatus = 'Gagal menguji engine: ' .. tostring(okEngine)
            propertyTable.testingEngine = false
            return
        end

        if okEngine and type(infoOrErr) == 'table' then
            local ver = tostring(infoOrErr.version or PLUGIN_VERSION_STR)
            local plat = tostring(infoOrErr.platform or (WIN_ENV and 'Windows' or 'macOS'))
            local mach = tostring(infoOrErr.machine or '')
            local presets = tonumber(infoOrErr.presets_count) or 0
            local detail = plat
            if mach ~= '' then
                detail = detail .. ' ' .. mach
            end
            if presets > 0 then
                detail = detail .. ', ' .. tostring(presets) .. ' Preset Idol'
            end
            propertyTable.engineStatus = string.format('Engine OK, v%s (%s)', ver, detail)
        else
            local errText = tostring(infoOrErr or 'Engine tidak merespons.')
            -- Ringkas agar muat rapi di satu-dua baris status Plug-in Manager
            errText = errText:gsub('\r', ''):gsub('\n+', ' ')
            if #errText > 160 then
                errText = errText:sub(1, 157) .. '...'
            end
            propertyTable.engineStatus = 'Engine GAGAL: ' .. errText
        end

        propertyTable.testingEngine = false
    end)
end

return {
    startDialog = function(propertyTable)
        local exePath, exists = Engine.getExecutablePath()
        propertyTable.pluginVersion = 'v' .. PLUGIN_VERSION_STR
        propertyTable.platformSummary = getPlatformSummary()
        propertyTable.enginePathDisplay = tostring(exePath or '-')
        propertyTable.testingEngine = false
        if exists then
            propertyTable.engineStatus = 'Siap diuji (klik "Tes Engine")'
        else
            propertyTable.engineStatus = 'Binary engine tidak ditemukan (cek antivirus / paket instalasi)'
        end
    end,

    sectionsForTopOfDialog = function(f, propertyTable)
        local bind = LrView.bind
        return {
            {
                title = 'LookMatch — Informasi + Diagnostik Engine',
                synopsis = 'Versi ' .. PLUGIN_VERSION_STR .. ' (100% Offline)',

                f:row {
                    spacing = f:label_spacing(),
                    f:static_text {
                        title = 'Versi Plugin:',
                        width = LrView.share('lm_info_label'),
                        alignment = 'right',
                    },
                    f:static_text {
                        title = bind('pluginVersion'),
                        font = '<system/bold>',
                    },
                    f:static_text {
                        title = '  |  Platform:',
                    },
                    f:static_text {
                        title = bind('platformSummary'),
                    },
                },

                f:row {
                    spacing = f:label_spacing(),
                    f:static_text {
                        title = 'Mode Operasi:',
                        width = LrView.share('lm_info_label'),
                        alignment = 'right',
                    },
                    f:static_text {
                        title = '100% Offline Lokal (Idol Look Studio + Foto Referensi + Closed-Loop)',
                        fill_horizontal = 1,
                    },
                },

                f:row {
                    spacing = f:label_spacing(),
                    f:static_text {
                        title = 'Binary Engine:',
                        width = LrView.share('lm_info_label'),
                        alignment = 'right',
                    },
                    f:static_text {
                        title = bind('enginePathDisplay'),
                        truncation = 'middle',
                        width_in_chars = 58,
                        fill_horizontal = 1,
                    },
                },

                f:row {
                    spacing = f:label_spacing(),
                    f:static_text {
                        title = 'Status Engine:',
                        width = LrView.share('lm_info_label'),
                        alignment = 'right',
                    },
                    f:static_text {
                        title = bind('engineStatus'),
                        width_in_chars = 58,
                        height_in_lines = 2,
                        wrap = true,
                        fill_horizontal = 1,
                        font = '<system/bold>',
                    },
                },

                f:row {
                    spacing = f:control_spacing(),
                    f:push_button {
                        title = 'Tes Engine',
                        enabled = LrView.bind {
                            key = 'testingEngine',
                            transform = function(v)
                                return not v
                            end,
                        },
                        action = function()
                            runEngineHealthCheck(propertyTable)
                        end,
                    },
                    f:push_button {
                        title = 'Buka Folder Log',
                        action = function()
                            openLogFolder()
                        end,
                    },
                    f:push_button {
                        title = 'Panduan Pengguna',
                        action = function()
                            LrHttp.openUrlInBrowser(DOCS_URL)
                        end,
                    },
                    f:push_button {
                        title = 'GitHub / Rilis',
                        action = function()
                            LrHttp.openUrlInBrowser(RELEASES_URL)
                        end,
                    },
                },

                f:row {
                    f:static_text {
                        title = 'Lisensi MIT — ' .. REPO_URL,
                        font = '<system/small>',
                        fill_horizontal = 1,
                    },
                },
            },
        }
    end,
}
