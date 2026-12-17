# Unicode and file encoding

English · [简体中文](encoding.zh-CN.md)

Use UTF-8 without a byte order mark for source, manifests, JSON, text assets and interprocess messages. Use a UTF-8 BOM for PowerShell scripts containing non-ASCII characters that must run on Windows PowerShell 5.1. Treat binaries, hashes and signatures as bytes.

Decode external input strictly. Report the source of invalid data. Do not guess the system code page or replace errors silently. Use a fatal TextDecoder in Node and read_to_string or from_utf8 in Rust. Frame messages before decoding or use a streaming decoder across chunks. Use wide Windows path APIs and explicit UTF8Encoding for PowerShell output.

## Verification

Run `./tools/check-encoding.ps1` to scan supported source files, configuration and nonignored new files. The check skips generated and archived content and rejects invalid bytes, NULs, replacement characters and known corruption patterns. Verify suspected corruption against the original source. The checker does not rewrite files.

Run `pwsh -NoProfile -File verify/encoding.ps1 -Headless` for cross-language round trips, non-ASCII paths, check marks, split multibyte sequences, truncation and invalid surrogate encodings. Omit `-Headless` for rendering checks. The script also supports Windows PowerShell 5.1.

UTF-8 validity does not guarantee glyph coverage. Check “夜航 ひかり 안녕 😀” and the first character after a checked menu icon on the target system. Preserve the original text when fixing missing glyphs. Hosts may set `Scoped.ui-font` for ordinary text. Keep numeric, monospace and icon families separate. See [font selection](locale.md).
