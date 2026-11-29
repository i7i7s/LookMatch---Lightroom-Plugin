--[[
    Dialog.lua
    Dialog utama LookMatch v0.5 (P1 — ringkas dengan Tab Utama & Lanjutan):
    - Tab Utama (sesuai wireframe PRD §6):
      * Path foto referensi + tombol Browse (filter jpg/jpeg/png/webp)
      * Opsi referensi dari katalog: "Pakai foto terpilih pertama sebagai referensi" (US-10)
      * Thumbnail preview referensi kompak (f:picture)
      * Slider Kekuatan 0-100% (default 80%)
      * 5 Grup slider (FR-10): Tone & Kontras, White Balance, Color Grading, HSL, Grain/Vignette
      * Checkbox Lindungi warna kulit (FR-11, default ON mode otomatis > 3%)
      * Checkbox Simpan juga sebagai Preset + nama preset (FR-14)
    - Tab Lanjutan (tersembunyi rapi tanpa menambah tinggi dialog):
      * Mode Perlindungan Kulit (Otomatis > 3% / Selalu aktif / Nonaktif)
      * Perilaku Metadata XMP Referensi (Tanya jika ada / Selalu analisis piksel)
      * Informasi folder penyimpanan Develop Preset "LookMatch"
    - Persistensi seluruh preferensi top-level di LrPrefs.
]]

local LrBinding = import 'LrBinding'
local LrColor = import 'LrColor'
local LrDialogs = import 'LrDialogs'
local LrFileUtils = import 'LrFileUtils'
local LrFunctionContext = import 'LrFunctionContext'
local LrPathUtils = import 'LrPathUtils'
local LrPrefs = import 'LrPrefs'
local LrView = import 'LrView'

local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local Dialog = {}

local SUPPORTED_EXTENSIONS = {
    jpg = true,
    jpeg = true,
    png = true,
    webp = true,
}

local PREVIEWABLE_EXTENSIONS = {
    jpg = true,
    jpeg = true,
    png = true,
}

local function trim(s)
    if type(s) ~= 'string' then
        return ''
    end
    return (s:gsub('^%s+', ''):gsub('%s+$', ''))
end

local function clampStrength(val)
    local n = tonumber(val)
    if not n then
        return 80
    end
    n = math.floor(n + 0.5)
    if n < 0 then n = 0 end
    if n > 100 then n = 100 end
    return n
end

local function prefBool(val, defaultVal)
    if val == nil then
        return defaultVal
    end
    return val == true
end

local function defaultPresetNameFromSource(useCatalogRef, firstPhotoName, refPath)
    local rawName = ''
    if useCatalogRef then
        rawName = firstPhotoName or ''
    else
        rawName = LrPathUtils.leafName(refPath or '') or ''
    end
    local stem = LrPathUtils.removeExtension(rawName) or rawName
    stem = trim(stem)
    if stem == '' then
        return 'LookMatch Look'
    end
    return 'LookMatch - ' .. stem
end

local function inspectReferencePath(rawPath, placeholderPath)
    local path = trim(rawPath)
    if path == '' then
        return {
            valid = false,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'Belum ada foto referensi dipilih.\nKlik "Browse..." untuk memilih JPEG, PNG, atau WebP.',
            metaText = '',
        }
    end

    if LrFileUtils.exists(path) ~= 'file' then
        return {
            valid = false,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'File referensi tidak ditemukan di disk.\nSilakan pilih ulang lewat tombol "Browse...".',
            metaText = '',
        }
    end

    local ext = string.lower(LrPathUtils.extension(path) or '')
    if not SUPPORTED_EXTENSIONS[ext] then
        return {
            valid = false,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'Format file tidak didukung (.' .. ext .. ').\nGunakan JPEG, PNG, atau WebP.',
            metaText = '',
        }
    end

    local fileName = LrPathUtils.leafName(path) or path
    local sizeText = ''
    local okAttr, attrs = pcall(LrFileUtils.fileAttributes, path)
    if okAttr and type(attrs) == 'table' and attrs.fileSize then
        local kb = attrs.fileSize / 1024.0
        if kb >= 1024.0 then
            sizeText = string.format(' (%.1f MB)', kb / 1024.0)
        else
            sizeText = string.format(' (%.0f KB)', kb)
        end
    end

    if PREVIEWABLE_EXTENSIONS[ext] then
        return {
            valid = true,
            hasPreview = true,
            previewPath = path,
            placeholderText = '',
            metaText = fileName .. sizeText,
        }
    else
        return {
            valid = true,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'File WebP dipilih: ' .. fileName .. '\nPreview tidak tampil di dialog,\ntetapi analisis warna berjalan normal.',
            metaText = fileName .. sizeText,
        }
    end
end

--[[
    Menampilkan dialog modal LookMatch v0.5.
    contextInfo = {
        photoCount        = number,
        skippedVideoCount = number,
        firstPhotoName    = string|nil,
        canUseCatalogRef  = boolean,
    }
    Return:
      nil jika user klik Batal
      table {
        refPath          = string,
        useCatalogRef    = boolean,
        strength         = number (0..100),
        groups           = { tone, wb, color_grading, hsl, effects },
        skinProtectMode  = 'auto'|'on'|'off',
        xmpBehavior      = 'ask'|'pixel',
        savePreset       = boolean,
        presetName       = string,
      }
]]
function Dialog.show(contextInfo)
    local info = contextInfo or {}
    local photoCount = info.photoCount or 0
    local skippedVideoCount = info.skippedVideoCount or 0
    local firstPhotoName = info.firstPhotoName or ''
    local canUseCatalogRef = (info.canUseCatalogRef == true) and (photoCount >= 2)

    local prefs = LrPrefs.prefsForPlugin()
    local placeholderPath = LrPathUtils.child(_PLUGIN.path, 'placeholder.png')
    local result = nil

    LrFunctionContext.callWithContext('LookMatchDialog', function(context)
        local props = LrBinding.makePropertyTable(context)

        -- Muat preferensi tersimpan (top-level keys di LrPrefs)
        local savedPath = trim(prefs.lastRefPath or '')
        if savedPath ~= '' and LrFileUtils.exists(savedPath) ~= 'file' then
            savedPath = ''
        end

        props.activeTab = 'main'
        props.refPath = savedPath
        props.useCatalogRef = false
        props.canUseCatalogRef = canUseCatalogRef
        props.strength = clampStrength(prefs.strength)

        -- 5 grup slider (FR-10; Grain/Vignette default OFF sesuai wireframe PRD §6)
        props.groupTone = prefBool(prefs.groupTone, true)
        props.groupWb = prefBool(prefs.groupWb, true)
        props.groupColorGrading = prefBool(prefs.groupColorGrading, true)
        props.groupHsl = prefBool(prefs.groupHsl, true)
        props.groupEffects = prefBool(prefs.groupEffects, false)

        -- Lindungi kulit (FR-11; default ON dengan mode 'auto' > 3%)
        local savedSkinMode = prefs.skinProtectMode
        if savedSkinMode ~= 'auto' and savedSkinMode ~= 'on' and savedSkinMode ~= 'off' then
            savedSkinMode = 'auto'
        end
        props.skinProtectMode = savedSkinMode
        props.skinProtectChecked = (savedSkinMode ~= 'off')

        -- XMP behavior (Lanjutan)
        local savedXmp = prefs.xmpBehavior
        if savedXmp ~= 'ask' and savedXmp ~= 'pixel' then
            savedXmp = 'ask'
        end
        props.xmpBehavior = savedXmp

        -- Simpan sebagai Preset (FR-14)
        props.savePreset = false
        props.presetName = trim(prefs.lastPresetName or '')
        if props.presetName == '' and savedPath ~= '' then
            props.presetName = defaultPresetNameFromSource(false, firstPhotoName, savedPath)
        end

        local refDiskValid = false
        local syncingSkin = false

        local function updateTargetSummary()
            local effectiveTargets = props.useCatalogRef and math.max(0, photoCount - 1) or photoCount
            local summary = string.format('Diterapkan ke: %d foto terpilih', effectiveTargets)
            if props.useCatalogRef and firstPhotoName ~= '' then
                summary = summary .. string.format(' (referensi katalog: %s)', firstPhotoName)
            end
            if skippedVideoCount > 0 then
                summary = summary .. string.format(' • %d video dilewati', skippedVideoCount)
            end
            props.targetSummary = summary
        end

        local function recomputeCanApply()
            local refOk = props.useCatalogRef or refDiskValid
            local anyGroup = props.groupTone or props.groupWb or props.groupColorGrading or props.groupHsl or props.groupEffects
            local presetOk = (not props.savePreset) or (trim(props.presetName) ~= '')

            props.canApply = refOk and anyGroup and presetOk

            if not refOk then
                props.validationHint = 'Pilih file referensi (atau centang referensi dari katalog) untuk memulai.'
            elseif not anyGroup then
                props.validationHint = 'Pilih minimal 1 grup slider pada bagian "Tiru".'
            elseif not presetOk then
                props.validationHint = 'Masukkan nama Develop Preset terlebih dahulu.'
            else
                props.validationHint = 'Hasil berupa slider standar Lightroom (1x Ctrl+Z untuk membatalkan).'
            end
        end

        local function refreshRefState(pathValue)
            if props.useCatalogRef then
                refDiskValid = false
                props.hasPreview = false
                props.previewPath = placeholderPath
                props.placeholderText = 'Menggunakan foto terpilih pertama dari katalog:\n' .. firstPhotoName .. '\n(Grading aktif pada foto pertama akan ditiru ke foto lainnya.)'
                props.refMetaText = 'Sumber: Katalog Lightroom (' .. firstPhotoName .. ')'
                updateTargetSummary()
                recomputeCanApply()
                return
            end

            local ok, refInfo = pcall(inspectReferencePath, pathValue, placeholderPath)
            if not ok or type(refInfo) ~= 'table' then
                logger:errorf('Dialog refreshRefState error: %s', tostring(refInfo))
                refDiskValid = false
                props.hasPreview = false
                props.previewPath = placeholderPath
                props.placeholderText = 'Gagal memeriksa file referensi.'
                props.refMetaText = ''
            else
                refDiskValid = refInfo.valid
                props.hasPreview = refInfo.hasPreview
                props.previewPath = refInfo.previewPath
                props.placeholderText = refInfo.placeholderText
                props.refMetaText = refInfo.metaText
                if refInfo.valid and trim(props.presetName) == '' then
                    props.presetName = defaultPresetNameFromSource(false, firstPhotoName, pathValue)
                end
            end
            updateTargetSummary()
            recomputeCanApply()
        end

        refreshRefState(props.refPath)

        props:addObserver('refPath', function(_, _, newValue)
            refreshRefState(newValue)
        end)

        props:addObserver('useCatalogRef', function(_, _, newValue)
            if newValue and trim(props.presetName) == '' then
                props.presetName = defaultPresetNameFromSource(true, firstPhotoName, props.refPath)
            end
            refreshRefState(props.refPath)
        end)

        for _, groupKey in ipairs({ 'groupTone', 'groupWb', 'groupColorGrading', 'groupHsl', 'groupEffects' }) do
            props:addObserver(groupKey, function()
                recomputeCanApply()
            end)
        end

        props:addObserver('savePreset', function(_, _, newValue)
            if newValue and trim(props.presetName) == '' then
                props.presetName = defaultPresetNameFromSource(props.useCatalogRef, firstPhotoName, props.refPath)
            end
            recomputeCanApply()
        end)

        props:addObserver('presetName', function()
            recomputeCanApply()
        end)

        -- Sinkronisasi dua arah antara checkbox utama & dropdown mode di tab Lanjutan
        props:addObserver('skinProtectChecked', function(_, _, checked)
            if syncingSkin then return end
            syncingSkin = true
            if checked then
                if props.skinProtectMode == 'off' then
                    props.skinProtectMode = 'auto'
                end
            else
                props.skinProtectMode = 'off'
            end
            syncingSkin = false
        end)

        props:addObserver('skinProtectMode', function(_, _, mode)
            if syncingSkin then return end
            syncingSkin = true
            props.skinProtectChecked = (mode ~= 'off')
            syncingSkin = false
        end)

        local f = LrView.osFactory()
        local bind = LrView.bind
        local share = LrView.share

        local catalogRefLabel = canUseCatalogRef
            and string.format('Pakai foto terpilih pertama sebagai referensi (%s)', firstPhotoName)
            or 'Pakai foto terpilih pertama sebagai referensi (pilih min. 2 foto)'

        local mainTabContent = f:column {
            spacing = f:control_spacing(),
            fill_horizontal = 1,

            -- Baris pilih file referensi
            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'Referensi:',
                    width = share('label_width'),
                    alignment = 'right',
                },
                f:edit_field {
                    value = bind('refPath'),
                    enabled = LrBinding.negativeOfKey('useCatalogRef'),
                    fill_horizontal = 1,
                    immediate = true,
                    placeholder_string = 'Pilih foto referensi (JPEG / PNG / WebP)...',
                },
                f:push_button {
                    title = 'Browse...',
                    enabled = LrBinding.negativeOfKey('useCatalogRef'),
                    action = function()
                        local initialDir = nil
                        local currentPath = trim(props.refPath)
                        if currentPath ~= '' then
                            local parentDir = LrPathUtils.parent(currentPath)
                            if parentDir and LrFileUtils.exists(parentDir) == 'directory' then
                                initialDir = parentDir
                            end
                        end

                        local chosen = LrDialogs.runOpenPanel {
                            title = 'Pilih Foto Referensi LookMatch',
                            prompt = 'Pilih',
                            canChooseFiles = true,
                            canChooseDirectories = false,
                            canCreateDirectories = false,
                            allowsMultipleSelection = false,
                            fileTypes = { 'jpg', 'jpeg', 'png', 'webp' },
                            initialDirectory = initialDir,
                        }
                        if chosen and chosen[1] then
                            props.refPath = chosen[1]
                            if trim(props.presetName) == '' then
                                props.presetName = defaultPresetNameFromSource(false, firstPhotoName, chosen[1])
                            end
                            refreshRefState(chosen[1])
                        end
                    end,
                },
            },

            -- Opsi US-10: Referensi dari katalog
            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = '',
                    width = share('label_width'),
                },
                f:checkbox {
                    title = catalogRefLabel,
                    value = bind('useCatalogRef'),
                    enabled = bind('canUseCatalogRef'),
                    font = '<system/small>',
                    fill_horizontal = 1,
                    tooltip = 'Menggunakan foto pertama yang dipilih di katalog sebagai referensi dan menerapkan look ke foto terpilih sisanya.',
                },
            },

            -- Thumbnail preview referensi (kompak agar dialog muat nyaman di layar laptop)
            f:group_box {
                title = 'Preview Referensi',
                fill_horizontal = 1,
                spacing = 4,

                f:column {
                    fill_horizontal = 1,
                    spacing = 4,
                    f:view {
                        place = 'overlapping',
                        place_horizontal = 0.5,
                        width = 260,
                        height = 135,

                        f:picture {
                            value = bind('previewPath'),
                            visible = bind('hasPreview'),
                            width = 260,
                            height = 135,
                            frame_width = 1,
                            frame_color = LrColor(0.35, 0.35, 0.35),
                            place_horizontal = 0.5,
                            place_vertical = 0.5,
                        },

                        f:static_text {
                            title = bind('placeholderText'),
                            visible = LrBinding.negativeOfKey('hasPreview'),
                            alignment = 'center',
                            width = 250,
                            height_in_lines = 4,
                            font = '<system/small>',
                            text_color = LrColor(0.55, 0.55, 0.55),
                            place_horizontal = 0.5,
                            place_vertical = 0.5,
                        },
                    },

                    f:static_text {
                        title = bind('refMetaText'),
                        alignment = 'center',
                        fill_horizontal = 1,
                        font = '<system/small>',
                        text_color = LrColor(0.6, 0.6, 0.6),
                        truncation = 'middle',
                    },
                },
            },

            -- Slider Kekuatan (0-100%, default 80%)
            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'Kekuatan:',
                    width = share('label_width'),
                    alignment = 'right',
                },
                f:slider {
                    value = bind('strength'),
                    min = 0,
                    max = 100,
                    integral = true,
                    fill_horizontal = 1,
                },
                f:static_text {
                    title = bind {
                        key = 'strength',
                        transform = function(v)
                            return string.format('%d%%', clampStrength(v))
                        end,
                    },
                    width_in_chars = 5,
                    alignment = 'right',
                },
            },

            -- Grup Slider (FR-10)
            f:group_box {
                title = 'Tiru Grup Slider',
                fill_horizontal = 1,
                spacing = 6,

                f:column {
                    spacing = 6,
                    fill_horizontal = 1,
                    f:row {
                        spacing = 14,
                        f:checkbox {
                            title = 'Tone & Kontras',
                            value = bind('groupTone'),
                            width = share('group_col_1'),
                            tooltip = 'Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Tone Curve.',
                        },
                        f:checkbox {
                            title = 'White Balance',
                            value = bind('groupWb'),
                            width = share('group_col_2'),
                            tooltip = 'Temperature & Tint (atau Incremental untuk JPEG).',
                        },
                        f:checkbox {
                            title = 'Color Grading',
                            value = bind('groupColorGrading'),
                            tooltip = 'Shadows, Midtones, Highlights, Blending, dan Balance.',
                        },
                    },
                    f:row {
                        spacing = 14,
                        f:checkbox {
                            title = 'HSL & Saturasi',
                            value = bind('groupHsl'),
                            width = share('group_col_1'),
                            tooltip = '8 band HSL (Hue, Saturation, Luminance) serta Vibrance & Saturation.',
                        },
                        f:checkbox {
                            title = 'Grain/Vignette',
                            value = bind('groupEffects'),
                            width = share('group_col_2'),
                            tooltip = 'Post-Crop Vignette dan Film Grain (panel Effects).',
                        },
                    },
                },
            },

            -- Lindungi warna kulit (FR-11)
            f:row {
                spacing = f:label_spacing(),
                f:checkbox {
                    title = 'Lindungi warna kulit',
                    value = bind('skinProtectChecked'),
                    tooltip = 'Membatasi pergeseran HSL Orange/Red (±15) dan mengecualikan piksel kulit dari WB & Color Grading. Mode default: aktif otomatis saat kulit > 3%.',
                },
                f:static_text {
                    title = bind {
                        key = 'skinProtectMode',
                        transform = function(m)
                            if m == 'auto' then
                                return '(Otomatis jika kulit > 3%)'
                            elseif m == 'on' then
                                return '(Selalu aktif)'
                            else
                                return '(Nonaktif)'
                            end
                        end,
                    },
                    font = '<system/small>',
                    text_color = LrColor(0.55, 0.55, 0.55),
                },
            },

            -- Simpan juga sebagai Develop Preset (FR-14)
            f:row {
                spacing = f:label_spacing(),
                f:checkbox {
                    title = 'Simpan juga sebagai Preset:',
                    value = bind('savePreset'),
                    tooltip = 'Menyimpan file Develop Preset (.xmp) ke folder "LookMatch" (hanya slider hasil LookMatch, tanpa crop/profil/lensa).',
                },
                f:edit_field {
                    value = bind('presetName'),
                    enabled = bind('savePreset'),
                    immediate = true,
                    fill_horizontal = 1,
                    placeholder_string = 'Nama preset di folder LookMatch...',
                },
            },
        }

        local advancedTabContent = f:column {
            spacing = f:dialog_spacing(),
            fill_horizontal = 1,

            f:group_box {
                title = 'Perlindungan Warna Kulit (FR-11)',
                fill_horizontal = 1,
                spacing = f:control_spacing(),

                f:row {
                    spacing = f:label_spacing(),
                    f:static_text {
                        title = 'Mode deteksi kulit:',
                        width = share('adv_label'),
                        alignment = 'right',
                    },
                    f:popup_menu {
                        value = bind('skinProtectMode'),
                        fill_horizontal = 1,
                        items = {
                            { title = 'Otomatis — aktif jika kulit > 3% (Disarankan)', value = 'auto' },
                            { title = 'Selalu aktif — paksa batas kulit di semua foto', value = 'on' },
                            { title = 'Nonaktif — izinkan pergeseran penuh Orange/Red', value = 'off' },
                        },
                    },
                },
                f:static_text {
                    title = 'Saat aktif, masker YCrCb mengecualikan piksel kulit dari estimasi White Balance dan Color Grading serta membatasi slider HSL Orange & Red maksimal ±15.',
                    font = '<system/small>',
                    text_color = LrColor(0.55, 0.55, 0.55),
                    width_in_chars = 56,
                    height_in_lines = 2,
                },
            },

            f:group_box {
                title = 'Metadata Edit Referensi (XMP)',
                fill_horizontal = 1,
                spacing = f:control_spacing(),

                f:row {
                    spacing = f:label_spacing(),
                    f:static_text {
                        title = 'Jika XMP ditemukan:',
                        width = share('adv_label'),
                        alignment = 'right',
                    },
                    f:popup_menu {
                        value = bind('xmpBehavior'),
                        fill_horizontal = 1,
                        items = {
                            { title = 'Tanya sebelum memakai settingan asli (Default)', value = 'ask' },
                            { title = 'Abaikan XMP, selalu analisis piksel', value = 'pixel' },
                        },
                    },
                },
            },

            f:group_box {
                title = 'Develop Preset (.xmp)',
                fill_horizontal = 1,
                spacing = 4,

                f:static_text {
                    title = 'Preset disimpan sebagai file .xmp di folder "LookMatch" (CameraRaw/Settings/LookMatch) dengan isi hanya slider hasil LookMatch dari grup yang dicentang — tanpa crop, profil kamera, atau lens corrections.',
                    font = '<system/small>',
                    text_color = LrColor(0.55, 0.55, 0.55),
                    width_in_chars = 56,
                    height_in_lines = 3,
                },
            },
        }

        local contents = f:column {
            bind_to_object = props,
            spacing = f:control_spacing(),
            width = 490,

            f:tab_view {
                value = bind('activeTab'),
                fill_horizontal = 1,

                f:tab_view_item {
                    title = 'Utama',
                    identifier = 'main',
                    mainTabContent,
                },
                f:tab_view_item {
                    title = 'Lanjutan',
                    identifier = 'advanced',
                    advancedTabContent,
                },
            },

            f:separator { fill_horizontal = 1 },

            -- Footer: ringkasan target + petunjuk validasi
            f:column {
                spacing = 3,
                f:static_text {
                    title = bind('targetSummary'),
                    font = '<system/bold>',
                    fill_horizontal = 1,
                    truncation = 'middle',
                },
                f:static_text {
                    title = bind('validationHint'),
                    font = '<system/small>',
                    text_color = LrColor(0.55, 0.55, 0.55),
                    fill_horizontal = 1,
                },
            },
        }

        local verb = LrDialogs.presentModalDialog {
            title = 'LookMatch v0.5',
            contents = contents,
            actionVerb = 'Terapkan',
            cancelVerb = 'Batal',
            actionBinding = {
                enabled = {
                    bind_to_object = props,
                    key = 'canApply',
                },
            },
        }

        if verb == 'ok' then
            local finalPath = trim(props.refPath)
            local finalStrength = clampStrength(props.strength)
            local finalPresetName = trim(props.presetName)

            -- Simpan seluruh preferensi sebagai top-level keys di LrPrefs
            if not props.useCatalogRef and finalPath ~= '' then
                prefs.lastRefPath = finalPath
            end
            prefs.strength = finalStrength
            prefs.groupTone = props.groupTone and true or false
            prefs.groupWb = props.groupWb and true or false
            prefs.groupColorGrading = props.groupColorGrading and true or false
            prefs.groupHsl = props.groupHsl and true or false
            prefs.groupEffects = props.groupEffects and true or false
            prefs.skinProtectMode = props.skinProtectMode
            prefs.xmpBehavior = props.xmpBehavior
            if props.savePreset and finalPresetName ~= '' then
                prefs.lastPresetName = finalPresetName
            end

            result = {
                refPath = finalPath,
                useCatalogRef = props.useCatalogRef and true or false,
                strength = finalStrength,
                groups = {
                    tone = props.groupTone and true or false,
                    wb = props.groupWb and true or false,
                    color_grading = props.groupColorGrading and true or false,
                    hsl = props.groupHsl and true or false,
                    effects = props.groupEffects and true or false,
                },
                skinProtectMode = props.skinProtectMode,
                xmpBehavior = props.xmpBehavior,
                savePreset = props.savePreset and true or false,
                presetName = finalPresetName,
            }
        end
    end)

    return result
end

return Dialog
