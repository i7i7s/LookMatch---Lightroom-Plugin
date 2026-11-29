--[[
    Logger.lua
    Helper logging untuk LookMatch menggunakan LrLogger.
    Output ditulis ke file log Lightroom Classic:
    Windows: %LOCALAPPDATA%\Adobe\Lightroom\Logs\LrClassicLogs\LookMatch.log
    macOS:   ~/Library/Logs/Adobe/Lightroom/LrClassicLogs/LookMatch.log
]]

local LrLogger = import 'LrLogger'

local logger = LrLogger('LookMatch')
logger:enable('logfile')

return logger
