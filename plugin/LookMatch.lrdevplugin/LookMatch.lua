--[[
    LookMatch.lua
    Menu utama: "LookMatch..." (v1.5 — Idol Look Studio Korea x JKT48 + Mode Foto Referensi v1.0)
    Mendukung dua mode sumber:
      - Mode Foto Referensi (v1.0 utuh): analisis piksel + Optimizer SWD + Closed-Loop FR-15
        + XMP shortcut + opsi parameter v2+ (Clarity2012 & RGB curves) + Efek Cepat Idol.
      - Mode Preset Idol (Korea x JKT48): 10 Preset terkurasi + Auto-Adaptasi Pencahayaan Target
        (low-light, spotlight/backlit, LED cast) + 4 Efek Cepat Idol + Idol Skin Guard asimetris.
    Keduanya mendukung batch cancelable, Preview US-09, Develop Preset .xmp (FR-14),
    Laporan Slider + Scene (FR-16), dan 1x Ctrl+Z Undo.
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
local Report = dofile(LrPathUtils.child(_PLUGIN.path, 'Report.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local function buildBaselinePayload(photo, fileFormat)
    local raw = photo:getDevelopSettings() or {}
    local payload = {}
    for k, v in pairs(raw) do
        payload[k] = v
    end
    payload.fileFormat = fileFormat or 'RAW'
    return payload
end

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
    local m = userChoice.modifiers or {}
    return {
        strength = (userChoice.strength or 80) / 100.0,
        skin_protect = skinOpt,
        idol_skin_guard = (userChoice.idolSkinGuard == true),
        auto_adapt = (userChoice.autoAdapt ~= false),
        estimate_v2 = (userChoice.estimateV2 == true),
        use_xmp = useXmp and true or false,
        optimize = (userChoice.useOptimizer ~= false),
        modifiers = {
            dreamy_glow = m.dreamy_glow or 'off',
            porcelain_skin = m.porcelain_skin or 'off',
            led_rescue = m.led_rescue or 'off',
            matte_fade = m.matte_fade or 'off',
        },
        groups = {
            tone = g.tone and true or false,
            wb = g.wb and true or false,
            color_grading = g.color_grading and true or false,
            hsl = g.hsl and true or false,
            effects = g.effects and true or false,
        },
    }
end

local function applySettingsToPhoto(catalog, photo, settings, historyName)
    return catalog:withWriteAccessDo(historyName, function()
        photo:applyDevelopSettings(settings, historyName)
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
        logger:info('=== LookMatch v1.5 dimulai ===')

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
        local firstFormat = (rawMetaAll[photos[1]] and rawMetaAll[photos[1]].fileFormat) or 'RAW'
        local secondPhoto = (#photos >= 2) and photos[2] or nil
        local secondFormat = (secondPhoto and rawMetaAll[secondPhoto] and rawMetaAll[secondPhoto].fileFormat) or 'RAW'

        -- Tampilkan Dialog v1.0 (termasuk Preview Simulasi US-09)
        local userChoice = Dialog.show({
            photoCount = #photos,
            skippedVideoCount = skippedVideos,
            firstPhotoName = firstPhotoName,
            canUseCatalogRef = (#photos >= 2),
            previewTargetPhoto = photos[1],
            previewTargetFormat = firstFormat,
            catalogRefPhoto = photos[1],
            secondTargetPhoto = secondPhoto,
            secondTargetFormat = secondFormat,
        })
        if not userChoice then
            logger:info('LookMatch dibatalkan oleh user di dialog.')
            return
        end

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

        local isIdolPresetMode = (userChoice.sourceMode == 'idol_preset')
        local catalogRefPhoto = nil
        local targetPhotos = photos
        if (not isIdolPresetMode) and userChoice.useCatalogRef then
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

        -- Guard AI Lightroom Classic 15.5 (SDK 15.3)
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
            title = isIdolPresetMode and 'LookMatch v1.5 — Idol Look Studio' or 'LookMatch v1.5',
            caption = isIdolPresetMode and 'Menyiapkan Preset Idol Adaptif...' or 'Menyiapkan referensi...',
            functionContext = context,
        }
        progress:setCancelable(true)

        local refPath = userChoice.refPath
        local refBaseName = isIdolPresetMode
            and (userChoice.idolPresetName or userChoice.idolPresetId or 'Idol Preset')
            or (LrPathUtils.leafName(refPath) or 'Referensi')
        if (not isIdolPresetMode) and catalogRefPhoto then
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
        end

        local historyName = isIdolPresetMode and ('LookMatch Idol: ' .. refBaseName) or ('LookMatch: ' .. refBaseName)
        local refCachePath = LrPathUtils.child(sessionDir, 'ref_cache.npz')

        local useXmpForBatch = (not isIdolPresetMode) and (not catalogRefPhoto) and (userChoice.xmpBehavior ~= 'pixel')
        local xmpAsked = false
        local appliedCount = 0
        local processedCount = 0
        local canceled = false
        local fatalError = nil
        local errorEntries = {}
        local lastSource = 'pixel'
        local firstAppliedSettings = nil
        local firstReportInfo = nil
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

            local okStep, stepErr = LrTasks.pcall(function()
                LrFileUtils.createAllDirectories(photoWorkDir)

                -- 1. Baca baseline (Mode A, PRD §8)
                progress:setCaption(string.format('Foto %d/%d: %s — membaca baseline...', i, total, fileName))
                local baselinePayload = buildBaselinePayload(photo, fileFormat)
                if progress:isCanceled() then canceled = true; return end

                -- 2. Export preview 768 px sRGB
                progress:setCaption(string.format('Foto %d/%d: %s — export preview 768 px...', i, total, fileName))
                local okExport, exportedPathOrErr = exportPreview768(photo, photoWorkDir, progress)
                if progress:isCanceled() then canceled = true; return end
                if not okExport then
                    photoErr = 'Export preview gagal: ' .. tostring(exportedPathOrErr)
                    return
                end

                -- 3. Analisis awal: Preset Idol Adaptif ATAU Foto Referensi (v1 + SWD Optimizer)
                local optsTable = buildOptions(userChoice, useXmpForBatch)
                local okEng, resultOrErr, exitCode
                if isIdolPresetMode then
                    progress:setCaption(string.format('Foto %d/%d: %s — adaptasi Preset Idol...', i, total, fileName))
                    okEng, resultOrErr, exitCode = Engine.applyPreset({
                        presetId = userChoice.idolPresetId,
                        targetPath = exportedPathOrErr,
                        baselineTable = baselinePayload,
                        optionsTable = optsTable,
                        workDir = photoWorkDir,
                    })
                else
                    progress:setCaption(string.format('Foto %d/%d: %s — analisis & optimasi warna...', i, total, fileName))
                    okEng, resultOrErr, exitCode = Engine.analyze({
                        refPath = refPath,
                        targetPath = exportedPathOrErr,
                        baselineTable = baselinePayload,
                        optionsTable = optsTable,
                        workDir = photoWorkDir,
                        refCachePath = refCachePath,
                    })
                end
                if progress:isCanceled() then canceled = true; return end
                if not okEng then
                    photoErr = tostring(resultOrErr)
                    if exitCode == -1 or ((not isIdolPresetMode) and i == 1 and exitCode == 2 and LrFileUtils.exists(refPath) ~= 'file') then
                        shouldAbortBatch = true
                        fatalError = photoErr
                    end
                    return
                end

                local result = resultOrErr

                -- 4. Jalur metadata XMP (US-12 / FR-04 & FR-05, khusus Mode Foto Referensi)
                if (not isIdolPresetMode) and result.source == 'xmp' and not xmpAsked then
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
                        return
                    elseif confirmChoice == 'cancel' then
                        useXmpForBatch = false
                        optsTable = buildOptions(userChoice, false)
                        progress:setCaption(string.format('Foto %d/%d: %s — analisis piksel...', i, total, fileName))
                        local okPix, pixResultOrErr = Engine.analyze({
                            refPath = refPath,
                            targetPath = exportedPathOrErr,
                            baselineTable = baselinePayload,
                            optionsTable = optsTable,
                            workDir = photoWorkDir,
                            refCachePath = refCachePath,
                        })
                        if progress:isCanceled() then canceled = true; return end
                        if not okPix then
                            photoErr = tostring(pixResultOrErr)
                            return
                        end
                        result = pixResultOrErr
                    end
                end

                lastSource = tostring(result.source or 'pixel')
                local warningsList = (type(result.warnings) == 'table') and result.warnings or {}
                for _, w in ipairs(warningsList) do
                    logger:warnf('[%s] Engine warning: %s', fileName, tostring(w))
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

                if progress:isCanceled() then canceled = true; return end

                -- 5. Terapkan slider awal
                progress:setCaption(string.format('Foto %d/%d: %s — menerapkan slider...', i, total, fileName))
                local writeStatus = applySettingsToPhoto(catalog, photo, applySettings, historyName)
                if writeStatus ~= 'executed' then
                    photoErr = 'Lightroom menolak akses tulis katalog (status: ' .. tostring(writeStatus) .. ').'
                    return
                end

                -- 6. Closed-Loop Refinement (FR-15): khusus Mode Foto Referensi
                local finalAppliedSettings = applySettings
                local maxClIters = tonumber(userChoice.closedLoopMaxIters) or 0
                local clEnabled = (not isIdolPresetMode) and (maxClIters > 0) and (lastSource == 'pixel') and ((userChoice.strength or 0) > 0)
                local clSummary = {
                    enabled = clEnabled,
                    iterations = 0,
                    initialSwd = nil,
                    finalSwd = nil,
                    reason = '',
                }

                if clEnabled and not progress:isCanceled() then
                    local bestSettings = applySettings
                    local bestSwd = nil
                    local prevSwd = nil
                    local currSettings = applySettings

                    for iter = 1, maxClIters do
                        if progress:isCanceled() then
                            canceled = true
                            break
                        end

                        local clDir = LrPathUtils.child(photoWorkDir, string.format('cl_%d', iter))
                        LrFileUtils.createAllDirectories(clDir)

                        progress:setCaption(string.format('Foto %d/%d: %s — closed-loop %d/%d (export render Lightroom)...', i, total, fileName, iter, maxClIters))
                        local okClExp, clRenderPathOrErr = exportPreview768(photo, clDir, progress)
                        if progress:isCanceled() then canceled = true; break end
                        if not okClExp then
                            clSummary.reason = 'Export ulang closed-loop gagal: ' .. tostring(clRenderPathOrErr)
                            logger:warnf('[%s] %s', fileName, clSummary.reason)
                            break
                        end

                        progress:setCaption(string.format('Foto %d/%d: %s — closed-loop %d/%d (koreksi selisih Adobe)...', i, total, fileName, iter, maxClIters))
                        local okRef, refResOrErr = Engine.refine({
                            refPath = refPath,
                            renderedPath = clRenderPathOrErr,
                            currentSettings = currSettings,
                            baselineTable = baselinePayload,
                            optionsTable = optsTable,
                            workDir = clDir,
                            refCachePath = refCachePath,
                            prevSwd = prevSwd,
                        })
                        if progress:isCanceled() then canceled = true; break end
                        if not okRef then
                            clSummary.reason = tostring(refResOrErr)
                            logger:warnf('[%s] Closed-loop iter %d dilewati: %s', fileName, iter, clSummary.reason)
                            break
                        end

                        local rInfo = refResOrErr.refine or {}
                        local currSwd = tonumber(rInfo.current_swd)
                        if currSwd then
                            if not clSummary.initialSwd then
                                clSummary.initialSwd = currSwd
                                bestSwd = currSwd
                                clSummary.finalSwd = currSwd
                            elseif currSwd < bestSwd then
                                bestSwd = currSwd
                                bestSettings = currSettings
                                clSummary.finalSwd = currSwd
                            else
                                -- Overshoot guard: render Lightroom malah menjauh -> kembalikan state terbaik
                                logger:infof('[%s] Closed-loop overshoot guard (SWD %.3f > terbaik %.3f), mengembalikan state terbaik.', fileName, currSwd, bestSwd)
                                applySettingsToPhoto(catalog, photo, bestSettings, historyName)
                                finalAppliedSettings = bestSettings
                                clSummary.reason = 'Berhenti lebih awal (overshoot guard menjaga hasil terbaik).'
                                break
                            end
                        end

                        if not rInfo.should_apply or rInfo.converged then
                            clSummary.reason = tostring(rInfo.reason or 'Sudah konvergen.')
                            logger:infof('[%s] Closed-loop berhenti pada iter %d: %s', fileName, iter, clSummary.reason)
                            break
                        end

                        local refGroupKeys = (type(refResOrErr.meta) == 'table') and refResOrErr.meta.group_keys or groupKeys
                        local refinedClean, refParamCount = Engine.sanitizeSettingsForApply(
                            refResOrErr.settings,
                            userChoice.groups,
                            refGroupKeys
                        )
                        if refParamCount == 0 then
                            break
                        end

                        progress:setCaption(string.format('Foto %d/%d: %s — closed-loop %d/%d (menerapkan koreksi)...', i, total, fileName, iter, maxClIters))
                        local refWriteStatus = applySettingsToPhoto(catalog, photo, refinedClean, historyName)
                        if refWriteStatus == 'executed' then
                            clSummary.iterations = clSummary.iterations + 1
                            currSettings = refinedClean
                            finalAppliedSettings = refinedClean
                            prevSwd = currSwd
                            if tonumber(rInfo.predicted_swd) then
                                clSummary.finalSwd = tonumber(rInfo.predicted_swd)
                            end
                            clSummary.reason = tostring(rInfo.reason or '')
                            logger:infof('[%s] Closed-loop iter %d diterapkan (SWD %.3f -> pred %.3f)', fileName, iter, currSwd or 0, tonumber(rInfo.predicted_swd) or 0)
                        else
                            clSummary.reason = 'Gagal menerapkan koreksi closed-loop.'
                            break
                        end
                    end
                end

                photoOk = true
                appliedCount = appliedCount + 1
                if not firstAppliedSettings then
                    firstAppliedSettings = finalAppliedSettings
                end

                local metaTbl = (type(result.meta) == 'table') and result.meta or {}
                local skinApplied = metaTbl.skin_protect_applied or false
                local skinFraction = metaTbl.skin_fraction or 0

                if not firstReportInfo then
                    firstReportInfo = {
                        photoName = fileName,
                        refName = refBaseName,
                        source = lastSource,
                        optimizerEnabled = userChoice.useOptimizer,
                        strength = userChoice.strength,
                        confidence = result.confidence,
                        warnings = warningsList,
                        skinProtectApplied = skinApplied,
                        skinFraction = skinFraction,
                        idolSkinGuard = metaTbl.idol_skin_guard or userChoice.idolSkinGuard,
                        scene = metaTbl.scene,
                        modifiers = metaTbl.modifiers,
                        baselineSettings = baselinePayload,
                        appliedSettings = finalAppliedSettings,
                        closedLoop = clSummary,
                    }
                end

                logger:infof(
                    '[%d/%d] %s berhasil (source=%s, cl_iters=%d, skinProtect=%s, confidence=%s)',
                    i,
                    total,
                    fileName,
                    lastSource,
                    clSummary.iterations,
                    tostring(skinApplied),
                    tostring(result.confidence)
                )
            end)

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

        -- Simpan Develop Preset .xmp bila diminta (FR-14)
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
            '=== LookMatch v1.5 selesai: %d berhasil, %d gagal, %d diproses dari %d, %d terkunci AI, durasi %.2fs ===',
            appliedCount,
            failedCount,
            processedCount,
            total,
            lockedCount,
            elapsed
        )

        if firstReportInfo then
            firstReportInfo.elapsedSeconds = elapsed
            firstReportInfo.presetSavedInfo = presetSavedInfo
            firstReportInfo.presetError = presetError
            if total > 1 then
                firstReportInfo.batchSummary = string.format(
                    '%d berhasil, %d gagal dari %d foto (%.2f dtk/foto)',
                    appliedCount,
                    failedCount,
                    total,
                    avgSec
                )
            end
        end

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

        -- 7. Tampilkan ringkasan / dialog Laporan Slider (FR-16)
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
            if firstReportInfo then
                local btn = LrDialogs.confirm('LookMatch Selesai dengan Peringatan', body, 'Lihat Laporan', 'Tutup')
                if btn == 'ok' then
                    Report.showDialog(firstReportInfo)
                end
            else
                LrDialogs.message('LookMatch Selesai dengan Peringatan', body, 'warning')
            end
        elseif total == 1 and firstReportInfo then
            if userChoice.showReport then
                Report.showDialog(firstReportInfo)
            else
                local modeLabel = (lastSource == 'preset') and ('Idol: ' .. refBaseName)
                    or ((lastSource == 'xmp') and 'XMP Asli' or 'Analisis Piksel + Optimizer')
                LrDialogs.showBezel(
                    string.format('LookMatch diterapkan (%s, %d%%) — Ctrl+Z untuk batal', modeLabel, userChoice.strength),
                    3.0
                )
            end
        else
            local modeLabel = (lastSource == 'preset') and ('Preset Idol: ' .. refBaseName)
                or ((lastSource == 'xmp') and 'Metadata XMP Asli' or 'Analisis Piksel + Optimizer')
            local extra = lockedCount > 0 and string.format('\nDilewati (sedang diproses AI): %d foto', lockedCount) or ''
            local body = string.format(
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
            )
            if firstReportInfo then
                local btn = LrDialogs.confirm('LookMatch v1.5 Selesai', body, 'Lihat Laporan Slider', 'Tutup')
                if btn == 'ok' then
                    Report.showDialog(firstReportInfo)
                end
            else
                LrDialogs.message('LookMatch v1.5 Selesai', body, 'info')
            end
        end
    end)
end, 'LookMatch')
