# Security Policy

## Privacy & Offline Guarantee

LookMatch is designed to run **100% offline** on your local machine:
- No photos, thumbnails, or catalog metadata are ever uploaded to external servers.
- The Lua plugin does not use `LrHttp` or `LrSocket`.
- Temporary 768 px preview images and JSON files are written to a unique per-session temp folder and deleted automatically upon completion, cancellation, or error.
- `.xmp` preset export refuses to overwrite existing photo sidecars or symlinks without explicit intent, and writes files atomically.

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.5.x` | :white_check_mark: Yes |
| `< 0.5.0` | :x: No |

## Reporting a Vulnerability

If you discover a security issue (such as command-injection edge cases in shell argument quoting in `Engine.lua`, unsafe file path handling in `preset.py` / `Preset.lua`, or XML/XMP parsing issues in `xmp.py`), please report it responsibly:

1. **Do not** open a public GitHub Issue containing exploit details.
2. Use GitHub's **Private Vulnerability Reporting** feature under the repository's **Security** tab (if enabled), or open a minimal issue asking the maintainer for a private contact channel.
3. Include:
   - Affected version and OS
   - Steps to reproduce or minimal proof-of-concept
   - Potential impact and any suggested remediation

We will acknowledge reports as quickly as possible and coordinate a fix before public disclosure.
