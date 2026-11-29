--[[
    DumpSettings.lua
    Menu: "LookMatch: Dump Develop Settings"
    Membaca develop settings foto terpilih (photo:getDevelopSettings()),
    metadata format file, dan versi Lightroom, lalu menyimpannya ke:
    ~/LookMatch/dump_<namafile>.json
]]

local LrApplication = import 'LrApplication'
local LrDialogs = import 'LrDialogs'
local LrFileUtils = import 'LrFileUtils'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'

local JSON = dofile(LrPathUtils.child(_PLUGIN.path, 'JSON.lua'))
local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

local function sanitizeFileName(name)
    if not name or name == "" then
        return "unknown"
    end
    -- Ganti karakter selain huruf, angka, titik, underscore, dan strip menjadi underscore
    local clean = name:gsub("[^%w%.%-%_]", "_")
    return clean
end

LrTasks.startAsyncTask(function()
    logger:info("=== LookMatch: Dump Develop Settings dimulai ===")

    local catalog = LrApplication.activeCatalog()
    local photo = catalog:getTargetPhoto()

    if not photo then
        logger:warn("Tidak ada foto yang dipilih.")
        LrDialogs.message(
            "LookMatch: Tidak Ada Foto Terpilih",
            "Silakan pilih 1 foto (RAW atau JPEG) di Grid Library atau Filmstrip terlebih dahulu.",
            "warning"
        )
        return
    end

    local fileName = photo:getFormattedMetadata("fileName") or "photo"
    local fileFormat = photo:getRawMetadata("fileFormat") or "UNKNOWN"
    local photoPath = photo:getRawMetadata("path") or ""
    local dimensions = photo:getRawMetadata("dimensions")
    local lrVersion = LrApplication.versionString()
    local lrVersionTable = LrApplication.versionTable()
    local devSettings = photo:getDevelopSettings()

    -- Hitung jumlah parameter yang dikembalikan oleh getDevelopSettings()
    local paramCount = 0
    for _, _ in pairs(devSettings) do
        paramCount = paramCount + 1
    end

    local payload = {
        plugin = "LookMatch Phase 0 Dump",
        timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
        lightroomVersion = lrVersion,
        lightroomVersionTable = lrVersionTable,
        photo = {
            fileName = fileName,
            fileFormat = fileFormat,
            path = photoPath,
            dimensions = dimensions,
            processVersion = devSettings and devSettings.ProcessVersion or nil,
        },
        parameterCount = paramCount,
        developSettings = devSettings,
    }

    local homeDir = LrPathUtils.getStandardFilePath("home")
    local outDir = LrPathUtils.child(homeDir, "LookMatch")
    LrFileUtils.createAllDirectories(outDir)

    local safeName = sanitizeFileName(fileName)
    local outFileName = "dump_" .. safeName .. ".json"
    local outPath = LrPathUtils.child(outDir, outFileName)

    local jsonText = JSON.encode(payload, true)

    local file, err = io.open(outPath, "wb")
    if not file then
        logger:errorf("Gagal menulis file dump ke %s: %s", tostring(outPath), tostring(err))
        LrDialogs.showError("Gagal menulis file dump JSON:\n" .. tostring(err))
        return
    end

    file:write(jsonText)
    file:close()

    logger:infof("Berhasil dump %d parameter untuk %s (%s) ke %s", paramCount, fileName, fileFormat, outPath)

    LrDialogs.message(
        "LookMatch: Dump Berhasil",
        string.format(
            "File: %s (%s)\nLightroom: %s\nJumlah Parameter: %d\n\nTersimpan di:\n%s",
            fileName,
            fileFormat,
            lrVersion,
            paramCount,
            outPath
        ),
        "info"
    )
end)
