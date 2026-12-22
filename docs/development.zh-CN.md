# 开发指南

根目录是 Cargo 工作区，库包位于 `crates/rufluent/`，通过 `crates/rufluent/src/lib.rs` 导出公开模块。SVG 源文件放在 `crates/rufluent/assets/branding/`，编译时嵌入，使用方运行时无需额外的资源目录。

可运行示例放在 `crates/rufluent/examples/`，公开接口的集成测试放在 `crates/rufluent/tests/`。提交前运行以下检查。

```sh
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --locked
cargo doc --no-deps
```
