--[[
    Engine.lua
    Bridge antara plugin Lua Lightroom Classic dan binary engine Python LookMatch.
    Menangani resolusi path executable, quoting path Windows yang mengandung spasi,
    eksekusi CLI `analyze` dan `export-preset` lewat LrTasks.execute,
    parsing result.json, filter grup defensif (FR-10), serta validasi error (NFR-05).
]]

local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'

local JSON = dofile(LrPathUtils.child(_PLUGIN.path, 'JSON.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local Engine = {}

-- Kembalikan path executable engine sesuai OS + boolean apakah file ada
function Engine.getExecutablePath()
    local binDir = LrPathUtils.child(_PLUGIN.path, 'bin')
    if WIN_ENV then
        local winDir = LrPathUtils.child(binDir, 'win')
        local primary = LrPathUtils.child(winDir, 'lookmatch.exe')
        if LrFileUtils.exists(primary) == 'file' then
            return primary, true
        end
        local nested = LrPathUtils.child(LrPathUtils.child(winDir, 'lookmatch'), 'lookmatch.exe')
        if LrFileUtils.exists(nested) == 'file' then
            return nested, true
        end
        return primary, false
    else
        local macDir = LrPathUtils.child(binDir, 'mac')
        local primary = LrPathUtils.child(macDir, 'lookmatch')
        if LrFileUtils.exists(primary) == 'file' then
            return primary, true
        end
        return primary, false
    end
end

-- Quote satu argumen secara aman untuk Windows cmd.exe / POSIX shell
local function quoteArg(arg)
    local s = tostring(arg or '')
    if WIN_ENV then
        -- Ganti kutip ganda internal bila ada, dan gandakan trailing backslash sebelum kutip penutup
        s = s:gsub('"', '\\"')
        if s:sub(-1) == '\\' then
            s = s .. '\\'
        end
        return '"' .. s .. '"'
    else
        -- POSIX single-quote escape
        return "'" .. s:gsub("'", "'\\''") .. "'"
    end
end

-- Bungkus perintah penuh agar aman terhadap perilaku stripping kutip cmd.exe /c pada Windows
local function wrapShellCommand(parts, stderrPath)
    local cmd = table.concat(parts, ' ')
    if stderrPath and stderrPath ~= '' then
        cmd = cmd .. ' 2>' .. quoteArg(stderrPath)
    end
    if WIN_ENV then
        return '"' .. cmd .. '"'
    end
    return cmd
end

-- Bangun command string penuh untuk `lookmatch analyze`
function Engine.buildAnalyzeCommand(exePath, refPath, targetPath, baselinePath, optionsPath, outPath, refCachePath, stderrPath)
    local parts = {
        quoteArg(exePath),
        'analyze',
        '--ref', quoteArg(refPath),
        '--target', quoteArg(targetPath),
        '--baseline', quoteArg(baselinePath),
        '--options', quoteArg(optionsPath),
    }

    if refCachePath and refCachePath ~= '' then
        table.insert(parts, '--ref-cache')
        table.insert(parts, quoteArg(refCachePath))
    end

    table.insert(parts, '--out')
    table.insert(parts, quoteArg(outPath))

    return wrapShellCommand(parts, stderrPath)
end

-- Bangun command string penuh untuk `lookmatch export-preset`
function Engine.buildExportPresetCommand(exePath, settingsPath, presetName, groupName, outPath, force, stderrPath)
    local parts = {
        quoteArg(exePath),
        'export-preset',
        '--settings', quoteArg(settingsPath),
        '--name', quoteArg(presetName),
        '--group', quoteArg(groupName or 'LookMatch'),
        '--out', quoteArg(outPath),
    }
    if force then
        table.insert(parts, '--force')
    end
    return wrapShellCommand(parts, stderrPath)
end

function Engine.writeJsonFile(filePath, data)
    local encoded = JSON.encode(data, true)
    local fh, err = io.open(filePath, 'wb')
    if not fh then
        return false, 'Gagal menulis file JSON (' .. tostring(filePath) .. '): ' .. tostring(err)
    end
    fh:write(encoded)
    fh:close()
    return true, nil
end

function Engine.readTextFile(filePath)
    local fh, err = io.open(filePath, 'rb')
    if not fh then
        return nil, err
    end
    local content = fh:read('*a')
    fh:close()
    return content, nil
end

local function trimText(s)
    if type(s) ~= 'string' then
        return ''
    end
    return (s:gsub('^%s+', ''):gsub('%s+$', ''))
end

--[[
    Bersihkan settings dari engine sebelum dikirim ke photo:applyDevelopSettings().
    Jika `enabledGroups` dan `groupKeys` (dari result.meta.group_keys milik engine) tersedia,
    filter ulang secara defensif agar key dari grup yang dimatikan tidak pernah dikirim (FR-10)
    tanpa menduplikasi daftar parameter di sisi Lua.
]]
function Engine.sanitizeSettingsForApply(settings, enabledGroups, groupKeys)
    local clean = {}
    local count = 0
    if type(settings) ~= 'table' then
        return clean, 0
    end

    local blockedKeys = nil
    if type(enabledGroups) == 'table' and type(groupKeys) == 'table' then
        blockedKeys = {}
        for groupName, keyList in pairs(groupKeys) do
            if enabledGroups[groupName] == false and type(keyList) == 'table' then
                for _, keyName in ipairs(keyList) do
                    blockedKeys[keyName] = true
                end
            end
        end
    end

    for k, v in pairs(settings) do
        -- AlreadyApplied hanya untuk file XMP, tidak diperlukan oleh applyDevelopSettings()
        if k ~= 'AlreadyApplied' and (not blockedKeys or not blockedKeys[k]) then
            clean[k] = v
            count = count + 1
        end
    end
    return clean, count
end

--[[
    Menjalankan `lookmatch.exe analyze` untuk satu foto.
    params = {
        refPath       = string,
        targetPath    = string,
        baselineTable = table,
        optionsTable  = table,
        workDir       = string,
        refCachePath  = string|nil,
    }
    Return: ok (boolean), resultTableOrErrorMsg (table|string), exitCode (number)
]]
function Engine.analyze(params)
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = string.format(
            'Executable engine LookMatch tidak ditemukan:\n%s\n\n' ..
            'Pastikan folder bin/win/ sudah terpasang lengkap (dan tidak dikarantina antivirus). ' ..
            'Tidak ada foto yang diubah.',
            tostring(exePath)
        )
        logger:error(msg)
        return false, msg, -1
    end

    local baselinePath = LrPathUtils.child(params.workDir, 'baseline.json')
    local optionsPath = LrPathUtils.child(params.workDir, 'options.json')
    local outPath = LrPathUtils.child(params.workDir, 'result.json')
    local stderrPath = LrPathUtils.child(params.workDir, 'stderr.log')

    -- Hapus result lama jika ada (mis. saat re-run pixel fallback setelah menolak XMP)
    if LrFileUtils.exists(outPath) then
        LrTasks.pcall(LrFileUtils.delete, outPath)
    end
    if LrFileUtils.exists(stderrPath) then
        LrTasks.pcall(LrFileUtils.delete, stderrPath)
    end

    local okBase, errBase = Engine.writeJsonFile(baselinePath, params.baselineTable or {})
    if not okBase then
        logger:error(errBase)
        return false, errBase, -2
    end

    local okOpt, errOpt = Engine.writeJsonFile(optionsPath, params.optionsTable or {})
    if not okOpt then
        logger:error(errOpt)
        return false, errOpt, -2
    end

    local cmd = Engine.buildAnalyzeCommand(
        exePath,
        params.refPath,
        params.targetPath,
        baselinePath,
        optionsPath,
        outPath,
        params.refCachePath,
        stderrPath
    )

    logger:debugf('Menjalankan engine: %s', cmd)
    local exitCode = LrTasks.execute(cmd)
    logger:infof('Engine selesai dengan exit code: %s', tostring(exitCode))

    if exitCode ~= 0 then
        local stderrText = trimText(Engine.readTextFile(stderrPath) or '')
        if #stderrText > 500 then
            stderrText = stderrText:sub(1, 500) .. '...'
        end

        local reason
        if exitCode == 2 then
            reason = 'Input tidak valid (exit code 2).'
        elseif exitCode == 3 then
            reason = 'Analisis warna gagal di engine (exit code 3).'
        else
            reason = 'Engine berhenti dengan error (exit code ' .. tostring(exitCode) .. ').'
        end

        local fullMsg = reason
        if stderrText ~= '' then
            fullMsg = fullMsg .. '\nDetail: ' .. stderrText
        end
        logger:errorf('Engine gagal: %s', fullMsg)
        return false, fullMsg, exitCode or -1
    end

    if LrFileUtils.exists(outPath) ~= 'file' then
        local msg = 'Engine selesai tanpa error, tetapi file result.json tidak ditemukan.'
        logger:error(msg)
        return false, msg, -3
    end

    local rawJson, readErr = Engine.readTextFile(outPath)
    if not rawJson or trimText(rawJson) == '' then
        local msg = 'File result.json kosong atau tidak dapat dibaca: ' .. tostring(readErr)
        logger:error(msg)
        return false, msg, -3
    end

    local decoded, decodeErr = JSON.decode(rawJson)
    if not decoded or type(decoded) ~= 'table' then
        local msg = 'Output result.json dari engine tidak valid: ' .. tostring(decodeErr)
        logger:error(msg)
        return false, msg, -4
    end

    if type(decoded.settings) ~= 'table' then
        local msg = 'Output result.json tidak memiliki objek "settings" yang valid.'
        logger:error(msg)
        return false, msg, -4
    end

    return true, decoded, 0
end

--[[
    Menjalankan `lookmatch.exe export-preset` untuk menulis file Develop Preset `.xmp` tervalidasi.
    params = {
        settingsTable = table,
        name          = string,
        group         = string|nil (default "LookMatch"),
        outPath       = string,
        workDir       = string,
        force         = boolean|nil,
    }
    Return: ok (boolean), outPathOrErrorMsg (string)
]]
function Engine.exportPreset(params)
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = 'Executable engine LookMatch tidak ditemukan saat menyimpan preset.'
        logger:error(msg)
        return false, msg
    end

    local settingsPath = LrPathUtils.child(params.workDir, 'preset_settings.json')
    local stderrPath = LrPathUtils.child(params.workDir, 'preset_stderr.log')

    local okWrite, errWrite = Engine.writeJsonFile(settingsPath, { settings = params.settingsTable or {} })
    if not okWrite then
        logger:error(errWrite)
        return false, errWrite
    end

    local cmd = Engine.buildExportPresetCommand(
        exePath,
        settingsPath,
        params.name,
        params.group or 'LookMatch',
        params.outPath,
        params.force,
        stderrPath
    )

    logger:debugf('Menjalankan export-preset: %s', cmd)
    local exitCode = LrTasks.execute(cmd)
    if exitCode ~= 0 then
        local stderrText = trimText(Engine.readTextFile(stderrPath) or '')
        local msg = 'Gagal menyimpan Develop Preset .xmp (exit code ' .. tostring(exitCode) .. ').'
        if stderrText ~= '' then
            msg = msg .. ' ' .. stderrText
        end
        logger:error(msg)
        return false, msg
    end

    if LrFileUtils.exists(params.outPath) ~= 'file' then
        local msg = 'File preset .xmp tidak ditemukan setelah export-preset selesai.'
        logger:error(msg)
        return false, msg
    end

    logger:infof('Develop Preset .xmp tersimpan di: %s', tostring(params.outPath))
    return true, params.outPath
end

return Engine
