---@meta

---@class LrFileUtils
local LrFileUtils = {}

--- Creates a path string that (if written to) would not overwrite any existing file.
---@param path string The initial path.
---@return string The unique path name derived from the given path.
---@since 1.3
function LrFileUtils.chooseUniqueFileName( path ) end

--- Copies a file from one location to another.
---@param srcPath string The path to the existing source file.
---@param destPath string The path to a location for the copy.
---@return boolean True on success. On failure, can return a second parameter indicating the reason.
---@since 1.3
function LrFileUtils.copy( srcPath, destPath ) end

--- Creates a directory at a given path, recursively creating any parent directories that do not already exist.
---@param path string The path of the new directory.
---@return boolean True if there were no errors, false if there were errors creating directories in the path.
---@return string|boolean A string describing the error if there were errors creating directories; otherwise, true if one or more directories were created, or false if all the directories already existed.
---@since 1.3
function LrFileUtils.createAllDirectories( path ) end

--- Creates a directory at a given path.
---@param path string The path of the new directory. The parent directory must already exist.
---@since 1.3
function LrFileUtils.createDirectory( path ) end

--- Immediately deletes the file or directory at a given path.
---@param path string The path.
---@return boolean True on success. On failure, can return a second parameter indicating the reason.
---@since 1.3
function LrFileUtils.delete( path ) end

---@alias LrFileUtilsIterator fun(): string?, string?

--- Iterates through the files and folder that are immediate children of the folder.
---@param pathToFolder string The folder to examine.
---@return LrFileUtilsIterator Iterator for a `for` loop.
---@since 2.0
function LrFileUtils.directoryEntries( pathToFolder ) end

--- Reports whether a given path indicates an existing file or directory.
---@param path string The path.
---@return string|boolean The string 'file' or 'directory' if the path corresponds to an existing entity on disk, false if not.
---@since 1.3
function LrFileUtils.exists( path ) end

--- Retrieves the file attributes for the file or directory at a given path.
---@param path string The path.
---@return table A set of file attributes (fileSize, fileCreationDate, fileModificationDate), or an empty table if the file does not exist.
---@since 1.3
function LrFileUtils.fileAttributes( path ) end

--- Iterates through the files that are immediate children of the folder.
---@param pathToFolder string The folder to examine.
---@return LrFileUtilsIterator Iterator for a `for` loop.
---@since 2.0
function LrFileUtils.files( pathToFolder ) end

--- Reports whether a given path refers to a directory that contains no visible files.
---@param path string The directory path.
---@return boolean True if the path is for a directory that contains no visible files; false otherwise.
---@since 1.3
function LrFileUtils.hasNoVisibleFiles( path ) end

--- Reports whether a file or directory can be deleted.
---@param path string The path.
---@return boolean True if there is a file that can be deleted at this path; false if not.
---@since 1.3
function LrFileUtils.isDeletable( path ) end

--- Reports whether a given path refers to a directory that contains no files.
---@param path string The directory path.
---@return boolean True if the path is for a directory that contains no files; false otherwise.
---@since 1.3
function LrFileUtils.isEmptyDirectory( path ) end

--- Reports whether a path indicates a readable disk file.
---@param path string The path.
---@return boolean True if there is a file that can be read at this path; false if not.
---@since 1.3
function LrFileUtils.isReadable( path ) end

--- Reports whether a path indicates a writable disk file.
---@param path string The path.
---@return boolean True if there is a file that can be written to at this path; false if not.
---@since 1.3
function LrFileUtils.isWritable( path ) end

--- Makes a file writeable, if possible.
---@param path string The path.
---@return boolean True if the file is writeable after the call, false if not.
---@since 1.3
function LrFileUtils.makeFileWritable( path ) end

--- Moves a file from one location to another.
---@param srcPath string The path to the existing source file.
---@param destPath string The path to a new location for the file.
---@return boolean True on success. On failure, can return a second parameter indicating the reason.
---@since 1.3
function LrFileUtils.move( srcPath, destPath ) end

--- Moves a file or directory to the system trash or recycle bin.
---@param path string The path.
---@return boolean True on success. If false, returns a second parameter indicating the reason.
---@since 1.3
function LrFileUtils.moveToTrash( path ) end

--- Reports whether two paths are on the same volume.
---@param path1 string The first path.
---@param path2 string The second path.
---@return boolean True if the two paths are on the same volume, false otherwise.
---@since 1.3
function LrFileUtils.pathsAreOnSameVolume( path1, path2 ) end

--- Reads the contents of a file into memory.
---@param path string The file to read.
---@return string The contents of the file.
---@since 2.2
function LrFileUtils.readFile( path ) end

--- Iterates through all files and folders that are anywhere inside the folder.
---@param pathToFolder string The folder to examine.
---@return LrFileUtilsIterator Iterator for a `for` loop.
---@since 2.0
function LrFileUtils.recursiveDirectoryEntries( pathToFolder ) end

--- Iterates through all files that are anywhere inside the folder.
---@param pathToFolder string The folder to examine.
---@return LrFileUtilsIterator Iterator for a `for` loop.
---@since 2.0
function LrFileUtils.recursiveFiles( pathToFolder ) end

--- Resolves an alias (in Mac OS) or shortcut (in Windows).
---@param path string path to examine.
---@return string If path points to an alias or shortcut file, returns the path pointed to by that alias or shortcut. If it is not an alias or shortcut, returns the path unchanged.
---@since 1.3
function LrFileUtils.resolveAlias( path ) end

--- Resolves all aliases and shortcuts in this path and returns the resulting path.
---@param path string The path.
---@return string The fully resolved path.
---@since 1.3
function LrFileUtils.resolveAllAliases( path ) end

--- Retrieves information about the disk volume containing a given path.
---@param path string The path.
---@return table A table containing `fileSystemSize` and `fileSystemFreeSize`.
---@since 1.3
function LrFileUtils.volumeAttributes( path ) end

return LrFileUtils
