# Cargo 组件包与图库

[English](gallery.md)

[组件库清单](../crates/rufluent/Cargo.toml)通过[静态入口](../crates/rufluent/src/index.ts)公开组件名称。[图库](../apps/gallery/src/App.ruvue)是独立 Cargo 应用，按名称导入组件。组件库无需应用入口、TypeScript 运行时或源码复制任务。

## 从工作区运行

使用支持 M11 的 Ruvue CLI 和匹配的 Ruvis 源码。后端位于默认搜索路径以外时，追加 `--ruvis-path PATH`。Rust 启动器支持 RUVUE 和 RUVIS 环境变量。

```sh
ruvue metadata --workspace --json
ruvue check -p rufluent --json
ruvue run -p rufluent-gallery
ruvue test -p rufluent-gallery --engine quickjs --json
ruvue test -p rufluent-gallery --engine v8 --scenario apps/gallery/pointer.json --json
python tools/package_surface.py ruvue
```

输入组件名或分类筛选，按 Tab 移到匹配项，再按 Enter 打开。System、Light 和 Dark 切换预览主题。Disable examples 只禁用示例，导航仍可操作。Fields 切页后保留输入，Options 中的两个控件共享状态，Status 使用操作次数。Typography 提供英文、中文、日文和阿拉伯文样本。阿拉伯文仅在标题区域设置方向。图库界面尚未整体本地化，系统字体回退也未验证。

## 从相邻包使用

```toml
[dependencies]
kit = { package = "rufluent", path = "../Rufluent/crates/rufluent" }

[package.metadata.ruvue]
entry = "src/App.ruvue"
```

在 `ruvue new` 创建的项目中，增删或重命名组件依赖后运行 `ruvue sync`，再运行 `cargo check`。该命令仅更新未手动修改的起始文件 `src/lib.rs`，按当前平台的 Cargo 解析结果为直接导出组件的依赖生成匿名导入。自定义 Rust 入口请手动添加 `use kit as _;`。 基础控件可独立使用。需要统一页面布局、字体和颜色时可包裹 `RTheme`。

```vue
<script setup lang="ts">
import { RTheme, RButton as Action } from "kit"
const count = ref(0)
function increment(label: string) { count.value++ }
</script>
<template>
  <window width="320px" height="160px">
    <RTheme>
      <Action label="Add" @pressed="increment"/>
      <text>{{ count }}</text>
    </RTheme>
  </window>
</template>
```

RTheme 提供组件依赖的 CSS 变量。使用 RText 获取 Fluent 排版，内建文本标签为 `<text>`。RFieldSurface 和 RMenuItemSurface 为内部组件。实验中的 RSpinButton 尚未公开。入口包含部分实现的组件，详见[差距清单](../catalog/inventory.json)。

[包检查工具](../tools/package_surface.py)核对打包文件与许可，使用独立应用同时验证依赖和组件别名，并确认私有导入会失败。原 Rust 消费者仍可读取源码常量。图库直接使用公开入口。编译时 Cargo 解析到的依赖源码必须包含所引用文件。

[键盘](../apps/gallery/smoke.json)和[指针](../apps/gallery/pointer.json)场景使用不同方式激活搜索结果，再验证相同的状态变化。[独立对照样本](../apps/fixtures)保留在图库包之外，沿用原有直接源码导入方式复测历史数据。

在工作区根目录运行 `python tools/gallery_checks.py ruvue --ruvis-path ../Ruvis` 可重新生成[图库结果](../catalog/gallery.json)。脚本比较两套引擎的七组截图，并核对两种操作路径的事件顺序与参数。语言示例仅覆盖文本与方向，未验证整套界面的翻译、输入法组合输入或字形覆盖。
