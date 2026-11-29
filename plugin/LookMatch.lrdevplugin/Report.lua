--[[
    Report.lua
    Dialog laporan slider yang berubah, confidence, warnings, & metrik closed-loop (FR-16 / US-11).
    Mendukung salin 1-klik ke clipboard OS serta seleksi teks manual (Ctrl+A / Ctrl+C).
]]

local LrBinding = import 'LrBinding'
local LrColor = import 'LrColor'
local LrDialogs = import 'LrDialogs'
local LrFunctionContext = import 'LrFunctionContext'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'
local LrView = import 'LrView'

local Engine = dofile(LrPathUtils.child(_PLUGIN.path, 'Engine.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local Report = {}

local IGNORED_REPORT_KEYS = {
    AlreadyApplied = true,
    EnableToneCurve = true,
    EnableColorAdjustments = true,
    EnableSplitToning = true,
    EnableEffects = true,
    EnableCalibration = true,
    ToneCurveName2012 = true,
    WhiteBalance = true,
}

local PANEL_SECTIONS = {
    {
        title = 'Basic - Tone',
        keys = {
            'Exposure2012', 'Contrast2012', 'Highlights2012',
            'Shadows2012', 'Whites2012', 'Blacks2012',
        },
    },
    {
        title = 'Basic - Presence (v2+)',
        keys = {
            'Texture', 'Clarity2012', 'Dehaze',
            'Vibrance', 'Saturation',
        },
    },
    {
        title = 'Basic - White Balance',
        keys = {
            'Temperature', 'Tint',
            'IncrementalTemperature', 'IncrementalTint',
        },
    },
    {
        title = 'Tone Curve',
        keys = {
            'ToneCurvePV2012',
            'ToneCurvePV2012Red', 'ToneCurvePV2012Green', 'ToneCurvePV2012Blue',
            'ParametricShadows', 'ParametricDarks', 'ParametricLights', 'ParametricHighlights',
        },
    },
    {
        title = 'Color Grading',
        keys = {
            'SplitToningShadowHue', 'SplitToningShadowSaturation', 'ColorGradeShadowLum',
            'ColorGradeMidtoneHue', 'ColorGradeMidtoneSat', 'ColorGradeMidtoneLum',
            'SplitToningHighlightHue', 'SplitToningHighlightSaturation', 'ColorGradeHighlightLum',
            'ColorGradeGlobalHue', 'ColorGradeGlobalSat', 'ColorGradeGlobalLum',
            'ColorGradeBlending', 'SplitToningBalance',
        },
    },
    {
        title = 'HSL / Color Mixer',
        keys = {
            'HueAdjustmentRed', 'SaturationAdjustmentRed', 'LuminanceAdjustmentRed',
            'HueAdjustmentOrange', 'SaturationAdjustmentOrange', 'LuminanceAdjustmentOrange',
            'HueAdjustmentYellow', 'SaturationAdjustmentYellow', 'LuminanceAdjustmentYellow',
            'HueAdjustmentGreen', 'SaturationAdjustmentGreen', 'LuminanceAdjustmentGreen',
            'HueAdjustmentAqua', 'SaturationAdjustmentAqua', 'LuminanceAdjustmentAqua',
            'HueAdjustmentBlue', 'SaturationAdjustmentBlue', 'LuminanceAdjustmentBlue',
            'HueAdjustmentPurple', 'SaturationAdjustmentPurple', 'LuminanceAdjustmentPurple',
            'HueAdjustmentMagenta', 'SaturationAdjustmentMagenta', 'LuminanceAdjustmentMagenta',
        },
    },
    {
        title = 'Calibration (v2+)',
        keys = {
            'ShadowTint',
            'RedHue', 'RedSaturation',
            'GreenHue', 'GreenSaturation',
            'BlueHue', 'BlueSaturation',
        },
    },
    {
        title = 'Effects',
        keys = {
            'PostCropVignetteAmount', 'PostCropVignetteMidpoint', 'PostCropVignetteFeather',
            'GrainAmount', 'GrainSize', 'GrainFrequency',
        },
    },
}

local function curvesEqual(a, b)
    if type(a) ~= 'table' or type(b) ~= 'table' then
        return false
    end
    if #a ~= #b then
        return false
    end
    for i = 1, #a do
        if tonumber(a[i]) ~= tonumber(b[i]) then
            return false
        end
    end
    return true
end

local function formatCurve(curve)
    if type(curve) ~= 'table' or #curve < 4 then
        return '(0,0) (255,255)'
    end
    local pts = {}
    for i = 1, #curve - 1, 2 do
        table.insert(pts, string.format('(%d,%d)', math.floor(tonumber(curve[i]) or 0), math.floor(tonumber(curve[i + 1]) or 0)))
    end
    return table.concat(pts, ' ')
end

local function formatNumberValue(key, val)
    local n = tonumber(val)
    if not n then
        return tostring(val)
    end
    if key == 'Exposure2012' then
        return string.format('%+.2f EV', n)
    elseif key == 'Temperature' then
        return string.format('%d K', math.floor(n + 0.5))
    elseif (key:find('^SplitToning') or key:find('^ColorGrade')) and key:find('Hue$', 1, false) then
        return string.format('%d deg', math.floor(n + 0.5))
    elseif (key:find('^SplitToning') or key:find('^ColorGrade')) and (key:find('Saturation$', 1, false) or key:find('Sat$', 1, false)) or key == 'ColorGradeBlending' then
        return string.format('%d', math.floor(n + 0.5))
    else
        return string.format('%+d', math.floor(n >= 0 and (n + 0.5) or (n - 0.5)))
    end
end

local function isValueChanged(key, appliedVal, baseVal)
    if appliedVal == nil then
        return false
    end
    if type(appliedVal) == 'table' then
        local defaultCurve = { 0, 0, 255, 255 }
        local effectiveBase = (type(baseVal) == 'table' and #baseVal >= 4) and baseVal or defaultCurve
        return not curvesEqual(appliedVal, effectiveBase)
    end
    if type(appliedVal) == 'number' then
        local defaultNum = 0
        if key == 'Temperature' then
            defaultNum = 5500
        elseif key == 'ColorGradeBlending' or key == 'PostCropVignetteMidpoint' or key == 'PostCropVignetteFeather' or key == 'GrainFrequency' then
            defaultNum = 50
        elseif key == 'GrainSize' then
            defaultNum = 25
        end
        local bNum = tonumber(baseVal)
        if bNum == nil then
            bNum = defaultNum
        end
        local eps = (key == 'Exposure2012') and 0.005 or 0.5
        return math.abs(appliedVal - bNum) >= eps
    end
    return appliedVal ~= baseVal
end

local function formatChangedLine(key, appliedVal, baseVal)
    if type(appliedVal) == 'table' then
        return string.format('  %-30s : %s', key, formatCurve(appliedVal))
    end
    if type(appliedVal) == 'number' then
        local bNum = tonumber(baseVal)
        if bNum ~= nil and math.abs(bNum) > 0.001 then
            local delta = appliedVal - bNum
            if key == 'Exposure2012' then
                return string.format('  %-30s : %+.2f -> %+.2f EV (%+.2f)', key, bNum, appliedVal, delta)
            elseif key == 'Temperature' then
                return string.format('  %-30s : %d K -> %d K (%+d K)', key, math.floor(bNum + 0.5), math.floor(appliedVal + 0.5), math.floor(delta + 0.5))
            else
                return string.format('  %-30s : %s -> %s', key, formatNumberValue(key, bNum), formatNumberValue(key, appliedVal))
            end
        end
        return string.format('  %-30s : %s', key, formatNumberValue(key, appliedVal))
    end
    return string.format('  %-30s : %s', key, tostring(appliedVal))
end

--[[
    Susun teks laporan lengkap (FR-16) dan hitung jumlah slider yang berubah.
    Return: reportText (string), changedCount (number)
]]
function Report.buildReportText(info)
    local data = info or {}
    local applied = data.appliedSettings or {}
    local base = data.baselineSettings or {}

    local lines = {}
    table.insert(lines, '=== LAPORAN LOOKMATCH v1.5 ===')
    table.insert(lines, string.format('Foto target   : %s', tostring(data.photoName or '-')))
    if data.source == 'preset' then
        table.insert(lines, string.format('Preset Idol   : %s', tostring(data.refName or '-')))
    else
        table.insert(lines, string.format('Referensi     : %s', tostring(data.refName or '-')))
    end

    local srcLabel = 'Analisis Piksel + Optimizer'
    if data.source == 'preset' then
        srcLabel = 'Idol Look Studio (Preset Adaptif Korea x JKT48)'
    elseif data.source == 'xmp' then
        srcLabel = 'Metadata XMP Asli'
    elseif data.optimizerEnabled == false then
        srcLabel = 'Analisis Piksel (v1 cepat)'
    end
    table.insert(lines, string.format('Sumber        : %s', srcLabel))
    table.insert(lines, string.format('Kekuatan      : %d%%', math.floor((tonumber(data.strength) or 80) + 0.5)))

    local conf = tonumber(data.confidence)
    if conf then
        table.insert(lines, string.format('Confidence    : %d%% (%.2f)', math.floor(conf * 100 + 0.5), conf))
    end

    if data.skinProtectApplied ~= nil then
        local skinPct = (tonumber(data.skinFraction) or 0) * 100.0
        local skinState = data.skinProtectApplied and 'Aktif' or 'Nonaktif'
        local guardTag = data.idolSkinGuard and ' [Idol Skin Guard]' or ''
        table.insert(lines, string.format('Lindungi Kulit: %s%s (terdeteksi %.1f%% piksel kulit)', skinState, guardTag, skinPct))
    end

    if type(data.modifiers) == 'table' then
        local m = data.modifiers
        local activeMods = {}
        if m.dreamy_glow and m.dreamy_glow ~= 'off' then
            table.insert(activeMods, 'Dreamy Glow=' .. tostring(m.dreamy_glow))
        end
        if m.porcelain_skin and m.porcelain_skin ~= 'off' then
            table.insert(activeMods, 'Porcelain Skin=' .. tostring(m.porcelain_skin))
        end
        if m.led_rescue and m.led_rescue ~= 'off' then
            local trig = m.led_rescue_triggered and 'aktif' or 'siaga'
            table.insert(activeMods, string.format('LED Rescue=%s (%s)', tostring(m.led_rescue), trig))
        end
        if m.matte_fade and m.matte_fade ~= 'off' then
            table.insert(activeMods, 'Matte Fade=' .. tostring(m.matte_fade))
        end
        if #activeMods > 0 then
            table.insert(lines, 'Efek Cepat    : ' .. table.concat(activeMods, ', '))
        end
    end

    if type(data.scene) == 'table' then
        local sc = data.scene
        local flags = {}
        if sc.is_low_light then table.insert(flags, 'Low-Light') end
        if sc.has_highlight_clip then table.insert(flags, 'Highlight Tinggi') end
        if sc.led_cast_type and sc.led_cast_type ~= 'neutral' then
            table.insert(flags, 'Cast=' .. tostring(sc.led_cast_type))
        else
            table.insert(flags, 'Cast=Netral')
        end
        table.insert(lines, string.format(
            'Deteksi Scene : median L*=%.1f, p98=%.1f, shadow=%.0f%% (%s)',
            tonumber(sc.median_l) or 0,
            tonumber(sc.p98_l) or 0,
            (tonumber(sc.shadow_ratio) or 0) * 100.0,
            table.concat(flags, ', ')
        ))
        if type(sc.adaptations) == 'table' and #sc.adaptations > 0 then
            for _, note in ipairs(sc.adaptations) do
                table.insert(lines, '  -> ' .. tostring(note))
            end
        end
    end

    if type(data.closedLoop) == 'table' then
        local cl = data.closedLoop
        if cl.enabled then
            local clLine = string.format('Closed-Loop   : %d iterasi diterapkan', tonumber(cl.iterations) or 0)
            if cl.initialSwd and cl.finalSwd then
                local drop = 0
                if cl.initialSwd > 0.0001 then
                    drop = ((cl.initialSwd - cl.finalSwd) / cl.initialSwd) * 100.0
                end
                clLine = clLine .. string.format(' (SWD render %.2f -> %.2f, %+.1f%%)', cl.initialSwd, cl.finalSwd, drop)
            end
            if cl.reason and cl.reason ~= '' then
                clLine = clLine .. ' - ' .. tostring(cl.reason)
            end
            table.insert(lines, clLine)
        else
            table.insert(lines, 'Closed-Loop   : Nonaktif')
        end
    end

    if data.elapsedSeconds then
        table.insert(lines, string.format('Durasi        : %.2f detik', tonumber(data.elapsedSeconds) or 0))
    end

    if data.batchSummary and data.batchSummary ~= '' then
        table.insert(lines, string.format('Ringkasan     : %s', tostring(data.batchSummary)))
    end

    if type(data.presetSavedInfo) == 'table' then
        table.insert(lines, string.format('Preset (.xmp) : "%s" (folder %s)', tostring(data.presetSavedInfo.name), tostring(data.presetSavedInfo.group)))
    elseif data.presetError and data.presetError ~= '' then
        table.insert(lines, string.format('Preset Error  : %s', tostring(data.presetError)))
    end

    -- Peringatan (warnings)
    table.insert(lines, '')
    local warns = (type(data.warnings) == 'table') and data.warnings or {}
    if #warns > 0 then
        table.insert(lines, string.format('Peringatan (%d):', #warns))
        for _, w in ipairs(warns) do
            table.insert(lines, '  ! ' .. tostring(w))
        end
    else
        table.insert(lines, 'Peringatan: Tidak ada.')
    end

    -- Daftar slider yang berubah (dikelompokkan per panel Lightroom)
    table.insert(lines, '')
    local changedCount = 0
    local visited = {}
    local sectionBlocks = {}

    for _, sec in ipairs(PANEL_SECTIONS) do
        local secLines = {}
        for _, key in ipairs(sec.keys) do
            visited[key] = true
            if not IGNORED_REPORT_KEYS[key] and isValueChanged(key, applied[key], base[key]) then
                table.insert(secLines, formatChangedLine(key, applied[key], base[key]))
                changedCount = changedCount + 1
            end
        end
        if #secLines > 0 then
            table.insert(sectionBlocks, '[' .. sec.title .. ']')
            for _, ln in ipairs(secLines) do
                table.insert(sectionBlocks, ln)
            end
        end
    end

    -- Tangkap key tambahan lain jika ada
    local extraKeys = {}
    for k, _ in pairs(applied) do
        if not visited[k] and not IGNORED_REPORT_KEYS[k] and isValueChanged(k, applied[k], base[k]) then
            table.insert(extraKeys, k)
        end
    end
    table.sort(extraKeys)
    if #extraKeys > 0 then
        table.insert(sectionBlocks, '[Lainnya]')
        for _, k in ipairs(extraKeys) do
            table.insert(sectionBlocks, formatChangedLine(k, applied[k], base[k]))
            changedCount = changedCount + 1
        end
    end

    table.insert(lines, string.format('Slider yang Berubah (%d):', changedCount))
    if #sectionBlocks == 0 then
        table.insert(lines, '  (Tidak ada slider yang berubah dari baseline.)')
    else
        for _, ln in ipairs(sectionBlocks) do
            table.insert(lines, ln)
        end
    end

    return table.concat(lines, '\n'), changedCount
end

--[[
    Tampilkan dialog laporan interaktif (FR-16) dengan tombol "Salin Laporan ke Clipboard"
    serta kotak teks multi-baris yang dapat diseleksi.
]]
function Report.showDialog(reportInfo)
    local info = reportInfo or {}
    local reportText, changedCount = Report.buildReportText(info)
    local warns = (type(info.warnings) == 'table') and info.warnings or {}

    LrFunctionContext.callWithContext('LookMatchReportDialog', function(context)
        local props = LrBinding.makePropertyTable(context)
        props.reportText = reportText
        props.copyStatus = 'Klik "Salin ke Clipboard" atau tekan Ctrl+A lalu Ctrl+C pada teks di atas.'
        props.copyBusy = false

        local conf = tonumber(info.confidence)
        local confLabel = conf and string.format('Confidence: %d%% (%.2f)', math.floor(conf * 100 + 0.5), conf) or 'Confidence: -'
        local warnBadge = (#warns > 0)
            and string.format('⚠ %d peringatan', #warns)
            or '✓ Tanpa peringatan'
        local clText = ''
        if type(info.closedLoop) == 'table' and info.closedLoop.enabled then
            clText = string.format('  •  Closed-Loop: %d iterasi', tonumber(info.closedLoop.iterations) or 0)
        end

        local f = LrView.osFactory()
        local bind = LrView.bind

        local headerChildren = {
            f:row {
                spacing = 12,
                f:static_text {
                    title = confLabel,
                    font = '<system/bold>',
                },
                f:static_text {
                    title = string.format('•  %d slider berubah%s  •  %s', changedCount, clText, warnBadge),
                    font = '<system/small>',
                    text_color = (#warns > 0) and LrColor(0.85, 0.55, 0.15) or LrColor(0.45, 0.72, 0.45),
                    fill_horizontal = 1,
                },
            },
        }

        if #warns > 0 then
            local warnLines = {}
            for _, w in ipairs(warns) do
                table.insert(warnLines, '• ' .. tostring(w))
            end
            table.insert(headerChildren, f:group_box {
                title = 'Peringatan Analisis',
                fill_horizontal = 1,
                f:static_text {
                    title = table.concat(warnLines, '\n'),
                    font = '<system/small>',
                    text_color = LrColor(0.88, 0.62, 0.20),
                    width_in_chars = 66,
                    height_in_lines = math.min(4, #warns),
                },
            })
        end

        local contents = f:column {
            bind_to_object = props,
            spacing = f:control_spacing(),
            width = 560,

            f:column(headerChildren),

            f:group_box {
                title = 'Daftar Slider + Rincian (Dapat Disalin)',
                fill_horizontal = 1,
                spacing = 6,

                f:edit_field {
                    value = bind('reportText'),
                    width_in_chars = 66,
                    height_in_lines = 18,
                    fill_horizontal = 1,
                    font = '<system/small>',
                },

                f:row {
                    spacing = f:control_spacing(),
                    f:push_button {
                        title = 'Salin ke Clipboard',
                        enabled = LrBinding.negativeOfKey('copyBusy'),
                        action = function()
                            if props.copyBusy then return end
                            props.copyBusy = true
                            props.copyStatus = 'Menyalin laporan ke clipboard...'
                            local textToCopy = props.reportText or reportText
                            LrTasks.startAsyncTask(function()
                                local okCopy = Engine.copyTextToClipboard(textToCopy)
                                if okCopy then
                                    props.copyStatus = '✓ Laporan berhasil disalin ke clipboard!'
                                else
                                    props.copyStatus = 'Gagal akses clipboard otomatis — tekan Ctrl+A lalu Ctrl+C pada kotak di atas.'
                                    logger:warn('Engine.copyTextToClipboard gagal.')
                                end
                                props.copyBusy = false
                            end)
                        end,
                    },
                    f:static_text {
                        title = bind('copyStatus'),
                        font = '<system/small>',
                        text_color = LrColor(0.55, 0.55, 0.55),
                        fill_horizontal = 1,
                    },
                },
            },

            f:static_text {
                title = 'Tip: Tekan Ctrl+Z di Lightroom Classic untuk membatalkan penerapan LookMatch.',
                font = '<system/small>',
                text_color = LrColor(0.55, 0.55, 0.55),
            },
        }

        LrDialogs.presentModalDialog {
            title = 'Laporan LookMatch v1.5 — ' .. tostring(info.photoName or 'Hasil'),
            contents = contents,
            actionVerb = 'Tutup',
            cancelVerb = '< exclude >',
        }
    end)
end

return Report
