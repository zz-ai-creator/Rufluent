# Rufluent

样式、原生功能、事件和组件通信统一遵循[设计规范](docs/design.zh-CN.md)。

[English](README.md)

### 在应用入口设置字体与主题

把自定义类放在根 `RFluentProvider` 上。省略 `theme` 时跟随系统明暗，也可指定 `theme="webLight"` 或用 `:theme="active"` 动态切换预设。

```html
<template>
  <RFluentProvider class="brand">
    <RButton>Create</RButton>
    <RFluentProvider><RLabel>Project</RLabel></RFluentProvider>
  </RFluentProvider>
</template>
<style scoped>
.brand {
  --fontFamilyBase: "Segoe UI", "Microsoft YaHei", sans-serif;
  --colorNeutralForeground1: #147d64;
}
</style>
```

`theme` 选择完整预设，类中的 CSS 令牌覆盖同名值。子 Provider 省略 `theme` 时继承父级，可用自己的类局部覆盖。在子级使用 `theme="auto"` 可恢复跟随系统明暗的 Web 默认令牌，例如[字阶示例](examples/labels/src/Typography.rv)中的 Restored。子级切换预设或使用 `auto` 时，三种字体族仍分别继承父级。需要局部字体时在该节点的类中覆盖对应令牌。方向沿用父级，局部 `dir` 可独立设为 `ltr` 或 `rtl`。普通控件按各自的字重和字号排版。等宽字体与数字字体分别使用 `--fontFamilyMonospace` 和 `--fontFamilyNumeric`。

随包字体需在应用入口用 `@font-face` 声明可访问的包内文件，再把族名填入 `--fontFamilyBase`。参见[动态切换与局部覆盖示例](examples/themes/src/ProviderTypography.rv)及[随库字体采集步骤](docs/portable-visual.zh-CN.md)。示例的 TTF 由采集脚本准备。

### 浮层和独立窗口

同一窗口的菜单、对话框与抽屉应放在调用方的 Provider 下。使用 [RPortal](examples/themes/src/PortalControls.rv) 将内容挂载到外部节点时，主题和字体来自声明位置。目标节点无需再安装主题。

独立原生窗口有自己的文档与字体集合。使用 [ThemeWindows](crates/rufluent/src/window_theme.rs) 同步应用选择的预设、品牌样式键和文字方向。每个文档在入口声明相同的字体资源和品牌类。应用用 `current()` 绑定 Provider，将 `palette` 映射到已声明的类。该接口不复制任意 CSS、字体字节或系统字体设置。

主题的优先顺序为局部覆盖、打开者传入的有效主题、应用默认配置、系统偏好、`webLight`。显式设置 `auto` 直接跟随当前窗口的系统偏好。应用根窗口的 `WindowTheme.preset` 留空时也跟随系统。颜色、品牌字体类和方向可以独立覆盖。参见[桌面示例](examples/themes/src/ProviderWindows.rv)。

1. 在窗口挂载时用 `ThemeWindows::new(&info, fallback)` 创建作用域，调用 `observe_native(&window.native_theme())` 获取初值。将 `BrowserWindowOptions.parent` 设为当前窗口的 `Some(window.id())`，再调用 `open` 打开子窗口，初始主题随 `BrowserWindowOptions.data` 传递。
2. 应用切换主题时调用 `set`。将桌面事件分发给 `handle`，每轮调用 `flush`，将最新有效状态发给子窗口。`NativeThemeUpdated` 会更新系统偏好，显式预设保持不变。组件库不会自行取走应用事件。
3. 绑定界面时读取 `current()`。编辑全局配置时从 `source().clone()` 开始，避免切换字体时将自动主题锁定为当前明暗。独立窗口可调用 `set_overrides(ThemeOverrides { rtl: Some(true), ..Default::default() })` 仅覆盖方向，传入 `ThemeOverrides::default()` 即恢复最新继承值。
4. 如果应用已使用 `BrowserWindowOptions.data`，可在自己的数据格式中嵌入 `WindowTheme::encode()` 的结果，接收时使用 `decode`。默认的 `open` 拒绝覆盖已有数据。

[双窗口示例](examples/themes/src/ProviderWindows.rv) 演示浅色、深色及随库字体与系统字体切换。[验证说明](docs/portable-visual.zh-CN.md) 列出了截图和像素比较命令。

### 组件示例

在[图库](apps/gallery/src/App.rv)打开 **Typography**，对比全部 17 个命名文字预设与默认 Text。[独立示例](examples/typography/src/App.rv)展示了每个预设在 Rust 模板中的用法。

在 **Tabs → Lists and options → Navigation** 试用[分类导航](examples/nav/src/Categories.rv)。

在 Gallery 依次打开 **Tabs → Lists and options → Color choices**。
选择 **Mix a color**，通过 [HSV 滑块](examples/color-sliders/src/App.rv)、
[不透明度滑块](examples/color-sliders/src/Alpha.rv)和[二维选色区](examples/color-sliders/src/Area.rv)调整颜色。
点 **Reset color** 恢复初始值。

可单独试用[列表选择](examples/lists/src/App.rv)、[分组选项](examples/listboxes/src/App.rv)、
[下拉选择](examples/dropdowns/src/App.rv)和[可编辑组合框](examples/comboboxes/src/App.rv)。
在[单行色板](examples/swatches/src/App.rv)和[受控网格](examples/swatches/src/Grid.rv)
中用方向键移动焦点，按回车或空格发出选择请求。在[图案色板](examples/swatches/src/Media.rv)
中选择 Bands 可选中本地图片，Add pattern 则触发独立操作。
在 Gallery 中点击 **Add gold**，选中 Gold，再从 **Related examples** 菜单
选择 **Back to routing** 返回列表。[菜单链接示例](examples/menus/src/Links.rv)
演示如何取消跳转并关闭菜单。

在 **Tabs → Lists and options → Data grid** 打开交付计划。
[数据网格示例](examples/datagrids/src/App.rv)支持方向键逐格移动，
Ctrl+Home 跳到首个列标题，Ctrl+End 跳到末尾单元格。
在 Gallery 中选中一项交付记录，再聚焦 **Team** 并按 Enter 排序，选中状态随记录一起移动。
[排序示例](examples/datagrids/src/SortFiles.rv)演示了如何接受或拒绝排序请求。

[静态表格示例](examples/tables/src/App.rv)展示三种行密度。还可试用[列排序](examples/tables/src/Sort.rv)，或缩窄[图文单元格示例](examples/tables/src/Layout.rv)查看文件名截断。按 **Tab** 可显示[行内操作](examples/tables/src/Actions.rv)，也可试用[多选与单选](examples/tables/src/Selection.rv)。

试用[标签选择器](examples/tag-picker/src/App.rv)，用键盘选择评审人并移除标签。

在[搜索框示例](examples/search/src/App.rv)中试用 Enter、Escape 和清除按钮。在[标签示例](examples/tags/src/App.rv)中选择和移除标签。用方向键切换[工具栏示例](examples/toolbars/src/App.rv)中的分组命令。运行[嵌套主题示例](examples/themes/src/App.rv)可在局部切换 Teams 配色。缩窄[消息栏示例](examples/messages/src/App.rv)的窗口可观察操作区移到文字下方。在图库中打开 **Report details**，选择 **View notifications** 可体验这两项功能。

[旧库清单](docs/inventory.json)已列出全部 87 个原导出名对应的入口。[React 清单](docs/catalog.json)单独记录公开名称的覆盖情况。各组件实测的状态和行为见[对照记录](docs/parity.md)。

面向 Ruvue 和 Ruvis 的 Rust 组件库，以 Fluent UI React v9 为对照。[图库](apps/gallery/src/App.rv)展示文字、按钮、输入框、徽章、分隔线和实时行数进度。可单独运行[双行按钮](examples/compound/src/App.rv)、[图标](examples/icons/src/App.rv)、[在线状态](examples/presence/src/App.rv)、[链接](examples/links/src/App.rv)和[滑块](examples/sliders/src/App.rv)示例。更多变体见[徽章](examples/badges/src/App.rv)、[分隔线](examples/dividers/src/App.rv)和[进度条](examples/progress/src/App.rv)示例。[排版](examples/typography/src/App.rv)与[按钮](examples/buttons/src/App.rv)示例保留 Fluent UI 的具名组件和属性，在内部共享实现。

```html
<RTitle1>Account</RTitle1>
<RButton appearance="primary" size="small" @click="save()">Save</RButton>
<RInput label="Name" placeholder="Name" v-model="name"/>
```

请根据[开发指南](docs/development.zh-CN.md)使用同级目录下的本地源码准备工作区。另见[验收标准](docs/parity.md)和[原 TypeScript 实现](https://github.com/zz-ai-creator/Rufluent/tree/typescript)。

[MITNC-1.0 许可](LICENSE) · [第三方许可](crates/rufluent/licenses)

试用[轮播示例](examples/carousel/src/App.rv)，通过分页标签和前后翻页按钮浏览日程。

试用[分步引导](examples/teaching/src/Steps.rv)、[自适应命令栏](examples/overflow/src/App.rv)和[嵌套上下文](examples/providers/src/App.rv)。

[评审翻页示例](examples/providers/src/ReviewPages.rv)直接组合菜单、教学浮层和翻页按钮。[列表过渡示例](examples/providers/src/Presence.rv)展示如何保留正在退出的项并处理同键重入。可以在[模板索引](docs/catalog.json)中查找每个组件的调用位置，按照[开发文档](docs/development.zh-CN.md#回放上下文对照)复现比较。
