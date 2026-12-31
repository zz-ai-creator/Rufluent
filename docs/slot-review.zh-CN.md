# Fluent 9.75.0 与 Rufluent 的非同名槽位核对

范围是 `tools/slot_inventory.py` 中标记为 `review` 的非动画字段。表格描述模板的静态结构，不代表已通过行为、布局或可访问性验收。空白用 `-` 表示。运行 `python -B tools/slot_review.py` 可检查本表与公开声明的对应关系。

- **默认内容**表示可以通过默认子项提供内容。它不保证能设置原槽的所有属性。
- **组合**表示可通过组合子组件表达。表格中注明尚待实际验证的路径。
- **内置结构**表示已找到相关节点或由关联组件管理。即使有默认外观，消费者也可能无法替换节点或监听其事件。
- **未透传**表示根组件已有同名槽，包装组件没有暴露。
- **缺独立入口**表示在当前模板里没有找到该用途的独立接口。需逐组检查 Fluent 的默认行为和无障碍要求后再决定实现。

| 组件 | 默认内容 | 组合 | 内置结构 | 未透传 | 缺独立入口 | 依据与边界 |
|---|---|---|---|---|---|---|
| RAccordionHeader | - | - | button expandIcon | - | - | 按钮与展开箭头由模板绘制，icon 只控制标题前图标 |
| RAlphaSlider | - | - | input rail thumb | - | - | 原生 range 与轨道、手柄 |
| RAvatarGroupItem | - | - | avatar overflowLabel | - | - | 内部 RAvatar 与成员文字 |
| RAvatarGroupPopover | - | - | content popoverSurface tooltip triggerButton | - | - | 内置触发器、提示及弹层，默认槽放成员列表 |
| RBreadcrumb | - | - | list | - | - | ol 包含默认子项 |
| RCard | - | - | checkbox | - | - | 内置选择框，与 floatingAction 分开 |
| RCarouselAutoplayButton | - | - | icon | - | - | 内置播放与暂停图形 |
| RCarouselButton | - | - | icon | - | - | 内置方向箭头 |
| RCarouselNavContainer | - | autoplay | - | - | autoplayTooltip nextTooltip prevTooltip | 默认槽内组合 RCarouselAutoplayButton 已核同排、焦点与按下状态，前后按钮仅有可访问名称 |
| RCarouselNavImageButton | - | - | image | - | - | 内部 img |
| RCheckbox | - | - | input | - | - | input 与可替换 indicator 分离 |
| RColorArea | - | - | inputX inputY thumb | - | - | 两个输入轴与手柄 |
| RColorSlider | - | - | input rail thumb | - | - | 原生 range 与轨道、手柄 |
| RColorSwatch | - | - | disabledIcon | - | icon | 仅内置禁用图形，普通图形没有插入点 |
| RCombobox | - | - | expandIcon input listbox | - | clearIcon | 编辑器、箭头和选项容器固定，默认槽放选项 |
| RCompoundButton | - | - | contentContainer | - | - | 标题和次级文字共用内部容器 |
| RCounterBadge | - | - | - | icon | - | 根 RBadge 有 icon |
| RDataGridHeaderCell | - | - | button | - | aside | 内部排序按钮，缺少与 RTableHeaderCell 对应的尾部 |
| RDataGridRow | - | selectionCell | - | - | - | 默认槽显式组合 RDataGridSelectionCell |
| RDataGridSelectionCell | - | - | checkboxIndicator radioIndicator | - | - | 内部 RCheckbox 和 RRadio 的 indicator 未开放 |
| RDialogSurface | - | - | backdrop | - | - | 遮罩由外层 RDialog 管理 |
| RDivider | - | - | wrapper | - | - | 默认内容外的标注容器 |
| RDrawerHeaderTitle | heading | - | - | - | - | 默认内容放在 h2，action 独立 |
| RDropdown | - | - | button expandIcon listbox | - | clearButton | 内部按钮、箭头和列表，缺清除按钮 |
| RField | - | - | validationMessageIcon | - | - | 按校验状态选内置图形 |
| RInfoButton | - | - | popover | - | - | 内置弹层 |
| RInfoLabel | label | - | infoButton | - | - | 默认内容传给 RLabel，RInfoButton 固定 |
| RInput | - | - | input | - | contentBefore contentAfter | 缺编辑器两侧内容 |
| RInteractionTagPrimary | primaryText | - | - | - | - | 默认内容在 title，次级文字独立 |
| RMenuItemCheckbox | - | - | - | submenuIndicator | - | 根 RMenuItem 有 submenuIndicator |
| RMenuItemRadio | - | - | - | submenuIndicator | - | 根 RMenuItem 有 submenuIndicator |
| RMessageBar | - | - | bottomReflowSpacer | - | - | 内置换行占位 |
| RMessageBarActions | - | - | - | - | containerAction | 普通操作共用默认槽，未分离容器操作 |
| RNavDivider | - | - | wrapper | - | - | RDivider 管理，当前包装层不接收子项 |
| ROption | - | - | checkIcon | - | - | 内置单选与多选标记 |
| RPersona | - | - | avatar presence | - | - | 内部 RAvatar 和 RPresenceBadge，badgeIcon 仅替换图标 |
| RProgressBar | - | - | bar | - | - | 内部进度条 |
| RRadio | - | - | input | - | - | 原生输入与 indicator 分离 |
| RRatingDisplay | - | - | countText valueText | - | - | 内置计数和评分文字 |
| RRatingItem | - | - | fullValueInput halfValueInput selectedIcon unselectedIcon | - | - | 整星和半星输入，选中与未选中图形 |
| RSearchBox | - | - | dismiss input | - | contentBefore contentAfter | 内置放大镜不提供替换，清除按钮独立于两侧内容 |
| RSelect | - | - | select | - | - | 原生 select 承载默认选项 |
| RSlider | - | - | input rail thumb | - | - | 原生 range 与轨道、手柄 |
| RSpinButton | - | - | decrementButton incrementButton input | - | - | 内部编辑器及上下按钮 |
| RSpinner | - | - | spinner spinnerTail | - | - | 内置环和尾部 |
| RSplitButton | - | - | menuButton primaryActionButton | - | - | 内部 RButton 与 RMenuButton，图标可分别传入 |
| RSplitNavItem | - | - | actionButton navItem toggleButton | - | actionButtonTooltip menuButton menuButtonTooltip toggleButtonTooltip | 操作与切换按钮已有图标，未见独立菜单按钮与提示层 |
| RSwitch | - | - | input | - | - | 原生输入与 indicator 分离 |
| RTab | content | - | - | - | - | 默认槽放入可见文字与隐藏测量副本 |
| RTableCellLayout | main | - | content | - | - | 默认槽放 main，外层还包含 description |
| RTableHeaderCell | - | - | button | - | - | 内部排序按钮，已有 aside 与 sortIcon |
| RTableSelectionCell | - | - | checkboxIndicator radioIndicator | - | - | 通过内部选择控件绘制 |
| RTag | primaryText | - | - | - | - | 两种根节点均有默认标题 |
| RTagPickerControl | - | - | - | - | secondaryAction | 默认子项与固定箭头之间没有独立操作槽 |
| RTeachingPopoverBody | - | - | - | - | media | 仅有正文默认槽 |
| RTeachingPopoverHeader | - | - | dismissButton | - | - | 内置关闭按钮 |
| RTeachingPopoverTitle | - | - | - | - | dismissButton | 默认标题不含关闭按钮，需与 Header 用法分开 |
| RTextarea | - | - | textarea | - | - | 内部原生输入 |
| RToastTitle | - | - | - | - | action media | 仅有标题默认槽 |
| RToolbarDivider | - | - | wrapper | - | - | RDivider 管理，包装层不接收子项 |
| RTreeItemLayout | main | - | expandIcon selector | - | actions aside iconAfter iconBefore | 默认主内容、内置展开和选择，缺左右图标及尾部操作 |
| RTreeItemPersonaLayout | main | - | expandIcon selector | - | actions aside | 复用 RTreeItemLayout，已有 media 和 description |

## 同名字段的消费范围

运行 `python -B tools/slot_consumers.py` 可查看同名槽的实际模板出口、同名输入的 Rust 类型，以及 `examples/*/src` 和 `apps/*/src` 下的直接调用位置。工具保留大小写，区分命名槽与属性，按模板最近父级归属。统计仅覆盖字面量调用，不能证明分支可达、视觉一致、键盘操作或无障碍语义。

81 个同名槽中，64 个在独立示例中直接传入，其中 18 个在应用中也有使用。以下 17 个有模板出口，仍缺直接消费样例。

| 分组 | 待验证的槽 | 验证重点 |
|---|---|---|
| 选择 | `RCheckbox.indicator`、`RRadio.indicator`、`RSwitch.indicator` | 三者均在装饰容器内替换子内容。检查默认内容是否退出、状态切换、禁用、名称和实际输入命中。Switch 的默认位移选择器在内部滑块上，不能假定自定义子节点自动获得位移。 |
| 表头 | `RTableHeaderCell.sortIcon`、`RDataGridHeaderCell.sortIcon` | 仅排序方向有效时渲染。核对未排序、升降序、反向布局及排序按钮名称。 |
| 导航和工具栏 | `RAppItemStatic.icon`、`RHamburger.icon`、`RNavCategoryItem.icon`、`RNavCategoryItem.expandIcon`、`RToolbarRadioButton.icon`、`RToolbarToggleButton.icon` | 图标与标题的顺序、展开或选中语义、键盘焦点。 |
| 头像和消息 | `RAvatar.badge`、`RAvatar.icon`、`RMessageBar.icon` | 图像、首字母及替代图标的优先级，徽章位置和重复朗读。 |
| 输入和标签 | `RSelect.icon`、`RTag.dismissIcon`、`RInteractionTagPrimary.secondaryText` | 原生选择入口、删除动作与多行内容的可见性。 |

19 个同名输入中，18 个是字符串，均有直接示例。剩余的 `RListItem.checkmark` 为布尔值，只有列表注入选中上下文时才控制内置复选框显隐，不接收自定义图形。不要仅凭同名字段将字符串、布尔值或装饰容器的子内容当作完整的 Fluent 节点定制能力。
