--[[
    JSON.lua
    Encoder/Decoder JSON minimal murni Lua 5.1 tanpa dependensi eksternal.
    Dirancang untuk lingkungan sandbox Adobe Lightroom Classic SDK.
]]

local JSON = {}

local escape_char_map = {
    ["\\"] = "\\\\",
    ["\""] = "\\\"",
    ["\b"] = "\\b",
    ["\f"] = "\\f",
    ["\n"] = "\\n",
    ["\r"] = "\\r",
    ["\t"] = "\\t",
}

local function escape_str(s)
    return s:gsub('[%z\1-\31\\"]', function(c)
        return escape_char_map[c] or string.format("\\u%04x", string.byte(c))
    end)
end

-- Cek apakah tabel merupakan array berurutan 1..N
local function is_array(t)
    local count = 0
    local max_idx = 0
    for k, _ in pairs(t) do
        if type(k) ~= "number" or k < 1 or math.floor(k) ~= k then
            return false, 0
        end
        if k > max_idx then
            max_idx = k
        end
        count = count + 1
    end
    if max_idx ~= count then
        return false, 0
    end
    return true, count
end

local function encode_value(val, indent, level, visited)
    local t = type(val)

    if val == nil then
        return "null"
    elseif t == "boolean" then
        return val and "true" or "false"
    elseif t == "number" then
        -- Tangani NaN atau Infinity agar JSON tetap valid
        if val ~= val or val <= -math.huge or val >= math.huge then
            return "null"
        end
        if math.floor(val) == val and val >= -2147483648 and val <= 2147483647 then
            return string.format("%d", val)
        end
        return string.format("%.10g", val)
    elseif t == "string" then
        return '"' .. escape_str(val) .. '"'
    elseif t == "table" then
        if visited[val] then
            return '"<cycle>"'
        end
        visited[val] = true

        local is_arr, arr_len = is_array(val)
        local pad = indent and string.rep(indent, level) or ""
        local child_pad = indent and string.rep(indent, level + 1) or ""
        local sep = indent and ",\n" or ", "
        local colon = indent and ": " or ":"

        if is_arr then
            if arr_len == 0 then
                visited[val] = nil
                return "[]"
            end
            -- Cek apakah array hanya berisi angka/string pendek supaya bisa 1 baris jika pendek
            local all_primitive = true
            for i = 1, arr_len do
                local vt = type(val[i])
                if vt == "table" then
                    all_primitive = false
                    break
                end
            end

            local items = {}
            for i = 1, arr_len do
                items[i] = encode_value(val[i], indent, level + 1, visited)
            end
            visited[val] = nil

            if all_primitive and arr_len <= 32 then
                return "[ " .. table.concat(items, ", ") .. " ]"
            elseif indent then
                for i = 1, arr_len do
                    items[i] = child_pad .. items[i]
                end
                return "[\n" .. table.concat(items, ",\n") .. "\n" .. pad .. "]"
            else
                return "[" .. table.concat(items, ",") .. "]"
            end
        else
            local keys = {}
            for k, _ in pairs(val) do
                table.insert(keys, k)
            end
            if #keys == 0 then
                visited[val] = nil
                return "{}"
            end
            table.sort(keys, function(a, b)
                return tostring(a) < tostring(b)
            end)

            local parts = {}
            for _, k in ipairs(keys) do
                local v = val[k]
                local vt = type(v)
                if vt ~= "function" and vt ~= "userdata" and vt ~= "thread" then
                    local key_str = '"' .. escape_str(tostring(k)) .. '"'
                    local val_str = encode_value(v, indent, level + 1, visited)
                    if indent then
                        table.insert(parts, child_pad .. key_str .. colon .. val_str)
                    else
                        table.insert(parts, key_str .. colon .. val_str)
                    end
                end
            end
            visited[val] = nil

            if #parts == 0 then
                return "{}"
            end
            if indent then
                return "{\n" .. table.concat(parts, sep) .. "\n" .. pad .. "}"
            else
                return "{" .. table.concat(parts, ",") .. "}"
            end
        end
    else
        -- Fallback untuk tipe non-JSON (userdata/function/thread)
        return '"' .. escape_str("<" .. t .. ": " .. tostring(val) .. ">") .. '"'
    end
end

function JSON.encode(val, pretty)
    local indent = pretty ~= false and "  " or nil
    return encode_value(val, indent, 0, {})
end

-- ============================================================================
-- JSON Decoder (pure Lua 5.1, safe for Lightroom Classic sandbox)
-- ============================================================================

local function codepoint_to_utf8(cp)
    if cp <= 0x7F then
        return string.char(cp)
    elseif cp <= 0x7FF then
        return string.char(
            0xC0 + math.floor(cp / 0x40),
            0x80 + (cp % 0x40)
        )
    elseif cp <= 0xFFFF then
        return string.char(
            0xE0 + math.floor(cp / 0x1000),
            0x80 + (math.floor(cp / 0x40) % 0x40),
            0x80 + (cp % 0x40)
        )
    elseif cp <= 0x10FFFF then
        return string.char(
            0xF0 + math.floor(cp / 0x40000),
            0x80 + (math.floor(cp / 0x1000) % 0x40),
            0x80 + (math.floor(cp / 0x40) % 0x40),
            0x80 + (cp % 0x40)
        )
    end
    return "?"
end

local decode_escape_map = {
    ['"'] = '"',
    ['\\'] = '\\',
    ['/'] = '/',
    ['b'] = '\b',
    ['f'] = '\f',
    ['n'] = '\n',
    ['r'] = '\r',
    ['t'] = '\t',
}

local function skip_ws(str, pos)
    local _, end_pos = str:find("^[ \t\r\n]*", pos)
    return (end_pos or (pos - 1)) + 1
end

local parse_value

local function parse_string(str, pos)
    -- pos points at opening '"'
    pos = pos + 1
    local chunks = {}
    local len = #str

    while pos <= len do
        local c = str:sub(pos, pos)
        if c == '"' then
            return table.concat(chunks), pos + 1
        elseif c == '\\' then
            pos = pos + 1
            if pos > len then
                error("Unexpected end of input in string escape")
            end
            local esc = str:sub(pos, pos)
            local mapped = decode_escape_map[esc]
            if mapped then
                table.insert(chunks, mapped)
                pos = pos + 1
            elseif esc == 'u' then
                local hex = str:sub(pos + 1, pos + 4)
                if #hex < 4 or not hex:match("^[0-9a-fA-F]+$") then
                    error("Invalid unicode escape at position " .. pos)
                end
                local code = tonumber(hex, 16)
                pos = pos + 5
                -- Handle UTF-16 surrogate pairs
                if code >= 0xD800 and code <= 0xDBFF then
                    if str:sub(pos, pos + 1) == "\\u" then
                        local low_hex = str:sub(pos + 2, pos + 5)
                        if #low_hex == 4 and low_hex:match("^[0-9a-fA-F]+$") then
                            local low = tonumber(low_hex, 16)
                            if low >= 0xDC00 and low <= 0xDFFF then
                                code = 0x10000 + (code - 0xD800) * 0x400 + (low - 0xDC00)
                                pos = pos + 6
                            end
                        end
                    end
                end
                table.insert(chunks, codepoint_to_utf8(code))
            else
                error("Invalid escape character '\\" .. esc .. "' at position " .. pos)
            end
        else
            local byte = string.byte(c)
            if byte < 0x20 then
                error("Unescaped control character in string at position " .. pos)
            end
            local next_special = str:find('["\\%z\1-\31]', pos)
            if not next_special then
                error("Unterminated string starting before end of input")
            end
            table.insert(chunks, str:sub(pos, next_special - 1))
            pos = next_special
        end
    end

    error("Unterminated string")
end

local function parse_number(str, pos)
    local num_str = str:match("^-?%d+%.?%d*[eE]?[+-]?%d*", pos)
    if not num_str then
        error("Invalid number at position " .. pos)
    end
    -- Validate strict JSON number grammar
    local valid = false
    if num_str:match("^-?0$")
        or num_str:match("^-?0%.%d+$")
        or num_str:match("^-?0[eE][+-]?%d+$")
        or num_str:match("^-?0%.%d+[eE][+-]?%d+$")
        or num_str:match("^-?[1-9]%d*$")
        or num_str:match("^-?[1-9]%d*%.%d+$")
        or num_str:match("^-?[1-9]%d*[eE][+-]?%d+$")
        or num_str:match("^-?[1-9]%d*%.%d+[eE][+-]?%d+$")
    then
        valid = true
    end
    if not valid then
        error("Malformed number '" .. num_str .. "' at position " .. pos)
    end
    local val = tonumber(num_str)
    if val == nil then
        error("Could not convert number '" .. num_str .. "' at position " .. pos)
    end
    return val, pos + #num_str
end

local function parse_array(str, pos)
    pos = skip_ws(str, pos + 1)
    local arr = {}
    if str:sub(pos, pos) == ']' then
        return arr, pos + 1
    end
    local idx = 1
    while true do
        local val
        val, pos = parse_value(str, pos)
        arr[idx] = val
        idx = idx + 1
        pos = skip_ws(str, pos)
        local c = str:sub(pos, pos)
        if c == ']' then
            return arr, pos + 1
        elseif c == ',' then
            pos = skip_ws(str, pos + 1)
        else
            error("Expected ',' or ']' in array at position " .. pos)
        end
    end
end

local function parse_object(str, pos)
    pos = skip_ws(str, pos + 1)
    local obj = {}
    if str:sub(pos, pos) == '}' then
        return obj, pos + 1
    end
    while true do
        if str:sub(pos, pos) ~= '"' then
            error("Expected string key in object at position " .. pos)
        end
        local key
        key, pos = parse_string(str, pos)
        pos = skip_ws(str, pos)
        if str:sub(pos, pos) ~= ':' then
            error("Expected ':' after object key at position " .. pos)
        end
        pos = skip_ws(str, pos + 1)
        local val
        val, pos = parse_value(str, pos)
        obj[key] = val
        pos = skip_ws(str, pos)
        local c = str:sub(pos, pos)
        if c == '}' then
            return obj, pos + 1
        elseif c == ',' then
            pos = skip_ws(str, pos + 1)
        else
            error("Expected ',' or '}' in object at position " .. pos)
        end
    end
end

parse_value = function(str, pos)
    pos = skip_ws(str, pos)
    if pos > #str then
        error("Unexpected end of JSON input")
    end
    local c = str:sub(pos, pos)
    if c == '"' then
        return parse_string(str, pos)
    elseif c == '{' then
        return parse_object(str, pos)
    elseif c == '[' then
        return parse_array(str, pos)
    elseif c == 't' then
        if str:sub(pos, pos + 3) == "true" then
            return true, pos + 4
        end
        error("Invalid literal at position " .. pos)
    elseif c == 'f' then
        if str:sub(pos, pos + 4) == "false" then
            return false, pos + 5
        end
        error("Invalid literal at position " .. pos)
    elseif c == 'n' then
        if str:sub(pos, pos + 3) == "null" then
            return nil, pos + 4
        end
        error("Invalid literal at position " .. pos)
    elseif c == '-' or (c >= '0' and c <= '9') then
        return parse_number(str, pos)
    else
        error("Unexpected character '" .. c .. "' at position " .. pos)
    end
end

function JSON.decode(str)
    if type(str) ~= "string" then
        return nil, "JSON input must be a string"
    end
    -- Strip optional UTF-8 BOM
    if str:sub(1, 3) == "\239\187\191" then
        str = str:sub(4)
    end
    local ok, result, next_pos = pcall(parse_value, str, 1)
    if not ok then
        return nil, tostring(result)
    end
    local tail = skip_ws(str, next_pos)
    if tail <= #str then
        return nil, "Trailing data after JSON value at position " .. tail
    end
    return result, nil
end

return JSON
