# 浮层

[English](popover.md) · [示例](../examples/popover/App.ruvue) · [组件库](../apps/gallery/src/App.ruvue)

将 RPopoverTrigger 放入 `#trigger` 插槽，将 RPopoverSurface 放入默认插槽。RPopover 管理弹层并按内容确定尺寸。通过 `v-model` 绑定显示状态，通过 `openChange` 监听打开与关闭请求。触发器支持 `label` 和 `disabled`。浮层继承 `size`（small、medium、large）和 `appearance`（neutral、inverted、brand）。三种尺寸的内边距分别为 12、16 和 20 px。

默认位置为 `above-center`。使用 `positioning="below-start"` 可在触发器下方沿起始边对齐。打开后聚焦首个可用操作。按 Escape 或点击外部空白时焦点回到触发器。点击其他按钮时焦点移到该按钮。

## 验证

每组主题和倍率覆盖四个浮层和十次操作。每张参考图连续采集五帧，另核对焦点、展开状态、事件、按钮与文字边界及背景色。`target/popover` 下的报告分别统计浮层内外的 RGB 差异，两区均参与精确比较。现有盒阴影与 React 的连续投影存在差异。箭头位置、悬停打开、焦点限制和读屏输出仍待验证。

```sh
(cd tools/reference && node popover.cjs)
for engine in quickjs v8; do
  python tools/popover.py "$RUVUE" "$RUVIS" "$engine"
  python tools/preset_gallery.py "$RUVUE" --ruvis-path "$RUVIS" --engine "$engine" --popover
done
```
