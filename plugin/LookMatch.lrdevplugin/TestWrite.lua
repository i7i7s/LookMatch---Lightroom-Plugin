--[[
    TestWrite.lua
    Menu: "LookMatch: Test Write"
    Menguji penulisan develop settings ke foto terpilih menggunakan
    photo:applyDevelopSettings() di dalam catalog:withWriteAccessDo
    dengan nama History "LookMatch Test".
]]

local LrApplication = import 'LrApplication'
local LrDialogs = import 'LrDialogs'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'

local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

LrTasks.startAsyncTask(function()
    logger:info("=== LookMatch: Test Write dimulai ===")

    local catalog = LrApplication.activeCatalog()
    local photo = catalog:getTargetPhoto()

    if not photo then
        logger:warn("Test Write dibatalkan: tidak ada foto terpilih.")
        LrDialogs.message(
            "LookMatch: Tidak Ada Foto Terpilih",
            "Silakan pilih 1 foto terlebih dahulu sebelum menjalankan Test Write.",
            "warning"
        )
        return
    end

    local fileName = photo:getFormattedMetadata("fileName") or "photo"
    local fileFormat = photo:getRawMetadata("fileFormat") or "UNKNOWN"

    -- Nilai uji terverifikasi Fase 0 (LrC 15.5, ProcessVersion 15.4):
    -- Exposure +0.50 EV dan Color Grading Shadows (SplitToningShadowHue=200, SplitToningShadowSaturation=20)
    local testSettings = {
        Exposure2012 = 0.5,
        EnableSplitToning = true,
        SplitToningShadowHue = 200,
        SplitToningShadowSaturation = 20,
    }

    logger:infof("Menerapkan Test Write pada %s (%s)", fileName, fileFormat)

    local writeStatus = catalog:withWriteAccessDo("LookMatch Test", function()
        photo:applyDevelopSettings(testSettings, "LookMatch Test")
    end, { timeout = 10 })

    logger:infof("withWriteAccessDo selesai dengan status: %s", tostring(writeStatus))

    -- Baca kembali nilai setelah ditulis untuk verifikasi di log
    local afterSettings = photo:getDevelopSettings()
    logger:infof(
        "Verifikasi pasca-tulis -> Exposure2012=%s, SplitToningShadowHue=%s, SplitToningShadowSaturation=%s",
        tostring(afterSettings.Exposure2012),
        tostring(afterSettings.SplitToningShadowHue),
        tostring(afterSettings.SplitToningShadowSaturation)
    )

    LrDialogs.message(
        "LookMatch: Test Write Selesai",
        string.format(
            "Berhasil menerapkan setting uji ke: %s (%s)\n\n" ..
            "Perubahan yang dikirim:\n" ..
            "• Exposure2012 = +0.50\n" ..
            "• Shadow Hue = 200, Shadow Sat = 20\n\n" ..
            "Silakan cek:\n" ..
            "1. Panel Develop > History (harus ada 'LookMatch Test')\n" ..
            "2. Tekan Ctrl+Z satu kali untuk memastikan semua perubahan batal sekaligus.",
            fileName,
            fileFormat
        ),
        "info"
    )
end)
