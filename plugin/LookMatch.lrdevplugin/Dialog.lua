--[[
    Dialog.lua
    Dialog utama LookMatch v1.5 (Revisi Fase 5 Lanjutan — Native 3-Tab Idol Look Studio):
    - Menggunakan f:tab_view native Lightroom Classic (100% bebas bug visible=false Windows):
      * Tab 1: `Preset Idol (Korea x JKT48)` — dropdown Kategori, dropdown 10 Preset Idol,
        tombol cepat `<` / `>` untuk ganti preset, deskripsi 2 baris, checkbox Auto-Adaptasi
        Cahaya & Auto-Preview saat ganti preset.
      * Tab 2: `Foto Referensi` — mode v1.0 utuh (path file + Browse + Referensi Katalog US-10
        + Closed-Loop FR-15).
      * Tab 3: `Lanjutan` — Optimizer SWD, estimasi v2+ (Clarity & RGB Curves), iterasi
        Closed-Loop, mode deteksi kulit + Idol Skin Guard, perilaku XMP, tips AI Denoise.
    - Panel bersama di bawah tab (selalu terlihat):
      * Preview Simulasi (US-09) dengan alternating path `sim_preview_0/1.jpg` + busy-guard
      * Slider Kekuatan (0-100%)
      * Panel Efek Cepat Idol (4 dropdown ringkas, berlaku untuk Preset & Referensi)
      * 5 Grup slider FR-10 (tanpa karakter `&` tunggal agar aman dari Windows mnemonic)
      * Lindungi warna kulit & Simpan juga sebagai Preset (.xmp)
]]

local LrBinding = import 'LrBinding'
local LrColor = import 'LrColor'
local LrDate = import 'LrDate'
local LrDialogs = import 'LrDialogs'
local LrExportSession = import 'LrExportSession'
local LrFileUtils = import 'LrFileUtils'
local LrFunctionContext = import 'LrFunctionContext'
local LrPathUtils = import 'LrPathUtils'
local LrPrefs = import 'LrPrefs'
local LrTasks = import 'LrTasks'
local LrView = import 'LrView'

local Engine = dofile(LrPathUtils.child(_PLUGIN.path, 'Engine.lua'))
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

-- Katalog 10 Preset Idol (Korea x JKT48) sinkron 1:1 dengan engine/lookmatch/idol_presets.py
local IDOL_CATEGORY_ITEMS = {
    { title = 'Semua Kategori (10 Look)', value = 'all' },
    { title = 'Low-Light / Panggung (3)', value = 'low_light_stage' },
    { title = 'Korean Homma Pastel (3)', value = 'korean_homma_pastel' },
    { title = 'Daylight / Event (4)', value = 'daylight_event' },
}

local IDOL_PRESET_CATALOG = {
    {
        id = 'seoul_stage_clean',
        name = '01. Seoul Stage Clean (Icy Crisp LED Rescue)',
        category = 'low_light_stage',
        description = 'Bersih crisp ala music show Korea: putih dingin jernih, redam spill LED, selamatkan spotlight, kulit cerah.',
    },
    {
        id = 'theater_soft_glow',
        name = '02. Theater Soft Glow (Moody Dark Teal Stage)',
        category = 'low_light_stage',
        description = 'Moody sinematik panggung gelap: bayangan emerald-teal dalam, highlight gading hangat, wajah lembut bercahaya.',
    },
    {
        id = 'neon_stage_pop',
        name = '03. Neon Stage Pop (Cyber Concert Punch)',
        category = 'low_light_stage',
        description = 'Kontras tajam + warna neon/lightstick meledak hidup (cyan-violet-magenta) dengan kulit tegas + vignette konser.',
    },
    {
        id = 'homma_porcelain',
        name = '04. Homma Porcelain Dream (High-Key Milky White)',
        category = 'korean_homma_pastel',
        description = 'High-key milky white khas fansite Korea: sangat cerah lembut, diffusion glow kuat, kulit glass-skin porselen.',
    },
    {
        id = 'peach_blossom_airy',
        name = '05. Peach Blossom Airy (Sakura Warm Pink Glow)',
        category = 'korean_homma_pastel',
        description = 'Nuansa sakura peach-pink hangat romantis, highlight merah muda lembut, glow dreamy untuk fansign + potret.',
    },
    {
        id = 'lavender_milk',
        name = '06. Lavender Milk (Fairy Cool Lilac Pastel)',
        category = 'korean_homma_pastel',
        description = 'Pastel dingin ungu-lilac fairy khas editorial Korea: bayangan periwinkle lembut, diffusion kuat, kulit rosy bersih.',
    },
    {
        id = 'airport_clean',
        name = '07. Airport Clean Natural (Japanese Summer Soda)',
        category = 'daylight_event',
        description = 'Segar jernih ala MV musim panas Jepang + bandara Korea: biru-aqua cerah sparkling, hijau jadi mint pastel.',
    },
    {
        id = 'golden_festival',
        name = '08. Golden Hour Festival (Amber Sunset Cinema)',
        category = 'daylight_event',
        description = 'Sangat hangat keemasan ala film sunset: highlight amber-emas kaya, shadow teal-slate sinematik, dedaunan olive.',
    },
    {
        id = 'twoshot_flash_clean',
        name = '09. 2-Shot / Direct Flash Clean (Editorial Y2K Flash)',
        category = 'daylight_event',
        description = 'Gaya editorial Y2K direct-flash bersih: redam kilap + kemerahan flash keras, tone perak-dingin sleek, kulit halus.',
    },
    {
        id = 'backstage_mixed_matte',
        name = '10. Backstage Candid Matte (Kodak Film Warm Matte)',
        category = 'daylight_event',
        description = 'Gaya film analog hangat dokumenter: netralkan neon hijau mall/van, matte faded klasik, kulit creamy + grain film.',
    },
}

local function findPresetEntry(presetId)
    for _, entry in ipairs(IDOL_PRESET_CATALOG) do
        if entry.id == presetId then
            return entry
        end
    end
    return IDOL_PRESET_CATALOG[4] -- default: homma_porcelain
end

local function buildPresetDropdownItems(category)
    local items = {}
    for _, entry in ipairs(IDOL_PRESET_CATALOG) do
        if category == 'all' or entry.category == category then
            table.insert(items, {
                title = entry.name,
                value = entry.id,
            })
        end
    end
    return items
end

-- Fixed-size module-level frame counter for f:picture path alternation (anti-leak Rule 1 & 4)
local _simFrameIndex = 0

local function nextAlternatingPreviewPath(previewDir)
    _simFrameIndex = (_simFrameIndex + 1) % 2
    return LrPathUtils.child(previewDir, 'sim_preview_' .. tostring(_simFrameIndex) .. '.jpg')
end

local function trim(s)
    if type(s) ~= 'string' then
        return ''
    end
    return (s:gsub('^%s+', ''):gsub('%s+$', ''))
end

local function clampStrength(val)
    local n = tonumber(val)
    if not n then
        return 85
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

local function prefChoice(val, allowedMap, defaultVal)
    if type(val) == 'string' and allowedMap[val] then
        return val
    end
    return defaultVal
end

local function defaultPresetNameFromSource(sourceMode, idolPresetId, useCatalogRef, firstPhotoName, refPath)
    if sourceMode == 'idol_preset' then
        local entry = findPresetEntry(idolPresetId)
        local shortName = entry and entry.name or 'Idol Look'
        shortName = shortName:gsub('^%d+%.%s*', '')
        local paren = shortName:find(' %(')
        if paren then
            shortName = shortName:sub(1, paren - 1)
        end
        return 'LookMatch Idol - ' .. shortName
    end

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
            placeholderText = 'Belum ada foto referensi dipilih.\nKlik "Browse..." pada tab Foto Referensi untuk memilih JPEG, PNG, atau WebP.',
        }
    end

    if LrFileUtils.exists(path) ~= 'file' then
        return {
            valid = false,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'File referensi tidak ditemukan di disk.\nSilakan pilih ulang lewat tombol "Browse...".',
        }
    end

    local ext = string.lower(LrPathUtils.extension(path) or '')
    if not SUPPORTED_EXTENSIONS[ext] then
        return {
            valid = false,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'Format file tidak didukung (.' .. ext .. ').\nGunakan JPEG, PNG, atau WebP.',
        }
    end

    local fileName = LrPathUtils.leafName(path) or path
    if PREVIEWABLE_EXTENSIONS[ext] then
        return {
            valid = true,
            hasPreview = true,
            previewPath = path,
            placeholderText = '',
        }
    else
        return {
            valid = true,
            hasPreview = false,
            previewPath = placeholderPath,
            placeholderText = 'File WebP dipilih: ' .. fileName .. '\nKlik "Perbarui Preview" untuk melihat perbandingan (Ref | Sebelum | Sesudah).',
        }
    end
end

-- Export ringan 640px untuk preview simulasi sebelum apply (US-09)
local function exportPreviewFast(photo, destDir)
    local exportSettings = {
        LR_format = 'JPEG',
        LR_jpeg_quality = 0.88,
        LR_export_colorSpace = 'sRGB',
        LR_size_doConstrain = true,
        LR_size_resizeType = 'longEdge',
        LR_size_maxHeight = 640,
        LR_size_maxWidth = 640,
        LR_size_units = 'pixels',
        LR_size_doNotEnlarge = true,
        LR_export_destinationType = 'specificFolder',
        LR_export_destinationPathPrefix = destDir,
        LR_export_useSubfolder = false,
        LR_collisionHandling = 'overwrite',
        LR_embeddedMetadataOption = 'copyrightOnly',
        LR_outputSharpeningOn = false,
    }
    local session = LrExportSession({
        photosToExport = { photo },
        exportSettings = exportSettings,
    })
    local exportedPath = nil
    local errorMsg = nil
    for _, rendition in session:renditions() do
        local success, pathOrMessage = rendition:waitForRender()
        if success then
            exportedPath = pathOrMessage
        else
            errorMsg = tostring(pathOrMessage)
        end
    end
    if exportedPath and LrFileUtils.exists(exportedPath) == 'file' then
        return true, exportedPath
    end
    return false, errorMsg or 'Gagal mengekspor preview target.'
end

local function createDialogPreviewDir()
    local tempRoot = LrPathUtils.getStandardFilePath('temp')
    local baseDir = LrPathUtils.child(tempRoot, 'LookMatch_DialogPreview')
    if LrFileUtils.exists(baseDir) then
        pcall(LrFileUtils.delete, baseDir)
    end
    local seed = math.floor((LrDate.currentTime() * 1000) % 2147483647)
    math.randomseed(seed)
    local sessionSub = LrPathUtils.child(baseDir, string.format('s_%06d', math.random(0, 999999)))
    LrFileUtils.createAllDirectories(sessionSub)
    return baseDir, sessionSub
end

--[[
    Menampilkan dialog modal LookMatch v1.5 (Native 3-Tab Idol Look Studio + Foto Referensi).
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
        local previewRootDir, previewWorkDir = createDialogPreviewDir()
        local dialogOpen = true
        local previewVersion = 0
        local previewBusy = false
        local previewPending = false
        local cachedTargetExport = {}
        local cachedCatalogRefPath = nil

        context:addCleanupHandler(function()
            dialogOpen = false
            if previewRootDir and LrFileUtils.exists(previewRootDir) then
                LrTasks.pcall(LrFileUtils.delete, previewRootDir)
            end
        end)

        local props = LrBinding.makePropertyTable(context)

        local savedPath = trim(prefs.lastRefPath or '')
        if savedPath ~= '' and LrFileUtils.exists(savedPath) ~= 'file' then
            savedPath = ''
        end

        local savedMode = prefChoice(prefs.sourceMode, { reference = true, idol_preset = true }, 'idol_preset')
        props.sourceMode = savedMode
        props.activeTab = savedMode -- Tab 1 = 'idol_preset', Tab 2 = 'reference', Tab 3 = 'advanced'
        props.refPath = savedPath
        props.useCatalogRef = false
        props.canUseCatalogRef = canUseCatalogRef

        -- Idol Preset Studio state
        local savedCat = prefChoice(
            prefs.idolCategory,
            { all = true, low_light_stage = true, korean_homma_pastel = true, daylight_event = true },
            'all'
        )
        props.idolCategory = savedCat
        props.idolPresetItems = buildPresetDropdownItems(savedCat)
        local savedPreset = findPresetEntry(prefs.idolPresetId or 'homma_porcelain')
        if savedCat ~= 'all' and savedPreset.category ~= savedCat then
            savedPreset = findPresetEntry(props.idolPresetItems[1].value)
        end
        props.idolPresetId = savedPreset.id
        props.idolPresetDesc = savedPreset.description
        props.autoAdapt = prefBool(prefs.autoAdapt, true)
        props.autoPreviewOnChange = prefBool(prefs.autoPreviewOnChange, true)

        -- Kekuatan & 4 Quick Effect Modifiers
        props.strength = clampStrength(prefs.strength)
        props.modDreamyGlow = prefChoice(prefs.modDreamyGlow, { off = true, soft = true, strong = true }, 'off')
        props.modPorcelainSkin = prefChoice(prefs.modPorcelainSkin, { off = true, natural = true, homma = true }, 'off')
        local defaultLed = (props.sourceMode == 'idol_preset') and 'auto' or 'off'
        props.modLedRescue = prefChoice(prefs.modLedRescue, { off = true, auto = true, force = true }, defaultLed)
        props.modMatteFade = prefChoice(prefs.modMatteFade, { off = true, soft = true, strong = true }, 'off')

        -- 5 grup slider (FR-10) — default Grain/Vignette ON agar karakter penuh preset Idol langsung terlihat
        props.groupTone = prefBool(prefs.groupTone, true)
        props.groupWb = prefBool(prefs.groupWb, true)
        props.groupColorGrading = prefBool(prefs.groupColorGrading, true)
        props.groupHsl = prefBool(prefs.groupHsl, true)
        props.groupEffects = prefBool(prefs.groupEffects, true)

        -- Lindungi kulit (FR-11) & Idol Skin Guard
        local savedSkinMode = prefs.skinProtectMode
        if savedSkinMode ~= 'auto' and savedSkinMode ~= 'on' and savedSkinMode ~= 'off' then
            savedSkinMode = 'auto'
        end
        props.skinProtectMode = savedSkinMode
        props.skinProtectChecked = (savedSkinMode ~= 'off')
        props.idolSkinGuard = prefBool(prefs.idolSkinGuard, true)
        props.estimateV2 = prefBool(prefs.estimateV2, true)

        -- Optimizer SWD & Closed-Loop FR-15
        props.useOptimizer = prefBool(prefs.useOptimizer, true)
        local savedClIters = tonumber(prefs.closedLoopMaxIters)
        if savedClIters ~= 0 and savedClIters ~= 1 and savedClIters ~= 2 then
            savedClIters = 2
        end
        props.closedLoopMaxIters = savedClIters
        props.closedLoopChecked = (savedClIters > 0)

        -- XMP behavior & Report FR-16
        local savedXmp = prefs.xmpBehavior
        if savedXmp ~= 'ask' and savedXmp ~= 'pixel' then
            savedXmp = 'ask'
        end
        props.xmpBehavior = savedXmp
        props.showReport = prefBool(prefs.showReport, true)

        -- Simpan sebagai Preset (FR-14)
        props.savePreset = false
        props.presetName = trim(prefs.lastPresetName or '')
        if props.presetName == '' then
            props.presetName = defaultPresetNameFromSource(
                props.sourceMode,
                props.idolPresetId,
                false,
                firstPhotoName,
                savedPath
            )
        end

        -- State preview simulasi (US-09)
        props.simPreviewPath = placeholderPath
        props.hasSimPreview = false
        props.simPreviewBusy = false
        props.simPreviewStatus = 'Klik "Perbarui Preview" untuk melihat simulasi Sebelum | Sesudah.'
        props.canPreview = false

        local refDiskValid = false
        local syncingSkin = false
        local syncingClosedLoop = false

        local function updateTargetSummary()
            local isPreset = (props.sourceMode == 'idol_preset')
            local effectiveTargets = (not isPreset and props.useCatalogRef) and math.max(0, photoCount - 1) or photoCount
            local summary = string.format('Diterapkan ke: %d foto terpilih', effectiveTargets)
            if isPreset then
                local entry = findPresetEntry(props.idolPresetId)
                summary = summary .. string.format('  •  Mode Preset Idol: %s', entry.name)
            elseif props.useCatalogRef and firstPhotoName ~= '' then
                summary = summary .. string.format('  •  Mode Referensi Katalog: %s', firstPhotoName)
            else
                local leaf = LrPathUtils.leafName(trim(props.refPath)) or 'belum dipilih'
                summary = summary .. string.format('  •  Mode Foto Referensi: %s', leaf)
            end
            if skippedVideoCount > 0 then
                summary = summary .. string.format(' (%d video dilewati)', skippedVideoCount)
            end
            props.targetSummary = summary
        end

        local function recomputeCanApply()
            local isPreset = (props.sourceMode == 'idol_preset')
            local sourceOk = isPreset or props.useCatalogRef or refDiskValid
            local anyGroup = props.groupTone or props.groupWb or props.groupColorGrading or props.groupHsl or props.groupEffects
            local presetOk = (not props.savePreset) or (trim(props.presetName) ~= '')

            props.canApply = sourceOk and anyGroup and presetOk
            props.canPreview = sourceOk and anyGroup and (not props.simPreviewBusy) and (info.previewTargetPhoto ~= nil)

            if not sourceOk then
                props.validationHint = 'Pilih file referensi di tab "Foto Referensi" atau beralih ke tab "Preset Idol".'
            elseif not anyGroup then
                props.validationHint = 'Pilih minimal 1 grup slider pada bagian "Tiru Grup Slider".'
            elseif not presetOk then
                props.validationHint = 'Masukkan nama Develop Preset terlebih dahulu.'
            elseif isPreset then
                props.validationHint = 'Gunakan dropdown Preset Idol atau tombol < / > untuk membandingkan 10 look (1x Ctrl+Z untuk batal).'
            else
                props.validationHint = 'Mode Foto Referensi aktif (Optimizer SWD + Closed-Loop, 1x Ctrl+Z untuk membatalkan).'
            end
        end

        local function markSimPreviewStale()
            if props.hasSimPreview then
                props.simPreviewStatus = 'Pengaturan berubah — klik "Perbarui Preview" untuk memperbarui simulasi.'
            end
        end

        local function refreshSourceDisplay(pathValue)
            if props.sourceMode == 'idol_preset' then
                local entry = findPresetEntry(props.idolPresetId)
                props.idolPresetDesc = entry.description
                props.hasPreview = false
                props.previewPath = placeholderPath
                props.placeholderText = string.format(
                    'Preset Idol Aktif: %s\n%s\n\nKlik "Perbarui Preview" (atau tombol < / >) untuk melihat simulasi Sebelum | Sesudah.',
                    entry.name,
                    entry.description
                )
                updateTargetSummary()
                recomputeCanApply()
                return
            end

            if props.useCatalogRef then
                refDiskValid = false
                props.hasPreview = false
                props.previewPath = placeholderPath
                props.placeholderText = 'Menggunakan foto terpilih pertama dari katalog:\n' .. firstPhotoName .. '\nKlik "Perbarui Preview" untuk melihat hasil.'
                updateTargetSummary()
                recomputeCanApply()
                return
            end

            local ok, refInfo = pcall(inspectReferencePath, pathValue, placeholderPath)
            if not ok or type(refInfo) ~= 'table' then
                logger:errorf('Dialog refreshSourceDisplay error: %s', tostring(refInfo))
                refDiskValid = false
                props.hasPreview = false
                props.previewPath = placeholderPath
                props.placeholderText = 'Gagal memeriksa file referensi.'
            else
                refDiskValid = refInfo.valid
                props.hasPreview = refInfo.hasPreview
                props.previewPath = refInfo.previewPath
                props.placeholderText = refInfo.placeholderText
                if refInfo.valid and trim(props.presetName) == '' then
                    props.presetName = defaultPresetNameFromSource('reference', props.idolPresetId, false, firstPhotoName, pathValue)
                end
            end
            updateTargetSummary()
            recomputeCanApply()
        end

        local function buildCurrentModifiersPayload()
            return {
                dreamy_glow = props.modDreamyGlow,
                porcelain_skin = props.modPorcelainSkin,
                led_rescue = props.modLedRescue,
                matte_fade = props.modMatteFade,
            }
        end

        -- Jalankan 1 siklus preview simulasi dengan busy-guard, version counter, & alternating path (US-09)
        local function runSimulationPreviewOnce(myVersion)
            if not dialogOpen or myVersion ~= previewVersion then
                return
            end

            local isPreset = (props.sourceMode == 'idol_preset')
            local targetPhoto = (not isPreset and props.useCatalogRef) and info.secondTargetPhoto or info.previewTargetPhoto
            local targetFormat = (not isPreset and props.useCatalogRef) and info.secondTargetFormat or info.previewTargetFormat
            if not targetPhoto then
                props.simPreviewStatus = 'Tidak ada foto target untuk preview.'
                return
            end

            local exePath, exeExists = Engine.getExecutablePath()
            if not exeExists then
                props.simPreviewStatus = 'Engine tidak ditemukan di: ' .. tostring(exePath)
                return
            end

            local targetSlot = (not isPreset and props.useCatalogRef) and 'second' or 'first'
            local targetFile = cachedTargetExport[targetSlot]
            if not targetFile or LrFileUtils.exists(targetFile) ~= 'file' then
                props.simPreviewStatus = 'Mengekspor preview foto target...'
                local tgtDir = LrPathUtils.child(previewWorkDir, 'tgt_' .. targetSlot)
                LrFileUtils.createAllDirectories(tgtDir)
                local okTgt, tgtPathOrErr = exportPreviewFast(targetPhoto, tgtDir)
                if not dialogOpen or myVersion ~= previewVersion then return end
                if not okTgt then
                    props.simPreviewStatus = 'Gagal export preview target: ' .. tostring(tgtPathOrErr)
                    return
                end
                cachedTargetExport[targetSlot] = tgtPathOrErr
                targetFile = tgtPathOrErr
            end

            local rawBase = targetPhoto:getDevelopSettings() or {}
            local baselinePayload = {}
            for k, v in pairs(rawBase) do
                baselinePayload[k] = v
            end
            baselinePayload.fileFormat = targetFormat or 'RAW'

            local skinOpt = 'auto'
            if props.skinProtectMode == 'on' then
                skinOpt = true
            elseif props.skinProtectMode == 'off' then
                skinOpt = false
            end

            local optionsPayload = {
                strength = clampStrength(props.strength) / 100.0,
                skin_protect = skinOpt,
                idol_skin_guard = isPreset or (props.idolSkinGuard and true or false),
                auto_adapt = props.autoAdapt and true or false,
                estimate_v2 = props.estimateV2 and true or false,
                use_xmp = (not props.useCatalogRef) and (props.xmpBehavior ~= 'pixel'),
                optimize = props.useOptimizer and true or false,
                modifiers = buildCurrentModifiersPayload(),
                groups = {
                    tone = props.groupTone and true or false,
                    wb = props.groupWb and true or false,
                    color_grading = props.groupColorGrading and true or false,
                    hsl = props.groupHsl and true or false,
                    effects = props.groupEffects and true or false,
                },
            }

            local altPreviewPath = nextAlternatingPreviewPath(previewWorkDir)
            local runDir = LrPathUtils.child(previewWorkDir, 'run')
            LrFileUtils.createAllDirectories(runDir)

            local okEng, resOrErr
            if isPreset then
                local entry = findPresetEntry(props.idolPresetId)
                props.simPreviewStatus = 'Merender preview: ' .. entry.name .. '...'
                okEng, resOrErr = Engine.applyPreset({
                    presetId = props.idolPresetId,
                    targetPath = targetFile,
                    baselineTable = baselinePayload,
                    optionsTable = optionsPayload,
                    workDir = runDir,
                    compareOutPath = altPreviewPath,
                    compareHeight = 180,
                })
            else
                local refFile = trim(props.refPath)
                if props.useCatalogRef then
                    if not cachedCatalogRefPath or LrFileUtils.exists(cachedCatalogRefPath) ~= 'file' then
                        if not info.catalogRefPhoto then
                            props.simPreviewStatus = 'Foto referensi katalog tidak tersedia.'
                            return
                        end
                        props.simPreviewStatus = 'Mengekspor foto referensi dari katalog...'
                        local refDir = LrPathUtils.child(previewWorkDir, 'ref_exp')
                        LrFileUtils.createAllDirectories(refDir)
                        local okExp, expPathOrErr = exportPreviewFast(info.catalogRefPhoto, refDir)
                        if not dialogOpen or myVersion ~= previewVersion then return end
                        if not okExp then
                            props.simPreviewStatus = 'Gagal export referensi: ' .. tostring(expPathOrErr)
                            return
                        end
                        cachedCatalogRefPath = expPathOrErr
                    end
                    refFile = cachedCatalogRefPath
                end

                if refFile == '' or LrFileUtils.exists(refFile) ~= 'file' then
                    props.simPreviewStatus = 'File referensi tidak valid.'
                    return
                end

                local refCachePath = LrPathUtils.child(previewWorkDir, 'dialog_ref_cache.npz')
                props.simPreviewStatus = 'Menganalisis + merender preview (Ref | Sebelum | Sesudah)...'
                okEng, resOrErr = Engine.analyze({
                    refPath = refFile,
                    targetPath = targetFile,
                    baselineTable = baselinePayload,
                    optionsTable = optionsPayload,
                    workDir = runDir,
                    refCachePath = refCachePath,
                    compareOutPath = altPreviewPath,
                    compareHeight = 180,
                })
            end

            if not dialogOpen or myVersion ~= previewVersion then
                return
            end

            if not okEng then
                props.simPreviewStatus = 'Preview gagal: ' .. tostring(resOrErr)
                return
            end

            if LrFileUtils.exists(altPreviewPath) == 'file' then
                props.simPreviewPath = altPreviewPath
                props.hasSimPreview = true

                if isPreset then
                    local sc = (type(resOrErr.meta) == 'table') and resOrErr.meta.scene or nil
                    local sceneTags = {}
                    if type(sc) == 'table' then
                        if sc.is_low_light then table.insert(sceneTags, 'Low-Light') end
                        if sc.has_highlight_clip then table.insert(sceneTags, 'Spotlight/Backlit') end
                        if sc.led_cast_type and sc.led_cast_type ~= 'neutral' then
                            table.insert(sceneTags, 'Cast: ' .. tostring(sc.led_cast_type))
                        end
                        if #sceneTags == 0 then
                            table.insert(sceneTags, 'Cahaya Seimbang')
                        end
                        props.simPreviewStatus = string.format(
                            'Preview siap  •  Scene: %s (L*=%.0f)',
                            table.concat(sceneTags, ', '),
                            tonumber(sc.median_l) or 50
                        )
                    else
                        props.simPreviewStatus = 'Preview Preset Idol siap (Sebelum | Sesudah).'
                    end
                else
                    local conf = tonumber(resOrErr.confidence) or 0
                    local metrics = (type(resOrErr.meta) == 'table') and resOrErr.meta.metrics or nil
                    local warns = (type(resOrErr.warnings) == 'table') and resOrErr.warnings or {}
                    local metricStr = ''
                    if type(metrics) == 'table' and metrics.zone_reduction_pct ~= nil then
                        metricStr = string.format(
                            '  •  SWD Zona: %+.1f%% (Global: %+.1f%%)',
                            tonumber(metrics.zone_reduction_pct) or 0,
                            tonumber(metrics.global_reduction_pct) or 0
                        )
                    end
                    local warnStr = (#warns > 0) and string.format('  •  ! %s', tostring(warns[1])) or ''
                    props.simPreviewStatus = string.format(
                        'Preview siap  •  Confidence: %d%%%s%s',
                        math.floor(conf * 100 + 0.5),
                        metricStr,
                        warnStr
                    )
                end
            else
                props.simPreviewStatus = 'Preview selesai, tetapi file gambar simulasi tidak ditemukan.'
            end
        end

        local function triggerSimulationPreview()
            if not props.canApply then return end
            previewVersion = previewVersion + 1
            if previewBusy then
                previewPending = true
                return
            end
            previewBusy = true
            props.simPreviewBusy = true
            recomputeCanApply()

            LrTasks.startAsyncTask(function()
                repeat
                    previewPending = false
                    local v = previewVersion
                    local okRun, errRun = LrTasks.pcall(runSimulationPreviewOnce, v)
                    if not okRun and dialogOpen then
                        logger:warnf('Preview simulasi error: %s', tostring(errRun))
                        props.simPreviewStatus = 'Preview error: ' .. tostring(errRun)
                    end
                until (not previewPending) or (not dialogOpen)

                previewBusy = false
                if dialogOpen then
                    props.simPreviewBusy = false
                    recomputeCanApply()
                end
            end)
        end

        local function stepPreset(delta)
            local items = props.idolPresetItems or {}
            if #items == 0 then return end
            local curIdx = 1
            for i, it in ipairs(items) do
                if it.value == props.idolPresetId then
                    curIdx = i
                    break
                end
            end
            local nextIdx = ((curIdx - 1 + delta) % #items) + 1
            props.idolPresetId = items[nextIdx].value
        end

        refreshSourceDisplay(props.refPath)

        -- Sync native tab switch -> sourceMode ('idol_preset' atau 'reference')
        props:addObserver('activeTab', function(_, _, newTab)
            if newTab == 'idol_preset' or newTab == 'reference' then
                if props.sourceMode ~= newTab then
                    props.sourceMode = newTab
                end
            end
        end)

        props:addObserver('sourceMode', function(_, _, newMode)
            props.hasSimPreview = false
            props.simPreviewPath = placeholderPath
            props.simPreviewStatus = (newMode == 'idol_preset')
                and 'Klik "Perbarui Preview" (atau ganti preset) untuk melihat Sebelum | Sesudah.'
                or 'Klik "Perbarui Preview" untuk melihat Referensi | Sebelum | Sesudah.'
            if newMode == 'idol_preset' and props.modLedRescue == 'off' then
                props.modLedRescue = 'auto'
            end
            props.presetName = defaultPresetNameFromSource(newMode, props.idolPresetId, props.useCatalogRef, firstPhotoName, props.refPath)
            refreshSourceDisplay(props.refPath)
        end)

        props:addObserver('idolCategory', function(_, _, newCat)
            local items = buildPresetDropdownItems(newCat)
            props.idolPresetItems = items
            local stillValid = false
            for _, it in ipairs(items) do
                if it.value == props.idolPresetId then
                    stillValid = true
                    break
                end
            end
            if not stillValid and items[1] then
                props.idolPresetId = items[1].value
            end
        end)

        props:addObserver('idolPresetId', function(_, _, newId)
            local entry = findPresetEntry(newId)
            props.idolPresetDesc = entry.description
            if props.sourceMode == 'idol_preset' then
                props.presetName = defaultPresetNameFromSource('idol_preset', newId, false, firstPhotoName, props.refPath)
            end
            refreshSourceDisplay(props.refPath)
            if props.sourceMode == 'idol_preset' and props.autoPreviewOnChange and props.canApply then
                triggerSimulationPreview()
            else
                markSimPreviewStale()
            end
        end)

        props:addObserver('refPath', function(_, _, newValue)
            props.hasSimPreview = false
            props.simPreviewPath = placeholderPath
            props.simPreviewStatus = 'Klik "Perbarui Preview" untuk melihat perbandingan Referensi | Sebelum | Sesudah.'
            refreshSourceDisplay(newValue)
        end)

        props:addObserver('useCatalogRef', function(_, _, newValue)
            props.hasSimPreview = false
            props.simPreviewPath = placeholderPath
            if newValue and trim(props.presetName) == '' then
                props.presetName = defaultPresetNameFromSource('reference', props.idolPresetId, true, firstPhotoName, props.refPath)
            end
            refreshSourceDisplay(props.refPath)
        end)

        for _, obsKey in ipairs({
            'groupTone', 'groupWb', 'groupColorGrading', 'groupHsl', 'groupEffects',
            'strength', 'useOptimizer', 'autoAdapt', 'idolSkinGuard', 'estimateV2',
            'modDreamyGlow', 'modPorcelainSkin', 'modLedRescue', 'modMatteFade',
        }) do
            props:addObserver(obsKey, function()
                markSimPreviewStale()
                recomputeCanApply()
            end)
        end

        props:addObserver('savePreset', function(_, _, newValue)
            if newValue and trim(props.presetName) == '' then
                props.presetName = defaultPresetNameFromSource(props.sourceMode, props.idolPresetId, props.useCatalogRef, firstPhotoName, props.refPath)
            end
            recomputeCanApply()
        end)

        props:addObserver('presetName', function()
            recomputeCanApply()
        end)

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
            markSimPreviewStale()
        end)

        props:addObserver('skinProtectMode', function(_, _, mode)
            if syncingSkin then return end
            syncingSkin = true
            props.skinProtectChecked = (mode ~= 'off')
            syncingSkin = false
            markSimPreviewStale()
        end)

        props:addObserver('closedLoopChecked', function(_, _, checked)
            if syncingClosedLoop then return end
            syncingClosedLoop = true
            if checked then
                if props.closedLoopMaxIters == 0 then
                    props.closedLoopMaxIters = 2
                end
            else
                props.closedLoopMaxIters = 0
            end
            syncingClosedLoop = false
        end)

        props:addObserver('closedLoopMaxIters', function(_, _, val)
            if syncingClosedLoop then return end
            syncingClosedLoop = true
            props.closedLoopChecked = ((tonumber(val) or 0) > 0)
            syncingClosedLoop = false
        end)

        local f = LrView.osFactory()
        local bind = LrView.bind
        local share = LrView.share

        local catalogRefLabel = canUseCatalogRef
            and string.format('Pakai foto terpilih pertama sebagai referensi (%s)', firstPhotoName)
            or 'Pakai foto terpilih pertama sebagai referensi (pilih min. 2 foto)'

        -- TAB 1: Preset Idol (Korea x JKT48) — 100% native visible controls
        local idolPresetTabContent = f:column {
            spacing = 6,
            fill_horizontal = 1,

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'Kategori:',
                    width = share('src_lbl'),
                    alignment = 'right',
                },
                f:popup_menu {
                    value = bind('idolCategory'),
                    width = 210,
                    items = IDOL_CATEGORY_ITEMS,
                },
                f:checkbox {
                    title = 'Auto-Adaptasi Cahaya',
                    value = bind('autoAdapt'),
                    tooltip = 'Menyelamatkan foto low-light, spotlight clip, dan spill LED secara otomatis tanpa merusak mood preset.',
                },
                f:checkbox {
                    title = 'Auto-Preview',
                    value = bind('autoPreviewOnChange'),
                    tooltip = 'Otomatis merender preview Sebelum | Sesudah setiap kali Anda mengganti Preset Idol.',
                },
            },

            f:row {
                spacing = 6,
                f:static_text {
                    title = 'Preset Idol:',
                    width = share('src_lbl'),
                    alignment = 'right',
                    font = '<system/bold>',
                },
                f:popup_menu {
                    value = bind('idolPresetId'),
                    items = bind('idolPresetItems'),
                    fill_horizontal = 1,
                },
                f:push_button {
                    title = '<',
                    width = 28,
                    tooltip = 'Preset Idol sebelumnya',
                    action = function()
                        stepPreset(-1)
                    end,
                },
                f:push_button {
                    title = '>',
                    width = 28,
                    tooltip = 'Preset Idol berikutnya',
                    action = function()
                        stepPreset(1)
                    end,
                },
            },

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = '',
                    width = share('src_lbl'),
                },
                f:static_text {
                    title = bind('idolPresetDesc'),
                    font = '<system/small>',
                    text_color = LrColor(0.55, 0.55, 0.55),
                    width_in_chars = 66,
                    height_in_lines = 2,
                    fill_horizontal = 1,
                },
            },
        }

        -- TAB 2: Foto Referensi (Mode v1.0 utuh)
        local referenceTabContent = f:column {
            spacing = 6,
            fill_horizontal = 1,

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'Referensi:',
                    width = share('src_lbl'),
                    alignment = 'right',
                    font = '<system/bold>',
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
                                props.presetName = defaultPresetNameFromSource('reference', props.idolPresetId, false, firstPhotoName, chosen[1])
                            end
                            refreshSourceDisplay(chosen[1])
                        end
                    end,
                },
            },

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = '',
                    width = share('src_lbl'),
                },
                f:checkbox {
                    title = catalogRefLabel,
                    value = bind('useCatalogRef'),
                    enabled = bind('canUseCatalogRef'),
                    font = '<system/small>',
                    fill_horizontal = 1,
                },
            },

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = '',
                    width = share('src_lbl'),
                },
                f:checkbox {
                    title = 'Closed-Loop Lightroom (kalibrasi ulang render Adobe, maks 2x)',
                    value = bind('closedLoopChecked'),
                    font = '<system/small>',
                },
            },
        }

        -- TAB 3: Lanjutan
        local advancedTabContent = f:column {
            spacing = 5,
            fill_horizontal = 1,

            f:row {
                spacing = 12,
                f:checkbox {
                    title = 'Optimizer SWD (Mode Referensi)',
                    value = bind('useOptimizer'),
                },
                f:checkbox {
                    title = 'Tangkap Clarity + RGB Curves (v2+)',
                    value = bind('estimateV2'),
                },
                f:checkbox {
                    title = 'Tampilkan Laporan',
                    value = bind('showReport'),
                },
            },

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'Closed-Loop:',
                    width = share('adv_lbl'),
                    alignment = 'right',
                    font = '<system/small>',
                },
                f:popup_menu {
                    value = bind('closedLoopMaxIters'),
                    width = 185,
                    font = '<system/small>',
                    items = {
                        { title = 'Maks 2 iterasi (Default)', value = 2 },
                        { title = 'Maks 1 iterasi (Cepat)', value = 1 },
                        { title = 'Nonaktif (1 pass)', value = 0 },
                    },
                },
                f:static_text {
                    title = 'Deteksi Kulit:',
                    alignment = 'right',
                    font = '<system/small>',
                },
                f:popup_menu {
                    value = bind('skinProtectMode'),
                    fill_horizontal = 1,
                    font = '<system/small>',
                    items = {
                        { title = 'Otomatis (> 3%)', value = 'auto' },
                        { title = 'Selalu aktif', value = 'on' },
                        { title = 'Nonaktif', value = 'off' },
                    },
                },
            },

            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'XMP Ref:',
                    width = share('adv_lbl'),
                    alignment = 'right',
                    font = '<system/small>',
                },
                f:popup_menu {
                    value = bind('xmpBehavior'),
                    width = 185,
                    font = '<system/small>',
                    items = {
                        { title = 'Tanya jika ada XMP', value = 'ask' },
                        { title = 'Selalu analisis piksel', value = 'pixel' },
                    },
                },
                f:checkbox {
                    title = 'Idol Skin Guard asimetris (Orange Lum +30)',
                    value = bind('idolSkinGuard'),
                    font = '<system/small>',
                },
            },

            f:static_text {
                title = 'Tips ISO Tinggi (3200-12800): Jalankan AI Denoise bawaan Lightroom (Detail > Denoise...) terpisah pada RAW aktif agar batch LookMatch tetap cepat.',
                font = '<system/small>',
                text_color = LrColor(0.55, 0.55, 0.55),
                width_in_chars = 72,
                height_in_lines = 2,
            },
        }

        -- Panel bersama di bawah tab (Preview + Kekuatan + Efek Cepat + Grup Slider + Kulit + Simpan Preset)
        local sharedControls = f:column {
            spacing = 6,
            fill_horizontal = 1,

            -- Preview Sebelum Apply (US-09)
            f:group_box {
                title = 'Preview Simulasi (Sebelum Apply)',
                fill_horizontal = 1,
                spacing = 4,

                f:column {
                    fill_horizontal = 1,
                    spacing = 4,

                    f:view {
                        place = 'overlapping',
                        place_horizontal = 0.5,
                        width = 560,
                        height = 165,

                        f:picture {
                            value = bind('simPreviewPath'),
                            visible = bind('hasSimPreview'),
                            width = 560,
                            height = 165,
                            frame_width = 1,
                            frame_color = LrColor(0.35, 0.35, 0.35),
                            place_horizontal = 0.5,
                            place_vertical = 0.5,
                        },

                        f:picture {
                            value = bind('previewPath'),
                            visible = LrBinding.andAllKeys('hasPreview', LrBinding.negativeOfKey('hasSimPreview')),
                            width = 240,
                            height = 152,
                            frame_width = 1,
                            frame_color = LrColor(0.35, 0.35, 0.35),
                            place_horizontal = 0.5,
                            place_vertical = 0.5,
                        },

                        f:static_text {
                            title = bind('placeholderText'),
                            visible = LrBinding.andAllKeys(LrBinding.negativeOfKey('hasPreview'), LrBinding.negativeOfKey('hasSimPreview')),
                            alignment = 'center',
                            width = 520,
                            height_in_lines = 4,
                            font = '<system/small>',
                            text_color = LrColor(0.55, 0.55, 0.55),
                            place_horizontal = 0.5,
                            place_vertical = 0.5,
                        },
                    },

                    f:row {
                        spacing = f:control_spacing(),
                        fill_horizontal = 1,
                        f:push_button {
                            title = bind {
                                key = 'simPreviewBusy',
                                transform = function(busy)
                                    return busy and 'Merender Preview...' or 'Perbarui Preview'
                                end,
                            },
                            enabled = bind('canPreview'),
                            action = triggerSimulationPreview,
                        },
                        f:static_text {
                            title = bind('simPreviewStatus'),
                            font = '<system/small>',
                            text_color = LrColor(0.60, 0.60, 0.60),
                            fill_horizontal = 1,
                            truncation = 'tail',
                        },
                    },
                },
            },

            -- Slider Kekuatan
            f:row {
                spacing = f:label_spacing(),
                f:static_text {
                    title = 'Kekuatan:',
                    width = share('src_lbl'),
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

            -- Efek Cepat Idol (tanpa karakter `&` tunggal!)
            f:group_box {
                title = 'Efek Cepat Idol (Berlaku untuk Preset / Referensi)',
                fill_horizontal = 1,
                spacing = 4,

                f:column {
                    spacing = 4,
                    fill_horizontal = 1,
                    f:row {
                        spacing = 8,
                        fill_horizontal = 1,
                        f:static_text { title = 'Dreamy Glow:', width = share('mod_lbl_1'), alignment = 'right', font = '<system/small>' },
                        f:popup_menu {
                            value = bind('modDreamyGlow'),
                            width = 165,
                            font = '<system/small>',
                            items = {
                                { title = 'Off', value = 'off' },
                                { title = 'Halus (Clarity -12)', value = 'soft' },
                                { title = 'Kuat (Clarity -26)', value = 'strong' },
                            },
                        },
                        f:static_text { title = 'Porcelain Skin:', width = share('mod_lbl_2'), alignment = 'right', font = '<system/small>' },
                        f:popup_menu {
                            value = bind('modPorcelainSkin'),
                            fill_horizontal = 1,
                            font = '<system/small>',
                            items = {
                                { title = 'Off', value = 'off' },
                                { title = 'Natural (Calib + Lum)', value = 'natural' },
                                { title = 'Homma (Glass Skin)', value = 'homma' },
                            },
                        },
                    },
                    f:row {
                        spacing = 8,
                        fill_horizontal = 1,
                        f:static_text { title = 'LED Rescue:', width = share('mod_lbl_1'), alignment = 'right', font = '<system/small>' },
                        f:popup_menu {
                            value = bind('modLedRescue'),
                            width = 165,
                            font = '<system/small>',
                            items = {
                                { title = 'Off', value = 'off' },
                                { title = 'Otomatis (Auto LED)', value = 'auto' },
                                { title = 'Paksa (+Dehaze)', value = 'force' },
                            },
                        },
                        f:static_text { title = 'Matte Fade:', width = share('mod_lbl_2'), alignment = 'right', font = '<system/small>' },
                        f:popup_menu {
                            value = bind('modMatteFade'),
                            fill_horizontal = 1,
                            font = '<system/small>',
                            items = {
                                { title = 'Off', value = 'off' },
                                { title = 'Halus (Fade 12)', value = 'soft' },
                                { title = 'Kuat (Fade 22)', value = 'strong' },
                            },
                        },
                    },
                },
            },

            -- Grup Slider FR-10 (tanpa `&` tunggal)
            f:group_box {
                title = 'Tiru Grup Slider',
                fill_horizontal = 1,
                spacing = 4,

                f:column {
                    spacing = 4,
                    fill_horizontal = 1,
                    f:row {
                        spacing = 14,
                        f:checkbox {
                            title = 'Tone + Presence',
                            value = bind('groupTone'),
                            width = share('grp_1'),
                        },
                        f:checkbox {
                            title = 'White Balance',
                            value = bind('groupWb'),
                            width = share('grp_2'),
                        },
                        f:checkbox {
                            title = 'Color Grading + Calib',
                            value = bind('groupColorGrading'),
                        },
                    },
                    f:row {
                        spacing = 14,
                        f:checkbox {
                            title = 'HSL + Saturasi',
                            value = bind('groupHsl'),
                            width = share('grp_1'),
                        },
                        f:checkbox {
                            title = 'Grain / Vignette',
                            value = bind('groupEffects'),
                            width = share('grp_2'),
                        },
                        f:checkbox {
                            title = 'Lindungi warna kulit',
                            value = bind('skinProtectChecked'),
                        },
                    },
                },
            },

            -- Simpan juga sebagai Develop Preset (.xmp)
            f:row {
                spacing = f:label_spacing(),
                f:checkbox {
                    title = 'Simpan juga sebagai Preset (.xmp):',
                    value = bind('savePreset'),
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

        local contents = f:column {
            bind_to_object = props,
            spacing = 6,
            width = 605,

            f:tab_view {
                value = bind('activeTab'),
                fill_horizontal = 1,

                f:tab_view_item {
                    title = 'Preset Idol (Korea x JKT48)',
                    identifier = 'idol_preset',
                    idolPresetTabContent,
                },
                f:tab_view_item {
                    title = 'Foto Referensi',
                    identifier = 'reference',
                    referenceTabContent,
                },
                f:tab_view_item {
                    title = 'Lanjutan',
                    identifier = 'advanced',
                    advancedTabContent,
                },
            },

            sharedControls,

            f:separator { fill_horizontal = 1 },

            f:column {
                spacing = 2,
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
            title = 'LookMatch v1.5 — Idol Look Studio',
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

        dialogOpen = false

        if verb == 'ok' then
            local finalPath = trim(props.refPath)
            local finalStrength = clampStrength(props.strength)
            local finalPresetName = trim(props.presetName)
            local selectedPresetEntry = findPresetEntry(props.idolPresetId)

            prefs.sourceMode = props.sourceMode
            prefs.idolCategory = props.idolCategory
            prefs.idolPresetId = selectedPresetEntry.id
            prefs.autoAdapt = props.autoAdapt and true or false
            prefs.autoPreviewOnChange = props.autoPreviewOnChange and true or false
            prefs.modDreamyGlow = props.modDreamyGlow
            prefs.modPorcelainSkin = props.modPorcelainSkin
            prefs.modLedRescue = props.modLedRescue
            prefs.modMatteFade = props.modMatteFade
            if props.sourceMode == 'reference' and not props.useCatalogRef and finalPath ~= '' then
                prefs.lastRefPath = finalPath
            end
            prefs.strength = finalStrength
            prefs.groupTone = props.groupTone and true or false
            prefs.groupWb = props.groupWb and true or false
            prefs.groupColorGrading = props.groupColorGrading and true or false
            prefs.groupHsl = props.groupHsl and true or false
            prefs.groupEffects = props.groupEffects and true or false
            prefs.skinProtectMode = props.skinProtectMode
            prefs.idolSkinGuard = props.idolSkinGuard and true or false
            prefs.estimateV2 = props.estimateV2 and true or false
            prefs.useOptimizer = props.useOptimizer and true or false
            prefs.closedLoopMaxIters = tonumber(props.closedLoopMaxIters) or 0
            prefs.xmpBehavior = props.xmpBehavior
            prefs.showReport = props.showReport and true or false
            if props.savePreset and finalPresetName ~= '' then
                prefs.lastPresetName = finalPresetName
            end

            result = {
                sourceMode = props.sourceMode,
                idolCategory = props.idolCategory,
                idolPresetId = selectedPresetEntry.id,
                idolPresetName = selectedPresetEntry.name,
                autoAdapt = props.autoAdapt and true or false,
                modifiers = buildCurrentModifiersPayload(),
                refPath = finalPath,
                useCatalogRef = (props.sourceMode == 'reference') and (props.useCatalogRef and true or false),
                strength = finalStrength,
                groups = {
                    tone = props.groupTone and true or false,
                    wb = props.groupWb and true or false,
                    color_grading = props.groupColorGrading and true or false,
                    hsl = props.groupHsl and true or false,
                    effects = props.groupEffects and true or false,
                },
                skinProtectMode = props.skinProtectMode,
                idolSkinGuard = (props.sourceMode == 'idol_preset') or (props.idolSkinGuard and true or false),
                estimateV2 = props.estimateV2 and true or false,
                useOptimizer = props.useOptimizer and true or false,
                closedLoopMaxIters = (props.sourceMode == 'reference') and (tonumber(props.closedLoopMaxIters) or 0) or 0,
                xmpBehavior = props.xmpBehavior,
                showReport = props.showReport and true or false,
                savePreset = props.savePreset and true or false,
                presetName = finalPresetName,
            }
        end
    end)

    return result
end

return Dialog
