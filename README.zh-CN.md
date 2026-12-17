# Rufluent

[English](README.md)

Rufluent 采用 Rust 工作区和 Ruvue CSS Lite，以 [Fluent UI React 9.75.0](catalog/react-v9.json) 为基准。三个试点尚在验证。

[主题示例](examples/themes/App.ruvue)展示 Web、Teams、Teams v2.1 与高对比度主题。[Rust 主题接口](crates/rufluent/src/theme.rs)可查询每套主题的 459 项令牌和 17 套排版。

```sh
cargo test --workspace --locked
cargo run --locked -p rufluent-gallery
```

启动器通过 Ruvue CLI 检查 [App.ruvue](apps/gallery/App.ruvue)。RUVUE 指向 CLI，RUVIS 指向 Ruvis 源码目录。追加 `-- render` 可输出预览。参见[试点与验证](docs/m10.zh-CN.md)、[组件源码](crates/rufluent/components)、[按钮示例](examples/button/App.ruvue)、[差距清单](catalog/inventory.json)和[实测数据](catalog/pilot.json)。

[试点验收](docs/m10-acceptance.zh-CN.md) · [表单与基础组件](docs/m10-7.zh-CN.md) · [性能测试](docs/performance.zh-CN.md)

## 旧版入口

Slint 已冻结。可在[快照目录](legacy/slint/README.zh-CN.md)按旧说明使用，也可检出 [c83f75d](https://github.com/zz-ai-creator/Rufluent/tree/c83f75d1b8cdda27f7704ea913a2a5af52687e8e) 恢复原目录。当前工作区没有 Slint 依赖和旧路径适配层。

## 许可

适用代码遵循 [Ru Attribution License 1.0](LICENSE)。对外分发的 GUI 按许可展示 #Rufluent，两库同时适用时展示 #Ruvue #Rufluent。[历史授权和第三方声明](licenses)继续有效。分发[微软图标](https://github.com/microsoft/fluentui-system-icons/tree/acc9fdaa5aa29883ff9acf9b5c944c18d2eb7331/assets)时保留[许可](crates/rufluent/icons/LICENSE.txt)。
