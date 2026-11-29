--[[
    Engine.lua
    Bridge antara plugin Lua Lightroom Classic dan binary engine Python LookMatch (v1.5).
    Menangani resolusi path executable, quoting path Windows yang mengandung spasi,
    eksekusi CLI `analyze` (termasuk `--compare-out` untuk preview US-09),
    `apply-preset` (Idol Look Studio + auto-adaptasi pencahayaan),
    `refine` (mode closed-loop FR-15), `export-preset` (FR-14), salin teks ke clipboard
    (FR-16), parsing result.json, filter grup defensif (FR-10), serta validasi error (NFR-05).
]]

local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrSystemInfo = import 'LrSystemInfo'
local LrTasks = import 'LrTasks'

local JSON = dofile(LrPathUtils.child(_PLUGIN.path, 'JSON.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local Engine = {}
local _macChmodDone = {}

local function detectMacArch()
    local okArch, arch = pcall(LrSystemInfo.architecture)
    if okArch and type(arch) == 'string' then
        local lower = arch:lower()
        if lower:find('arm', 1, true) or lower:find('aarch64', 1, true) then
            return 'arm64'
        end
        if lower:find('x64', 1, true) or lower:find('x86_64', 1, true) or lower:find('intel', 1, true) then
            return 'x86_64'
        end
    end
    return 'arm64'
end

-- Kembalikan path executable engine sesuai OS & arsitektur + boolean apakah file ada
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
        -- 1. Prioritaskan binary spesifik arsitektur jika tersedia (arm64 / x86_64)
        local arch = detectMacArch()
        local archBin = LrPathUtils.child(LrPathUtils.child(macDir, arch), 'lookmatch')
        if LrFileUtils.exists(archBin) == 'file' then
            return archBin, true
        end
        -- 2. Binary universal2 atau single-arch standar di bin/mac/lookmatch
        local primary = LrPathUtils.child(macDir, 'lookmatch')
        if LrFileUtils.exists(primary) == 'file' then
            return primary, true
        end
        -- 3. Fallback arsitektur lain (mis. x86_64 via Rosetta 2 di Apple Silicon)
        local altArch = (arch == 'arm64') and 'x86_64' or 'arm64'
        local altBin = LrPathUtils.child(LrPathUtils.child(macDir, altArch), 'lookmatch')
        if LrFileUtils.exists(altBin) == 'file' then
            return altBin, true
        end
        local nested = LrPathUtils.child(LrPathUtils.child(macDir, 'lookmatch'), 'lookmatch')
        if LrFileUtils.exists(nested) == 'file' then
            return nested, true
        end
        return primary, false
    end
end

-- Pesan error yang jelas bila executable engine tidak ditemukan sesuai OS
local function formatMissingBinaryMessage(exePath, contextLabel)
    local suffix = contextLabel and (' saat ' .. contextLabel) or ''
    if WIN_ENV then
        return string.format(
            'Executable engine LookMatch tidak ditemukan%s:\n%s\n\n' ..
            'Pastikan folder bin/win/ terpasang lengkap dan tidak dikarantina Windows Defender/antivirus. ' ..
            'Tidak ada foto yang diubah.',
            suffix,
            tostring(exePath)
        )
    else
        return string.format(
            'Executable engine LookMatch tidak ditemukan%s:\n%s\n\n' ..
            'Pastikan folder bin/mac/ terpasang lengkap dari paket macOS (arm64/x86_64). ' ..
            'Tidak ada foto yang diubah.',
            suffix,
            tostring(exePath)
        )
    end
end

-- Quote satu argumen secara aman untuk Windows cmd.exe / POSIX shell
local function quoteArg(arg)
    local s = tostring(arg or '')
    if WIN_ENV then
        s = s:gsub('"', '\\"')
        if s:sub(-1) == '\\' then
            s = s .. '\\'
        end
        return '"' .. s .. '"'
    else
        return "'" .. s:gsub("'", "'\\''") .. "'"
    end
end

-- Pada macOS, pastikan bit eksekusi (+x) aktif (sekali per sesi) setelah ekstrak arsip
function Engine.ensureExecutablePermission(exePath)
    if WIN_ENV or not exePath or exePath == '' then
        return true
    end
    if _macChmodDone[exePath] then
        return true
    end
    local rc = LrTasks.execute('chmod +x ' .. quoteArg(exePath))
    if rc == 0 then
        _macChmodDone[exePath] = true
        return true
    end
    logger:warnf('chmod +x gagal (exit %s) pada: %s', tostring(rc), tostring(exePath))
    return false
end

local function appendPlatformFailureHint(msg, exitCode)
    if not WIN_ENV and (exitCode == 126 or exitCode == 137 or exitCode == 255) then
        return msg ..
            '\nPetunjuk macOS Gatekeeper: jalankan di Terminal:\n' ..
            'xattr -dr com.apple.quarantine "' .. tostring(_PLUGIN.path) .. '"'
    end
    return msg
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
function Engine.buildAnalyzeCommand(
    exePath,
    refPath,
    targetPath,
    baselinePath,
    optionsPath,
    outPath,
    refCachePath,
    stderrPath,
    compareOutPath,
    compareHeight
)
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

    if compareOutPath and compareOutPath ~= '' then
        table.insert(parts, '--compare-out')
        table.insert(parts, quoteArg(compareOutPath))
        if compareHeight and tonumber(compareHeight) then
            table.insert(parts, '--compare-height')
            table.insert(parts, tostring(math.floor(tonumber(compareHeight))))
        end
    end

    table.insert(parts, '--out')
    table.insert(parts, quoteArg(outPath))

    return wrapShellCommand(parts, stderrPath)
end

-- Bangun command string penuh untuk `lookmatch apply-preset` (Idol Look Studio v1.5)
function Engine.buildApplyPresetCommand(
    exePath,
    presetId,
    targetPath,
    baselinePath,
    optionsPath,
    outPath,
    stderrPath,
    compareOutPath,
    compareHeight
)
    local parts = {
        quoteArg(exePath),
        'apply-preset',
        '--preset', quoteArg(presetId),
        '--target', quoteArg(targetPath),
        '--baseline', quoteArg(baselinePath),
        '--options', quoteArg(optionsPath),
    }

    if compareOutPath and compareOutPath ~= '' then
        table.insert(parts, '--compare-out')
        table.insert(parts, quoteArg(compareOutPath))
        if compareHeight and tonumber(compareHeight) then
            table.insert(parts, '--compare-height')
            table.insert(parts, tostring(math.floor(tonumber(compareHeight))))
        end
    end

    table.insert(parts, '--out')
    table.insert(parts, quoteArg(outPath))

    return wrapShellCommand(parts, stderrPath)
end

-- Bangun command string penuh untuk `lookmatch refine` (closed-loop FR-15)
function Engine.buildRefineCommand(
    exePath,
    refPath,
    renderedPath,
    currentPath,
    baselinePath,
    optionsPath,
    outPath,
    refCachePath,
    prevSwd,
    stderrPath
)
    local parts = {
        quoteArg(exePath),
        'refine',
        '--ref', quoteArg(refPath),
        '--rendered', quoteArg(renderedPath),
        '--current', quoteArg(currentPath),
        '--baseline', quoteArg(baselinePath),
        '--options', quoteArg(optionsPath),
    }

    if refCachePath and refCachePath ~= '' then
        table.insert(parts, '--ref-cache')
        table.insert(parts, quoteArg(refCachePath))
    end

    if prevSwd ~= nil and tonumber(prevSwd) then
        table.insert(parts, '--prev-swd')
        table.insert(parts, string.format('%.4f', tonumber(prevSwd)))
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

-- Bangun command string penuh untuk `lookmatch version --out <path>`
function Engine.buildVersionCommand(exePath, outPath, stderrPath)
    local parts = {
        quoteArg(exePath),
        'version',
        '--out', quoteArg(outPath),
    }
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

function Engine.writeTextFile(filePath, content)
    local fh, err = io.open(filePath, 'wb')
    if not fh then
        return false, 'Gagal menulis file teks (' .. tostring(filePath) .. '): ' .. tostring(err)
    end
    fh:write(tostring(content or ''))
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
        refPath        = string,
        targetPath     = string,
        baselineTable  = table,
        optionsTable   = table,
        workDir        = string,
        refCachePath   = string|nil,
        compareOutPath = string|nil,
        compareHeight  = number|nil,
    }
    Return: ok (boolean), resultTableOrErrorMsg (table|string), exitCode (number)
]]
function Engine.analyze(params)
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = formatMissingBinaryMessage(exePath)
        logger:error(msg)
        return false, msg, -1
    end
    Engine.ensureExecutablePermission(exePath)

    local baselinePath = LrPathUtils.child(params.workDir, 'baseline.json')
    local optionsPath = LrPathUtils.child(params.workDir, 'options.json')
    local outPath = LrPathUtils.child(params.workDir, 'result.json')
    local stderrPath = LrPathUtils.child(params.workDir, 'stderr.log')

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
        stderrPath,
        params.compareOutPath,
        params.compareHeight
    )

    logger:debugf('Menjalankan engine analyze: %s', cmd)
    local exitCode = LrTasks.execute(cmd)
    logger:infof('Engine analyze selesai dengan exit code: %s', tostring(exitCode))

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
        fullMsg = appendPlatformFailureHint(fullMsg, exitCode)
        logger:errorf('Engine analyze gagal: %s', fullMsg)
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
    Menjalankan `lookmatch.exe apply-preset` untuk menerapkan Preset Idol (Korea x JKT48)
    dengan deteksi pencahayaan target & auto-adaptasi.
    params = {
        presetId       = string,
        targetPath     = string,
        baselineTable  = table,
        optionsTable   = table,
        workDir        = string,
        compareOutPath = string|nil,
        compareHeight  = number|nil,
    }
    Return: ok (boolean), resultTableOrErrorMsg (table|string), exitCode (number)
]]
function Engine.applyPreset(params)
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = formatMissingBinaryMessage(exePath)
        logger:error(msg)
        return false, msg, -1
    end
    Engine.ensureExecutablePermission(exePath)

    local baselinePath = LrPathUtils.child(params.workDir, 'baseline.json')
    local optionsPath = LrPathUtils.child(params.workDir, 'options.json')
    local outPath = LrPathUtils.child(params.workDir, 'preset_result.json')
    local stderrPath = LrPathUtils.child(params.workDir, 'preset_apply_stderr.log')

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

    local cmd = Engine.buildApplyPresetCommand(
        exePath,
        params.presetId,
        params.targetPath,
        baselinePath,
        optionsPath,
        outPath,
        stderrPath,
        params.compareOutPath,
        params.compareHeight
    )

    logger:debugf('Menjalankan engine apply-preset: %s', cmd)
    local exitCode = LrTasks.execute(cmd)
    logger:infof('Engine apply-preset selesai dengan exit code: %s', tostring(exitCode))

    if exitCode ~= 0 then
        local stderrText = trimText(Engine.readTextFile(stderrPath) or '')
        if #stderrText > 500 then
            stderrText = stderrText:sub(1, 500) .. '...'
        end
        local msg = 'Penerapan Preset Idol gagal (exit code ' .. tostring(exitCode) .. ').'
        if stderrText ~= '' then
            msg = msg .. '\nDetail: ' .. stderrText
        end
        msg = appendPlatformFailureHint(msg, exitCode)
        logger:errorf('Engine apply-preset gagal: %s', msg)
        return false, msg, exitCode or -1
    end

    if LrFileUtils.exists(outPath) ~= 'file' then
        local msg = 'Engine selesai tanpa error, tetapi file preset_result.json tidak ditemukan.'
        logger:error(msg)
        return false, msg, -3
    end

    local rawJson, readErr = Engine.readTextFile(outPath)
    if not rawJson or trimText(rawJson) == '' then
        local msg = 'File preset_result.json kosong atau tidak dapat dibaca: ' .. tostring(readErr)
        logger:error(msg)
        return false, msg, -3
    end

    local decoded, decodeErr = JSON.decode(rawJson)
    if not decoded or type(decoded) ~= 'table' or type(decoded.settings) ~= 'table' then
        local msg = 'Output preset_result.json tidak valid: ' .. tostring(decodeErr)
        logger:error(msg)
        return false, msg, -4
    end

    return true, decoded, 0
end

--[[
    Menjalankan `lookmatch.exe refine` (mode closed-loop FR-15) setelah apply + export ulang preview.
    params = {
        refPath         = string,
        renderedPath    = string,
        currentSettings = table,
        baselineTable   = table,
        optionsTable    = table,
        workDir         = string,
        refCachePath    = string|nil,
        prevSwd         = number|nil,
    }
    Return: ok (boolean), resultTableOrErrorMsg (table|string), exitCode (number)
]]
function Engine.refine(params)
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = formatMissingBinaryMessage(exePath, 'closed-loop refine')
        logger:error(msg)
        return false, msg, -1
    end
    Engine.ensureExecutablePermission(exePath)

    local currentPath = LrPathUtils.child(params.workDir, 'current.json')
    local baselinePath = LrPathUtils.child(params.workDir, 'baseline.json')
    local optionsPath = LrPathUtils.child(params.workDir, 'options.json')
    local outPath = LrPathUtils.child(params.workDir, 'refine_result.json')
    local stderrPath = LrPathUtils.child(params.workDir, 'refine_stderr.log')

    if LrFileUtils.exists(outPath) then
        LrTasks.pcall(LrFileUtils.delete, outPath)
    end
    if LrFileUtils.exists(stderrPath) then
        LrTasks.pcall(LrFileUtils.delete, stderrPath)
    end

    local okCur, errCur = Engine.writeJsonFile(currentPath, { settings = params.currentSettings or {} })
    if not okCur then
        logger:error(errCur)
        return false, errCur, -2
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

    local cmd = Engine.buildRefineCommand(
        exePath,
        params.refPath,
        params.renderedPath,
        currentPath,
        baselinePath,
        optionsPath,
        outPath,
        params.refCachePath,
        params.prevSwd,
        stderrPath
    )

    logger:debugf('Menjalankan engine refine: %s', cmd)
    local exitCode = LrTasks.execute(cmd)
    logger:infof('Engine refine selesai dengan exit code: %s', tostring(exitCode))

    if exitCode ~= 0 then
        local stderrText = trimText(Engine.readTextFile(stderrPath) or '')
        local msg = 'Closed-loop refine gagal (exit code ' .. tostring(exitCode) .. ').'
        if stderrText ~= '' then
            msg = msg .. ' ' .. stderrText:sub(1, 300)
        end
        logger:warn(msg)
        return false, msg, exitCode or -1
    end

    local rawJson, readErr = Engine.readTextFile(outPath)
    if not rawJson or trimText(rawJson) == '' then
        return false, 'File refine_result.json kosong: ' .. tostring(readErr), -3
    end

    local decoded, decodeErr = JSON.decode(rawJson)
    if not decoded or type(decoded) ~= 'table' or type(decoded.settings) ~= 'table' or type(decoded.refine) ~= 'table' then
        return false, 'Output refine_result.json tidak valid: ' .. tostring(decodeErr), -4
    end

    return true, decoded, 0
end

--[[
    Menjalankan `lookmatch.exe export-preset` untuk menulis file Develop Preset `.xmp` tervalidasi.
]]
function Engine.exportPreset(params)
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = formatMissingBinaryMessage(exePath, 'menyimpan preset')
        logger:error(msg)
        return false, msg
    end
    Engine.ensureExecutablePermission(exePath)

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

--[[
    Salin teks laporan ke clipboard OS (FR-16). Harus dipanggil di dalam LrTasks.startAsyncTask.
    Menggunakan `clip` (Windows) atau `pbcopy` (macOS) lewat file temp agar aman dari karakter khusus.
]]
function Engine.copyTextToClipboard(text)
    local tempRoot = LrPathUtils.getStandardFilePath('temp')
    local clipPath = LrPathUtils.child(tempRoot, 'LookMatch_Report_Clip.txt')
    local okWrite, errWrite = Engine.writeTextFile(clipPath, text)
    if not okWrite then
        logger:warnf('Gagal menulis file clipboard temp: %s', tostring(errWrite))
        return false
    end

    local cmd
    if WIN_ENV then
        cmd = '"cmd.exe /c chcp 65001 >nul && clip < ' .. quoteArg(clipPath) .. '"'
    else
        cmd = 'pbcopy < ' .. quoteArg(clipPath)
    end

    local exitCode = LrTasks.execute(cmd)
    LrTasks.pcall(LrFileUtils.delete, clipPath)
    return exitCode == 0
end

--[[
    Uji kesehatan engine untuk Plug-in Manager (`PluginInfoProvider.lua`).
    Harus dipanggil di dalam LrTasks.startAsyncTask.
    Return: ok (boolean), versionInfoTableOrErrorMsg (table|string)
]]
function Engine.testEngine()
    local exePath, exists = Engine.getExecutablePath()
    if not exists then
        local msg = formatMissingBinaryMessage(exePath, 'uji engine')
        logger:error(msg)
        return false, msg
    end

    Engine.ensureExecutablePermission(exePath)

    local tempRoot = LrPathUtils.getStandardFilePath('temp')
    local stamp = tostring(os.time()) .. '_' .. tostring(math.random(1000, 9999))
    local outPath = LrPathUtils.child(tempRoot, 'LookMatch_Health_' .. stamp .. '.json')
    local stderrPath = LrPathUtils.child(tempRoot, 'LookMatch_Health_' .. stamp .. '.err')

    local cmd = Engine.buildVersionCommand(exePath, outPath, stderrPath)
    logger:infof('Menjalankan uji engine: %s', cmd)
    local exitCode = LrTasks.execute(cmd)

    local rawJson = nil
    local stderrText = ''
    if LrFileUtils.exists(outPath) == 'file' then
        rawJson = Engine.readTextFile(outPath)
        LrTasks.pcall(LrFileUtils.delete, outPath)
    end
    if LrFileUtils.exists(stderrPath) == 'file' then
        stderrText = trimText(Engine.readTextFile(stderrPath) or '')
        LrTasks.pcall(LrFileUtils.delete, stderrPath)
    end

    if exitCode ~= 0 then
        local msg = 'Exit code ' .. tostring(exitCode) .. '.'
        if stderrText ~= '' then
            msg = msg .. ' ' .. stderrText:sub(1, 200)
        end
        msg = appendPlatformFailureHint(msg, exitCode)
        logger:errorf('Tes engine gagal: %s', msg)
        return false, msg
    end

    if not rawJson or trimText(rawJson) == '' then
        local msg = 'Engine merespons, tetapi output versi kosong.'
        logger:error(msg)
        return false, msg
    end

    local decoded, decodeErr = JSON.decode(rawJson)
    if not decoded or type(decoded) ~= 'table' or not decoded.version then
        local msg = 'Output JSON versi tidak valid: ' .. tostring(decodeErr)
        logger:error(msg)
        return false, msg
    end

    logger:infof('Tes engine berhasil: v%s (%s %s)', tostring(decoded.version), tostring(decoded.platform or ''), tostring(decoded.machine or ''))
    return true, decoded
end

return Engine
