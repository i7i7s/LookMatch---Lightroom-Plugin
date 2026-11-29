--[[
    LookMatch.lua
    Menu utama: "LookMatch..." (v0.5 — Fase 3 Fitur P1)
    Alur end-to-end:
      1. Validasi foto terpilih (+ saring video + guard AI LrC 15.5)
      2. Tampilkan Dialog v0.5 (referensi disk / foto katalog pertama, kekuatan,
         5 grup slider FR-10, lindungi kulit FR-11, simpan preset FR-14, opsi lanjutan)
      3. Siapkan folder temp unik per sesi + cleanup handler otomatis
      4. Jika memakai referensi katalog (US-10), export preview 768px dari foto pertama
      5. Loop batch per foto (LrProgressScope cancelable di setiap tahap, isolasi error per foto):
         a. Ambil baseline photo:getDevelopSettings() + fileFormat (Mode A)
         b. Export preview 768px sRGB JPEG via LrExportSession
         c. Jalankan lookmatch.exe analyze (--ref-cache + options.json)
         d. Tangani XMP (US-12) sekali per sesi jika xmpBehavior == 'ask'
         e. Filter defensif & terapkan slider dalam 1 catalog:withWriteAccessDo (1x Ctrl+Z)
      6. Jika "Simpan sebagai Preset" aktif, buat file .xmp di folder "LookMatch"
      7. Tampilkan ringkasan batch matang ("18 berhasil, 2 gagal: ...")
]]

local LrApplication = import 'LrApplication'
local LrDate = import 'LrDate'
local LrDialogs = import 'LrDialogs'
local LrExportSession = import 'LrExportSession'
local LrFileUtils = import 'LrFileUtils'
local LrFunctionContext = import 'LrFunctionContext'
local LrPathUtils = import 'LrPathUtils'
local LrProgressScope = import 'LrProgressScope'
local LrTasks = import 'LrTasks'

local Dialog = dofile(LrPathUtils.child(_PLUGIN.path, 'Dialog.lua'))
local Engine = dofile(LrPathUtils.child(_PLUGIN.path, 'Engine.lua'))
local Preset = dofile(LrPathUtils.child(_PLUGIN.path, 'Preset.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

-- Salin baseline develop settings tingkat atas + tambahkan fileFormat agar engine deteksi RAW vs non-RAW
local function buildBaselinePayload(photo, fileFormat)
    local raw = photo:getDevelopSettings() or {}
    local payload = {}
    for k, v in pairs(raw) do
        payload[k] = v
    end
    payload.fileFormat = fileFormat or 'RAW'
    return payload
end

-- Export 1 foto ke JPEG sRGB 768px di folder kerja
local function exportPreview768(photo, destDir, progress)
    local exportSettings = {
        LR_format = 'JPEG',
        LR_jpeg_quality = 0.90,
        LR_export_colorSpace = 'sRGB',
        LR_size_doConstrain = true,
        LR_size_resizeType = 'longEdge',
        LR_size_maxHeight = 768,
        LR_size_maxWidth = 768,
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
    local iterOpts = progress and { progressScope = progress, stopIfCanceled = true } or {}
    for _, rendition in session:renditions(iterOpts) do
        if progress and progress:isCanceled() then
            return false, 'Dibatalkan oleh user.'
        end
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
    return false, errorMsg or 'Export preview gagal tanpa pesan detail.'
end

local function buildOptions(userChoice, useXmp)
    local skinOpt = 'auto'
    if userChoice.skinProtectMode == 'on' then
        skinOpt = true
    elseif userChoice.skinProtectMode == 'off' then
        skinOpt = false
    else
        skinOpt = 'auto'
    end

    local g = userChoice.groups or {}
    return {
        strength = (userChoice.strength or 80) / 100.0,
        skin_protect = skinOpt,
        use_xmp = useXmp and true or false,
        groups = {
            tone = g.tone and true or false,
            wb = g.wb and true or false,
            color_grading = g.color_grading and true or false,
            hsl = g.hsl and true or false,
            effects = g.effects and true or false,
        },
    }
end

local function createUniqueSessionDir()
    local tempRoot = LrPathUtils.getStandardFilePath('temp')
    local seed = math.floor((LrDate.currentTime() * 1000) % 2147483647)
    math.randomseed(seed)
    local suffix = string.format('%s_%06d', os.date('%Y%m%d_%H%M%S'), math.random(0, 999999))
    local dirPath = LrPathUtils.child(tempRoot, 'LookMatch_Session_' .. suffix)
    local attempt = 1
    while LrFileUtils.exists(dirPath) do
        dirPath = LrPathUtils.child(tempRoot, string.format('LookMatch_Session_%s_%d', suffix, attempt))
        attempt = attempt + 1
    end
    LrFileUtils.createAllDirectories(dirPath)
    return dirPath
end

local function formatErrorList(errorEntries, maxShown)
    local limit = maxShown or 8
    local lines = {}
    for idx = 1, math.min(#errorEntries, limit) do
        table.insert(lines, '• ' .. errorEntries[idx])
    end
    if #errorEntries > limit then
        table.insert(lines, string.format('... dan %d error lainnya (lihat LookMatch.log).', #errorEntries - limit))
    end
    return table.concat(lines, '\n')
end

LrTasks.startAsyncTask(function()
    LrFunctionContext.callWithContext('LookMatchMain', function(context)
        logger:info('=== LookMatch v0.5 dimulai ===')

        local catalog = LrApplication.activeCatalog()
        local selected = catalog:getTargetPhotos()
        if not selected or #selected == 0 then
            LrDialogs.message(
                'LookMatch: Tidak Ada Foto Terpilih',
                'Silakan pilih minimal 1 foto (RAW/JPEG/DNG) di Library atau Filmstrip terlebih dahulu.',
                'warning'
            )
            return
        end

        -- Saring file video (hanya foto yang dapat di-develop)
        local rawMetaAll = catalog:batchGetRawMetadata(selected, { 'isVideo', 'fileFormat' })
        local fmtMetaAll = catalog:batchGetFormattedMetadata(selected, { 'fileName' })
        local photos = {}
        local skippedVideos = 0
        for _, photo in ipairs(selected) do
            local meta = rawMetaAll[photo]
            if meta and meta.isVideo then
                skippedVideos = skippedVideos + 1
            else
                table.insert(photos, photo)
            end
        end

        if #photos == 0 then
            LrDialogs.message(
                'LookMatch: Tidak Ada Foto yang Didukung',
                'Semua item terpilih adalah file video. Pilih minimal 1 foto RAW, DNG, atau JPEG.',
                'warning'
            )
            return
        end

        local firstPhotoName = (fmtMetaAll[photos[1]] and fmtMetaAll[photos[1]].fileName) or 'Foto #1'

        -- Tampilkan Dialog v0.5
        local userChoice = Dialog.show({
            photoCount = #photos,
            skippedVideoCount = skippedVideos,
            firstPhotoName = firstPhotoName,
            canUseCatalogRef = (#photos >= 2),
        })
        if not userChoice then
            logger:info('LookMatch dibatalkan oleh user di dialog.')
            return
        end

        -- Verifikasi ketersediaan executable engine sebelum memodifikasi apa pun (NFR-05)
        local exePath, exeExists = Engine.getExecutablePath()
        if not exeExists then
            logger:errorf('Engine tidak ditemukan di: %s', tostring(exePath))
            LrDialogs.message(
                'LookMatch: Engine Tidak Ditemukan',
                string.format(
                    'File engine LookMatch tidak ditemukan di:\n%s\n\n' ..
                    'Pastikan folder bin/win/ lengkap dan tidak diblokir antivirus.\n' ..
                    'Tidak ada foto yang diubah.',
                    tostring(exePath)
                ),
                'critical'
            )
            return
        end

        -- Pisahkan foto referensi bila mode US-10 (referensi dari katalog) dipilih
        local catalogRefPhoto = nil
        local targetPhotos = photos
        if userChoice.useCatalogRef then
            if #photos < 2 then
                LrDialogs.message(
                    'LookMatch: Butuh Minimal 2 Foto',
                    'Opsi "Pakai foto terpilih pertama sebagai referensi" membutuhkan minimal 2 foto terpilih.',
                    'warning'
                )
                return
            end
            catalogRefPhoto = photos[1]
            targetPhotos = {}
            for idx = 2, #photos do
                table.insert(targetPhotos, photos[idx])
            end
        end

        -- Guard AI Lightroom Classic 15.5 (SDK 15.3): lewati foto target yang sedang dikunci AI Denoise/Enhance
        local lockedCount = 0
        if type(catalog.getPhotosAvailableForEditing) == 'function' then
            local okAvail, availablePhotos, unavailablePhotos = LrTasks.pcall(function()
                return catalog:getPhotosAvailableForEditing(targetPhotos)
            end)
            if okAvail and type(availablePhotos) == 'table' then
                targetPhotos = availablePhotos
                if type(unavailablePhotos) == 'table' then
                    lockedCount = #unavailablePhotos
                end
            end
        end

        if #targetPhotos == 0 then
            LrDialogs.message(
                'LookMatch: Foto Sedang Diproses AI',
                'Semua foto target terpilih sedang dikunci oleh proses AI Lightroom di background. Tunggu selesai lalu coba lagi.',
                'warning'
            )
            return
        end

        -- Buat folder temp unik per sesi & daftarkan cleanup handler (selalu jalan walau error/cancel)
        local sessionDir = createUniqueSessionDir()
        logger:infof('Folder temp sesi dibuat: %s', sessionDir)

        context:addCleanupHandler(function()
            if sessionDir and LrFileUtils.exists(sessionDir) then
                local okDel, delErr = LrTasks.pcall(LrFileUtils.delete, sessionDir)
                if okDel then
                    logger:infof('Folder temp sesi dibersihkan: %s', sessionDir)
                else
                    logger:warnf('Gagal menghapus folder temp sesi %s: %s', sessionDir, tostring(delErr))
                end
            end
        end)

        local total = #targetPhotos
        local progress = LrProgressScope {
            title = 'LookMatch',
            caption = 'Menyiapkan referensi...',
            functionContext = context,
        }
        progress:setCancelable(true)

        -- Siapkan path referensi (dari file disk atau export foto pertama katalog)
        local refPath = userChoice.refPath
        local refBaseName = LrPathUtils.leafName(refPath) or 'Referensi'
        if catalogRefPhoto then
            progress:setCaption('Mengekspor referensi dari katalog: ' .. firstPhotoName .. '...')
            local refWorkDir = LrPathUtils.child(sessionDir, 'catalog_ref')
            LrFileUtils.createAllDirectories(refWorkDir)
            local okRefExp, refPathOrErr = exportPreview768(catalogRefPhoto, refWorkDir, progress)
            if progress:isCanceled() then
                progress:done()
                LrDialogs.showBezel('LookMatch dibatalkan — tidak ada foto yang diubah.', 2.0)
                return
            end
            if not okRefExp then
                progress:done()
                logger:errorf('Gagal export referensi dari katalog (%s): %s', firstPhotoName, tostring(refPathOrErr))
                LrDialogs.message(
                    'LookMatch: Gagal Mengekspor Referensi Katalog',
                    string.format('Foto pertama (%s) gagal diekspor sebagai referensi:\n%s\n\nTidak ada foto yang diubah.', firstPhotoName, tostring(refPathOrErr)),
                    'critical'
                )
                return
            end
            refPath = refPathOrErr
            refBaseName = firstPhotoName
            logger:infof('Referensi katalog diekspor: %s -> %s', firstPhotoName, refPath)
        end

        local historyName = 'LookMatch: ' .. refBaseName
        local refCachePath = LrPathUtils.child(sessionDir, 'ref_cache.npz')

        local useXmpForBatch = (not catalogRefPhoto) and (userChoice.xmpBehavior ~= 'pixel')
        local xmpAsked = false
        local appliedCount = 0
        local processedCount = 0
        local canceled = false
        local fatalError = nil
        local errorEntries = {}
        local lastSource = 'pixel'
        local firstAppliedSettings = nil
        local tStart = LrDate.currentTime()

        for i, photo in ipairs(targetPhotos) do
            if progress:isCanceled() then
                canceled = true
                logger:infof('Batch dibatalkan oleh user sebelum foto %d/%d.', i, total)
                break
            end

            local fileName = (fmtMetaAll[photo] and fmtMetaAll[photo].fileName) or string.format('Foto #%d', i)
            local fileFormat = (rawMetaAll[photo] and rawMetaAll[photo].fileFormat) or 'RAW'
            local photoWorkDir = LrPathUtils.child(sessionDir, string.format('p_%04d', i))

            local photoOk = false
            local photoErr = nil
            local shouldAbortBatch = false

            -- Bungkus seluruh pemrosesan 1 foto dengan LrTasks.pcall agar error satu foto tidak menghentikan foto lain
            local okStep, stepErr = LrTasks.pcall(function()
                LrFileUtils.createAllDirectories(photoWorkDir)

                -- 1. Ambil baseline (Mode A, PRD §8)
                progress:setCaption(string.format('Foto %d/%d: %s — membaca baseline...', i, total, fileName))
                local baselinePayload = buildBaselinePayload(photo, fileFormat)

                if progress:isCanceled() then
                    canceled = true
                    return
                end

                -- 2. Export preview 768 px sRGB ke folder temp sesi
                progress:setCaption(string.format('Foto %d/%d: %s — export preview 768 px...', i, total, fileName))
                local okExport, exportedPathOrErr = exportPreview768(photo, photoWorkDir, progress)
                if progress:isCanceled() then
                    canceled = true
                    return
                end
                if not okExport then
                    photoErr = 'Export preview gagal: ' .. tostring(exportedPathOrErr)
                    return
                end

                -- 3. Panggil engine lewat LrTasks.execute (dengan --ref-cache untuk batch)
                progress:setCaption(string.format('Foto %d/%d: %s — analisis warna...', i, total, fileName))
                local okEng, resultOrErr, exitCode = Engine.analyze({
                    refPath = refPath,
                    targetPath = exportedPathOrErr,
                    baselineTable = baselinePayload,
                    optionsTable = buildOptions(userChoice, useXmpForBatch),
                    workDir = photoWorkDir,
                    refCachePath = refCachePath,
                })

                if progress:isCanceled() then
                    canceled = true
                    return
                end

                if not okEng then
                    photoErr = tostring(resultOrErr)
                    if exitCode == -1 or (i == 1 and exitCode == 2 and LrFileUtils.exists(refPath) ~= 'file') then
                        shouldAbortBatch = true
                        fatalError = photoErr
                    end
                    return
                end

                local result = resultOrErr

                -- 4. Jalur metadata XMP (US-12 / FR-04 & FR-05)
                if result.source == 'xmp' and not xmpAsked then
                    xmpAsked = true
                    local confirmChoice = LrDialogs.confirm(
                        'Metadata Lightroom Ditemukan',
                        'Referensi ini punya settingan Lightroom asli. Pakai itu?',
                        'Pakai Settingan Asli',
                        'Analisis Piksel',
                        'Batal'
                    )
                    if confirmChoice == 'other' then
                        canceled = true
                        logger:info('User membatalkan saat konfirmasi metadata XMP.')
                        return
                    elseif confirmChoice == 'cancel' then
                        useXmpForBatch = false
                        logger:info('User memilih analisis piksel (mengabaikan metadata XMP).')
                        progress:setCaption(string.format('Foto %d/%d: %s — analisis piksel...', i, total, fileName))
                        local okPix, pixResultOrErr = Engine.analyze({
                            refPath = refPath,
                            targetPath = exportedPathOrErr,
                            baselineTable = baselinePayload,
                            optionsTable = buildOptions(userChoice, false),
                            workDir = photoWorkDir,
                            refCachePath = refCachePath,
                        })
                        if progress:isCanceled() then
                            canceled = true
                            return
                        end
                        if not okPix then
                            photoErr = tostring(pixResultOrErr)
                            return
                        end
                        result = pixResultOrErr
                    else
                        logger:info('User memilih memakai settingan Lightroom asli (XMP).')
                    end
                end

                -- 5. Filter defensif berdasar group_keys dari engine & terapkan dalam 1 transaksi write (1x Ctrl+Z)
                lastSource = tostring(result.source or 'pixel')
                if type(result.warnings) == 'table' then
                    for _, w in ipairs(result.warnings) do
                        logger:warnf('[%s] Engine warning: %s', fileName, tostring(w))
                    end
                end

                local groupKeys = (type(result.meta) == 'table') and result.meta.group_keys or nil
                local applySettings, paramCount = Engine.sanitizeSettingsForApply(
                    result.settings,
                    userChoice.groups,
                    groupKeys
                )
                if paramCount == 0 then
                    photoErr = 'Tidak ada slider yang berubah pada grup yang dipilih.'
                    return
                end

                if progress:isCanceled() then
                    canceled = true
                    return
                end

                progress:setCaption(string.format('Foto %d/%d: %s — menerapkan slider...', i, total, fileName))
                local writeStatus = catalog:withWriteAccessDo(historyName, function()
                    photo:applyDevelopSettings(applySettings, historyName)
                    if type(photo.needsUpdateAISettings) == 'function'
                        and type(photo.updateAISettings) == 'function'
                    then
                        local okNeed, needsUpd = LrTasks.pcall(function()
                            return photo:needsUpdateAISettings()
                        end)
                        if okNeed and needsUpd then
                            LrTasks.pcall(function()
                                photo:updateAISettings()
                            end)
                        end
                    end
                end, { timeout = 15 })

                if writeStatus == 'executed' then
                    photoOk = true
                    appliedCount = appliedCount + 1
                    if not firstAppliedSettings then
                        firstAppliedSettings = applySettings
                    end
                    local skinApplied = (type(result.meta) == 'table') and result.meta.skin_protect_applied or false
                    logger:infof(
                        '[%d/%d] %s berhasil (%d slider, source=%s, skinProtect=%s, confidence=%s)',
                        i,
                        total,
                        fileName,
                        paramCount,
                        lastSource,
                        tostring(skinApplied),
                        tostring(result.confidence)
                    )
                else
                    photoErr = 'Lightroom menolak akses tulis katalog (status: ' .. tostring(writeStatus) .. ').'
                end
            end)

            -- Bersihkan temp per-foto segera agar penggunaan disk minimal saat batch 50+ foto
            LrTasks.pcall(LrFileUtils.delete, photoWorkDir)

            if canceled then
                logger:infof('Batch dihentikan oleh user pada foto %d/%d.', i, total)
                break
            end

            processedCount = processedCount + 1
            if not okStep then
                photoErr = 'Error internal: ' .. tostring(stepErr)
            end
            if not photoOk and photoErr then
                logger:errorf('[%d/%d] %s gagal (foto tidak diubah): %s', i, total, fileName, photoErr)
                table.insert(errorEntries, string.format('%s: %s', fileName, photoErr))
            end

            progress:setPortionComplete(i, total)
            LrTasks.yield()

            if shouldAbortBatch then
                break
            end
        end

        -- 6. Simpan Develop Preset .xmp di folder "LookMatch" bila diminta (FR-14)
        local presetSavedInfo = nil
        local presetError = nil
        if userChoice.savePreset and firstAppliedSettings and not fatalError then
            progress:setCaption('Menyimpan Develop Preset "' .. userChoice.presetName .. '"...')
            local presetWorkDir = LrPathUtils.child(sessionDir, 'preset_export')
            LrFileUtils.createAllDirectories(presetWorkDir)
            local okPreset, presetRes = Preset.save(firstAppliedSettings, userChoice.presetName, presetWorkDir)
            if okPreset then
                presetSavedInfo = presetRes
            else
                presetError = tostring(presetRes)
                logger:errorf('Gagal menyimpan preset: %s', presetError)
            end
        end

        progress:done()

        local elapsed = LrDate.currentTime() - tStart
        local avgSec = appliedCount > 0 and (elapsed / appliedCount) or 0
        local failedCount = #errorEntries
        logger:infof(
            '=== LookMatch v0.5 selesai: %d berhasil, %d gagal, %d diproses dari %d, %d terkunci AI, durasi %.2fs ===',
            appliedCount,
            failedCount,
            processedCount,
            total,
            lockedCount,
            elapsed
        )

        local presetSummary = ''
        if presetSavedInfo then
            presetSummary = string.format(
                '\nPreset tersimpan: "%s" (folder %s)\nFile: %s\n(Jika belum muncul di panel Presets, restart Lightroom Classic.)',
                presetSavedInfo.name,
                presetSavedInfo.group,
                presetSavedInfo.path
            )
        elseif presetError then
            presetSummary = '\nPeringatan preset gagal disimpan: ' .. presetError
        end

        -- 7. Ringkasan batch matang di akhir ("18 berhasil, 2 gagal: ...")
        if appliedCount == 0 and (failedCount > 0 or fatalError) then
            local errBody = fatalError or formatErrorList(errorEntries, 8)
            LrDialogs.message(
                'LookMatch: Gagal Menerapkan Color Grading',
                string.format('0 berhasil, %d gagal:\n%s\n\nTidak ada foto yang diubah.', math.max(1, failedCount), errBody),
                'critical'
            )
        elseif canceled then
            local remaining = math.max(0, total - processedCount)
            if appliedCount > 0 or failedCount > 0 then
                local body = string.format(
                    'Batch dibatalkan di tengah proses.\n%d berhasil, %d gagal, %d belum diproses.',
                    appliedCount,
                    failedCount,
                    remaining
                )
                if failedCount > 0 then
                    body = body .. '\n\nRincian gagal:\n' .. formatErrorList(errorEntries, 5)
                end
                body = body .. presetSummary .. '\n\nTekan Ctrl+Z untuk membatalkan foto yang sudah diterapkan.'
                LrDialogs.message('LookMatch Dibatalkan', body, 'info')
            else
                LrDialogs.showBezel('LookMatch dibatalkan — tidak ada foto yang diubah.', 2.0)
            end
        elseif failedCount > 0 then
            local body = string.format(
                '%d berhasil, %d gagal:\n%s\n\nDurasi: %.1f detik.%s',
                appliedCount,
                failedCount,
                formatErrorList(errorEntries, 8),
                elapsed,
                presetSummary
            )
            LrDialogs.message('LookMatch Selesai dengan Peringatan', body, 'warning')
        elseif total == 1 and not presetSavedInfo and not presetError then
            local modeLabel = (lastSource == 'xmp') and 'XMP Asli' or 'Analisis Piksel'
            LrDialogs.showBezel(
                string.format('LookMatch diterapkan (%s, %d%%) — Ctrl+Z untuk batal', modeLabel, userChoice.strength),
                3.0
            )
        else
            local modeLabel = (lastSource == 'xmp') and 'Metadata XMP Asli' or 'Analisis Piksel'
            local extra = lockedCount > 0 and string.format('\nDilewati (sedang diproses AI): %d foto', lockedCount) or ''
            LrDialogs.message(
                'LookMatch Selesai',
                string.format(
                    '%d berhasil, 0 gagal (%s, kekuatan %d%%).\n' ..
                    'Durasi total: %.1f detik (%.2f detik/foto).%s%s\n\n' ..
                    'History tercatat sebagai "%s". Tekan Ctrl+Z untuk membatalkan.',
                    appliedCount,
                    modeLabel,
                    userChoice.strength,
                    elapsed,
                    avgSec,
                    extra,
                    presetSummary,
                    historyName
                ),
                'info'
            )
        end
    end)
end, 'LookMatch')
