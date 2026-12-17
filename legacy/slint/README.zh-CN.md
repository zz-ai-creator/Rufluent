# Rufluent

[English](README.md) · 简体中文

Rufluent 是面向 Slint 1.19.1 的原生组件库，以 Fluent UI React v9 9.75.0 为对照。完整覆盖仍在开发中。

- [设计系统、组件 API 与开发规范](DESIGN.zh-CN.md)
- [全局语言、字体与 Windows 宿主接入](docs/locale.zh-CN.md)
- [组件验收进度](catalog/coverage.zh-CN.md)
- [主题与排版](docs/15-theme.zh-CN.md)
- [UTF-8 与文本处理](docs/encoding.zh-CN.md)
- [图标来源和许可](icons/README.zh-CN.md)

## 使用 Slint 组件

运行示例需要完整的 [Rufluent](https://github.com/zz-ai-creator/Rufluent) 源码树。请在包含 [base](base/)、[tokens](tokens/) 和 [icons](icons/) 的根目录创建 Demo.slint。单独安装 Rust crate 无法获得这些组件。

```slint
import { RFluentButton } from "base/fluent-buttons.slint";

export component Demo inherits Window {
    RFluentButton { label: "OK"; }
}
```

安装 slint-viewer 后运行 `./gallery.ps1 buttons` 预览。运行 `npm ci --prefix reference` 安装对照工具。

## Rust crate

使用未发布的开发版时，可指定路径依赖，例如 `rufluent = { path = "../Rufluent", version = "=0.1.0-alpha.2-dev" }`。

在 Cargo.toml 的 dependencies 中添加 `rufluent = "=0.1.0-alpha.1"`。该版本仅提供无依赖的头像辅助函数，Slint 源码单独从仓库引入。

```rust
use rufluent::avatar::{colorful, initials, COLORS};

assert_eq!(initials("Ada Lovelace", 32, false), "AL");
assert_eq!(initials("Ada Lovelace", 16, false), "A");
assert_eq!(initials("Ada Lovelace", 32, true), "LA");
assert!(COLORS.contains(&colorful("user-42")));
```

向 `initials` 传入显示名称、头像尺寸和从右向左书写标志。返回空字符串时可显示通用头像图标。将稳定的用户 ID 传给 `colorful`，即可在不同会话中选择相同的调色板名称。

## 许可与分发

本开发版本中有权授权的 Rufluent 新增内容采用 [Ru Attribution License 1.0（RAL-1.0）](LICENSE)。允许免费使用、修改、再分发、收费销售和闭源商用，免版税。分发受许可内容时请保留版权声明和完整协议。应用自有代码可自行选择许可，无需公开源码。

对外分发使用受许可组件构建的图形应用时，请在关于页、设置、技术致谢、启动画面、官网或公开下载页任选一处清晰展示 `#Rufluent`。例如，关于页可显示“使用 #Rufluent 构建”。两项许可均适用时展示 `#Ruvue #Rufluent`。免费、开源和使用生成界面的应用同样适用。请向下游分发者传递署名要求。无需常驻水印。未对外分发的个人学习、内部开发和测试免于展示标签。

[已发布的 0.1.0-alpha.1 包](licenses/rufluent-0.1.0-alpha.1.txt)及[此前按 MIT 授权的副本](licenses/rufluent-mit.txt)保留原授权。头像规则改编自 [Microsoft Fluent UI](licenses/microsoft-fluentui.txt)。请保留第三方许可和声明，并独立遵守[适用的 Slint 条款](https://slint.dev/legal/)，包括署名和分发要求。项目标签不能替代这些义务。详见[分发边界](DESIGN.zh-CN.md#分发边界)。

## 后台验证

安装对照依赖后，运行 `node reference/check-gallery.cjs` 检查组件名、示例和 Gallery 编译。运行 `pwsh -NoProfile -File verify/encoding.ps1 -Headless` 验证多语言文本读写。这两项均不显示窗口。文本回读不验证字形，原生截图需另行测试。
