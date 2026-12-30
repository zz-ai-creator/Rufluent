# RvApp 集成反馈与验收清单

适用于 Rufluent `0.2.0-dev`。初次反馈来自 Windows x64、1040 × 680 窗口下的本地工作树，Rufluent 基点为 `3a156e0`。三个仓库当时均可能含本地修改，提交号不足以单独复现画面。原始记录见 RvApp 仓库的 `docs/qa/frameworks.zh-CN.md`，下文证据文件名相对于该仓库的 `docs/qa/evidence/`。

| 编号 | 现状 | 后续责任 |
| --- | --- | --- |
| RF-01 | [窄栏定向复验](dropdown-narrow.zh-CN.md)通过，历史 938 条经两阶段清零 | 保留参考图自身的 8 次越界与阈值内残差 |
| RF-02 | 图标占位、45px 按钮、导航分隔线与弹性占位组合通过 | 旧应用整页上移原因仍待原样式证据 |
| RF-03 | 已生成 260 个组件的接口索引，12 个常用组件附接入说明 | Rufluent 核对实际示例，Ruvue 负责 inspect 的字段与诊断 |
| RF-04 | 表头错位已在应用侧关闭 | RvApp 保持业务选择器隔离 |
| RF-05 | [复选与开关主题专项](audit-remediation.zh-CN.md)的 4160 区通过，原 646 条清零 | 整窗超 8 点为 693，未重复采集 |

## RF-01　窄容器中的下拉框

在 96px 和 108px 宽的滚动设置栏里，当前值存在，但文字和展开箭头落在可见区域外，见 `open17.png`。[共享样式](../crates/rufluent/src/combobox.css)给根元素设置了 250px 最小宽度，弹层另有 250px 默认宽度。只缩小父容器不能解除根元素的最小宽度。RvApp 在设置页局部调整了触发器所在根元素的最小宽度和宽度，保留弹层独立布局。

[受控示例](../examples/dropdowns/src/Controlled.rv)将 `selected-options` 绑定到选项标识列表，另用 `value` 提供显示文字。示例故意保持原值以演示拒绝选择。应用接受选择时需同步更新这两项。`@option-select` 的第一项是标识，不能假设它等于可见文案。

[派生文案示例](../examples/dropdowns/src/Selection.rv)省略 `value`。展开或持焦时，父级接受新集合会按选中键查找文字。同键替换时递增 `selection-revision`，拒绝时保持不变。初始文字用 `default-value`。失焦关闭后替换集合时列表已卸载，无可派生的文字。仅改名或移除选项不会主动刷新文案，需要实时同步时用 `value` 显式控制。

[窄栏示例](../examples/dropdowns/src/Narrow.rv)使用调用方的类调整根元素宽度。Ruvue `0af3d63`、Ruvis `6182287` 下，浅深两种主题和三档缩放共 438 步、108 帧。1800 个布局框在原误差范围内，432 个触发器的箭头都在按钮内，完整名称、值、焦点和选项状态与参考一致。原生弹层均在视口内。Chrome 在 125% 下另有 8 帧右边缘超出约 0.4 CSS px，保留原值。

首轮像素验收有 1126 条重叠区域记录。日文 180px 和韩文 108px 在部分倍率下，省略号前可见的字符数与参考相差一个。24 个弹层打开状态均缺少参考图中的下方阴影。

Ruvue `3272ec9` 和 Ruvis `4ccfcf7` 的复验保留原图与原门槛。24 帧下方阴影带中通道差大于 8 的像素由 39200 降至 0，最大通道差为 2。1800 个布局框通过，540 个平色采样完全相同。原始评分仍有 1120 条重叠区域记录。整窗超限像素从 664622 降至 572731，其中 4446 个位置为新增。阴影恢复只适用于上述条带。

Ruvue `6d6db1f9` 和 Ruvis `d9e9610` 的复验中，1800 个布局框仍在原门槛内，540 个平色采样完全相同，24 帧阴影带最大通道差仍为 2。原始评分保留 938 条重叠区域记录，含 1.5 倍缩放下的文字抗锯齿差异。相对首轮，整窗超限像素由 664622 降至 512434，其中 6534 个位置为新增。

**验收条件**　保留无约束默认尺寸，提供仅依赖公开接口的窄栏示例。用 96、108、180、250px，覆盖应用五种语言和 100%、125%、150% 缩放。滚动和靠近窗口边缘时，检查触发器、箭头、长文本省略、完整可访问名称、弹层独立测宽与定位。逐步核对方向键、Enter、Esc、焦点返回及选中状态。分别检查派生文案和显式控制。

## RF-02　图标、按钮和导航占位

| 现象 | 可用入口和限制 | 验收条件 |
| --- | --- | --- |
| 子 SVG 放大后文字起点偏左 7px | [RIcon](../examples/icons/src/App.rv) 默认占位 1em。在 14px 字号下给外层 RIcon 传 `:font-size="21"`，再匹配 SVG 尺寸。RvApp 文字起点由 462 回到 469 | 分别检查图标盒、图形和相邻文字。装饰图标不重复报读，有意义的独立图标提供名称 |
| 纯图标按钮只设置宽度仍达不到 45px | [按钮图标插槽](../examples/button-icons/src/IconColumn.rv)使用 `#icon` 和 `aria-label`。[默认样式](../crates/rufluent/src/button.css)对小、标准、大号纯图标按钮分别设 24、32、40px 最大宽度 | 保持各档默认尺寸，另验显式 45px 目标的可见边界、实际命中区及键盘焦点环，普通按钮不受影响 |
| 导航底部区域上移约 110px | [RDivider](../crates/rufluent/src/RDivider.rv) 默认 `flex-grow: 1`，[RNavDivider](../crates/rufluent/src/RNavDivider.rv) 已声明 `flex-grow: 0`。应用限定分隔线不扩张后恢复 | Ruvue 独立最小样例中，240px 高的列含弹性占位和 32px 底部按钮，导航分隔线高 1px，普通分隔线高 104.5px。调用方的类能透传，宽度可能被同名组件样式覆盖。仍需核对原应用组合的最终样式 |

[纯图标按钮示例](../examples/button-icons/src/Targets.rv)使用调用方的 `.page .actions > .target` 同时指定宽、高和最大宽度，默认图标尺寸不变。原选择器优先级不足，按钮实测为 32 × 45px，右侧内点漏掉一次点击。Ruvue `63b12b80`、Ruvis `883392b8` 下，浅深主题、四档缩放共 8 组 104 帧，2,288 个布局框的最大误差为 0.667 CSS px，目标始终为 45 × 45px，焦点和点击计数与 React 一致。1,560 个比较区域中仍有 915 条像素超限，区域包含整窗及局部，存在重叠，保留原门槛。

Ruvue `1b8e3ac0` 与 Ruvis `1051c74` 沿用原 104 帧和全部判据。此前主线还余 74 条，分别来自不透明边框与内阴影未共用轮廓，以及完整包围图标的圆角裁剪改变了路径抗锯齿。两项均在 Ruvis 修正。2288 个框完全相同，1560 区通过。整窗超 8 点从 10453 降到 1524，新增位置为 1.25× 小号按钮焦点态的四点。详见[审计台账](audit-remediation.zh-CN.md)第 1412 组。

[底部导航示例](../examples/nav/src/Footer.rv)在等宽栏中使用同一个弹性占位。窗口高度从 384px 增至 604px 时，`RNavDivider` 保持 1px，前面的状态文字下移 220px。普通 `RDivider` 从 105px 增至 215px，同占位各分得 110px，状态文字只下移 110px。两侧末项都离窗口底部 17px。需要状态和末项一起贴底时使用前者。此例未覆盖内部类，未复现导航分隔线本身异常伸展。应用原页面仍需保留现场层叠样式才能归因。

## RF-03　按公开契约接入

[组件目录](catalog.json)可查入口与模板引用。[接口索引](contracts.json)保留编译器导出的输入、事件参数和插槽。RDropdown、RCombobox、RButton、RIcon、RCheckbox、RSwitch、RSearchBox、RNavItem、RNavDivider、RDivider、RTableRow 和 RTableHeaderCell 另有 `usage` 及直接消费示例。以下按当前模板和 Rust 定义列出容易混淆的用法，沿用[组件事件规范](design.zh-CN.md)。

| 组件 | 绑定与参数 |
| --- | --- |
| [RDropdown](../crates/rufluent/src/RDropdown.rv) | 必填 `aria-label`。`@option-select` 接收 `String` 和 `Vec<String>`，与 `@open-change` 的 `bool` 分开 |
| [RCombobox](../examples/comboboxes/src/ControlledEdge.rv) | 父级接受新的选中集合时，即使键相同也要递增 `:selection-revision`。拒绝请求或继续使用原集合时保持不变。`options-revision` 单独表示候选项集合的替换 |
| [RCheckbox](../examples/checkboxes/src/ChoiceColumn.rv)、[RSwitch](../examples/switches/src/App.rv) | 受控用 `:checked` 与 `@update:checked`，处理器接收 `bool`。非受控初值用 `default-checked`。复选框半选另用 `indeterminate` |
| [RSearchBox](../crates/rufluent/src/RSearchBox.rv) | `v-model` 更新字符串。指定唯一 `input-id`，在已挂载且允许搜索时用 `tasks.host().document().get_element_by_id(...)` 找到真实输入框，再对返回的元素调用 `focus()` |
| [RNavItem](../crates/rufluent/src/RNavItem.rv) | `value` 是导航标识，`@click` 转发 `PointerEvent`。读取 `rustAbi.eventObjects`，避免把通用事件字段当作路由参数 |
| [RText](../crates/rufluent/src/typography/RText.rv) | 正文放在默认插槽中。需要特定字阶时参考[排版示例](../examples/typography/src/App.rv) |
| [RTableHeaderCell、RTableRow](../examples/tables/src/Sort.rv) | 表头列宽 `width` 为整数，`sort-direction` 表示排序状态，点击后的排序由调用方处理。行的 `appearance` 与表头上下文独立 |

**验收条件**　目录和可编译示例应共享默认尺寸、收缩限制、公开令牌、父子组合、无障碍必填项、键盘行为、焦点目标、绑定模式及 Rust 事件签名。用上述八项和 RIcon 逐一核对，记录常见错误及最小修正。仅能导出接口仍不足以证明布局和交互正确。

紧凑尺寸、导航底部固定区、DataGrid 排序与多选及虚拟化、Toolbar 溢出、Dialog 和 Drawer 焦点管理、长文案提示另列为组合示例建议。先查现有组件能否组合实现，再评估是否缺少通用能力。业务扫描、清理、窗口控制和具体品牌色板留在应用层。

## RF-04　表头偏移的更正记录

初报为 125% 缩放下四列表头逐列偏移，见 `files-021.png`。复查发现应用的全局 `.heading` 同时命中 [RTableRow](../crates/rufluent/src/RTableRow.rv) 的表头行，带入标题高度和 12px 间距，每列累积 15 个物理像素。应用改用 `.pageHeading` 后，四列和五列均对齐，见 `aligned.png`。此项按应用样式冲突关闭。遇到同类问题先核对动态类与全局选择器，避免在表头单元格添加补偿。

## RF-05　复合控件的品牌色

原图 `cancel021.png` 中两个选中框仍呈蓝色。初报版本的 [choice.css](../crates/rufluent/src/choice.css) 在普通、悬停和按下时分别定义局部 `--accent`。RvApp 在表格内局部映射三态后，两个选中框均呈品牌色。该实测仅覆盖复选框，开关依据共享样式纳入待验范围。

[公开主题示例](../examples/themes/src/Choices.rv)通过 Provider 内的容器设置复合控件的背景、边框和前景色，并保留嵌套主题与无 Provider 对照。具体变量见[开发指南](development.zh-CN.md)。

在 Ruvue `889b2cc`、Ruvis `c0e9f9b` 的独立宿主中，四种配置的 64 帧共 8192 个布局框与 React 对齐。4096 个平色采样中有 28 个超出原门槛，全部位于切换或恢复主题后的开关滑块。浅色 1× 切换后，首行滑块中心坐标 (353, 28) 的参考色为白色，实际为黑色。已向 Ruvue 转交动态颜色问题。原始评分另保留 2254 条超限区域记录，包含视口、控件和指示器的重叠区域，视觉验收仍未通过。

[主题定义](../crates/rufluent/src/provider.css)区分普通品牌背景 `--colorBrandBackground` 和复合控件背景 `--colorCompoundBrandBackground`、`--colorCompoundBrandBackgroundHover`、`--colorCompoundBrandBackgroundPressed`。自定义色板需区分这两组语义，不能据普通按钮的颜色推断复合控件已继承。

**验收条件**　以[嵌套与动态主题示例](../examples/themes/src/App.rv)为起点，只改变公开主题，避免覆盖 `.choice` 和 `.indicator`。核对标准浅色、深色、高对比度、无 Provider 回退和自定义色板，验证内外 Provider 隔离、动态切换、悬停、按下、禁用、键盘焦点、文字与标记对比度。复选框覆盖未选、选中及半选，开关覆盖开和关。两者分别记录颜色、焦点和受控值结果，保留标准主题基线。

原始样例的颜色过渡终点数值正确，但 Skia SVG DOM 将八位 `#RRGGBBAA` 填色显示为黑色。Ruvue `3272ec9` 曾将填色与透明度分开输出。自 Ruvis `d9e9610` 起，Ruvis 在创建 SVG DOM 前转换颜色属性和简单行内样式中的八位颜色。Ruvue 直接输出颜色值，开关和复选框无需分别适配。Skia 库保持原版本。

在同一批 `4ccfcf7` 宿主上，64 帧的 8192 个布局框和 4096 个平色采样均与参考相同。原 28 个错误黑色滑块已恢复，4 个应为黑色的滑块保持正确。按原门槛，重叠区域差异由 2254 条降至 1142 条，主要涉及文字和矢量图形边缘。全图超限像素从 292870 降至 197881，其中 345 个位置为新增。保留全图和区域原始记录。

在 Ruvue `6d6db1f9` 与 Ruvis `d9e9610` 的消费宿主上，复用原 308 步、64 帧和判据。8192 个布局框与 4096 个平色采样仍全部相同，包括 28 个原错误点和 4 个黑色对照。4160 个检查区域中还有 646 条像素超限记录，其中 644 条在指示器区域，2 条在 Idle 区域。相对最初的 292870 个超限像素，当前为 30121 个，其中 105 个位置为新增。本次关闭错误黑色问题，保留上述区域差异。

## 复验与归属

按 Ruvis、Ruvue、Rufluent 的顺序逐层验证。Skia 作为固定的绘制依赖，用直接绘图定位栅格与混合差异。Ruvis 负责适配这些差异，并验证节点布局、裁剪、绘序和损伤区域。Ruvue 负责样式求值、数据编码和宿主生成。Rufluent 负责公开样式、组合布局和调用契约。下层交付后只复核受影响场景。

以上条件补充场景，继续采用[原验收规则](parity.md)和[依赖核对流程](development.zh-CN.md)。由 Rufluent 统一维护台账，保留最小输入、原始差异、参考图及版本。在各仓库主线按归属修复，确认底层修复和实际链接后，优先复用同源小型示例宿主成组复验受影响入口。应用适配、建议能力和未测场景分别记录，不计作组件验收通过。
