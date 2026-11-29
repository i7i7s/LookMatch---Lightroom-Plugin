---@meta

---@class LrDate
local LrDate = {}

--- Retrieves the current date and time as a Cocoa date stamp (number of seconds since midnight UTC on January 1, 2001).
---@return number
---@since 1.3
function LrDate.currentTime() end

--- Converts a timestamp to the user's preferred long date format (e.g., "December 31, 2009"). The result is based on the current user's locale and time zone.
---@param time number The Cocoa date stamp (seconds since Jan 1, 2001 UTC).
---@return string
---@since 3.0
function LrDate.formatLongDate(time) end

--- Converts a timestamp to the user's preferred medium date format (e.g., "Dec 31, 2009").
---@param time number The Cocoa date stamp.
---@return string
---@since 3.0
function LrDate.formatMediumDate(time) end

--- Converts a timestamp to the user's preferred medium time format (e.g., "9:12:34 PM").
---@param time number The Cocoa date stamp.
---@return string
---@since 3.0
function LrDate.formatMediumTime(time) end

--- Converts a timestamp to the user's preferred short date format (e.g., "12/31/09").
---@param time number The Cocoa date stamp.
---@return string
---@since 3.0
function LrDate.formatShortDate(time) end

--- Converts a timestamp to the user's preferred short time format (e.g., "9:12 PM").
---@param time number The Cocoa date stamp.
---@return string
---@since 3.0
function LrDate.formatShortTime(time) end

--- Composes a time stamp from the component values.
---@param year number The 4-digit year.
---@param month number The month [1..12].
---@param day number The day [1..31].
---@param hour number The hour [0..23].
---@param minute number The minute [0..59].
---@param second number The second [0..59].
---@param timeZone number|string|boolean The string "local" or true to use the local time zone, or an explicit time zone offset in seconds from UTC (e.g., PST is -28800).
---@return number
---@since 1.3
function LrDate.timeFromComponents(year, month, day, hour, minute, second, timeZone) end

--- Converts a Unix/Posix-style date timestamp (seconds since Jan 1, 1970) to a Mac-style (Cocoa) timestamp.
---@param time number The Unix/Posix date stamp.
---@return number
---@since 3.0
function LrDate.timeFromPosixDate(time) end

--- Converts a timestamp to an ISO formatted date string (e.g., "2007-10-06"). Does not include the time.
---@param time number The Cocoa date stamp.
---@return string
---@since 1.3
function LrDate.timeToIsoDate(time) end

--- Converts a Mac-style (Cocoa) timestamp to a Unix/Posix-style date timestamp.
---@param time number The Cocoa date stamp.
---@return number
---@since 3.0
function LrDate.timeToPosixDate(time) end

--- Converts a timestamp to a specified date-time format using the user's locale.
---@param time number The Cocoa date stamp.
---@param format string The date-time format string. Supported special strings:
  -- %B: Full name of month
  -- %b: 3-letter name of month
  -- %m: 2-digit month number
  -- %d: Day number with leading zero
  -- %e: Day number without leading zero
  -- %j: Julian day of the year with leading zero
  -- %a: Day name abbreviation
  -- %A: Day name
  -- %y: 2-digit year number
  -- %Y: 4-digit year number
  -- %H: Hour with leading zero (24-hour clock)
  -- %1H: Hour without leading zero (24-hour clock)
  -- %I: Hour with leading zero (12-hour clock)
  -- %1I: Hour without leading zero (12-hour clock)
  -- %M: Minute with leading zero
  -- %S: Second with leading zero
  -- %p: AM/PM designation
  -- %P: AM/PM designation (with white space trimming)
  -- %%: % symbol
---@param isGMT boolean If true, use GMT rather than the local timezone.
---@return string
---@since 1.3
function LrDate.timeToUserFormat(time, format, isGMT) end

--- Converts a timestamp to a W3C formatted date and time (e.g., "2007-10-06T12:54:39-07:00").
---@param time number The Cocoa date stamp.
---@return string
---@since 1.3
function LrDate.timeToW3CDate(time) end

--- Retrieves the current time zone offset and DST status.
---@return number, boolean
---@since 2.0
function LrDate.timeZone() end

--- Converts a Cocoa date stamp to its individual components.
---@param time number The Cocoa date stamp.
---@param optTimeZone number? (Optional) Time zone bias in seconds relative to UTC. Defaults to local time zone.
---@return number, number, number, number, number, number, number
---@since 2.0
function LrDate.timestampToComponents(time, optTimeZone) end

return LrDate
