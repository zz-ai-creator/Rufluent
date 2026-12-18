# Rufluent 组件重构与验收

[English](refactor.md)

以 [Fluent UI React 9.75.0](../catalog/react-v9.json) 为行为和视觉依据。现有组件是回归样本，需逐项验证。[清单](../catalog/refactor.json)按唯一主阶段列出 83 个公开导出、四个内部实现及新增项。分阶段验收，不以旧版测试通过代替当前验证。

## R1 · 工程与主题

锁定 Ruvue 远程依赖 c30f2b1c25a626c615cfaadd4a096deaa964fe5b，包含 e39c543 的样式复用、38f6329 的不可达祖先选择器过滤、逻辑文本对齐和字形溢出显示。验证工作区、独立包导入和资源归属。对照 459 个主题令牌和 17 个排版预设，提取公共 CSS，复测行为、视觉和性能。

`RTheme`

## R2 · 文字与媒体

从 RBody1 开始逐项验证 17 个预设，再验证通用文本、标签关联、图标、图片加载与头像回退。检查混排、换行、方向、字体与行高。

`RBody1`, `RBody1Strong`, `RBody1Stronger`, `RBody2`, `RCaption1`, `RCaption1Strong`, `RCaption1Stronger`, `RCaption2`, `RCaption2Strong`, `RDisplay`, `RLargeTitle`, `RSubtitle1`, `RSubtitle2`, `RSubtitle2Stronger`, `RTitle1`, `RTitle2`, `RTitle3`, `RText`, `RLabel`, `RIcon`, `RImage`, `RAvatar`

## R3 · 基础组件

验证尺寸、外观、内容插槽、按钮分区、禁用、键盘激活、焦点和进度语义。菜单按钮与 R6 联测。

`RBadge`, `RButton`, `RCompoundButton`, `RCounterBadge`, `RDivider`, `RSplitButton`, `RMenuButton`, `RPresenceBadge`, `RProgressBar`, `RToggleButton`

## R4 · 表单

增加 RTextarea，复核内部 RFieldSurface 和 RSpinButton。验证输入法、选区、撤销、校验、描述与必填关联、受控拒绝及组导航。

`RCheckbox`, `RField`, `RInput`, `RRadio`, `RRadioGroup`, `RSelect`, `RSwitch`

## R5 · 组合组件

验证嵌套上下文、单选多选、动态增删、漫游焦点、折叠动效与内容尺寸。

`RAccordion`, `RAccordionHeader`, `RAccordionItem`, `RAccordionPanel`, `RBreadcrumb`, `RBreadcrumbButton`, `RBreadcrumbDivider`, `RBreadcrumbItem`, `RCard`, `RCardFooter`, `RCardHeader`, `RCardPreview`, `RTab`, `RTabList`

## R6 · 浮层

增加 RTooltip，复核内部 RMenuItemSurface。验证锚点、层叠、外部点击、嵌套关闭顺序、Escape、Tab 和焦点恢复。

`RDialog`, `RDialogActions`, `RDialogBody`, `RDialogContent`, `RDialogSurface`, `RDialogTitle`, `RDialogTrigger`, `RDrawer`, `RDrawerBody`, `RDrawerFooter`, `RDrawerHeader`, `RDrawerHeaderTitle`, `RInlineDrawer`, `RMenu`, `RMenuDivider`, `RMenuGroup`, `RMenuGroupHeader`, `RMenuItem`, `RMenuItemCheckbox`, `RMenuItemRadio`, `RMenuItemSwitch`, `RMenuList`, `RMenuPopover`, `RMenuSubTrigger`, `RMenuTrigger`, `ROverlayDrawer`, `RPopover`, `RPopoverSurface`, `RPopoverTrigger`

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

## 性能复现

先运行 `python tools/performance_fixtures.py`，再按顺序运行以下脚本，将 quickjs 替换为 v8 重复一次。图像与测量结果位于 target/performance。首轮和重复轮次均记录宿主缓存实际命中情况。计时包含命令启动、编译、脚本执行、离屏渲染和截图写入。显示器呈现延迟与空闲资源仍需单独测量。

```sh
python tools/performance_visual.py <cli> <renderer> quickjs
python tools/performance_report.py quickjs
python tools/performance_candidate.py <cli> <renderer> quickjs
python tools/performance_replay.py <cli> --ruvis-path <renderer> --engine quickjs
```
