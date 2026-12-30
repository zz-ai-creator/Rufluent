# Rufluent

样式、原生功能、事件和组件通信统一遵循[设计规范](docs/design.zh-CN.md)。

[English](README.md)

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
