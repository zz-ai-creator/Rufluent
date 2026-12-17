# Unicode 与文件编码

[English](encoding.md) · 简体中文

源码、清单、文本资源、JSON 和进程间文本消息使用 UTF-8，默认写入时不加 BOM。Windows PowerShell 5.1 的非 ASCII 脚本使用 UTF-8 BOM。二进制资源、签名和哈希校验按原始字节处理。

读取外部文本时严格解码，失败应报告来源，禁止猜测系统代码页或静默替换。Node 使用 fatal 模式的 TextDecoder，Rust 使用 read_to_string 或 from_utf8。分块消息先组帧或用流式解码，避免在多字节字符中间截断。Windows 路径走宽字符接口。PowerShell 写入数据使用显式 UTF8Encoding，避免默认重定向编码。

UI 宿主通过 Scoped.ui-font 设置常规字体。Windows 中文预览使用 Microsoft YaHei UI，未设置时沿用主题。等宽、数字和图标保留各自字体。发布前在目标机核对“夜航 ひかり 안녕 😀”和勾选菜单的首字。

运行 `./tools/check-encoding.ps1` 检查 Git 工作区中受支持的源码和配置，包括未忽略的新文件。检查跳过归档和生成目录。非法字节、替换字符、NUL 和已知误转码片段会阻止通过。合法 UTF-8 也可能包含误转码文本，命中时对照原始输入修复，禁止批量猜测转码。检查不修改原文件。

## 编码检查与多语预览

运行 `pwsh -NoProfile -File verify/encoding.ps1`，也可从 Windows PowerShell 5.1 运行同一脚本。测试覆盖中文路径、带勾选符号的 JSON、UTF-8 多字节边界、截断字节、非法代理编码及 PowerShell、Node、Python 之间的原文往返。脚本同时渲染 Slint 预览至 `.local/encoding/native.png`。运行 `./gallery.ps1 encoding` 可交互查看。检查菜单项首字时确认勾选图标与正文之间留有空隙，首字无裁切或方框。

- PowerShell 脚本点加载 `tools/utf8.ps1`，通过 `Read-VmUtf8` 和 `Write-VmUtf8` 读写数据。文本按 UTF-8 严格解码，数据输出无 BOM。
- Node 使用 `tools/utf8.cjs` 的 read、json 或 decode，解码失败时保留来源和错误原因。二进制图片直接读取字节。
- Python 文件操作显式指定 `encoding="utf-8"`。保留默认严格错误处理。
- `tools/check-encoding.ps1` 也检查 JSX、TSX、MDX、CSV、SVG、TXT、C#、编辑器配置和忽略规则。ASCII PowerShell 脚本可省略 BOM。非 ASCII PowerShell 脚本为兼容 Windows PowerShell 5.1 保留 BOM。

有效的 UTF-8 不能保证字体包含全部字形。检查原始字节后再核对字体和排版，禁止为修复缺字而修改原文。
