--[[
    Info.lua
    Manifest plugin LookMatch untuk Adobe Lightroom Classic (SDK 12.0+)
]]

return {
    LrSdkVersion = 12.0,
    LrSdkMinimumVersion = 12.0,
    LrToolkitIdentifier = "com.lookmatch.plugin",
    LrPluginName = "LookMatch",

    LrLibraryMenuItems = {
        {
            title = "LookMatch...",
            file = "LookMatch.lua",
        },
        {
            title = "LookMatch Dev: Dump Develop Settings",
            file = "DumpSettings.lua",
        },
        {
            title = "LookMatch Dev: Test Write",
            file = "TestWrite.lua",
        },
        {
            title = "LookMatch Dev: Test Export Preview",
            file = "TestExport.lua",
        },
    },

    LrExportMenuItems = {
        {
            title = "LookMatch...",
            file = "LookMatch.lua",
        },
        {
            title = "LookMatch Dev: Dump Develop Settings",
            file = "DumpSettings.lua",
        },
        {
            title = "LookMatch Dev: Test Write",
            file = "TestWrite.lua",
        },
        {
            title = "LookMatch Dev: Test Export Preview",
            file = "TestExport.lua",
        },
    },

    VERSION = {
        major = 0,
        minor = 5,
        revision = 0,
        build = "v0.5",
        display = "0.5",
    },
}
