# 浮层

[English](popover.md) · [独立示例](../examples/popover/App.ruvue) · [图库](../apps/fixtures/popover/App.ruvue) · [React](../catalog/popover-react.json) · [QuickJS](../catalog/popover-quickjs.json)

RPopover 管理布尔模型。RPopoverTrigger 支持 label 和 disabled，通过 RButton 暴露展开状态。RPopoverSurface 从最近的 RPopover 获取 size 与 appearance。小、中、大三档内边距分别为 12、16 和 20 px。默认采用中性色，品牌色和反色背景使用对应的对比文字。次要按钮在这些背景中仍使用自己的中性前景色。

示例在触发器之后放置锚定弹层，通过 changed 转发关闭事件。宿主尺寸由操作按钮宽度、两行内容、间距、内边距和边框计算。前三个示例显式指定下方起始侧对齐，测试内部操作、Escape 与外部点击。第四个示例使用 React 默认的上方居中定位。原生宿主目前会根据垂直空间翻转方向，并沿起始侧对齐，默认示例的两个轴均有偏差。四种配置都需要打开时自动聚焦首个可交互子项。箭头定位、焦点约束、悬停打开与内容自适应尺寸仍待补齐。

## 对照

使用 tools/reference 中锁定的依赖和 Chrome。每个主题与缩放组合连续执行十个动作。检查开关事件、展开状态、焦点、按钮几何、浮层颜色采样和 Review 文字着色范围。截图覆盖浅深主题及 1×、2×。当底色与浮层同色时，预期位置的颜色一致无法证明定位正确，因此单独检查几何。

```sh
(cd tools/reference && node popover.cjs)
python tools/popover.py "$RUVUE" "$RUVIS" quickjs
python tools/audit.py --require-parity
```
