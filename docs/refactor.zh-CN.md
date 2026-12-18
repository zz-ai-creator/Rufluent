# Rufluent 组件重构与验收

[English](refactor.md)

以 [Fluent UI React 9.75.0](../catalog/react-v9.json) 为行为和视觉依据。现有组件是回归样本，需逐项验证。[清单](../catalog/refactor.json)按唯一主阶段列出 84 个公开导出、六个内部实现及新增项。分阶段验收，不以旧版测试通过代替当前验证。

## R1 · 工程与主题

锁定 Ruvue 远程依赖 701d27ac6d798ab3f97ddb660310962e7843ea54，包含 e39c543 的样式复用、38f6329 的不可达祖先选择器过滤、逻辑文本对齐和字形溢出显示。验证工作区、独立包导入和资源归属。对照 459 个主题令牌和 17 个排版预设，提取公共 CSS，复测行为、视觉和性能。

`RHighContrast`, `RTheme`

## R2 · 文字与媒体

从 RBody1 开始逐项验证 17 个预设，再验证通用文本、标签关联、图标、图片加载与头像回退。检查混排、换行、方向、字体与行高。

`RBody1`, `RBody1Strong`, `RBody1Stronger`, `RBody2`, `RCaption1`, `RCaption1Strong`, `RCaption1Stronger`, `RCaption2`, `RCaption2Strong`, `RDisplay`, `RLargeTitle`, `RSubtitle1`, `RSubtitle2`, `RSubtitle2Stronger`, `RTitle1`, `RTitle2`, `RTitle3`, `RText`, `RLabel`, `RIcon`, `RImage`, `RAvatar`

## R3 · 基础组件

验证尺寸、外观、内容插槽、按钮分区、禁用、键盘激活、焦点和进度语义。菜单按钮与 R6 联测。

`RBadge`, `RButton`, `RCompoundButton`, `RCounterBadge`, `RDivider`, `RSplitButton`, `RMenuButton`, `RPresenceBadge`, `RProgressBar`, `RToggleButton`

## R4 · 表单

复核内部 RFieldSurface。验证输入法、选区、撤销、校验、描述与必填关联、受控拒绝及组导航。

`RCheckbox`, `RField`, `RInput`, `RTextarea`, `RRadio`, `RRadioGroup`, `RSelect`, `RSpinButton`, `RSwitch`

## R5 · 组合组件

验证嵌套上下文、单选多选、动态增删、漫游焦点、折叠动效与内容尺寸。

`RAccordion`, `RAccordionHeader`, `RAccordionItem`, `RAccordionPanel`, `RBreadcrumb`, `RBreadcrumbButton`, `RBreadcrumbDivider`, `RBreadcrumbItem`, `RCard`, `RCardFooter`, `RCardHeader`, `RCardPreview`, `RTab`, `RTabList`

## R6 · 浮层

复核 RTooltip 和内部 RMenuItemSurface。验证锚点、层叠、外部点击、嵌套关闭顺序、Escape、Tab 和焦点恢复。

`RDialog`, `RDialogActions`, `RDialogBody`, `RDialogContent`, `RDialogSurface`, `RDialogTitle`, `RDialogTrigger`, `RDrawer`, `RDrawerBody`, `RDrawerFooter`, `RDrawerHeader`, `RDrawerHeaderTitle`, `RInlineDrawer`, `RMenu`, `RMenuDivider`, `RMenuGroup`, `RMenuGroupHeader`, `RMenuItem`, `RMenuItemCheckbox`, `RMenuItemRadio`, `RMenuItemSwitch`, `RMenuList`, `RMenuPopover`, `RMenuSubTrigger`, `RMenuTrigger`, `ROverlayDrawer`, `RPopover`, `RPopoverSurface`, `RPopoverTrigger`, [`RTooltip`](tooltip.zh-CN.md)

## R7 · 联合验收

逐项核对独立消费者、图库、API 文档和打包清单。复跑完整交互与视觉矩阵，按相同工作负载比较性能。列出未通过项及最小复现。

## 实现与证据

通过 src/index.ts 公开 R 前缀组件。每个组件保留一个实现入口，优先使用语义标签、CSS Lite 级联与共享令牌、组件组合和 Vue 脚本。仅在平台能力必需时采用原生桥接。按职责共享样式与逻辑，不混合不同语义。不增加旧接口兼容层，不通过坐标、颜色或 DPI 偏移修正截图。

逐项记录 React 属性和默认值、插槽、结构、事件顺序、受控与非受控模型。独立导入和图库都要覆盖 QuickJS、V8 × 浅色、深色 × 1×、2×。验证键盘、焦点、无障碍名称、角色、值和状态。参考图等待字体与布局稳定后连续五帧一致。纯色精确比较，几何误差不超过一个逻辑像素，保留完整像素差异并单列栅格化差异。未测项保持开放。

历史基线包括[图库](../catalog/gallery.json)、[文字](../catalog/typography-quickjs.json)和[浏览器负载](../catalog/performance-full-react.json)。性能使用 800×600 窗口、一个输入框与 100 个 32px 按钮，分别记录冷暖启动、空闲、滚动、编辑、批量更新与 100ms 阻塞。区分构建耗时、保存到可见反馈和运行时开销。

## 包内样式

在 scoped 样式块内使用 `@import "rufluent/webLightTheme.css";` 和 `@import "rufluent/typography.css";`。容器使用 `webLightTheme` 类，后代元素使用 `body1` 类。其他主题分别导入同名文件。类名与 [themes.json](../catalog/themes.json) 的键一致。主题变量只在对应类下定义。前景和背景可分别引用 `var(--colorNeutralForeground1)` 和 `var(--colorNeutralBackground1)`。排版样式继承主题变量，未设置时使用 Web 默认值。

运行 `python tools/theme_css.py --check` 比较生成的 CSS 与清单。运行 `python tools/check_theme_css.py <cli> --ruvis-path <renderer> --engine quickjs` 并换用 `v8` 复测。独立消费者通过包别名导入七套主题，在运行中切换常规字重令牌。此项单独验证 CSS 解析，组件行为另行验收。

## 排版预设

从包导入具名组件，例如 `import { RBody1 } from "rufluent"`，在默认插槽提供文本。每个预设由 [生成器](../tools/presets.py) 生成。私有 RPresetLine 接收对齐、换行、块布局、斜体与下划线属性，公开样式表提供字体族、大小、行高与字重。RBody1 对应 React 的 Body1，默认 14px、20px 行高、字重 400。默认从起始边对齐，允许换行。未实现完整的浏览器内联排版、删除线、截断和两端对齐。

运行 `python tools/presets.py --check` 检查源码。在 tools/reference 下执行 `node typography.cjs` 采集稳定参考。在仓库根目录执行 `python tools/typography.py <cli> <renderer> quickjs` 检查预设集，执行 `python tools/preset_consumer.py <cli> RBody1 --ruvis-path <renderer> --engine quickjs` 单独验证导入、文本更新、焦点顺序及相邻实例的样式隔离。两项都需以 v8 重跑。图库通过 `python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine quickjs --theme light --scale 1` 验证，组合两种引擎、明暗主题、1× 和 2× 后执行 `python tools/preset_results.py RBody1`。保留像素差异。

在 tools/reference 下执行 `node preset-alignment.cjs`，为每个预设生成稳定的 React 换行和对齐参考。在独立消费者之后，用相同的参数运行 `tools/preset_alignment.py`（传入对应的具名预设）验证左右书写方向、父级居中隔离和换行。RBody1 的基础契约已覆盖，读屏与字体回退仍待验证。

使用 `python tools/preset_raster.py` 将所有行的差异与原图交叉核对。默认文字与对齐场景分别统计像素。对齐场景同时比较完整行与行中部墨迹，以识别降部跨行。几何通过时仍保留原始像素差异。

在 tools/reference 中运行 `node typography.cjs text` 和 `node preset-alignment.cjs RText` 采集参考图。两个引擎分别运行 `python tools/typography.py <cli> <renderer> <engine> text`，每个引擎构建一次独立消费者，并用同一二进制重放四种配置。完成上述独立导入、对齐和 Gallery 检查后运行 `python tools/preset_results.py RText`。14 行样本覆盖十档字号和四档字重。行内流式排版、省略号、删除线、两端对齐、读屏输出及跨字体族回退仍待验证。

在 tools/reference 中运行 `node labels.cjs` 和 `node label-association.cjs` 采集 RLabel 参考图。回到仓库根目录，分别用 QuickJS 和 V8 执行下列命令。检查覆盖七种标签、装饰标记的无障碍隐藏、焦点转移、动态关联、复选框事件和 Gallery 重挂载。指针点击禁用目标时，复选框保持原值。按名称激活该目标应返回 RV9401。无障碍树检查未覆盖实际读屏输出。

~~~sh
python tools/labels.py <cli> <renderer> <engine>
python tools/label_association.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --engine <engine> --ruvis-path <renderer> --labels
~~~

在 tools/reference 中运行 `node icon-component.cjs`，回到仓库根目录运行 `python tools/icon_component.py <cli> <renderer> <engine>` 和 `python tools/preset_gallery.py <cli> --engine <engine> --ruvis-path <renderer> --icons`。RIcon 与 React Icons 2.0.344 使用相同的 ChevronDownRegular 路径，覆盖 16、20、24、32 像素，验证装饰隐藏、可访问名称、动态标题、焦点顺序、几何与精确 RGB 输出。报告位于 target/icon-quickjs 和 target/icon-v8。

在 tools/reference 执行 `node images.cjs` 后，在仓库根目录执行 `python tools/images.py <cli> <renderer> <engine>`。RImage 示例覆盖两个包的图片来源、动态切换、加载失败与恢复，以及 Flex 和普通块容器中的固有尺寸、占满宽度、适配模式和单轴尺寸。上述 Gallery Status 场景也检查图片替换和恢复。

RAvatar 的可访问名称优先取 `ariaLabel`，其次取 `name` 和首字母。未命名且无首字母的占位头像按装饰图隐藏，React 在此场景保留无名称的图像角色。图片加载或失败回退时，根元素的可访问名称保持不变。使用与 `tools/images.py` 相同的参数运行 `tools/avatar.py`、`tools/avatar_icon.py` 和 `tools/avatar_identity.py`，两个引擎完成后用 `python tools/avatar_edges.py` 对比固定布局取样和原始墨迹相对取样。精确像素结果独立保留。

使用 `badge="busy"` 添加状态徽章。通过 `badgeLabel` 提供本地化状态名称，或用 `ariaLabel` 指定完整可访问名称。可在 `badge` 插槽放入自定义内容。头像宽度小于 28 或分别达到 28、40、56、64、96 像素时，对应徽章直径为 6、10、12、16、20、28 像素。设置 `rtl` 将徽章置于左侧。图片与活动环的缺口会透出底层背景。

在 tools/reference 运行 `node avatar-badge.cjs` 和 `node avatar-status.cjs`。在仓库根目录对每个引擎分别运行 `python tools/avatar_badge.py <cli> <renderer> <engine> <case>` 和 `python tools/avatar_status.py <cli> <renderer> <engine> <case>`，覆盖 `light-1`、`light-2`、`dark-1`、`dark-2`。交互样例检查焦点遍历、可访问名称、照片徽章的移除与恢复及 RTL 自定义插槽。

两个引擎跑完全部场景后，执行 `python tools/avatar_badge_report.py`。脚本逐张核对浏览器参考帧并比较两种引擎的输出。

## 按钮

`RButton` 默认使用中号、圆角和次要外观。`disabled` 跳过键盘遍历。`disabledFocusable` 保留键盘焦点并阻止激活，同时设置两者时也保留焦点。使用 `icon` 插槽放置图标。纯图标按钮需要 `ariaLabel`，小、中、大号的边长分别为 24、32、40 像素。激活时 `pressed` 携带标签，纯图标按钮使用可访问名称。

在 tools/reference 运行 `node button-contract.cjs`，然后在仓库根目录运行 `python tools/button_contract.py <cli> <renderer> <engine> <case>` 和 `python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --buttons`。每个引擎都要覆盖上述四个场景。圆角、图标、正文和控件外部的像素差异分别记录，所有区域均参与严格比较。

## 徽章

`RBadge` 默认使用品牌色、中号、圆形和实心外观。内容放在默认插槽，图标放在 `icon` 插槽。使用 `iconPosition="after"` 将图标置于文字后。徽章不加入键盘焦点顺序。

`RCounterBadge` 默认隐藏零值。使用 `showZero` 显示零，`overflowCount` 设置上限，默认超过 99 显示 99+。自定义内容优先于自动生成的数字。`dot` 显示直径 6 像素的圆点。两者共享私有 `RBadgeSurface`，徽章尺寸与图标外溢独立。

在 tools/reference 依次运行 `node badge.cjs` 和 `node counter-badge.cjs`。回到根目录对两个引擎分别执行 `python tools/badge.py <cli> <renderer> <engine>`、`python tools/counter_badge.py <cli> <renderer> <engine>` 和 `python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --badges`。最后运行 `python tools/badge_edges.py`。报告保存在 target/badge 和 target/counter-badge。扫描线检查与精确像素比较分别判定。

## 分隔线

`RDivider` 默认水平显示。`vertical` 同时改变布局和无障碍方向。默认插槽内容作为分隔线名称。用 `alignContent`（start、center、end）和 `inset` 控制位置。

在 tools/reference 中运行 `node divider.cjs`，再从仓库根目录为每个引擎执行以下命令。

```sh
python tools/divider.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --dividers
```

## 进度条

`RProgressBar` 接受 `ariaLabel` 和可选的 `value`、`max`、`color`、`shape`、`thickness`。上限默认为 1，非正上限也按 1 处理。进度值限制在 0 到上限之间，超过 0.01 时宽度采用 300 毫秒的 ease 过渡。省略值时不暴露当前值，色块每三秒滑过轨道一次。减少动态效果模式下，色块铺满轨道并循环改变透明度。放入 `RField` 时，字段标签提供名称，验证消息、提示和显式描述依次排列。`color` 可覆盖验证状态颜色。没有字段标签时请提供 `ariaLabel`。

在 tools/reference 运行 `node progress.cjs` 和 `node progress-fields.cjs`，再从仓库根目录分别使用两个引擎运行以下命令。`target/progress` 保留每帧图像和数值。参考帧不稳定时，对应场景停止像素对比，整体验收失败。

```sh
python tools/progress.py <cli> <renderer> <engine>
python tools/progress_fields.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --progress
```

两个引擎都完成后，运行 `python tools/progress_report.py` 核对 92 对截图。与浏览器的差异和不稳定的参考帧仍会使验收失败。

## 切换按钮

`RToggleButton` 和 `RButton` 共享 `components/button.css`，选中状态由 `RToggleButton` 单独处理。使用 `defaultChecked` 初始化本地状态，使用 `v-model:checked` 双向绑定。父组件可以通过 `:checked` 和 `@update:checked` 决定是否接受更新。激活时先触发 `pressed`，随后请求切换。`ariaPressed` 表示持久选中状态，`pressed` 观察字段仅表示按键或指针正在按下。`disabledFocusable` 允许聚焦但阻止激活。

示例见 `examples/button/Toggle.ruvue`。在 tools/reference 下运行 `node toggle.cjs`，然后从仓库根目录为每个引擎执行以下命令。

```sh
python tools/toggle.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --toggles
```

## 性能复现

基准生成工具需要可读取提交 `6a2fd2c` 中的原始按钮 Git 对象。请使用包含该历史的仓库。

先运行 `python tools/performance_fixtures.py`，再按顺序运行以下脚本，将 quickjs 替换为 v8 重复一次。图像与测量结果位于 target/performance。首轮和重复轮次均记录宿主缓存实际命中情况。计时包含命令启动、编译、脚本执行、离屏渲染和截图写入。显示器呈现延迟与空闲资源仍需单独测量。

视觉报告会记录每个未通过的画面，并以非零状态退出。计时重放独立运行，计时成功不会抵消视觉失败。

```sh
python tools/performance_visual.py <cli> <renderer> quickjs
python tools/performance_report.py quickjs
python tools/performance_candidate.py <cli> <renderer> quickjs
python tools/performance_replay.py <cli> --ruvis-path <renderer> --engine quickjs
```

历史工作负载与当前 React 参考分别验收。完成双引擎采集后，在 `tools/reference` 执行 `node performance-focus.cjs`，再回到根目录执行 `python tools/performance_focus.py`。浏览器在每次激活后移开指针。对比范围包含聚焦行的全部像素和圆角。两类检查遇到像素差异均返回非零退出码。

## 复合按钮与拆分按钮

`RCompoundButton` 通过 `secondaryContent` 属性或同名插槽显示可选的副标题。使用自定义内容时，请通过 `ariaLabel` 提供完整的无障碍名称。按钮触发 `pressed` 时传入主标题。`disabledFocusable` 允许键盘聚焦并禁止执行操作。

`RSplitButton` 包含两个独立按钮。主操作触发 `pressed`，菜单触发器触发 `menuPressed`。使用 `menuLabel` 区分两者。省略时，菜单触发器使用主操作的名称。`menu` 插槽容纳与外层 `RMenu` 关联的弹层。选择和关闭示例见 `examples/split-button/Buttons.ruvue`。

在 `tools/reference` 中执行 `node compound.cjs` 与 `node split-button.cjs`，再在仓库根目录用两种引擎分别执行以下命令。

```sh
python tools/compound.py <cli> <renderer> <engine>
python tools/split_button.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --buttons
```

复合按钮场景分别记录指针按键状态、CSS 焦点可见性和 Fluent 键盘焦点标记。在每个缩放档位检查顶边三行逻辑像素，并比较整帧。拆分按钮场景检查两个焦点目标、菜单展开状态、命令顺序和分隔线颜色。几何通过后仍保留像素差异。

## 菜单按钮

在 `RMenu` 中使用 `RMenuButton` 切换弹层，也可通过 `expanded` 设置独立触发器的展开状态。标题来自 `label` 或默认插槽。未指定 `ariaLabel` 时，按钮使用可见文字作为无障碍名称。纯图标按钮应显式提供名称。没有标题时，`icon` 插槽替代箭头。`menuIcon` 插槽用于自定义箭头。

示例见 `examples/menu-button/Slots.ruvue`。在 `tools/reference` 中运行 `node menu-button.cjs`，再在根目录执行 `python tools/menu_button.py <cli> <renderer> <engine>`。图库与拆分按钮共用 `--buttons` 场景。

## 在线状态徽标

`RPresenceBadge` 提供带状态名称的图像语义，默认状态为 `available`，尺寸为中等。可通过 `ariaLabel` 指定本地化名称或补充上下文。离开办公室时，默认名称追加“out of office”，已有该名称时不重复。`icon` 插槽中的图形属于装饰。徽标没有键盘动作。

`examples/presence-badge` 通过公开接口覆盖八种状态、六种尺寸和两种 `outOfOffice` 取值。在 `tools/reference` 中运行 `node presence-badge.cjs` 和 `node presence-slot.cjs` 生成参考图。回到根目录，为 QuickJS 和 V8 分别逐条运行以下命令。首项比较即使在像素或纯色检查失败时也会写入报告，动态更新重放需要该报告。

```sh
python tools/presence_badge.py <cli> <renderer> <engine>
python tools/presence_slot.py <cli> <renderer> <engine>
python tools/presence_updates.py <cli> <renderer> <engine>
python tools/preset_gallery.py <cli> --ruvis-path <renderer> --engine <engine> --presence
```

## 多行输入

从 `rufluent` 导入 `RTextarea`。[独立示例](../examples/textarea/Fields.ruvue)展示了本地模型、初始值和受控写入。双向编辑使用 `v-model`。需要在接受编辑前验证内容时，绑定 `:modelValue` 并处理 `@update:modelValue`。处理函数收到包含换行符的候选字符串，保持传入值不变即可拒绝编辑。

使用 `ariaLabel` 或通过 `RField` 提供标签。编辑器继承字段尺寸、描述、必填和校验状态。默认外观为 `outline`，尺寸为 `medium`，默认关闭拖动调整大小。`resize` 支持 `none`、`vertical`、`horizontal` 和 `both`。Tab 可以聚焦只读编辑器，会跳过禁用编辑器。

在 `tools/reference` 下运行 `node textarea.cjs`，再在仓库根目录运行 `python tools/textarea.py <cli> <renderer> <engine>`。五种状态逐一对照稳定的 Chrome 参考图。Gallery 使用 `tools/preset_gallery.py --textarea`。编辑行为与像素结果分开记录。输入法组合、读屏播报及实际拖动调整尺寸仍需单独验证。

如需核查浏览器图层，可运行 `node textarea.cjs --layers`。该模式保留独立的延迟采样和合成原因，不会替换参考图。

## 单行输入

[输入框示例](../examples/input/Fields.ruvue)展示了 `RInput` 的三种用法。用 `v-model` 双向绑定，用 `modelValue` 提供初始值，或用 `:modelValue` 与 `@update:modelValue` 让父组件决定是否接受更新。一次撤销可清除连续键入的内容。按 Enter 保持单行。`readOnly` 允许聚焦和选择文字，`disabled` 会让键盘导航跳过编辑器。

用 `ariaLabel` 或外层 [RField](../examples/input/Association.ruvue) 提供可访问名称。字段向编辑器传入尺寸、校验状态、必填状态和描述。可用 `ariaDescribedBy` 追加描述 ID。用 `contentBefore` 和 `contentAfter` 插槽放置货币、单位等辅助内容。默认尺寸为 `medium`，外观为 `outline`。

在 `tools/reference` 下运行 `node input.cjs` 和 `node fields.cjs`，然后在仓库根目录针对每个引擎执行 `python tools/input.py <cli> <renderer> <engine>` 和 `python tools/field_appearances.py <cli> <renderer> <engine>`。报告位于 `target/input` 和 `target/field-appearances`，区分逻辑布局边界与取整后的绘制边界。`tools/preset_gallery.py --input` 验证搜索、编辑、撤销、重做、Tab 和禁用状态。矩阵覆盖普通文本，其他输入类型、输入法和读屏需单独验证。

## 字段标签与反馈

在 `RField` 中放置一个 `RInput` 或 `RTextarea`。[字段示例](../examples/field/Fields.ruvue)展示了纵向及横向排列。标签通过 ID 关联控件。如需固定 ID，在字段上设置 `controlId`。描述依次包含校验消息、提示和控件追加的描述。必填星号仅用于视觉提示。

未指定 `validationState` 时，校验消息默认为错误。错误和警告使用警报角色，只有错误会把编辑器标为无效。成功和普通消息保留为描述。可通过 `validationMessageIcon` 插槽替换默认图标。

先在 `tools/reference` 下运行 `node field.cjs`，再运行 `python tools/field.py <cli> <renderer> <engine>`。每种布局以浏览器连续五帧稳定图为参考，逐项验证标签、编辑器与剪贴板。Gallery 的 `--field` 场景验证必填字段从错误切换至成功再恢复错误。角色和描述断言不代表读屏语音已验证。

独立示例 `examples/field/Validation.ruvue` 初始隐藏字段。测试对照 React，逐步检查显示、输入与清空后的焦点、值、有效性和描述，再隐藏并重新显示字段，检查警报和 Tab 顺序。

## 复选框

[二态示例](../examples/checkbox-field/App.ruvue)和[混合态示例](../examples/checkbox-field/Mixed.ruvue)均使用公开导出的 `RCheckbox`。通过 `v-model` 绑定布尔值，通过 `v-model:mixed` 单独绑定混合态标记。激活混合态复选框会清除标记并请求选中。键盘导航跳过禁用项。外层 `RField` 提供必填、无效状态和描述。

在 `tools/reference` 下运行 `node mixed.cjs binary` 和 `node mixed.cjs mixed`。回到工作区根目录，分别使用两种模式和两个引擎执行 `python tools/checkbox_field.py <cli> <renderer> <engine> <mode>`。指示器、标签文字和整图分别对比。Tab 导航从新页面开始，以隔离鼠标焦点的影响。Gallery 的 `--checkbox` 场景验证标签激活、空格键释放、共享状态和导航。

## 单选组

[三种布局](../examples/radio-group/Groups.ruvue)通过 `RRadioGroup` 的 `v-model` 绑定选中值。组内 `RRadio` 使用不同的 `value`。激活新选项时，选项先触发 `change`，组随后发出 `update:modelValue` 和 `change`。显式设置 `:disabled="false"` 或 `:required="false"` 可覆盖组默认值。

[字段示例](../examples/radio-group/Fields.ruvue)演示字段描述、禁用继承和拒绝更新的受控组。单击字段标题不会替用户选择选项。在 `tools/reference` 运行 `node radio-group.cjs`，随后在仓库根目录运行 `python tools/radio_group.py <cli> <renderer> <engine>`。Gallery 的 `--radio` 场景检查方向键跳过禁用项、循环选择和页面切换后的状态。

## 开关

[RSwitch](../examples/switch/Switches.ruvue) 的布尔型 `v-model` 默认为 false。`labelPosition` 可选 `before`、`after`（默认）或 `above`。默认尺寸为 `medium`，紧凑尺寸为 `small`。松开空格键时切换。[受控示例](../examples/switch/Controlled.ruvue) 拒绝更新，每次激活仍先请求 `update:modelValue`，再通过 `change` 发出尝试设置的布尔值。

在 `tools/reference` 运行 `node switch.cjs`、`node switch.cjs positions` 和 `node switch-motion.cjs`。在工作区根目录用 `quickjs` 和 `v8` 分别运行 `python tools/switch.py <cli> <renderer> <engine> <mode>`（模式为 `default` 和 `positions`）及 `python tools/switch_motion.py <cli> <renderer> <engine>`。将新生成的冻结参考目录传给 `python tools/switch_motion_pixels.py <directory>`。Gallery 测试用 `--switch` 检查键盘导航与状态保留。

双向动效采用 Fluent UI React v9 Switch 的 200 ms 曲线，减少动效时缩短至 0.01 ms。从 0 到 200 ms 采样五次，位移在几何容差内。颜色插值仍有单通道 1 级偏差，整图像素仍有差异。尚未验证读屏播报及从右向左的动效。

## 下拉框

[下拉框示例](../examples/select/App.ruvue) 从 `rufluent` 导入 `RSelect`。传入的 `options` 数组每项包含唯一字符串 `value`、可见标签 `label`、布尔值 `disabled` 和可选的 `ariaLabel`。`v-model` 绑定选项值。未绑定时，重排保留选中项。绑定后，每次替换列表都重新查找传入的值。仅替换选项不会触发变更事件。

方向键跳过禁用项。Home 和 End 分别移到首尾可用项。展开后先预览选择，实测 Chromium 序列中 Escape 和 Tab 都提交待选值。父组件拒绝更新时仍会收到尝试值。表单字段提供无障碍名称、描述、必填和无效状态。

在 `tools/reference` 运行 `node select-options.cjs`。将输出目录的**名称**传给仓库根目录下的 `python tools/select_options.py <cli> <renderer> <engine> <capture-name>`，分别验证两个引擎。每轮截图独立检查五帧稳定性。仅检查行为时，第一条命令追加 `--behavior`，第二条用该选项替代目录名。Gallery 场景使用 `--select`。图像对照覆盖四个闭合控件，圆角、图标和禁用文字仍有像素差异。此对照未验证浏览器弹层绘制和读屏播报。

## 数字步进框

[RSpinButton](../examples/spin-button/App.ruvue) 支持小数步长、翻页步长、可选上下限、键盘编辑和只读值。用 `defaultValue` 设置本地初值。[受控模式](../examples/spin-button/Controlled.ruvue) 绑定数值模型，例如 `ref<number>(2)`。步进操作请求更新数值并发出 `change`。直接编辑后按 Enter 或移开焦点，通过 `displayChange` 发出原始文本。受控父组件负责解析、接受或拒绝。Escape 放弃草稿。

在 `tools/reference` 运行 `node spin-button.cjs` 和 `node spin-states.cjs`。在根目录依次运行 `python tools/spin_checks.py <cli> <renderer>`、`python tools/spin_visual.py` 和 `python tools/spin_states.py`。每个引擎分别运行 `python tools/spin_controlled.py <cli> <renderer> <engine>`。Gallery 测试使用 `--spin`。

拒绝编辑时，显示值与无障碍数值同步恢复。Chromium 中的 Fluent UI React 有时在 `aria-valuenow` 中保留已拒绝的数字。对照测试单独记录此差异。圆角和箭头仍有光栅化差异。尚未验证指针长按连发和读屏播报。

## 标签页

从 `rufluent` 导入 `RTabList` 和 `RTab`。用 `ariaLabel` 命名列表，每个标签提供唯一的字符串 `value` 和可见的 `label`。本地选择使用 `defaultSelectedValue`，双向绑定使用 `v-model`。父组件可保持绑定值不变来拒绝请求。重复激活也会通过 `tabSelect` 报告请求值。

方向键移动焦点，Enter 或空格选择当前项。开启 `selectTabOnFocus` 后，获得焦点即请求选择。列表统一设置 `vertical`、`size`、`disabled` 和默认开启的 `reserveSelectedTabSpace`。禁用项省略选中语义，预留宽度的文字不进入无障碍树。

在 `tools/reference` 运行 `node tabs.cjs` 和 `node tab-focus.cjs`。在仓库根目录对两个引擎分别运行 `python tools/tabs.py CLI RUVIS ENGINE` 和 `python tools/tab_focus.py CLI RUVIS ENGINE`。`examples/tabs` 的公开导入示例覆盖手动与自动选择。Gallery 的 `--tabs` 场景分别检查主题与语言。像素差异与焦点、事件顺序、选中状态独立记录。

## 折叠面板

从 `rufluent` 导入 `RAccordion`、`RAccordionItem`、`RAccordionHeader` 和 `RAccordionPanel`。各项使用唯一的字符串值，并在各项上用 `panelId` 指定唯一的面板 ID。标题按钮通过 `aria-controls` 关联面板。收起时保留子节点。

用 `defaultOpenItems` 初始化本地数组，单选模式只取首项。通过 `v-model` 双向更新，或用 `:modelValue` 和 `@update:modelValue` 接受或拒绝数组更新。`toggle` 事件提供激活项的值和请求展开的数组。`multiple` 允许同时展开多项，`collapsible` 允许收起最后一项。锁定展开的标题仍能获得焦点，禁用项跳过键盘导航。

在 `tools/reference` 运行 `node accordion.cjs`、`node accordion.cjs multiple` 和 `node accordion-motion.cjs`。在仓库根目录运行 `python tools/accordion.py CLI RUVIS ENGINE`，再追加 `multiple` 运行一次。用 `python tools/accordion_motion.py CLI RUVIS ENGINE` 核对普通及减弱动态两种偏好下展开与收起时相邻标题的位移。Gallery 的 `--accordion` 场景检查本地选择、拒绝更新和切页。

## 面包屑导航

从 `rufluent` 导入 `RBreadcrumb`、`RBreadcrumbItem`、`RBreadcrumbDivider` 和 `RBreadcrumbButton`。在根组件统一设置 `size`（small、medium 或 large）、`rtl` 和导航名称 `ariaLabel`。每项包含一个按钮，在相邻项之间放置分隔符。分隔符只作视觉提示，不计入无障碍列表项。设置 `current` 的按钮代表当前页，可以获得焦点，但不触发 `pressed`。需要在 Tab 导航时跳过的项使用 `disabled`。

在 `tools/reference` 运行 `node breadcrumb.cjs`，再在仓库根目录运行 `python tools/breadcrumb.py CLI RUVIS ENGINE`。`examples/breadcrumb` 的公开导入示例覆盖三种尺寸和从右向左排列。Gallery 的 `--breadcrumb` 场景检查导航、当前页激活和状态保留。

## 卡片

[卡片](cards.zh-CN.md)
