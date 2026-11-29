--[[
    TestExport.lua
    Menu: "LookMatch: Test Export Preview"
    Menguji export foto terpilih secara programatik menggunakan LrExportSession
    menjadi JPEG sRGB dengan sisi panjang 768 px, kualitas 90 (0.9),
    ke folder temp standar sistem.
]]

local LrApplication = import 'LrApplication'
local LrDialogs = import 'LrDialogs'
local LrExportSession = import 'LrExportSession'
local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrPhotoInfo = import 'LrPhotoInfo'
local LrTasks = import 'LrTasks'

local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

LrTasks.startAsyncTask(function()
    logger:info("=== LookMatch: Test Export Preview dimulai ===")

    local catalog = LrApplication.activeCatalog()
    local photo = catalog:getTargetPhoto()

    if not photo then
        logger:warn("Test Export dibatalkan: tidak ada foto terpilih.")
        LrDialogs.message(
            "LookMatch: Tidak Ada Foto Terpilih",
            "Silakan pilih 1 foto terlebih dahulu sebelum menjalankan Test Export Preview.",
            "warning"
        )
        return
    end

    local fileName = photo:getFormattedMetadata("fileName") or "photo"
    local tempRoot = LrPathUtils.getStandardFilePath("temp")
    local exportDir = LrPathUtils.child(tempRoot, "LookMatch_Preview")

    if not LrFileUtils.exists(exportDir) then
        LrFileUtils.createAllDirectories(exportDir)
    end

    logger:infof("Mengekspor preview 768px untuk %s ke folder %s", fileName, exportDir)

    local exportSettings = {
        LR_format = "JPEG",
        LR_jpeg_quality = 0.90,
        LR_export_colorSpace = "sRGB",
        LR_size_doConstrain = true,
        LR_size_resizeType = "longEdge",
        LR_size_maxHeight = 768,
        LR_size_maxWidth = 768,
        LR_size_units = "pixels",
        LR_size_doNotEnlarge = true,
        LR_export_destinationType = "specificFolder",
        LR_export_destinationPathPrefix = exportDir,
        LR_export_useSubfolder = false,
        LR_collisionHandling = "overwrite",
        LR_embeddedMetadataOption = "copyrightOnly",
        LR_outputSharpeningOn = false,
    }

    local session = LrExportSession({
        photosToExport = { photo },
        exportSettings = exportSettings,
    })

    for _, rendition in session:renditions() do
        local success, pathOrMessage = rendition:waitForRender()
        if success then
            local exportedPath = pathOrMessage
            local attrs = LrFileUtils.fileAttributes(exportedPath)
            local fileSizeKB = attrs and attrs.fileSize and (attrs.fileSize / 1024.0) or 0
            local dimInfo = LrPhotoInfo.fileAttributes(exportedPath)
            local dimStr = (dimInfo and dimInfo.width and dimInfo.height)
                and string.format("%d x %d px", dimInfo.width, dimInfo.height)
                or "tidak diketahui"

            logger:infof(
                "Export preview berhasil: %s (ukuran: %.1f KB, dimensi: %s)",
                exportedPath,
                fileSizeKB,
                dimStr
            )

            LrDialogs.message(
                "LookMatch: Test Export Preview Berhasil",
                string.format(
                    "Foto sumber: %s\nDimensi hasil: %s\nUkuran file: %.1f KB\n\nPath hasil export:\n%s",
                    fileName,
                    dimStr,
                    fileSizeKB,
                    exportedPath
                ),
                "info"
            )
        else
            logger:errorf("Export preview gagal untuk %s: %s", fileName, tostring(pathOrMessage))
            LrDialogs.showError("Gagal meng-export preview:\n" .. tostring(pathOrMessage))
        end
    end
end)
