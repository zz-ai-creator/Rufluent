# Fluent UI React v9 主题验收

[English](15-theme.md) · 简体中文

以 @fluentui/react-components 9.75.0 的实际导出为基准。上游 [Theme 故事](https://github.com/microsoft/fluentui/tree/b29f101ff16f832aa1aaf4514ebdab75b9b70cb2/packages/react-components/react-theme/stories/src/Theme) 存放在 reference/stories/Theme，[Theme Designer](https://github.com/microsoft/fluentui/tree/b29f101ff16f832aa1aaf4514ebdab75b9b70cb2/packages/react-components/theme-designer/src) 相关源文件在 reference/vendor。保留上游版权与 [MIT 许可](../licenses/microsoft-fluentui.txt)。图标由 @fluentui/react-icons 2.0.344 按需生成。发布时保留 licenses、图标许可和上游源码内的单独声明。

## 本地复现

在仓库根目录使用 PowerShell 7。准备 Slint viewer 1.19.1、Chrome、Node、Python 和 Pillow。可用 SLINT_VIEWER 指定可执行文件。

~~~powershell
npm ci --prefix reference
npm --prefix reference run theme
./gallery.ps1 theme
./gallery.ps1 designer
./verify/theme.ps1
node reference/build.cjs
~~~

各预览窗口退出后再执行下一条。修改生成逻辑后重新生成并检查差异。常规控件迭代直接编辑 .slint 文件，免编 Rust。官方 MDX 与设计器在 .local/official.html，外层导航与文档容器由本地实现。扩展的 .local/theme.html 支持搜索及导出。二者都使用 React。原生主题页通过 gallery/only-theme.slint 预览。独立原生设计器复用 Node 配色算法，产品组件不依赖 Node。

| 入口 | 验收范围 |
| --- | --- |
| Border Radii | 11 项，含圆形及无圆角 |
| Colors | 366 项，按名称查找，对照主题与透明度 |
| Fonts | 27 项，字体栈、字号、字重、行高 |
| Shadows | 12 项，普通与品牌两组，双层阴影 |
| Spacing | 22 项，横纵间距 |
| Stroke Widths | 4 项，逻辑线宽和 DPI 栅格需分别验证 |
| Typography | 17 个预设，组合引用字体属性，不额外计入令牌数 |
| Theme Designer | 品牌色、色相、鲜艳度、浅深独立覆盖、对比度、重置及导出 |
| Motion | 额外列出 8 项时长和 9 项缓动 |

## 接入与核验边界

通过 tokens/fluent.slint 的 Fluent.scheme 选择主题。默认 -1 跟随系统。0 到 6 依次为 Web 浅深、Teams 浅深、Teams v21 浅深和 Teams 高对比度。自定义导出文件追加 7 和 8 两套颜色。引用导出的同一份 Fluent 全局对象，显式设置 7 或 8，避免组件继续引用旧文件。原生工具导出至 .local/export-*。颜色覆盖数组按 catalog/themes.json 的颜色键顺序生效，切换主题时应同步替换或清空。

每套 459 项。核对 .local/theme-audit.csv 的 verification 列，450 项由 Slint 接口读回，颜色按 8 位通道比较，阴影和字体栈按原文比较。9 项 easing 以生成源码验证。63 张原生截图检查画幅、背景、选中项及各页内容差异。该检查无法判断每个字形、实际字体回退、阴影合成或动画轨迹是否一致。字体依赖目标系统安装情况。高对比度主题仍需配合系统辅助功能实测。

组件覆盖另见 [清单](../catalog/coverage.zh-CN.md)。仅当具体组件使用对应令牌且通过逐状态视觉及交互测试，才可认定该组件对齐。原生设计器当前覆盖主要调色流程，其布局、分享和完整检查能力仍需与上游逐项比对。

## 文本与字体实测

运行 `./gallery.ps1 text`，在底部切换 Base、Monospace、Numeric。RText 暴露 font、size、weight、align、rtl、italic、underline、strikethrough、multiline、truncate。默认允许换行，单行省略需设置 multiline 为 false 且 truncate 为 true。17 个排版组件复用 RText。FluentFonts 可在宿主覆盖三个实际字体族，完整 CSS 栈仍保留在 Fluent 令牌中。当前按 Windows 字体解析结果校准，500 的令牌值不变，Segoe UI 和 Bahnschrift 实际选择 Semibold。Consolas 的基线补偿按字号计算，宿主可覆盖 baseline-offset。

运行 `./verify/text.ps1`，读取 Chrome 实际使用的字体名称和行框，比较浅深两套主题、三类字体、十档字号和四档字重，另含单行装饰与截断。Windows 100% 288 个字形区域的边界差均不超过 1 像素。以文字宽度裁剪后，43 个区域 MAE 达到或超过 10，最大 12.701，验收仍失败。禁用 Chrome LCD 文字后仍有 2 个区域超标，灰度对照只用于诊断。Persona 复测原有 44 个三级文字区域仍超标。未验证其他 DPI、完整字体回退和多行装饰。两端对齐及按行绘制装饰线尚未实现。Slint 使用父布局表达块级占位。

Typography 和 Fonts 页按字体栈内容自适应高度。check-theme.py 检查首屏 Default Values 列行间间隔，防止长字体栈和后续字号值重叠。

## 原生导出面板

运行 `./gallery.ps1 designer`，点击 Export theme。Code、JSON (light)、JSON (dark) 三页分别显示 React 主题代码与两份完整主题。Copy to clipboard 复制当前页。Save local files 在 .local/export-* 生成 theme.ts、light.json、dark.json、theme.json、theme.css 和 fluent.slint。Code 页沿用上游片段形式，theme.ts 额外包含导入与导出，可供 React 项目直接使用。主题名会转为合法的 TypeScript 标识符。只有点击 Preview theme in CodeSandbox 才会通过系统浏览器向 CodeSandbox 提交配色与示例源码。

导出模板取自锁定的 ExportPanel.tsx 与 ExportLink.tsx。上游代码在展开覆盖值后再次写入深色 colorBrandForeground1 和 colorBrandForeground2。为使代码和两种 JSON 保持一致，显式覆盖优先，无覆盖时仍取品牌色阶 110 和 120。原生面板与上游一致，固定使用 webLightTheme。原生版另有本地保存按钮。

运行 `pwsh -NoProfile -File verify/designer-export.ps1`。测试导出浅深 JSON，编译并执行 theme.ts，逐个比较 459 个令牌，仅忽略十六进制颜色中字母的大小写。另在本地解码分享链接并编译两个 TSX 示例，检查实际窗口中的三个选项卡、按钮边界和关闭。测试不访问 CodeSandbox，不写系统剪贴板。

### 局部主题

`tokens/scoped.slint` 由 `node reference/theme.cjs` 生成。Scoped 的每个同名函数接受主题索引，0 到 6 的顺序与 Fluent.names 前七项一致。默认 -1 或越界索引读取当前 Fluent，包括宿主覆盖。局部读取不会改写窗口主题。示例为 `Scoped.color-brand-background(0)`。

RTabList、RTab、RFluentButton 及其派生控件、RSplitButton、RLink、RShadow 已支持 theme-index。组合控件需要显式向子项传递索引。当前未实现任意子树自动继承。导出面板固定传入 0，外层设计器仍可预览品牌色。

`node reference/theme-audit.cjs` 将窗口设为与局部不同的主题，逐项检查 7 套局部令牌，并验证默认及越界时回退到自定义颜色。结果写入 .local/scoped-audit.csv。导出面板测试还会在默认与自定义深色窗口中切换三个标签，逐像素比较面板标题和操作区。代码内容随配色不同，单独验证导出值。

### 组合控件的局部主题验收

运行 `pwsh -NoProfile -File gallery.ps1 theme-grid` 查看同窗对照。左上角跟随窗口，余下七格按 Fluent.names 顺序分别绑定七套内置主题。RFlatTree、RFlatTreeItem、RTreeItem 和两种布局均支持 theme-index。树行向 RSelectionIndicator 和 RAvatar 传递主题。RAvatarGroup 连同组内头像、溢出入口与弹层、活动头像阴影和在线状态使用同一个索引。RBadge、RCounterBadge 和 RPresenceBadge 也支持独立指定主题。生成器保留 palette 接口，scoped 函数额外接受主题索引。

运行 `pwsh -NoProfile -File verify/theme-grid.ps1` 检查 32 套头像调色板和 32 套徽章调色板的生成结果，再以 Winit 和 Skia Software 串行绘制七张全局基准和七张混合主题图。每格与同坐标、同主题的全局样本比较，避免跨位置圆弧抗锯齿误差。49 组 RGB 比较均逐像素相同。另检查左上角全局样本、各区域非空及品牌徽章底色。此测试验证主题隔离，未覆盖展开的头像弹层或所有交互状态，也不能代替 React 对照。

### 嵌套 FluentProvider

运行 `pwsh -NoProfile -File gallery.ps1 provider`。修改 gallery/only-provider.slint.in，Node 监视输入文件并更新同目录的 .slint，独立 Slint Viewer 自动加载。不要直接编辑生成文件。关闭窗口后脚本结束监视进程。此路径只需要 Node 和固定版 Viewer。正式构建可直接使用生成文件。对应命令如下。

```powershell
node tools/provider.cjs gallery/only-provider.slint.in
node tools/provider.cjs gallery/only-provider.slint.in --check
pwsh -NoProfile -File verify/provider.ps1
```

RFluentProvider 以 colorNeutralBackground1 绘制表面，暴露 colorNeutralForeground1 和 Body1 的字体、字号、字重、行高。生成器为已支持 theme-index 的基础组件绑定最近一层 Provider，支持同文件内先声明后使用的普通包装组件、重复项、导入别名及显式覆盖。具有 rtl 输入的控件同时接收方向。RText 及 17 个派生排版样式已接入局部主题。左栏与右上区域跟随窗口参数，中上固定 Web 浅色，中下固定高对比度，右下固定 Teams 浅色。baseline 参数仅供同位置基准截图使用。

此功能通过构建时展开实现。普通 .slint 文件不会自动展开。生成器是面向当前模板的词法转换工具，不支持任意 Slint 语法，未使用模板的跨文件自定义包装组件还需手动传递绑定。内置 Text 没有自动样式继承。尚未支持任意局部令牌对象合并、React Portal 和 DOM 属性透传。

验收包含同一原生实例上 18 次主题和方向设置、7 套主题双向排版共 70 组同坐标区域对照。截屏比较覆盖继承、覆盖和兄弟隔离。另以锁定的 React v9 在 Chrome 渲染 14 张参考图，读取实际组件边界及文字方向，检查 84 块面板背景和 420 个组件区域。


#### 跨文件组件

入口只需导入正常的 .slint 路径，例如 `import { ProjectCard as Example } from "./provider-card.slint";`。如果同目录有对应的 .slint.in，生成器先递归处理依赖，再为导入的导出组件绑定最近一层主题。提交构建输入时应同时保留模板和生成物。示例见 gallery/provider-card.slint.in。原生运行时只读取 .slint。

监视器跟踪入口已发现的模板依赖，导入路径变更后重新计算依赖。新增同名模板覆盖已有普通组件时需重新启动监视。仅内容变化的生成文件会写入。发现循环导入、未闭合块或手写目标文件时停止当次生成。这里只检查模板转换错误，Slint 语法及类型仍由 Viewer 或编译器验证。当前支持直接 export component 声明和 as 别名，不保证间接重导出。

`node reference/provider-imports.cjs` 验证三层导入、仅子文件重写、运行时切换、错误恢复和依赖替换。完整检查 `pwsh -NoProfile -File verify/provider.ps1` 包含上述测试和 React 对照，结果位于 .local/provider/proof.png 与 scores.csv。图中左列 React，右列 Slint。高对比度主题下 colorTransparentStroke 为白色。徽章按独立描边层绘制，不能把该令牌替换成固定透明色。
