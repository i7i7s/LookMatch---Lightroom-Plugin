--[[
    Info.lua
    Manifest plugin LookMatch untuk Adobe Lightroom Classic (SDK 12.0+)
]]

return {
    LrSdkVersion = 12.0,
    LrSdkMinimumVersion = 12.0,
    LrToolkitIdentifier = "com.lookmatch.plugin",
    LrPluginName = "LookMatch",
    LrPluginInfoUrl = "https://github.com/i7i7s/LookMatch---Lightroom-Plugin",
    LrPluginInfoProvider = "PluginInfoProvider.lua",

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
        major = 1,
        minor = 5,
        revision = 0,
        build = "20261129",
        display = "1.5.0",
    },
}
