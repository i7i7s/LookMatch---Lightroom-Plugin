--[[
    TestWrite.lua
    Menu: "LookMatch Dev: Test Write"
    Menguji penulisan develop settings (v1 + v2+ terverifikasi LrC 15.5 / PV 15.4)
    ke foto terpilih menggunakan photo:applyDevelopSettings() di dalam
    catalog:withWriteAccessDo dengan nama History "LookMatch Test".
]]

local LrApplication = import 'LrApplication'
local LrDialogs = import 'LrDialogs'
local LrPathUtils = import 'LrPathUtils'
local LrTasks = import 'LrTasks'

local logger = dofile(LrPathUtils.child(_PLUGIN.path, 'Logger.lua'))

LrTasks.startAsyncTask(function()
    logger:info("=== LookMatch: Test Write (v1 + v2+) dimulai ===")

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

    -- Nilai uji terverifikasi LrC 15.5 (ProcessVersion 15.4): v1 + v2+ Presence, RGB Curves, Calibration, Effects
    local testSettings = {
        Exposure2012 = 0.5,
        Clarity2012 = -15,
        Texture = -6,
        Dehaze = 6,
        EnableToneCurve = true,
        ToneCurveName2012 = "Custom",
        ToneCurvePV2012Red = { 0, 4, 128, 130, 255, 255 },
        ToneCurvePV2012Green = { 0, 0, 128, 128, 255, 252 },
        ToneCurvePV2012Blue = { 0, 8, 128, 132, 255, 254 },
        EnableSplitToning = true,
        SplitToningShadowHue = 200,
        SplitToningShadowSaturation = 20,
        EnableCalibration = true,
        ShadowTint = 4,
        RedHue = 2,
        RedSaturation = -18,
        GreenHue = 6,
        GreenSaturation = -8,
        BlueHue = -12,
        BlueSaturation = 16,
        EnableEffects = true,
        PostCropVignetteAmount = -10,
        PostCropVignetteMidpoint = 45,
        PostCropVignetteFeather = 70,
        GrainAmount = 10,
        GrainSize = 25,
        GrainFrequency = 50,
    }

    logger:infof("Menerapkan Test Write (v1 + v2+) pada %s (%s)", fileName, fileFormat)

    local writeStatus = catalog:withWriteAccessDo("LookMatch Test", function()
        photo:applyDevelopSettings(testSettings, "LookMatch Test")
    end, { timeout = 10 })

    logger:infof("withWriteAccessDo selesai dengan status: %s", tostring(writeStatus))

    -- Baca kembali nilai setelah ditulis untuk verifikasi di log
    local afterSettings = photo:getDevelopSettings()
    local checkKeys = {
        "Exposure2012",
        "Clarity2012",
        "Texture",
        "Dehaze",
        "SplitToningShadowHue",
        "SplitToningShadowSaturation",
        "ShadowTint",
        "RedHue",
        "RedSaturation",
        "GreenHue",
        "GreenSaturation",
        "BlueHue",
        "BlueSaturation",
        "PostCropVignetteMidpoint",
        "PostCropVignetteFeather",
        "GrainSize",
        "GrainFrequency",
    }

    local verifiedLines = {}
    for _, k in ipairs(checkKeys) do
        local v = afterSettings[k]
        logger:infof("Verifikasi pasca-tulis -> %s = %s", k, tostring(v))
        table.insert(verifiedLines, string.format("• %s = %s", k, tostring(v)))
    end

    local hasRgbCurves = (type(afterSettings.ToneCurvePV2012Red) == "table")
        and (type(afterSettings.ToneCurvePV2012Green) == "table")
        and (type(afterSettings.ToneCurvePV2012Blue) == "table")
    logger:infof("Verifikasi pasca-tulis -> ToneCurvePV2012{Red,Green,Blue} tables=%s", tostring(hasRgbCurves))

    LrDialogs.message(
        "LookMatch: Test Write (v2+) Selesai",
        string.format(
            "Berhasil menerapkan setting uji v1 + v2+ ke: %s (%s)\n\n" ..
            "Verifikasi baca-balik:\n%s\n• RGB Curves (R/G/B) = %s\n\n" ..
            "Cek panel Develop > History ('LookMatch Test') lalu tekan Ctrl+Z 1× untuk membatalkan.",
            fileName,
            fileFormat,
            table.concat(verifiedLines, "\n"),
            hasRgbCurves and "OK" or "TIDAK TERDETEKSI"
        ),
        "info"
    )
end)
