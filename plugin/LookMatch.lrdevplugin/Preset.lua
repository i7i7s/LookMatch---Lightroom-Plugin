--[[
    Preset.lua
    Menyimpan hasil LookMatch sebagai Develop Preset (.xmp) di folder "LookMatch" (FR-14).

    Catatan teknis SDK Lightroom Classic:
    - `LrApplication.addDevelopPresetForPlugin` menyimpan preset di folder tersembunyi
      "Plugin Develop Presets" yang TIDAK muncul di panel Presets Lightroom Classic.
    - Karena itu LookMatch menulis file `.xmp` tervalidasi (melalui engine `export-preset`,
      mengikuti aturan validasi skema Camera Raw PV 15.4) langsung ke folder user presets
      Lightroom Classic (`CameraRaw/Settings/LookMatch/`), sehingga preset tampil di panel
      Presets pada grup "LookMatch" dan hanya memuat slider hasil LookMatch (tanpa crop,
      profil kamera, atau lens corrections).
]]

local LrApplication = import 'LrApplication'
local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'

local Engine = dofile(LrPathUtils.child(_PLUGIN.path, 'Engine.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local Preset = {}

Preset.GROUP_NAME = 'LookMatch'

local function trim(s)
    if type(s) ~= 'string' then
        return ''
    end
    return (s:gsub('^%s+', ''):gsub('%s+$', ''))
end

-- Bersihkan nama preset agar aman sebagai nama file lintas platform (Windows & macOS)
function Preset.sanitizeFileName(name)
    local cleaned = trim(name)
    cleaned = cleaned:gsub('[<>:"/\\|%?%*]', '_')
    cleaned = cleaned:gsub('[%c]', '')
    cleaned = cleaned:gsub('%s+', ' ')
    cleaned = cleaned:gsub('^%.+', ''):gsub('%.+$', '')
    cleaned = trim(cleaned)
    if cleaned == '' then
        cleaned = 'LookMatch Preset'
    end
    if #cleaned > 80 then
        cleaned = trim(cleaned:sub(1, 80))
    end
    return cleaned
end

-- Cari direktori folder Develop Presets "LookMatch" yang aktif dipakai Lightroom Classic
function Preset.resolveLookMatchFolder()
    -- 1. Periksa folder preset aktif dari LrApplication.developPresetFolders()
    --    (otomatis mendukung opsi "Store presets with this catalog" bila user mengaktifkannya)
    if type(LrApplication.developPresetFolders) == 'function' then
        local okFolders, folders = LrTasks.pcall(LrApplication.developPresetFolders)
        if okFolders and type(folders) == 'table' then
            local settingsRoot = nil
            for _, folder in ipairs(folders) do
                local okName, name = LrTasks.pcall(function() return folder:getName() end)
                local okPath, path = LrTasks.pcall(function() return folder:getPath() end)
                if okPath and type(path) == 'string' and path ~= '' then
                    if okName and name == Preset.GROUP_NAME then
                        return path
                    end
                    local lowerPath = string.lower(path)
                    if okName and name == 'User Presets' then
                        if lowerPath:find('cameraraw', 1, true) or lowerPath:find('settings', 1, true) then
                            local leaf = string.lower(LrPathUtils.leafName(path) or '')
                            if leaf == 'user presets' then
                                settingsRoot = LrPathUtils.parent(path)
                            else
                                settingsRoot = path
                            end
                        end
                    elseif not settingsRoot and lowerPath:find('cameraraw', 1, true) and lowerPath:find('settings', 1, true) then
                        local leaf = string.lower(LrPathUtils.leafName(path) or '')
                        if leaf == 'settings' then
                            settingsRoot = path
                        else
                            settingsRoot = LrPathUtils.parent(path)
                        end
                    end
                end
            end
            if settingsRoot and settingsRoot ~= '' then
                return LrPathUtils.child(settingsRoot, Preset.GROUP_NAME)
            end
        end
    end

    -- 2. Fallback standar Adobe CameraRaw Settings per OS
    if WIN_ENV then
        local appData = LrPathUtils.getStandardFilePath('appData') or ''
        local adobeDir = appData
        local leaf = string.lower(LrPathUtils.leafName(appData) or '')
        if leaf == 'lightroom' then
            adobeDir = LrPathUtils.parent(appData) or appData
        elseif leaf ~= 'adobe' then
            adobeDir = LrPathUtils.child(appData, 'Adobe')
        end
        local cameraRawSettings = LrPathUtils.child(LrPathUtils.child(adobeDir, 'CameraRaw'), 'Settings')
        return LrPathUtils.child(cameraRawSettings, Preset.GROUP_NAME)
    else
        local homeDir = LrPathUtils.getStandardFilePath('home') or ''
        local libDir = LrPathUtils.child(homeDir, 'Library')
        local appSupport = LrPathUtils.child(libDir, 'Application Support')
        local adobeDir = LrPathUtils.child(appSupport, 'Adobe')
        local cameraRawSettings = LrPathUtils.child(LrPathUtils.child(adobeDir, 'CameraRaw'), 'Settings')
        return LrPathUtils.child(cameraRawSettings, Preset.GROUP_NAME)
    end
end

-- Pilih path .xmp unik agar tidak menimpa preset lama milik user secara diam-diam
local function chooseUniquePresetTarget(folderPath, displayName)
    local baseName = trim(displayName)
    if baseName == '' then
        baseName = 'LookMatch Preset'
    end

    local stem = Preset.sanitizeFileName(baseName)
    local candidate = LrPathUtils.child(folderPath, stem .. '.xmp')
    if not LrFileUtils.exists(candidate) then
        return candidate, baseName
    end

    local idx = 2
    while idx <= 999 do
        local numberedDisplay = string.format('%s (%d)', baseName, idx)
        local numberedStem = Preset.sanitizeFileName(numberedDisplay)
        local numberedPath = LrPathUtils.child(folderPath, numberedStem .. '.xmp')
        if not LrFileUtils.exists(numberedPath) then
            return numberedPath, numberedDisplay
        end
        idx = idx + 1
    end

    return candidate, baseName
end

--[[
    Simpan settings LookMatch sebagai Develop Preset `.xmp` di folder "LookMatch".
    Return: ok (boolean), infoTableOrErr (table { path, name, group } | string)
]]
function Preset.save(settingsTable, presetName, workDir)
    local cleanName = trim(presetName)
    if cleanName == '' then
        return false, 'Nama preset tidak boleh kosong.'
    end

    local folderPath = Preset.resolveLookMatchFolder()
    local okDir, dirErr = LrTasks.pcall(LrFileUtils.createAllDirectories, folderPath)
    if not okDir then
        local msg = 'Gagal membuat folder preset LookMatch (' .. tostring(folderPath) .. '): ' .. tostring(dirErr)
        logger:error(msg)
        return false, msg
    end

    local targetPath, finalDisplayName = chooseUniquePresetTarget(folderPath, cleanName)
    local okExport, pathOrErr = Engine.exportPreset({
        settingsTable = settingsTable,
        name = finalDisplayName,
        group = Preset.GROUP_NAME,
        outPath = targetPath,
        workDir = workDir,
        force = false,
    })

    if not okExport then
        return false, pathOrErr
    end

    return true, {
        path = pathOrErr,
        name = finalDisplayName,
        group = Preset.GROUP_NAME,
    }
end

return Preset
