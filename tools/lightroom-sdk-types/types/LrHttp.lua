---@meta

---@class LrHttp
local LrHttp = {}

--- Retrieves data over the network using HTTP or HTTPS GET.
---@param url string The URL to get.
---@param headers? table A table of tables, one for each header. Each header table has a `field` and a `value` entry.
---@param timeout number The length of time (in seconds) to wait during each phase of the connection before canceling the request. This parameter will be ignored by Lightroom 1.3 and 1.4.
---@return string The body of the HTTP response.
---@return table A table of tables, one for each header. The headers table contains the key `status` whose value is the HTTP status (an integer). Cookies are stored in a `Set-Cookie` header.
---@since 1.3
function LrHttp.get( url, headers, timeout ) end

--- Opens a URL in the user's preferred web browser.
---@param url string The URL to open.
---@since 1.3
function LrHttp.openUrlInBrowser( url ) end

--- Converts a received "Set-Cookie" field into a Lua table. Each field is a separate table key, with the field's value as the table value. For fields that do not have an explicit value (such as `secure`), the value is set to `true`.
---@param cookie string The received cookie value from a `Set-Cookie` HTTP header.
---@param decodeUrlEncoding? boolean `true` to decode URL-encoded content. Default is `true`.
---@since 1.3
function LrHttp.parseCookie( cookie, decodeUrlEncoding ) end

--- Sends or retrieves data using HTTP or HTTPS POST. This function is limited to a single chunk of post data. It must be called from within an asynchronous task.
---@param url string The URL to post to.
---@param postBody string|function The data to send. As of Lightroom 4.1, this may also be a callback function to be called to provide data chunks. This function must return `nil` when all data has been provided.
---@param headers? table A table of tables, one for each header. Each header table has a `field` and a `value` entry.
---@param method? string The name of the HTTP method to use. Default is `"POST"`.
---@param timeout number The length of time (in seconds) to wait during each phase of the connection before canceling the request.
---@param totalSize? number The total size of the post body, when a byte getter function is passed in for the `postBody` parameter (supported starting with Lightroom 4.1).
---@return string The body of the HTTP response.
---@return table A table of tables, one for each header. The headers table contains the key `status`.
---@since 1.3
function LrHttp.post( url, postBody, headers, method, timeout, totalSize ) end

--- Sends or retrieves MIME-Multipart data using HTTP or HTTPS POST.
---@param url string The URL to post to.
---@param content table An array of content chunks. Each entry should contain:
---    - `name` (optional, string): The name of the multipart chunk.
---    - `fileName` (optional, string): The name of a file to pass in the MIME header.
---    - `filePath` (optional, string): The path to the file.
---    - `value` (optional, string or function): The data for the chunk.
---    - `totalSize` (optional, number): Required if `value` is a function.
---    - `contentType` (optional, string): The content MIME type.
---@param headers? table A table of tables, one for each header.
---@param timeout number The length of time (in seconds) to wait.
---@param callbackFn? function Will be called back with a number between 0 and 1 indicating the upload progress.
---@param suppressFormData? boolean If `true`, a `Content-Disposition` header will not be added to each MIME chunk.
---@return string The body of the HTTP response.
---@return table A table of tables, one for each header.
---@since 1.3
function LrHttp.postMultipart( url, content, headers, timeout, callbackFn, suppressFormData ) end

return LrHttp
