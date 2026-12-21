# Rufluent

[English](README.md)

[Cargo & Gallery](docs/gallery.zh-CN.md)

Rufluent 采用 Rust 工作区和 Ruvue CSS Lite，以 [Fluent UI React 9.75.0](catalog/react-v9.json) 为基准。三个试点尚在验证。

[主题示例](examples/themes/App.ruvue)展示 Web、Teams、Teams v2.1 与高对比度主题。[Rust 主题接口](crates/rufluent/src/theme.rs)可查询每套主题的 459 项令牌和 17 套排版。

```sh
cargo test --workspace --locked
cargo run --locked -p rufluent-gallery
```

图库使用 ruvue-build 编译 [App.ruvue](apps/gallery/src/App.ruvue)，通过 `ruvue::run!()` 启动。Cargo 自动获取指定提交的 Ruvue 及其 Ruvis 依赖。参见[试点与验证](docs/m10.zh-CN.md)、[组件源码](crates/rufluent/components)、[按钮示例](examples/button/App.ruvue)、[差距清单](catalog/inventory.json)和[实测数据](catalog/pilot.json)。

[试点验收](docs/m10-acceptance.zh-CN.md) · [表单与基础组件](docs/m10-7.zh-CN.md) · [性能测试](docs/performance.zh-CN.md)

公开控件使用 R 前缀，例如 RButton、RInput、RText 和 RRadioGroup。[组件清单](catalog/inventory.json) 的 `rufluentExports` 列出原名与导入名。内建标签为 `<window>` 和 `<text>`。

## 许可

Rufluent 采用 [MITNC-1.0 许可证](LICENSE)。分发时保留版权声明、许可声明及第 2 条，无需在应用界面展示品牌标签。请保留适用的[第三方声明](licenses)。分发[微软图标](https://github.com/microsoft/fluentui-system-icons/tree/acc9fdaa5aa29883ff9acf9b5c944c18d2eb7331/assets)时保留[许可](crates/rufluent/icons/LICENSE.txt)。

[组件架构与验收](docs/refactor.zh-CN.md)
