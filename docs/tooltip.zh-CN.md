# 工具提示

[English](tooltip.md) · [独立示例](../examples/tooltip/App.ruvue) · [图库](../apps/gallery/src/App.ruvue)

用 `RTooltip` 包裹一个触发控件。操作事件仍由触发控件处理。需要交互内容时可使用浮层。

```html
<script setup lang="ts">
import { RButton, RTooltip } from "rufluent"
</script>
<template>
  <RTooltip content="Save changes" relationship="description">
    <RButton label="Save"/>
  </RTooltip>
</template>
```

## 可访问文本

| relationship | 效果 |
| --- | --- |
| description | 提供描述，即使提示隐藏也能读取。触发控件保留原名称。 |
| label | 使用提示文本作为可访问名称，触发控件显式指定的无障碍标签优先。 |
| inaccessible | 不添加名称或描述，仅用于重复已有信息的提示。 |

## 行为

默认位于上方居中，间距为 4 px。设置 `positioning="below-start"` 可在下方沿起始边对齐。设置 `appearance="inverted"` 可使用反色背景。

指针移入或键盘聚焦会启动显示计时。`showDelay` 和 `hideDelay` 均默认 250ms。指针移入提示内容会取消待执行的隐藏操作。已有提示可见时，移到第二个触发器会跳过初始延时。失焦或按 Escape 可关闭提示。提示本身不获取键盘焦点。通过 `visibleChange` 获取每次可见性变化的布尔值。

## 验证

示例涵盖三种文本关系、默认和自定义延时、指针和键盘切换、Escape 与焦点保留。浏览器参考图必须连续五帧一致。各引擎对照结果位于 `target/tooltip`，应用轨迹位于 `target/tooltip-gallery`。阴影和文字渲染仍存在 RGB 差异。箭头、富文本、受控可见性和实际读屏播报尚未验收。

```sh
(cd tools/reference && node tooltip.cjs)
for engine in quickjs v8; do
  python tools/tooltip.py "$RUVUE" "$RUVIS" "$engine"
  python tools/preset_gallery.py "$RUVUE" --ruvis-path "$RUVIS" --engine "$engine" --tooltip
done
```
