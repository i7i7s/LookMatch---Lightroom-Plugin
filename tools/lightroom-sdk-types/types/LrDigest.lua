---@meta

---@class LrDigest
local LrDigest = {}

---@class digester
local digester = {}

--- Hashing factory interface.
---@class LrDigest.Factory
local Factory = {}

---@class LrDigest.HMAC
local HMAC = {}

--- Calculates the digest of a string quickly.
---@param input string Input string to hash.
---@param digest_name string Used only for HMAC. Supported digest names: "SHA256" or "SHA512".
---@param key? string Used only for HMAC. Key for HMAC.
---@return string digestHex Hash as a hexadecimal string.
---@return string digestBin Hash as binary data string.
---@since 4.0
function Factory.digest( input, digest_name, key ) end

--- Creates a new digester instance.
---@return digester digester A new digester instance.
---@since 4.0
function Factory.init() end

--- Creates an HMAC digest.
---@param digest_name string Supported digest names: "SHA256" or "SHA512".
---@param key string Key for HMAC.
---@return digester? digester A new digester instance, or `nil` if arguments are invalid.
---@since 4.0
function HMAC.init( digest_name, key ) end

--- Calculates the current digest of the digester.
---@return string digestHex Hash as a hexadecimal string.
---@return string digestBin Hash as binary data string.
---@since 4.0
---@note As of SDK 5.0, calling this method also resets the digester.
function digester:digest() end

--- Clears the digester and makes it reusable.
---@since 4.0
function digester:reset() end

--- Adds new data to the digester.
---@param str string Input string to add to the hash.
---@since 4.0
function digester:update( str ) end

--- Hashing factory.
---@type LrDigest.Factory
LrDigest.Factory = {}

--- HMAC digest factory.
---@type LrDigest.HMAC
LrDigest.HMAC = {}

return LrDigest
