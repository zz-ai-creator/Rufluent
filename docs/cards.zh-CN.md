# 卡片

[English](cards.md) · [独立示例](../examples/cards/App.ruvue) · [组件图库](gallery.zh-CN.md)

使用 `RCard` 组织内容和独立操作。默认采用中等尺寸、填充外观和纵向布局。容器本身不获取焦点，内部按钮支持 Tab、Shift+Tab、Enter 和空格键。

| 组件 | 选项与插槽 |
|---|---|
| RCard | `size` 支持 small、medium、large。`appearance` 支持 filled、filled-alternative、outline、subtle。`orientation` 支持 horizontal、vertical。默认插槽容纳内容，`floatingAction` 放置角落操作。 |
| RCardHeader | 使用 `header` 提供标题，另有可选的 `image`、`description`、`action` 插槽。 |
| RCardFooter | 在默认插槽放置操作，可选的 `action` 插槽靠末端排列。 |
| RCardPreview | 默认插槽提供预览内容，`logo` 插槽提供可选标志。需要为内容指定尺寸。 |

## 验证

在 `tools/reference` 安装锁定的 Fluent UI React 9.75.0 依赖后运行 `node cards.cjs` 和 `node card-edges.cjs`。在仓库根目录分别用 QuickJS 和 V8 运行 `python tools/cards.py CLI RUVIS ENGINE` 和 `python tools/card_edges.py CLI RUVIS ENGINE`，再运行 `python tools/card_pixels.py`。报告与截图写入 `target/`。Gallery 的 `--cards` 场景检查独立操作、键盘顺序和状态保留。

每张浏览器参考图均要求连续五帧一致。独立示例检查 23 个布局框、七个按钮和十一步操作。[卡片内预览](../examples/cards/Edges.ruvue)另外检查 19 个布局框，覆盖三种尺寸、两个方向、浮动操作和长标题换行。仅直接子预览抵消卡片内边距。普通包裹层保留内边距。独立预览没有继承的卡片外边距。

几何与颜色采样独立于整图 RGB 精确比较。整图仍有阴影等差异。整卡选择与激活、焦点分组、强制颜色、标题自动关联和高图片的网格布局仍待实现。
