# Rufluent 设计系统与组件开发规范

[English](DESIGN.md) · 简体中文

独立仓库 · Slint 1.19.1 · Fluent UI React 9.75.0。全组件移植进行中，发布状态以 [验收进度](catalog/coverage.zh-CN.md) 为准。

[UTF-8 编码](docs/encoding.zh-CN.md)

## Windows 验证依赖

直接构建原生验证程序前运行 `python -I tools/windows-lcd.py`。脚本优先使用 Cargo 缓存，缺失时通过 `cargo info` 获取固定版本的源码包。通过 SHA-256 校验后才会解包到 `.local/windows-lcd`。校验失败时停止准备。仅使用无障碍适配时可加 `--uia-only`。

离线验证前，请先联网准备补丁并构建一次目标验证程序。三个补丁源码包不包含其他 Cargo 依赖、Skia 二进制文件和 npm 对照工具。设置 `CARGO_NET_OFFLINE=true` 可关闭 Cargo 网络访问。联网运行 `python -I verify/windows-cache.py` 可在临时 Cargo 目录中检查首次下载、离线复用与校验失败处理。

## 主题与组件开发

RFieldFrame 的底边沿圆角弧线与侧边相接。RTextArea 保留 CSS 边框的小数宽度，最末一行不完整的物理像素只绘制外轮廓。运行 `pwsh -NoProfile -File verify/textarea-dpi.ps1`，对照 Chrome 与 Windows Skia 在 100%、125%、150%、175%、200% 下的截图。覆盖九套主题、双向布局，每组 30 个未聚焦样例。独立测量 10,800 个直边区域和 5,400 个底部圆角。每档缩放的直边 RGB 平均绝对误差需低于 1，单个区域低于 5。每组前四个正常轮廓型样例的圆角平均误差需低于 10，所有单个圆角低于 13。追加 `-Replay` 可复用 Chrome 截图。

运行 `pwsh -NoProfile -File verify/textarea-dpi.ps1 -SingleLine` 验证 RInput。复用五档缩放、九套主题，在五种外观之外加入下划线样式。单行输入框在自定义主题中也使用 1 CSS 像素边框和 2 CSS 像素焦点线。指针移出后若焦点仍保留，外框继续显示按压色。带阴影的禁用样式保留外阴影和透明背景。四种交互状态与多行输入框使用相同的主题及布局方向组合。

运行 `pwsh -NoProfile -File verify/textarea-dpi.ps1 -Search` 验证 RSearchBox。五档缩放共检查 640 帧交互画面，分别对比搜索和清除图标所在区域。默认图标使用 Fluent SVG 原始路径绘制，自定义图标仍使用传入的图像。

运行 `node reference/search-spacing.cjs` 对比 React 输入框的文字区域边距与 Slint 布局预留量。九套主题、三档尺寸、两种方向及搜索图标、清除按钮和后缀的组合共 432 组。分别检查静止和聚焦状态，扣除各自后缀字宽，容差为 0.05 CSS 像素。聚焦时后缀区域的起始间距取自 `spacingHorizontalM`，Studio 与 Studio Ocean 为 16px。

运行 `node reference/search-form.cjs` 对比 Chrome 与 Slint 的 36 组配置、612 个状态快照。按下清除按钮时焦点移至按钮并保留输入选区，移出后松开会取消点击。可写时点击依次触发 dismissed、请求空值、恢复输入焦点。测试对照回调中的焦点、选区端点以及受控模式下接受、拒绝和转换输入的行为。Tab 和 Shift+Tab 应跳过禁用的搜索框，清除按钮不单独占用 Tab 停靠点。只读清除按钮被点击后，Tab 应移至下一个控件，Shift+Tab 应返回输入框。返回后继续检查输入与 Escape 清空行为。

### 文本值与表单重置

RTextArea 默认 20 列、2 行。cols 或 rows 为非正数时使用相应默认值。将 width 绑定至 self.preferred-width 可按列数设置宽度。估算采用 Windows Chromium 的 Segoe UI 平均字符宽度，并为滚动条预留 15px。其他字体或系统滚动条设置可能产生偏差。textarea 示例提供 intrinsic、cols、rows 和 resize。开启 controlled-resize 后，宿主通过 resized(w,h) 接收尺寸请求，控件保留原尺寸绑定。运行 `node reference/text-fields.cjs` 检查表单值、固有尺寸及双向布局拖拽。

`RInput`、`RTextArea` 和 `RSearchBox` 在首次定时器触发时记录 `default-value`。请在事件循环启动前设置初始值。之后修改默认值不会覆盖已挂载的文本。受控模式下设置 `controlled: true`，将 `value` 绑定到应用状态。在输入框、搜索框的 `edited` 或多行文本框的 `draft` 回调中同步写入建议值或转换后的值即可接受编辑。保持状态不变即可拒绝编辑。

宿主重置表单时保留当前文本。如需主动清空，请直接更新值。`node reference/text-reset.cjs` 对比 648 个快照中的文本、必填校验、提交条目和编辑历史。Chrome 执行原生表单重置，Slint 宿主在对应步骤保留原实例和绑定。


同一测试另采集 320 个交互画面，包含悬停、按下、松开和移出后保留焦点。覆盖 Web 浅色、Web 深色、高对比度和 Studio 的轮廓、校验错误、深填充、浅填充带阴影四种样例。关闭动效后每帧测量四块区域，底边中央平均绝对误差低于 10，其余区域低于 5。

原生 TextInput 接管鼠标时，如需显示按压色，请从 base/inputs.slint 导出 REditorPointer。开启 Slint 的 unstable-winit-030 特性，在现有窗口事件过滤器转发事件前调用 [editor_pointer::observe](host/editor_pointer.rs)，用闭包设置当前窗口全局对象的 set_primary_down。参见 [Rust 示例](verify/text-lcd/editor-dpi.rs)。未接入适配器时可正常聚焦和选择文字，但按下期间可能显示松开时的颜色。测试按顺序回放合成的 Winit 和 Slint 事件。

安装 Slint viewer 后执行 `./gallery.ps1 theme` 预览主题或 `./gallery.ps1 buttons` 测试基础交互。日常使用 Slint 文件热更新，不需重编 Rust。开发工具及官方对照样例用 `npm ci --prefix reference` 安装。

- `./gallery.ps1 avatar` 打开头像和成员溢出弹层。RAvatar 接收 name、initials、tone、photo 和状态。宿主按需引入 host/avatar.rs，用 initials(name,size,rtl) 生成缩写，colorful(id) 返回与 AvatarColor 对应的名称。Slint Gallery 使用预先计算的样本，可直接热更新。RAvatarGroup 默认最多显示 5 项，超出后保留末尾成员并为溢出按钮留位。运行 `./verify/avatar.ps1` 核对 Rust 辅助函数、两套主题的 14 档尺寸、活动状态、方形与圆形、堆叠与展开布局和弹层。动态过渡尚未逐帧验收。
- `./gallery.ps1 avatar-pie` 展示扇形头像。RAvatarGroup 设置 pie 为 true 后展示前 3 名成员，弹层按输入顺序列出全员。rtl 可镜像分区。`./verify/avatar-pie.ps1` 对照浅深色和 LTR、RTL 下的 6 档尺寸、1 至 4 人及横竖图片裁切，核验分隔线、React 名单顺序和原生弹层各行、开关。堆叠与展开布局也支持 rtl，宿主须同步将方向传给 initials 函数。
- `./gallery.ps1 badges` 打开徽章、计数与在线状态。运行 `node reference/badge-tokens.cjs` 从锁定版本样式和图标映射重新生成配色与 SVG，`./verify/badges.ps1` 核对颜色、标签、可见边界、计数隐藏及图像差异。边界检测忽略每通道最多 2 级的合成噪声，原始 MAE 不做过滤。大于等于 10 的区域写入 .local/badges/review.png 供复核，该脚本完成不代表所有视觉区域合格。RBadge 的 has-text-slot 用于区分空字符串子项与未提供子项。
- `./gallery.ps1 rating` 预览 RRating、RRatingItem 和 RRatingDisplay。交互评分传入 maximum、half 和 value，监听 selected，悬停只更新 preview。只读评分支持 compact、count 和 separator，特殊地区格式用 count-text 覆盖。通过 `./verify/rating.ps1` 比对 4 种尺寸、3 套配色和浅深主题。脚本短暂移动并还原指针，输出在 .local/rating。
- `./gallery.ps1 radio` 打开单选组件。RRadioGroup 接收唯一非空 value 的选项数组，空字符串表示未选。通过 selected(value) 处理变更。支持纵排、横排和文字下置横排。运行 `./verify/radio.ps1` 核对布局、焦点、跳过禁用项、循环、悬停及按压。测试期间会暂时移动鼠标，用户接管后停止移动。输出位于 .local/radio。
- `./gallery.ps1 search` 预览独立 SearchBox，`./verify/search.ps1` 验证搜索、清除、只读、禁用、焦点与 React 对照。纯文本搜索框从 base/search.slint 导入 RSearchBox。
- `./gallery.ps1 form` 预览 Field、Label 和 Input。运行 `./verify/fields.ps1` 对照 24 组表单，结果在 .local/fields/compare.html 和 fields.csv。示例展示显式绑定校验、描述、尺寸和标签聚焦。输入框的 natural-width 根据 Windows Chrome 默认 20 字符宽度测得。宿主可通过 control-min-width 决定收缩边界。
- `./gallery.ps1 buttons` 打开独立按钮族，`./verify/buttons.ps1` 生成 .local/buttons/compare.html 和 scores.csv。40 组静态截图涵盖浅深、五种外观、三种尺寸及选中和禁用样例。逐区域 MAE 上限 10 用于发现回归，不等于逐像素一致。菜单按钮与分割按钮已接入命令菜单。通过 `./verify/menu.ps1` 测试鼠标、键盘、禁用项、按字母定位和焦点返回。生成的 .local/menu/comparison.png 左列为 React，右列为 Slint。
- `RToggleButton` 继承 `RFluentButton` 的切换逻辑。非受控模式可用 `default-checked` 设置初值。受控模式设 `controlled: true` 并把 `checked` 绑定到宿主值。激活前先计算请求值，随后执行 `activate`，此时可读取原选中值。若 `prevent-toggle(next)` 返回 true 则取消默认切换。否则仅在非受控模式写入选中值，再用 `toggled(next)` 通知请求。受控宿主可以立即更新、推迟或忽略请求。React 的 ToggleButton 不单独提供 toggled 事件，测试从 onClick 读取 aria-pressed 推导请求值，再核对每一步实际的 aria-pressed。
- `pwsh -NoProfile -File verify/button-input.ps1` 采集 Chrome 基准并在后台重放，追加 `-Replay` 可复用基准。前六组依次为普通按钮、默认未选、默认选中、点击 Next 后确认、交替阻止默认切换、同步确认。前六组各 26 步，逐步核对焦点、按压样式、选中值与回调次序。Enter 每次按下及重复按键都触发。空格放开触发一次，单独按 Escape 不取消，Tab 移走焦点会取消。拖出后取消按压样式，在外部松开不触发，移回再松开触发一次。前六组使用 Web 浅色中号。另有 18 组各 18 步，覆盖 Web 浅色、Web 深色、Teams 高对比度三个主题和小、中、大三种尺寸，在普通按钮与切换按钮上重复切换可聚焦禁用、普通禁用和启用。可聚焦禁用时，Enter 与空格恢复键盘焦点框且不触发命令。普通禁用会清除焦点，重新启用不会抢回焦点。Windows LCD 下每档 480 步、1440 个区域全部通过。100%、125%、150% 的最大 RGB MAE 分别为 1.3924、0.9814、5.5408，阈值保持为 10。Slint 使用首选尺寸，评分采用 React 实测边界，分别核对 64×24、96×32 和 96×40。高对比度采用 Teams 主题，未开启系统强制颜色模式。默认结果在 `.local/text-lcd/button-input`。未测过渡时间和系统键盘重复间隔。
  - 单独运行 `pwsh -NoProfile -File verify/button-input.ps1 -DpiPercent 125` 或 `-DpiPercent 150`，目录分别追加 `-125`、`-150`。每档单独运行，追加 `-Replay` 只复用该档 React 基准。
  - Chrome 使用 deviceScaleFactor，Slint 仅在运行期设置 SLINT_SCALE_FACTOR，核对实际缩放与截图物理尺寸，按原始像素计算 MAE。Slint 1.19.1 编译时若设置该环境变量会把比例固化。此验证不改变系统设置。
  - 运行 `pwsh -NoProfile -File verify/button-input.ps1 -Cycle`，在同一个页面和同一个 Slint 窗口内往返切换 100%、125%、150%。Chrome 通过 CDP 调整设备像素比并直接截图，Slint 派发 ScaleFactorChanged 并按逻辑尺寸更新物理窗口。验证逐帧检查像素比、截图尺寸、焦点、按住空格跨缩放后释放、选中值与事件次序。普通按钮和切换按钮各覆盖三种主题与三种尺寸，18 组、306 步、918 个区域通过，最高 MAE 5.5408。结果位于 `.local/text-lcd/button-input-cycle`。此项模拟缩放事件，未测试实际跨屏移动及系统 DPI 通知。
  - 焦点框分开绘制边框和内阴影，保留小数缩放的边缘覆盖率。150% 下非复合小号按钮的 Segoe UI 12px 基线下移一个物理像素。
- `./gallery.ps1 button-focus` 打开普通按钮键盘焦点示例，按 Tab 逐个查看。运行 `pwsh -NoProfile -File verify/button-focus.ps1` 刷新 Chrome 基准并后台回放，追加 `-Replay` 可复用基准。九套主题 × 三种形状 × 三种尺寸 × 五种外观，共 405 个焦点状态。React 检查 activeElement 对应按钮及 data-fui-focus-visible，Slint 检查 keyboard-active 对应序号。每步比较整格、React 按钮边界和向内收 4px 的区域。Windows 100% LCD 实测 1,215 个区域全部低于 RGB MAE 10，三个区域类别最大值分别为 4.4735、8.5688、9.7625。详见 `.local/text-lcd/button-focus/scores.csv` 和 `studio.png`。仅验证文字按钮的稳定键盘焦点，不包含图标、禁用、悬停叠加和切换按钮。
- `./gallery.ps1 button-icon-focus` 打开纯图标按钮，使用 DismissRegular 和无障碍名称 Dismiss。运行 `pwsh -NoProfile -File verify/button-focus.ps1 -IconOnly` 生成独立基准。九主题共 405 次 Tab，React 聚焦后的按钮边长依次为 24、32、40px。Windows 100% LCD 下 1,215 个区域通过，整格、按钮、内缩区域的最大 RGB MAE 分别为 1.1901、9.5330、4.3496。结果在 `.local/text-lcd/button-icon-focus`。焦点为正圆时单独绘制外轮廓、主按钮内圈、边框和细描边，保持各层边缘抗锯齿。这里验证键盘焦点与像素，未验证其他图标、按压、屏幕阅读器播报或多档 DPI。
- 焦点外框使用 colorTransparentStroke 和 strokeWidthThick，在高对比度主题可见。主按钮内侧的品牌前景色描边仅显示粗描边比细描边多出的部分。Studio 和 Studio Ocean 的两档宽度相同，因此没有这条内线。
- `./gallery.ps1 menu-choice` 展示分组、分隔线、复选、单选和开关。运行 `./verify/menu-choice.ps1` 比对两套主题下选择前后的画面。MenuEntry 以 name 分组、id 标识值，checked 由宿主传入。change-value(name,id,value) 报告变更，单选组由宿主用一个选中 id 驱动互斥。header 和 divider 插入到该项前，grouped 表示与前一项同组且无额外间距。
- `./gallery.ps1 cascade` 展示三级命令菜单。RCascadingMenu 作为窗口最后一个子元素覆盖内容，pages 为无环的命令页数组，submenu 从 1 开始引用，0 表示执行命令。根页序号为 1。设置 `rtl` 可镜像左右键和子菜单优先展开方向。每层独立判断展开方向。将按钮左边缘的逻辑像素坐标传给 `anchor-left`，宽度传给 `anchor-width`，首层空间不足时会尝试对齐按钮另一侧。首字母搜索在当前页循环，Enter 按下时激活，空格松开时激活当前焦点项。运行 `node reference/cascade-keys.cjs` 对照 90 个三级菜单键盘快照，添加 `--replay` 复用浏览器记录。用 `./verify/cascade.ps1` 验证双向布局、两种边缘位置及浅深主题下的键盘和指针操作，100% 缩放下的 8 组截图共对照 72 个区域，每组包含触发按钮、三级面板、三个文字标签和两个方向箭头。设置 max-menu-height 可限制每列高度。勾选、开关和单选通过 change-value 回调把值交给宿主保存。带勾选列的页面可设置 has-checkmarks，让普通命令为勾选图标留出相同空间。
- `./gallery.ps1 menu-scroll` 展示可滚动的混合菜单。通过 `./verify/menu-scroll.ps1` 核对 React 的焦点、受控选择、滚轮与 Home/End、滚动后打开第三级的位置。对照文件 .local/menu/scroll-comparison.png 左侧为 React，右侧为 Slint。
- `./gallery.ps1 designer` 运行原生 Theme Designer。Node 只为开发工具提供官方配色计算与本地导出。
- `./verify/theme.ps1` 核对声明、生成的主题值、官方示例、导出与实际 Slint 属性。
- [主题的来源、结构与边界](docs/15-theme.zh-CN.md) · [上游许可](licenses/microsoft-fluentui.txt)

### 自定义表单错误与提交

RInput 和 RSearchBox 支持 `pattern` 与 `pattern-mismatch`。非空表达式默认匹配整个字段，显式设置空模式需指定 `pattern-enabled: true;`。空值由 required 判断，无效表达式不参与校验。只读和禁用字段保留不匹配标志，但通过 check-validity()。自定义错误提示优先于格式错误提示。

从 base/inputs.slint 重新导出 RTextEditing，并在首次校验前安装匹配回调。未安装时不校验非空表达式。使用应用自身定义的规则。支持 Unicode 集合的 Node 可设置 `ui.RTextEditing.pattern_mismatch = require('./host/editing.cjs').patternMismatch`。Rust 宿主将 [host/pattern.rs](host/pattern.rs) 作为 pattern 模块引入，并添加依赖 `regress = "=0.12.0"`。高级表达式在 Rust 引擎与 Chromium 中可能存在差异。

```rust
let validator = std::cell::RefCell::new(pattern::PatternValidator::default());
ui.global::<RTextEditing>().on_pattern_mismatch(move |pattern, value| {
    validator.borrow_mut().mismatch(&pattern, &value)
});
```

运行 `node reference/text-reset.cjs --patterns` 对照五种语言的浏览器表现，运行 `cargo test --locked --manifest-path verify/pattern/Cargo.toml` 验证 Rust 匹配器。

运行 `node reference/pattern.cjs`，将 Node 和 Rust 匹配器与 Chrome 原生 `input.validity.patternMismatch` 对照。样本覆盖 Unicode 集合与属性、表情符号、反向引用、前后断言、无效转义和空值。regress 将 Unicode 校验和集合语法分为独立开关，Rust 适配器需要同时开启两项。浏览器端仅使用 `v` 标志。

给 RInput、RTextArea 或 RSearchBox 的 `custom-validity` 赋非空消息即可设置自定义错误，赋空字符串即可清除。编辑与 `reset-form()` 均保留该消息。通过 `custom-error` 和 `valid` 读取约束状态。禁用或只读时，`will-validate` 为假，`active-custom-message` 为空。恢复可编辑后，原错误重新生效。 用户输入过短后，禁用或只读的单行字段仍可能报告 `valid: false`，同时通过 `check-validity()`。Chrome 在禁用或只读的 Textarea 上会暂时忽略该长度错误。

调用 `check-validity()` 检查字段，每次检查失败触发一次 `validation-failed`。不参与校验的字段直接通过。单字段表单可监听 RInput 或 RSearchBox 的 `submitted(value)`，接收回车且校验通过的提交。RInput 的 `accepted` 是编辑事件，不能据此判断校验通过。多字段表单仍需宿主在提交前检查其他字段。外观属性 `invalid` 与约束校验相互独立。

运行 `node reference/text-reset.cjs --validity` 对照 Chrome 和 Slint 的自定义错误、校验、重置、可编辑状态、回车提交与事件顺序。可将 `validation-message` 绑定到 RField 显示当前错误。自定义消息优先于必填和长度不足提示。只读和禁用时消息为空。控件通过 `lang` 选择自动生成的文案，默认依次使用应用语言和系统语言，未支持的语言回退到英文。Chrome 使用浏览器界面语言，对照测试会为每种语言单独启动浏览器。

运行 `node reference/text-reset.cjs --messages` 对照 en-US、zh-CN、zh-TW、ja-JP 和 ko-KR。打开 `./gallery.ps1 validation`，输入一个字符、四个以上字符或 `admin`，分别查看长度不足、校验成功和自定义错误。示例使用行内消息，浏览器原生校验弹窗未纳入对照。

### 文本长度限制

设置 `min-length` 可校验用户编辑后的非空文本。`too-short` 表示长度不足，空值单独由 `value-missing` 判断。初始值和程序替换的值不触发过短错误，只读或禁用时也不报告该错误。表单重置时调用 `reset-form()` 并保留文本。Chrome 会清除 Input 和 SearchBox 的编辑标记，Textarea 则保留。搜索框在查询过短时阻止提交。Node 使用 `ui.RTextEditing.utf16_length = require('./host/editing.cjs').utf16Length`，Rust 使用下方回调按 UTF-16 计数。未注册时回退到 Slint 字符数。运行 `node reference/text-reset.cjs --minimum` 对照动态长度限制、可编辑状态、Unicode 文本与表单重置。

在 RInput、RTextArea 或 RSearchBox 上设置 `max-length`。默认值 -1 表示不限，0 禁止插入。宿主赋值可以超长。为按浏览器规则计数和截取插入内容，请从 `base/inputs.slint` 重新导出 `RTextEditing` 和 `RLimitedEdit`，将 [host/limits.rs](host/limits.rs) 引入为 Rust 模块 `limits`，并注册下方回调。Node 宿主可使用 `ui.RTextEditing.limit_edit = require('./host/editing.cjs').limitEdit`。未接入适配器时，Slint 只能拒绝字符数继续增长且超过限制的编辑，无法截取批量插入内容或准确计算 UTF-16 代理对。

RInput、RTextArea 和 RSearchBox 均提供 `set-selection-offsets(anchor,focus)`、`selection-start-byte()`、`selection-end-byte()` 和 `selection-backward()`。传入位于字符边界的 UTF-8 字节偏移。反向选择时起止位置仍按升序返回。RSearchBox 也提供 copy、cut、paste、undo 和 redo。运行 `node reference/text-reset.cjs --ranges`，再追加 `--keys` 复测，与 Chromium 对照替换结果、光标、选区方向和变更事件。

初始光标在单行输入框的末尾，在多行文本域的开头。通过 Tab 导航进入单行输入框时全选内容，多行文本域则保留原选区和方向。运行 `node reference/text-reset.cjs --caret` 验证初始值、受控回写及键盘导航。运行 `node reference/text-reset.cjs --caret-ranges` 验证切换焦点前后的正向与反向选区。

读取编辑器内容和构造表单数据时使用 `form-value`。受控的 `value` 保留宿主字符串绑定。单行字段去除赋值中的 CR 和 LF，RTextArea 将 CRLF 和单独的 CR 统一为 LF。运行 `node reference/text-reset.cjs --lines` 验证初始化、必填校验、受控更新和重置。

批量提交时将原文写入 `RTextEditing.commit-source`，分发 `RTextEditing.normalize-commit(raw,multiline)` 的结果。单行提交将换行转为空格。分发后立即清空 commit-source。在 Rust 全局对象注册 `on_commit_advance(|value, caret, source| limits::commit_advance(value.as_str(), caret, source.as_str()))`，或在 Node 设置 `ui.RTextEditing.commit_advance = require('./host/editing.cjs').commitAdvance`。这样 CRLF 合并为一个字符后，光标仍按 Chromium 原始提交的 UTF-16 长度前进。运行 `node reference/text-reset.cjs --insert-lines` 对照提交及后续输入。

分发输入法提交文本时将 `RTextEditing.committing-text` 设为 true，分发后恢复。Chrome 因长度限制截断或拒绝提交时会将光标移至末尾，普通按键则保持该属性为 false。运行 `node reference/text-reset.cjs --keys` 和 `node reference/text-reset.cjs --limits`，分别用 Chromium 字符事件和 insertText 对照汉字与表情输入，两组都包含批量 insertText。测试模拟宿主提交标记，未驱动系统输入法。

```rust
ui.global::<RTextEditing>().on_utf16_length(|s| limits::utf16_length(&s));
ui.global::<RTextEditing>().on_limit_edit(|old, next, caret, max, start| {
    match limits::limit_edit(&old, &next, caret, max, start) {
        Some((text, caret)) => RLimitedEdit { clipped: true, text: text.into(), caret },
        None => RLimitedEdit::default(),
    }
});
```


## 标准库边界

以 Fluent UI React v9 的公开组件、主题和行为为依据。标准库独立构建和验证，不导入应用代码。产品快捷键、数据模型、编辑事务及自定义组合由调用方维护。

使用 Slint Viewer 1.19.1，设置 SLINT_VIEWER 或安装到 .local/bin。运行 `./gallery.ps1` 打开主题总览，运行 `./gallery.ps1 buttons -Check` 检查单页。检查时同步校验 UTF-8 和仓库内 Slint 导入、图片路径。执行 `node reference/build.cjs` 生成 .local/fluent/fluent.html。React 基准页独立运行，可传入截图 JSON 路径在该文件所在目录生成对照页。

### Persona 人员信息

在 RAvatar 或 RPersona 上设置 `tone: colorful`。id-for-color 默认跟随 name。指定稳定 ID 后，改名时保留色板，显式空 ID 则使用空字符串计算。Provider 编译器在构建时解析静态姓名和 ID。动态值与首字母共用 install_avatar_defaults。color-slot 回调返回从 1 开始的 30 色索引，没有解析器时返回 0，使用中性色。指定具体色板时跳过哈希。切换主题时 resolved-tone 保持不变，背景、文字和激活环颜色由主题提供。

使用 `node reference/avatar-colorful.cjs` 对照 React 在七套主题和重置后的 35 组身份配色。使用 `python -X utf8 reference/text-live-hints.py` 检查 Rust 回调在更改姓名和 ID 时的行为。

对于 RAvatar 和 RPersona，Provider 编译器根据静态姓名生成首字母，尺寸和文字方向改变时自动更新。显式指定 initials 时以该值为准，空字符串表示使用图标，照片优先。尺寸不超过 16 时仅显示第一个首字母。

动态姓名需要在窗口模块中从 base/avatar.slint 重新导出 RAvatarDefaults。使用当前源码路径依赖并引入 Slint 的 ComponentHandle 后，在每个窗口首次绘制前调用一次 `rufluent::install_avatar_defaults!(ui.global::<RAvatarDefaults>());`。使用已发布的 alpha 辅助函数时可直接注册 on_initials。原始 Slint 窗口没有回调或编译器生成的首字母时显示默认图标。头像组成员默认使用彩色头像。对于 person 和 members 字面量，编译器会生成首字母和色板索引。动态记录使用同一组窗口回调。显式首字母和配色优先。动态记录可设置 hide-initials 隐藏首字母，或设置 has-color-id 使用空配色标识。overflow-label 可替代溢出列表中的姓名。

运行 `python -X utf8 reference/avatar-members.py` 在 100%、125% 和 150% 缩放下对比 React 与 Slint 的 378 组头像。Windows 测试使用本地 text-lcd 构建，向原生窗口发送缩放事件，逐张核对截图物理尺寸与 Chromium 是否一致。覆盖展开、堆叠、扇形三种布局、两个方向、三种尺寸和七个主题。每组截图的 RGB 通道平均绝对误差须低于 10（量程 0–255）。逐项结果见 `.local/avatar-members/scores.json`。

头像组沿用 Fluent React 9.75.0 的分配规则。max-inline 为 1 时，上游切片从零开始，所有成员均保留在行内。需要限制显示数量并保留溢出按钮时，请使用 2 或更大的值。RAvatarGroupPopover 的 count 只控制显示数字，列表按 members 的实际成员和 member-limit 上限生成。按 Esc 关闭后焦点回到触发按钮。运行 `node reference/avatar-overflow.cjs` 对比 React 分配与计数行为。原生 avatar-members 测试还检查列表更新、焦点恢复以及行数和计数同时归零时自动关闭。

RAvatarGroup 和 RAvatarGroupPopover 可通过 default-open 设置初始展开状态。由应用控制时，将 controlled 设为 true，绑定 external-open 并处理 open-change(bool) 请求。直接修改 external-open 不会重复触发请求。expanded 表示弹窗的实际可见状态。头像组 Provider 示例最后一列通过一个行号统一控制。受控弹窗应将 viewport-width 和 viewport-height 绑定到宿主窗口尺寸。对于 Window 和 Dialog 定义中的实例，Provider 编译器会自动补齐未显式设置的尺寸。点击视口内的弹窗外部时，组件先请求关闭，应用拒绝时保留滚动位置。首选方向空间不足且另一侧空间更大时自动翻转。未传入视口尺寸时，原生弹窗先关闭，若应用拒绝则重新显示。

先运行 `rustc --edition 2021 verify/avatar-host.rs -o .local/avatar-host.exe`，再运行 `node reference/avatar-host.cjs`，将两种实现与锁定的 React 函数比较。运行 `python -X utf8 reference/text-live-hints.py` 验证动态姓名变化与画面恢复。

RAvatar 和 RPersona 支持 reduced-motion，同时遵循全局 Tokens.reduced-motion 和 Tokens.motion-enabled。激活与取消激活时，头像透明度使用 durationFaster，外环和阴影透明度使用 durationSlower，缩放与外扩使用 durationUltraSlow。激活使用 curveEasyEaseMax，退出使用 curveDecelerateMin。外环和阴影淡出至完全透明后再移除。

在 Windows 运行 `python -X utf8 reference/avatar-transition.py`，对照锁定的 React 版本检查 32、56、96 逻辑像素下的外环、阴影和组合效果，共 747 个时点，每个时点核对四项数值。原生截图检查起始帧、中间帧和结束帧，并对比减少动效时的画面与正常结束帧。另有 936 个采样点覆盖默认状态、首次激活、重置和三种外观的切换。新出现的装饰层直接使用目标几何尺寸和透明度。增减外环时，已有阴影独立改变外扩距离。原生截图核对首次激活和重置时的画面。在 40、20、200、180 和 120 毫秒后反向切换，对照 Chromium 检查连续性。每个属性按照自己的剩余变化量缩短过渡时长。另用两个独立进程分别测试正常动效和减少动效，96 像素的组合效果头像每隔 700 毫秒切换一次，共六次。统计每次切换的 Winit 重绘请求数及内部间隔，排除两次切换之间的空闲时间。该指标不代表屏幕实际呈现帧率。

RPersona 通过 avatar-active（unset、active、inactive）和 avatar-active-appearance（ring、shadow、ring-shadow）控制内置头像。自定义媒体与仅显示状态徽章的模式使用各自的内容。组合阴影沿激活环外缘绘制，surface 应与头像周围的背景一致。运行 `python -X utf8 reference/persona-active.py`，对照 Fluent React v9 验证六种尺寸及有无状态徽章的组合。

运行 `./gallery.ps1 persona`。按需导入 base/persona.slint 中的 RPersona，传入 name 与宿主计算的 initials。primary-text 默认使用 name，可附加 secondary-text、tertiary-text、quaternary-text。size 提供六档，text-position 可选 after、before、below，center 控制垂直居中。presence 启用状态标记，presence-only 隐藏头像，rtl 同时镜像布局与状态点。默认按词换行并随内容更新首选高度，single-line 启用单行省略。custom-media 允许把原生子组件放入头像位置，avatar-size 决定容器尺寸。primary-color 和 optional-color 可覆盖文字颜色。四行均可单独放入原生子组件，示例见 `./gallery.ps1 persona-slots`。

在 RPersona 中设置 `primary-height`、`secondary-height`、`tertiary-height` 或 `quaternary-height`。负值沿用内置文本，零隐藏这行，正值为自定义内容保留高度。把对应的 `primary-box` 等绑定到 RPersonaSlot 的 placement。默认占满文字列，指定宽度后按文字方向和位置对齐。用 `content-width` 声明自定义行的自然宽度，内容较长时由宿主绑定实际测量值。自定义头像与文字槽混用时，另将头像放进绑定 `media-box` 的槽，并启用 custom-media。

~~~slint
person := RPersona {
    name: "Ada Lovelace"; initials: "AL";
    width: 272px; height: self.preferred-height;
    secondary-height: 22px; content-width: 84px;
    RPersonaSlot {
        placement: person.secondary-box; width: 84px;
        RLink { text: "Contact"; }
    }
}
~~~

运行 `pwsh -NoProfile -File verify/persona-uia.ps1` 对照 React Persona 的 Chrome 无障碍树与 Windows UI Automation。六个样例切换 after、before、below 及 LTR、RTL，合计 90 个 Persona 节点，另有 6 个 Body1 步骤标记。比较图片、图片外文字与组的角色、名称及遍历顺序，头像内的缩写按图片内容处理。before 先读有效文字行，其他位置先读媒体。空行不创建节点，默认容器不另加姓名组。`avatar-aria-hidden` 可隐藏头像及其徽章，`avatar-aria-label` 非空时覆盖头像名称，`presence-label` 设置在线状态文字。自定义插槽由插槽内容提供语义，此测试未覆盖自定义插槽读序和实际语音。

默认 Slint 文字视觉回归仍有未通过项。`./verify/text.ps1` 中 43/288 个区域 MAE 达到或超过 10，`node reference/persona-mixed.cjs --pixels` 中 7/48 个区域超标。分离文字绘制与无障碍角色前后，六张普通文字截图和一张混排截图的 SHA-256 分别一致。

**Windows 可选 LCD 文字渲染**

仅用于已确认水平 RGB 子像素排列的 Windows 不透明 Winit + Skia Software 窗口。普通 Slint viewer、离屏快照、GPU 后端和现有宿主默认保持原样。BGR、旋转屏、混合排列的多屏环境及透明合成不建议开启，可能产生彩边。开关在进程首次创建软件绘制表面时读取，切换需重启。

```powershell
cargo fetch --locked --manifest-path verify/text-window/Cargo.toml --target x86_64-pc-windows-msvc
pwsh -NoProfile -File verify/text-lcd.ps1
pwsh -NoProfile -File verify/text-lcd.ps1 -Replay -Mixed
pwsh -NoProfile -File verify/text-lcd.ps1 -Persona
pwsh -NoProfile -File verify/text-lcd.ps1 -Replay -Control
pwsh -NoProfile -File verify/text-lcd.ps1 -Replay -Control -Mixed
pwsh -NoProfile -File verify/text-lcd.ps1 -Replay -Control -Persona
```

脚本对照锁定的 React v9 与原生窗口客户区截图。`-Replay` 复用 React 截图和混排样例，基准或组件模板更新后先运行无参数命令，九主题矩阵需单独运行 `-Persona` 刷新。`-Control` 用同一可执行文件关闭 LCD。100% 缩放下实测如下。所有命令沿用 MAE < 10，任一区域超标会返回失败。

| 样例 | 默认绘制超标 | LCD 超标 | LCD 最大 MAE |
|---|---:|---:|---:|
| 三种字体、四种字重和浅深色普通文字 | 43/288 | 0/288 | 6.617 |
| 四种语言环境下的 Persona 混排 | 7/48 | 0/48 | 5.135 |
| 九主题、双向、头像或状态、单行或四行 Persona | 1,074/9,072 | 0/9,072 | 5.917 |
| 独立 Label 与必填标记 | 183/1,188 | 0/1,188 | 4.847 |
| Field 标签换行 | 36/1,836 | 0/1,836 | 4.667 |
| Field 验证消息、图标与提示 | 147/2,268 | 0/2,268 | 4.312 |
| 六种输入框外观与主题 | 24/1,530 | 0/1,530 | 2.533 |

表单使用单独的 form-lcd 程序，按需编译。以下各命令单独运行，追加 `-Replay -Control` 可使用同一批 React 基准关闭 LCD 对照。结果分别写入对应配置目录的同名子目录。文字、标记、外框等区域部分重叠。此处检查静态图像，交互和标签点击仍使用原有专项脚本。

```powershell
pwsh -NoProfile -File verify/text-lcd.ps1 -Form label
pwsh -NoProfile -File verify/text-lcd.ps1 -Form field-wrap
pwsh -NoProfile -File verify/text-lcd.ps1 -Form field-messages
pwsh -NoProfile -File verify/text-lcd.ps1 -Form field-themes
pwsh -NoProfile -File verify/text-lcd.ps1 -Form field-controls
```

Windows 下 `verify/text-lcd.ps1`、`verify/info.ps1`、`verify/popover.ps1`、`verify/toggle-uia.ps1` 和 `verify/message-bar.ps1` 默认使用后台原生验证。脚本在子进程启动前设置 `RUFLUENT_BACKGROUND_TEST=1`。测试窗口置于底层，不激活，截图前检查窗口样式及前台句柄，结束后恢复环境。桌面空白时仍可能看到窗口。此设置不影响手动 Gallery 或原版查看器。

LCD 路径为静态文字保留横向小数起点，纵向仍对齐物理像素，文字输入框保留原有锚点取整。en-US 和 zh-CN 中 “Design 设计 2026” 主行的 MAE 分别为 2.785 和 2.615。带状态徽章的头像缩写通过独立透明图层绘制，对齐 Chrome 使用遮罩时的灰度抗锯齿。结果分别在 `.local/text-control` 和 `.local/text-lcd`，混排在 mixed 子目录，九主题矩阵在 persona 子目录。测试跳过尚未绘制出内容的空白帧，重试耗尽即失败。

独立宿主可运行 `python -I tools/windows-lcd.py`，从 Cargo 缓存校验固定 SHA-256 后在忽略目录解包并调整 i-slint-renderer-skia 1.19.1。参考 `verify/text-lcd/Cargo.toml` 在宿主工作区根的 `[patch.crates-io]` 指向工具输出路径，重新生成宿主锁文件并编译一次。启动前设置 `$env:RUFLUENT_LCD='rgb'`，退出后恢复环境。补丁指定软件表面的 RGBH 像素排列、字形抗锯齿方式和静态文字横向定位方式，不改字体、字重、布局或 Cargo 注册表。未对上游其他版本验证。

`pwsh -NoProfile -File verify/persona-slots.ps1` 对照 React 与 Slint 的头像、内容槽和整体高度。六档尺寸、六种位置与对齐组合、两种文字方向、两种头像模式、八种可选行组合共 1,152 组，允许几何误差小于 0.1px。另在 Chrome 与 Windows 原生窗口用 Tab、Enter、Space 验证两条链接。脚本不判断任意插槽内部的像素或宿主业务回调。

运行 `./gallery.ps1 persona-wrap` 预览 148 至 240 像素宽度。运行 `./verify/persona-wrap.ps1` 对照 160 个组件的实际排版高度、800 个视觉区域和自定义头像。验证时启用 measure 在左侧间隙标记首选高度，截图对照图隐藏标记。

`./verify/persona.ps1` 以 Chrome 默认截图为主基准，另用关闭 LCD 字形渲染的 Chrome 对照。两次 DOM 位置必须完全一致。32 组输入覆盖深浅主题、左右方向、头像和纯状态、一至四行。每组含 36 种尺寸与布局组合。查看 .local/persona/tests.json 和 scores.csv，item 为尺寸序号乘 6 加布局序号。默认 RGB 误差验收仍会报告 44 个深色居中第三行样本失败，灰度对照仅用于定位差异。

### Divider 分隔线

运行 `./gallery.ps1 divider`。从 base/divider.slint 导入 RDivider。appearance 的 standard 对应 React default，另有 brand、subtle、strong。align-content 取 start、center 或 end。vertical 切换方向，inset 在轴向两端分别预留 12px，竖向时计入容器占用高度。rtl 镜像横向的起止位置。可用 text 或指定 content-width 与 content-height 后插入原生子组件。线条按绝对坐标吸附物理像素。

`./verify/divider.ps1` 串行对照 Chrome CSS zoom 与 Winit Skia Software 窗口，比例为 100%、125%、150%、175%、200%。每档包含深浅主题、LTR/RTL、两种缩进和 96 个变体。检查 .local/divider/scores.csv 中的区域 RGB 平均绝对误差和线条像素集合差。排除内容及其周边 3px 后，线条区域只允许主题线色和底色，横截面位置、厚度须完全相同。无内容及自定义圆点要求线条完全重合，文字两端合计容许 4 个物理像素点差异。测试未覆盖操作系统实际切换显示器。React 参考检查 separator 与方向，Slint 1.19.1 没有对应的独立无障碍角色。

运行 `pwsh -NoProfile -File verify/button-press.ps1` 对照渲染像素。修改 Slint 后可用 `-Replay` 复用 Chrome 截图。每次通过 `-Size small`、`-Size medium`（默认）或 `-Size large` 指定一个尺寸。用 `-DpiPercent 100`、`125` 或 `150` 指定单轮缩放。每轮覆盖圆角按钮的五种外观和九套主题，分别在键盘输入前后检查悬停、按下、拖出、移回与松开。Chrome 禁用按钮表面的过渡效果。聚焦可能改变高度，因此逐帧读取实际边界和圆角半径。

每个尺寸记录 450 帧、2,250 个采样区域。中号报告为 `.local/text-lcd/button-press/pixels.csv`，小号和大号分别写入同级目录 `button-press-small` 和 `button-press-large`。额外缩放比例写在尺寸后缀之前，例如 `button-press-125-small`。诊断文件 `stroke-profiles.csv` 记录上下边缘向内四个逻辑像素内逐行的 RGB 与误差，包含部分覆盖的边缘和内侧混色，不计入通过项。例如 125% 下 Teams 浅色主题的透明按钮，其焦点描边第二个物理行仍可能有混色差异。主按钮聚焦时还会检查底边外侧是否出现阴影，高对比度主题则检查亮色轮廓。背景和上下直边首个完整覆盖物理行的单通道最大差值不超过 1，整块按钮和左上圆角各自的 RGB 平均绝对误差需低于 10。同目录 `pressed.png` 每组左侧为 Chrome，右侧为编译版 Slint。本组不测量过渡时序。

采集三种尺寸和三档缩放共九组截图后，运行 `python -I reference/button-press-matrix.py` 重新评分，输出 `.local/text-lcd/button-press-matrix.csv`。任一组合缺失或超标，命令即返回失败。报告只反映已保存的截图。修改 Slint 后用 `-Replay` 重跑受影响的原生用例，修改 React 对照页面后重新生成 Chrome 截图。

### Link 链接

显式指定 anchor 且没有地址时，鼠标可点击，Enter 不触发。带地址的锚点按住 Enter 只激活一次。鼠标点击后再次使用键盘会恢复焦点下划线。

运行 `pwsh -NoProfile -File verify/link-focus.ps1` 在解释器和 Rust 编译版逐步对照 Chrome 的 704 个快照，覆盖禁用及可聚焦禁用组合、按键重复、失焦、指针移出与返回、锚点拖动取消。在 Windows Chrome 的 100% 缩放下，任一轴位移达到 4 像素即取消锚点点击。宿主可通过 `drag-threshold` 调整。每次拖动从未选中的文字开始，不覆盖浏览器已选文字拖放或操作系统拖放数据传输。

运行 `./gallery.ps1 link`，从 base/link.slint 导入 RLink。默认按按钮处理，传入非空 href 后切换为锚点，也可指定 kind 为 span。激活后由 activated(url) 交给宿主导航，按钮和 span 传空字符串。支持 subtle、inline、surface 的 standard、inverted、brand，及 disabled 和 disabled-focusable。按钮在空格松开时激活，span 在按下时激活，锚点只响应回车和点击。Tab 聚焦显示双下划线。原生无障碍暂以 button 表达，未提供浏览器文字选择、自动导航、跨行行内排版或字形下行部分的下划线避让。

运行 `./verify/link.ps1` 串行对照 React 与 Windows 原生窗口的两套主题、Tab 顺序、键鼠回调、禁用拦截、状态颜色和下划线位置。测试期间会短暂移动并恢复指针。结果在 .local/link/scores.csv。

### ProgressBar 进度条

使用 Provider 模板时，省略 value 表示不确定进度，数值零表示确定进度。手写 Slint 且不使用模板编译器时，请显式设置 indeterminate。将 indeterminate-motion 设为 false 可让渐变条停在行首，减少动效模式下铺满整行。外层 RField 可通过静态包装组件传递标签、校验颜色和说明。局部 tone 与 label 优先，字段消息及提示排在局部说明之前。运行 `node reference/progress-context.cjs` 与 React 对照。

运行 `./gallery.ps1 progress`。base/progress.slint 的 RProgressBar 用 value 和 maximum 表达数值，maximum 非正时按 1 处理。large 选择 4px，其余为 2px，square 取消圆角，rtl 从右侧填充。tone 可选 brand、error、warning、success。不确定进度按 React 规则固定为品牌色，3 秒一个周期，reduced-motion 改为全宽脉冲，running 为 false 时静止。phase 允许预览固定相位，默认负数随时间播放。进度值不高于 0.01 时跳过过渡。

按需导入 base/progress-field.slint 的 RProgressField 可根据 validation 自动选色，并允许显式覆盖 tone。无障碍名称使用标签，说明单独提供。Slint 未独立提供 ARIA 关联 ID。原始 Slint 在不确定模式下将值设为空字符串，保留范围元数据。可选 Windows 适配层只在确定进度时提供只读 RangeValue，不确定时清除范围和空文本 Value 接口。运行 `python -I reference/skeleton-uia.py` 与 React 核对七次动态更新，覆盖无效上限、越界值、小数、恢复范围和 FullDescription。

运行 `./verify/progress.ps1` 对比 Chrome 真实动画暂停在 8 个相位的截图及原生窗口对应采样，覆盖深浅主题、两个方向、尺寸、形状、边界与字段校验。运行 `./verify/progress-live.ps1` 记录原生实时过渡，在第 500ms 设为满值，在第 1100ms 回到 0 和 0.01，结果见 .local/progress/live.csv。定帧对照不测播放帧率。

### 按钮激活

RFluentButton、RCompoundButton 和 RToggleButton 用 `pressed` 表示实际按下状态，用 `down` 驱动按压样式。指针拖出时可能仍按住按钮，但按压样式已经消失。若按钮保留键盘焦点，Chrome 在 Fluent 焦点框消失后仍保持按压样式直到松开。失焦会取消待触发的空格操作。

运行 `pwsh -NoProfile -File verify/button-activation.ps1` 在解释器和 Rust 编译版中分别核对 2,016 个 Chrome 快照。对照焦点、键盘轮廓、实际按下状态、按压样式对应的 CSS 选择器、点击记录和选中状态。用例覆盖键盘与鼠标先后顺序、按键重复、可聚焦禁用、受控选择、默认选中和阻止切换。选择器对照不采样渲染颜色。

### 按钮图标插槽

RFluentButton 设置 `icon-slot: true` 后可在图标位置放置可视子组件。小号、中号按钮的插槽为 20 像素，大号为 24 像素。子组件保持自身尺寸并居中。使用 RSpinner 时将宽高设为 self.diameter，默认 32 像素圆环超出插槽时请显式选择尺寸。icon-after 将图标放在文字后方，位置随 rtl 镜像。纯图标按钮需设置 aria-label。运行 `./gallery.ps1 button-spinner` 查看示例，运行 `node reference/button-spinner.cjs` 与 React 对照布局。

RSplitButton 主操作支持相同的图标插槽。RTL 镜像主操作、菜单区域和分隔线，Tab 仍先到主操作。菜单按钮默认沿用主操作的无障碍名称，可通过 menu-label 覆盖。接入菜单时设置 menu-trigger 为 true，使菜单按钮响应向下方向键，绑定 expanded 到弹窗状态，关闭时调用 restore-focus。运行 `python -I reference/split-button.py` 核对 React 布局和原生输入。

通过 action-visible 和 menu-visible 可分别隐藏主操作或菜单。两侧默认继承 enabled 和 disabled-focusable，支持用 action-enabled、menu-enabled、action-disabled-focusable 和 menu-disabled-focusable 独立覆盖。可聚焦禁用状态保留 Tab 顺序并阻止操作。menu-icon 可替换箭头，menu-icon-visible 可移除箭头。隐藏主操作时请提供 menu-label。在 button-spinner 示例底部可切换各状态。

### CompoundButton 复合按钮

固定宽度时，RFluentButton 会扣除内边距、图标和菜单箭头占用的宽度，再将标签换行。设置 `height: self.preferred-height;` 可让按钮随行数增高。运行 `python -I reference/compound-button.py --plain` 可在 100%、125%、150% 缩放下与 React Button 对照 120 种布局，覆盖双向阅读和前后图标。

RMenuButton 按阅读方向将主图标放在标签前、下拉箭头放在标签后，即使设置了 icon-after 也保持该顺序。标签采用渲染器提供的最小单词宽度。运行 `python -I reference/compound-button.py --menu` 可与 React MenuButton 对照图标位置、无障碍名称和完整按钮截图。

RMenuButton 无文字时优先显示主图标，未提供主图标时显示下拉箭头。用 aria-label 提供操作名称。小、中、大三种尺寸在布局内分别固定为 24、32、40 个逻辑像素，显式设置 Slint 宽度会覆盖布局约束。在 menu-choice 示例中将 icon-only 设为 true，再切换 show-more-icon 可对照两种图标。运行 `python -I reference/compound-button.py --menu-slots` 验证受限宽度和隐藏箭头的布局。

RFluentButton 和 RToggleButton 在纯图标布局下按尺寸将宽度限制为 24、32、40 个逻辑像素。自定义图标颜色绑定至 icon-ink，并用 aria-label 指定操作名称。RToggleButton 的 is-accessible 对应 React 的 isAccessible，仅影响样式。启用后，选中时使用品牌色背景，主按钮额外显示内描边。在 buttons 示例中将 initial-check 和 is-accessible 设为 true 即可预览。分别使用 `--icons`、`--toggle-icons`、`--accessible-icons` 参数运行 `python -I reference/compound-button.py`，追加 `--disabled` 可验证禁用配色。

RCompoundButton 的 label 为主标题，description 为副标题。无障碍名称默认包含两者。纯图标按钮可用 aria-label 提供名称，额外说明用 aria-description。指定宽度并将高度绑定至 self.preferred-height 即可让两行文字按可用宽度换行。默认图标插槽为 40 像素，图文间距为 12 像素。运行 `./gallery.ps1 compound-button` 切换方向、图标位置与禁用状态。运行 `python -I reference/compound-button.py` 在 100% 缩放下核对 React 逻辑尺寸和无障碍名称，在 100%、125% 和 150% 下分别对比 120 组原生截图。每个样本的可见边界偏差不得超过 1 个物理像素，RGB 通道平均绝对误差须低于 10（量程 0–255）。

### Spinner 加载指示器

RSpinner 在延迟显示期间保留进度角色。可见标签出现后作为无障碍名称，等待期间或没有标签时使用 aria-label。显式设置 accessible-name 可覆盖两者，description 用于补充说明。设置 spinner-visible 为 false 可移除圆环和间距，保留文字及其字号。运行 `node reference/spinner-delay.cjs` 核对四种位置、延迟显示与可选圆环。Windows 下运行 `python -I reference/skeleton-uia.py` 对照 React 的名称变化、移除和重新挂载。

运行 `./gallery.ps1 spinner`。按需导入 base/spinner.slint 的 RSpinner。size 提供 16 至 44px 八档，默认 medium。label-position 取 after、before、above 或 below，标签留白 8px。inverted 使用反色，rtl 镜像旋转和水平布局，delay 控制初次显示延迟。普通动画周期 1500ms，reduced-motion 保留 1800ms 渐变旋转，running 为 false 时固定在中间相位。phase 可指定 0 到 1 的采样点。Slint 用锥形渐变边框近似 React 的径向蒙版，通过曲线近似计算可见弧段。标签按剩余空间自动换行。圆环保持固定尺寸，纵向排列时标签可使用完整容器宽度。设置 label-font-family 可显式指定中文字体，默认 Segoe UI。

`./verify/spinner.ps1` 在浅色和深色两套主题、两种方向及动效模式下，各采样 8 个相位。Chrome 动画由 Web Animations API 暂停，原生走相同的相位输入。额外灰度 Chrome 仅作字体诊断。当前默认路径下 3,072 个圆环区域与 320 个标签区域均通过。结果保存在 .local/spinner/scores.csv。运行 `./verify/spinner-live.ps1` 单独核对延迟与两次周期回绕，采样数据为组件时间轴读数。

运行 `./verify/spinner-delay.ps1` 对照 React 和 Windows UI Automation。初始无延迟，切到 30 秒等待时隐藏文字和圆环，改成 200 毫秒时重新计时。首次正延迟完成后，该实例保持显示，再改变延迟不重新隐藏。五步检查进度角色、名称、可见状态，测量文字和可视标签不额外暴露为独立文字节点。

以下命令验证 Windows RGB 横向 LCD 配置，依赖上文的 Slint 1.19.1 本地补丁。每次选一项，追加 `-Replay -Control` 复用对应基准并关闭 LCD。原始 RGB MAE 门槛保持小于 10，九主题的文字边界偏差须不超过 1 像素。

| 命令 | 关闭 LCD 超标 | 开启 LCD 超标 | LCD 最大 MAE |
|---|---:|---:|---:|
| `./verify/text-lcd.ps1 -Spinner motion` | 0/3,392 | 0/3,392 | 8.734 |
| `./verify/text-lcd.ps1 -Spinner themes` | 40/2,448 | 0/2,448 | 7.662 |
| `./verify/text-lcd.ps1 -Spinner wrap` | 20/1,408 | 0/1,408 | 9.669 |

上述静态取样覆盖八档尺寸、反色、浅深色、双向排列、普通与减少动效、九主题和中英文换行。结果输出到 `.local/text-lcd` 或 `.local/text-control` 下的 spinner、spinner-themes、spinner-wrap。

### Skeleton 加载占位

运行 `./gallery.ps1 skeleton` 查看 20 档尺寸和三种形状。运行 `./gallery.ps1 loading` 在相同的行高内切换人员列表与骨架屏，可操作脉冲、半透明、减少动效和深色主题开关。

按需导入 base/skeleton.slint。RSkeletonContextProvider 提供 settings，RSkeleton 表示加载区域，RSkeletonItem 绘制占位。Provider 模板自动向子项传递最近一层的尺寸、形状、动效和透明度，支持静态包装组件。嵌套 RSkeleton 默认只沿用动效和透明度，尺寸和形状重置为 16 像素矩形。RSkeletonContextProvider 开启独立作用域。运行 `node reference/skeleton-context.cjs` 核对 React 实际样式。纯 Slint 需显式绑定 context 到父级的 settings，子项可单独覆盖 theme-index、size、shape、animation、translucent、rtl。波纹周期 3 秒，脉冲周期 1 秒，减少动效时停止。独立绝对定位时请指定宽度。RSkeleton 默认 busy 为 true，加载结束后若仍保留组件，请设为 false。可选 Windows 适配层将此属性映射为 UI Automation 的 AriaProperties 忙碌状态，并消耗内部标识。原生 Slint 后端只提供进度角色和名称。安装 comtypes 后，运行 `python -I reference/skeleton-uia.py` 在独立桌面切换状态并与 React 核对。屏幕阅读器的实际播报需另行验证。

`./verify/skeleton.ps1` 对照默认和减少动效下的 React 伪元素，默认检查 8640 个区域及加载前后头像占位。传入 -Group 0 至 4 分组运行，依次覆盖 Web、Teams、Teams v2.1、高对比度与 Studio、Studio Ocean，共 38880 个区域。-Replay 使用上次该组的 React 帧。运行 `./verify/skeleton-live.ps1` 验证父子设置、两次波纹与六次脉冲周期、运行中切换减少动效。原生时间轴记录在 .local/skeleton/live.csv。

### Tag 和 TagGroup

运行 `./gallery.ps1 tags`。base/tag.slint 中 RTag 支持 filled、outline 和 brand，三档尺寸、圆角与胶囊、选中、禁用、图标、头像、可移除状态。双行使用 medium。标签正文和关闭图标均触发 dismiss(value)。组内传入 RTagGroup.items 和 dismissible，通过 dismiss 回调按唯一 value 更新模型。移除后优先聚焦下一项，其次上一项。方向键循环并跳过禁用项。只读标签可用 selected 表达外部选择状态。组内键盘使用单个焦点入口，尚未提供 React listbox 完整选择语义。主次分离操作见下节。

运行 `./verify/tags.ps1` 对照 614 个区域，核对浅深主题、双向布局、鼠标与键盘移除、焦点迁移、关闭图标的悬停和按压。测试会暂时移动指针并恢复原位，输出在 .local/tags。为减少组内舍入累积，使用放大字号的隐藏文本测量小数宽度，长列表额外开销尚未单独测量。

### InteractionTag 双操作标签

运行 `./gallery.ps1 interaction-tags`。base/interaction-tag.slint 提供组合组件 RInteractionTag 和两个独立按钮 RInteractionTagPrimary、RInteractionTagSecondary。正文激活发出 activated(value)，selectable 开启时切换 selected 并发出 selection-changed(value, selected)。dismissible 显示次按钮，点击或键盘激活发出 dismiss(value)，由宿主更新列表。次按钮额外支持 Delete 与 Backspace。dismiss-label 可提供本地化无障碍名称。支持两种形状、三种尺寸与外观、双向布局、图标和头像。组内选择与焦点迁移见下节。

`./verify/interaction-tags.ps1` 对照 1080 个静态区域与 60 个交互区域，检查 Tab、Enter、空格、主按钮忽略 Delete、鼠标激活、禁用与拖出取消。测试会短暂移动并恢复指针，结果见 .local/interaction-tags/scores.csv。

### TagGroup 交互模式

运行 `./gallery.ps1 tag-group`。上方是可移除的受控多选组，下方是组件维护选中状态的筛选组。RTagGroup 使用 interactive 开启正文操作，dismissible 决定是否提供独立移除按钮。selectable 开启多选，默认更新可写 items 模型的 selected 字段。只读或由宿主维护的模型请设 controlled 为 true，并在 selection-changed(value, selected) 回调中更新对应条目。dismiss(value) 通知宿主移除条目，使用唯一且稳定的 value。

组内方向键循环经过可用按钮，跳过禁用条目。移除后优先聚焦下一项正文，末项被移除时回到前一个可用项的末个按钮。运行 `./gallery.ps1 tag-mixed` 查看普通与交互标签的混合组。TagEntry.kind 默认 inherit，沿用组级 interactive 和 dismissible。逐项设置 display、dismiss、primary、split 分别表示只读、可删除、单主操作、主操作与删除按钮并列。方向键跳过只读和禁用项，点击这些项移走当前组内焦点。运行 `pwsh -NoProfile -File verify/tag-mixed.ps1 -Groups` 在后台对照 React，追加 `-Replay` 复用采样。混合组 70 步核对焦点、回调记录和剩余数量，原有同类标签组 100 步核对焦点与回调记录。异步更新时每项须有唯一且稳定的 value。发出删除请求后立即移焦，后续重排按当前标签值与按钮位置恢复焦点。运行 `pwsh -NoProfile -File verify/tag-deferred.ps1` 对照延迟删除与重排，覆盖左右两种阅读方向、整体替换和模型原地更新共 176 步，样例最多 23 项，包含连续跳过 20 个禁用项和重排后保留删除按钮焦点。另有两项 Slint 专项测试，在同一事件循环内用点击打断方向键查找，确认定时器不会再次移焦。标签组通过共享 FocusScope 导航。拆分标签的删除按钮名称由主按钮名称和删除说明组成。每项可设置 TagEntry.dismiss-label 提供本地化说明，缺省沿用英文 Remove 加标签文本。

运行 `pwsh -NoProfile -File verify/tag-uia.ps1` 采集 Chrome 无障碍树并在后台核对 Windows UI Automation，追加 `-Replay` 复用 Chrome 数据。按 Chrome 无障碍树的子节点顺序核对组名及 8 个按钮的名称、角色、启用状态和选中状态，含中文删除说明。普通组和可选组覆盖 LTR 与 RTL 两个方向，共 12 份快照。两种布局均保留模型顺序，另检查每个按钮的原生边界非空，中心横坐标在 LTR 下严格递增，在 RTL 下严格递减。可选组通过 onTagSelect 启用选择，主按钮不另传 onClick。Windows 通过 TogglePattern 依次选择 c、e、f 并取消 c，仅三个主按钮具备切换能力。Windows 原生适配层将 RTagGroup 与 RToolbar 的容器映射为 UIA ToolBar，直接对照 Chrome toolbar。脚本另用 InvokePattern 执行工具栏命令并检查回调次数，确认普通 RToolbarGroup 保留 Group 角色与原有 AutomationId。此项验证按钮树顺序，实际读屏软件的朗读顺序仍需单独验证。

Slint 1.19.1 没有内置 toolbar 角色。上述映射需要启用 slint/accessibility，并使用 `tools/windows-lcd.py` 准备的 Winit 后端，Cargo 配置见 `verify/text-lcd/Cargo.toml`。为此保留 Groupbox 的 accessible-id 值 `rufluent:toolbar`，适配层消费该标记，不将其公开为 AutomationId。覆盖这一标记会失去映射。原版 Slint 后端仍报告 Group，可能暴露该标记。

运行 `./verify/tag-group.ps1` 在两种方向和主题下对照 React 事件、焦点与 1012 个按钮区域。结果见 .local/tag-group/tests.json、scores.csv。普通标签仍从 base/tag.slint 导入，Slint 原生绘制代码拆分到 base/tag-core.slint，避免双操作组件循环导入。

### Select 单选下拉框

运行 `./gallery.ps1 select`。从 base/select.slint 导入 RSelect、SelectOption、SelectAppearance 和 FieldSize。options 接收 value、label、disabled。默认选择第一个可用项，auto-select 关闭时可保留空值。index 可双向绑定，value 和 text 只读。controlled 为 true 时可按索引或值受控，由宿主处理 selection-changed(index, value) 后更新。弹层通过 highlighted 表达暂时预选，Esc 取消，回车提交。输入字母可查找前缀，重复同一字母循环匹配。visible-rows 限制弹层高度，above 指定向上展开。

收起时 PageUp 和 PageDown 每次移动三项，遇到禁用项沿当前方向继续查找。方向键不清空连续输入记录，失焦或停顿一秒后开始新一轮搜索。连续输入相同字母会循环选择，随后输入不同字符时使用包含全部重复字母的完整前缀。`searching` 表示选项仍在分批查找。

`./verify/select.ps1` 对照四种外观、三档尺寸、深浅主题和两个方向，检查禁用、无效、悬停与焦点、键盘选择、事件次数和受控值。测试将指针消息发送到独立桌面的窗口。原生弹层单独检查滚动、取消、禁用项和点击选择。React 使用浏览器原生 select，Slint 列表并未逐像素对齐系统菜单。表单数据及收起时的 Tab 和 Shift+Tab 焦点由 select-form.cjs 验证。

`./gallery.ps1 select-group` 展示分组。SelectOption.group 从 1 开始引用 groups，0 表示无分组，每个分组需对应一段连续的选项。分组列表会创建全部行，普通列表仍使用虚拟滚动。`./verify/select-group.ps1` 对照 Chrome 的索引、事件和 Tab 提交后的焦点，并在 Slint 中检查禁用组、标题和禁用项的点击、滚动、高亮位置与缩进。

分组弹层按实际排版高度计算，并以 visible-rows 限制最大行数。同一组连续出现时只绘制一个标题，分段出现时每段各有一个标题。未使用的分组不占高度。分组测试覆盖浅色和深色主题、两种文字方向，共 12 张截图。

### Image

`./gallery.ps1 image` 展示五种 fit。依次为方角、圆角、非等边圆形、等边圆形和 block 撑宽。使用 `base/image.slint` 中的 RImage，source 接收 Slint image，alt 提供无障碍名称。image-width 与 image-height 对应 HTML 尺寸属性，默认 -1px 表示省略。block 或 fit 需要父容器尺寸时绑定 container-width 和 container-height。普通位图默认拉伸，对使用 xMidYMid meet 的 SVG 显式开启 svg-meet。`fit: none` 保持图片原始尺寸，LTR 从左上角裁切，RTL 从右上角裁切，图像本身不镜像。直接绑定 `rtl`，或通过 `.slint.in` 继承最近的 RFluentProvider 方向。`surface` 默认透明，如需指定图像底色可显式设置。阴影只绘制在外轮廓，用当前主题两层 shadow4 的颜色、偏移和模糊半径估算外侧透明度，不再填充轮廓内部。

为有内容的图片提供 `alt`。非空的 `aria-label` 优先于 `alt`。`aria-hidden: true` 或两项名称均为空时，图片继续显示，不向无障碍树添加节点。Slint 的 `alt` 默认为空字符串，对应 HTML 的显式 `alt=""`，未模拟省略 alt 后浏览器可能使用文件名的行为。普通图片不进入 Tab 顺序。

`./verify/image-uia.ps1` 在 Windows 对照 Chrome Accessibility 树与 Slint UI Automation。八张图经过改名、隐藏和恢复，四次读取分别应有 6、5、5、6 个图片节点。核对名称、顺序、键盘焦点能力和按比例换算的相对边界。测试只向自己的 viewer 窗口发送空格键。结果写入 `.local/image-uia`。此检查不覆盖屏幕阅读器实际语音输出。

`./verify/image.ps1` 使用同一张 160×96 SVG 及由 Chrome Canvas 栅格化的 PNG，覆盖九种主题、LTR/RTL、描边和阴影开关共 144 组，每组 25 例。SVG 显式绑定主题和方向，PNG 经过 Provider 编译器继承。Chrome 读取每张图片的 object-position 和实际边界，对照图片内部和外部区域，平均绝对通道误差分别要求低于 6/255。输出在 `.local/image`，`-Replay` 复用 React 基准并从当前 Gallery 重新生成原生 PNG 页面。当前未覆盖网络加载、错误回退和屏幕阅读器实测。

`./verify/image.ps1 -Alpha` 在双色条纹上验证 PNG 的全透明、半透明及不透明区域。覆盖九种主题、双向布局、边框和阴影开关，共 1,800 个区域。对 900 对阴影切换截图，检查远离抗锯齿边缘的中心竖条逐像素不变。结果见 `.local/image-alpha`。

两条命令均可加 `-Scale 1.25`、`-Scale 1.5` 或 `-Scale 2`。一次运行一个比例，结果目录追加 `-125`、`-150` 或 `-200`。100% 使用 viewer。高 DPI 使用 Chrome deviceScaleFactor 和独立的 Rust Winit + Skia Software 窗口，发送 ScaleFactorChanged，校验窗口比例与实际截图尺寸。位图页面在运行前由 Gallery 生成，无需编译宿主程序。边框宽度向下取整到物理像素，最小为一个物理像素。无边框 block 图片按比例计算出高度时，布局保留小数，绘制内容与阴影使用同一个取整后的逻辑高度。

Windows 实测每个比例 3,600 个普通区域和 1,800 个透明区域，均通过。表中为最大 MAE，内部和外围各自须低于 6。

| 缩放 | SVG 与普通 PNG 内部 / 外围 | 透明 PNG 内部 / 外围 |
|---|---:|---:|
| 100% | 4.192 / 3.420 | 1.514 / 3.115 |
| 125% | 4.267 / 5.138 | 2.866 / 3.501 |
| 150% | 5.354 / 3.020 | 2.712 / 2.932 |
| 200% | 3.488 / 2.615 | 2.234 / 2.907 |

`./verify/image.ps1 -Perf` 串行测量 25 张带边框 SVG 的原生整窗快照。

阴影使用逐物理像素的渐变描边近似。含模糊范围的宽高均不超过 512 物理像素时，向 Slint 请求缓存阴影层，单层 RGBA 像素约 1 MiB 以内。大图保持原绘制方式。高 DPI 验证在保留阴影实例的同时切换主题、方向与边框，结果须与重新挂载阴影时的截图逐像素一致。每个比例包含 SVG、普通 PNG 和透明 PNG 各 9 次切换。

`./verify/image.ps1 -Memory` 在 Windows 下依次启动独立进程，顺序为关、开、开、关、关、开。每个进程预热 8 张整窗快照，释放快照后等待父进程取样。

### Breadcrumb

运行 `./gallery.ps1 breadcrumb` 查看三档尺寸。base/breadcrumb.slint 提供 RBreadcrumb、RBreadcrumbItem、RBreadcrumbButton 和 RBreadcrumbDivider。items 的每一项可传 label、icon、href、current、disabled 和 disabled-focusable。导航由宿主处理 navigate(index,href)。当前项默认可聚焦且不触发导航，普通禁用项跳过。按照 React v9 的 useARIAButtonProps，链接与按钮均支持 Enter 和松开空格时激活。rtl 只镜像布局，保留 Tab 顺序。

`./verify/breadcrumb.ps1` 对照 Chrome 和实际 Slint 窗口。每组页面独立启动以重置 Tab 起点，比较深浅色和双向布局下焦点所在行、名称、事件次数和最终顺序，并检查常态、键盘焦点、普通项与当前项悬停及按压。输出在 .local/breadcrumb。浏览器原生跳转由宿主处理，尚未实测导航地标朗读。RBreadcrumbProvider 的尺寸、主题和方向继承见下文。

运行 `./gallery.ps1 breadcrumb-icons` 查看纯图标、链接、可聚焦禁用项、自定义图文组合和当前页。修改 `gallery/only-breadcrumb-icons.slint.in` 后用 `node tools/provider.cjs gallery/only-breadcrumb-icons.slint.in` 生成上下文绑定。Crumb.icon-only 设为 true 时用 label 提供可访问名称。小、中、大按钮边长分别为 24、32、40px。RBreadcrumbButton 和 RBreadcrumbItem 的 content-width 为负时显示内置内容，非负时使用指定宽度的 Slint 子内容。子内容可绑定 foreground，指针和键盘激活由外层按钮统一处理。

`./verify/breadcrumb.ps1 -Icons` 对照九套主题和两个方向的常态截图，在 Web 浅色、深色两个主题中额外核对两种方向下三档尺寸的键盘激活、Tab 顺序和首行五项的鼠标操作。按下和松开时分别检查激活次数，另外比较焦点所在行、名称和最终激活顺序。使用 React DOM 的水平边界和各行对应的按钮高度裁切两边图像，单个区域的 RGB MAE 必须低于 10。图标模式还用 `reference/breadcrumb-geometry.cjs` 对照 270 个按钮的宽高、图标尺寸及位置、前景色和自定义内容起点。React 侧核对当前页的 aria-current 与 aria-disabled，Slint 侧核对行为和显示。

按播报章节安装 comtypes 后运行 `./verify/breadcrumb-uia.ps1`。该测试在 Chrome 读取导航组、控件名称、链接、当前页、启用状态和点击结果，再对照三个 Gallery 页面的 Windows UI Automation 树。两种文字方向共 18 组、78 个控件，逐项调用 Invoke 并检查实际导航记录或禁用错误。装饰图标、箭头和重复文字不应单独出现。记录位于 `.local/breadcrumb-uia`。

RBreadcrumbProvider 使用 Slint 的 navigation 角色，默认说明为可翻译的 Breadcrumb navigation。当前 Windows 后端将其映射为 Group，LandmarkType 为 0。Slint 1.19.1 没有独立的超链接角色或 aria-current 属性。原生按钮通过 FullDescription 提供 Link、Current page 或 Current page, link，宿主可通过 Crumb.description 覆盖完整说明。普通禁用按钮的 UIA IsKeyboardFocusable 仍可能为真，Tab 顺序以实际输入回放为准。该测试不包含屏幕阅读器的语音输出。

### MessageBar

`./gallery.ps1 message-bar` 包含 info、success、warning、error，圆角和方角，带或不带图标及操作的示例。使用 base/message-bar.slint 的 RMessageBar。heading 与 message 分别为标题和正文，action 和 secondary 对应 invoked(0) 和 invoked(1)。dismissible 开启关闭按钮，宿主收到 dismiss 后决定何时移除消息。多行时先访问关闭按钮，单行时先访问操作按钮。rtl 镜像布局，纯 RTL 文本可设置 title-right。

`./verify/message-bar.ps1` 在 Chrome 和 Slint 中对照深浅色及两个方向下的 Tab、Enter、空格与鼠标事件，React 基准保存在 .local/message-bar，原生结果在 .local/text-lcd/message-bar。Windows 100% 下 92 个状态和 328 个视觉区域通过。auto 依据内容自然宽度估算，尚未复现浏览器滚动宽度判定与回切阈值，长文换行、混合双向文本、动态播报待完善。

### MessageBarGroup

`./gallery.ps1 message-group` 可逐条关闭消息，Restore 恢复消息。RMessageBarGroup 默认 exit-only，示例启用 both。退出时原位淡出，结束后移除对应消息视图并收起空间。双向模式下恢复时从上方一个自身高度滑入并淡入。使用 Theme 的 durationGentle 和 curveLinear。宿主将系统减少动态效果偏好传入 reduced-motion，动画时长随之变为 1ms。

items 的 id 需唯一且稳定。dismiss 和 invoked 返回 id，宿主决定是否调用 hide(index)。收到 exited(id) 后可从宿主模型删除对应行，或保留并调用 show(index) 恢复。新消息需要入场动画时先追加 hidden 行，再于下一次事件循环调用 show。整表替换会重建视图，当前未实现任意列表替换的按键差异更新。

`./verify/message-group.ps1` 读取 Chrome 动画关键帧，对照 6 组明暗主题和动效设置下的初始、关闭后和恢复后布局。采样 Slint 实际中间帧检查退出占位、滑动距离与透明度关系，并连续关闭直至清空。结果位于 .local/message-group。此项按整行评估，标题与正文细部仍以 message-bar 测试为准。

### Toolbar

`./gallery.ps1 toolbar` 展示保存、禁用删除、粗体和斜体多选、左右对齐单选及可聚焦的禁用复制。base/toolbar.slint 的 RToolbar 通过 items 接收 ToolItem。command(index) 处理普通命令，selection(index,checked) 处理选中变化。相同 name 的 radio 互斥，重复点击已选单选项仍发出事件。toggle 可独立选中，初始项默认 order 为 0，后续选中按正整数递增，宿主可按 order 稳定排序后读取 value。controlled 为 true 时由宿主更新模型。RToolbarGroup 提供无外侧间距的布局与键盘导航。

方向键双轴循环，rtl 反转左右方向，Home 和 End 移到首尾。普通禁用项及分隔线跳过，disabled-focusable 可停留但不执行。工具栏为一个 Tab 停靠点。按钮默认尺寸按 React 实测，普通命令为中号，切换及单选按钮跟随 size。

`./verify/toolbar.ps1` 在 24 个主题、方向、排列与尺寸组合中，对照 16 步键盘序列和 5 次鼠标点击。每次键盘操作核对活动项、事件及选中状态，鼠标操作核对事件与选中状态。截图覆盖初始、键盘结束与点击结束三种状态。此组用例尚未覆盖溢出菜单及过渡中间帧。

动态工具栏为每个可操作项设置稳定且非空的 value，kind、name 与 value 组合须唯一。替换模型或原地重排时按该组合追踪焦点。当前项被删除时移出焦点，并为下次 Tab 记录邻近可用项。无可用按钮时暂停键盘导航，原地恢复可用项后重新启用。运行 `pwsh -NoProfile -File verify/toolbar-update.ps1` 后台采集 React 并回放，追加 `-Replay` 复用基准。408 步覆盖横竖布局、LTR 与 RTL、整体替换与原地更新，核对命令按钮焦点及回调记录。按住空格期间插入或删除相邻项，原按钮保留焦点时，松键触发一次原命令。方向键移焦、失焦或删除原按钮会取消按压。另有 4 项 Slint 专项测试，模型更新后立即松键，覆盖跨批次查找时保留与移除目标两种情况。


运行 `pwsh -NoProfile -File verify/toolbar-uia.ps1` 在后台对照 Chrome 和 Windows UI Automation。横排、竖排各覆盖 LTR 和 RTL，初始状态及切换 Italic、Right、Bold、Left 后共 20 份快照。检查 8 个叶节点的顺序、名称、角色、禁用和选中状态，以及各方向下的位置顺序。追加 `-Replay` 复用 Chrome 数据。Windows 适配层保留 accessible-id 值 `rufluent:separator` 用于分隔线，原版 Slint 中该元素为 Group。独立 RToolbarRadioGroup 使用 radio-group 角色。混合工具栏按连续同名的单选项生成嵌套 radiogroup，保留原始 ToolItem 索引。测试核对容器角色、直接父节点和树顺序，另在四种方向布局中执行 448 次点击，覆盖连续 11 项和 41 项、原地拆分、合并、改名、删除和追加。超过 32 项的连续单选组分批测量，首帧宽高可能尚未稳定。

#### Toolbar 选中值与回调

RToolbar 和 RToolbarGroup 的 `checked-value-change(name, values)` 对应 React 的 onCheckedValueChange。为可选按钮提供非空 name 和组内唯一的非空 value。ToolItem.checked 表示该按钮是否选中，order 表示组内选中顺序，初始值相同时按模型顺序排列。切换按钮取消时移除该值，再次选择时追加到末尾。单选按钮始终请求只含一个值的列表，重复点击也触发回调。每次产生独立列表，随后发出 `selection(index, checked)`。

默认直接更新 items。controlled 为 true 时仅发出请求，宿主决定是否回写 checked 和 order。受控单选直接返回。其他选择操作分批扫描，每批最多处理 64 项，长列表中的请求依次排队，替换整个模型或改变长度会取消尚未完成的请求。上述默认模式按当前按钮收集选中值。

需要像 React checkedValues 一样独立保存选择时，在 RToolbar 或 RToolbarGroup 设置 `use-checked-values: true`。使用按组内顺序排列的 `[ToolCheckedValue]`，每条记录包含 name 和 value，二者组成唯一键。非受控模式在初始化时读取 default-checked-values，随后维护 checked-values。受控模式设置 controlled 并绑定 checked-values，由宿主接受或拒绝回调。此模式下通过 is-checked(index) 查询当前按钮，ToolItem.checked 不再作为选择来源。未挂载项继续参与同组多选结果，单选切换会替换整组。大模型以 64 次操作为一批建立索引或收集结果，索引构建期间 is-checked 返回上一份完整结果，完成后一次切换。首次构建尚无旧结果，需要最终值时等待 values-busy 为 false。首次布局前原地修改模型时，行监听器可能尚未建立，可调用 refresh-checked-values() 显式同步。示例见 `gallery/only-toolbar-appearance.slint`。

运行 `pwsh -NoProfile -File verify/toolbar-retain.ps1` 检查两个方向、受控与非受控共 72 步。覆盖未挂载初值、移除和重新挂载、初始化后替换默认值、拒绝请求及外部更新，包含 80 个隐藏选中值。另以 514 条记录执行 8 次挂载后的切换与 4 次首次布局前的显式刷新，检查整体替换、原地修改与中途再次更新。追加 `-Replay` 复用 React 基准。

运行 `pwsh -NoProfile -File verify/toolbar-values.ps1`。Chrome 采集受控拒绝更新和自动更新两种场景，Slint 以逐步和连续输入两种方式回放。LTR 与 RTL、5 项、45 项和 77 项共 312 次选择，逐步检查组名、顺序、历史结果与选中状态，连续输入检查完整回调序列及最终状态。追加 `-Replay` 复用基准。

#### Toolbar 按钮外观

运行 `./gallery.ps1 toolbar-appearance` 并排查看命令、切换、单选与禁用按钮。ToolItem.appearance 和独立按钮的 appearance 使用 ToolAppearance，可选 subtle（默认）、primary、transparent。选中后静止时沿用选中底色，高对比主题下透明按钮的悬停与按压背景取自透明背景状态令牌。工具栏向 Windows UI Automation 提供横排或竖排方向。

运行 `pwsh -NoProfile -File verify/toolbar-appearance.ps1` 对照 Chrome 计算样式与 Slint 颜色属性。九套主题、三种外观、三类按钮共 270 个组合，覆盖 540 个静止、悬停、按下及禁用状态。每个状态核对背景、文字和图标的 RGBA 值。追加 `-Replay` 复用 Chrome 数据。测试关闭过渡，不衡量截图像素差或动效中间帧。

运行 `pwsh -NoProfile -File verify/toolbar-pixels.ps1` 对照 Chrome 和 Windows Winit + Skia Software 的实际截图，追加 `-Replay` 复用 Chrome 截图。用 `-Dpi 125` 指定缩放百分比，支持 100（默认）、125、150 和 200。横排 LTR、中号、九套主题和三种外观，每档 225 对截图。按 React 控件边界核对 162 个初始区域和 216 个悬停、按压区域，覆盖 Save、Bold、Left 和 Right。四档共 1512 个区域的 RGB 平均绝对误差均低于 10，按缩放顺序实测最高值为 5.305、9.024、4.726 和 3.764。另对 108 条分隔线逐像素检查中心横截面的 10 个物理像素，最大通道差为 1。默认明细在 `.local/toolbar-pixels/scores.csv`，其他档位目录带百分比后缀，如 `.local/toolbar-pixels-125`。每套主题的 proof 图依次为 React、Slint 和绝对差。该测试关闭动效。

运行 `pwsh -NoProfile -File verify/toolbar-appearance-motion.ps1` 对照三种按钮外观的过渡，追加 `-Replay` 复用 Chrome 数据。九套主题覆盖悬停、按下、松开及移出。React 使用 checkedValues 固定选中值或 defaultCheckedValues 自动切换，Slint 通过 grouped 固定按钮状态或由独立按钮自行切换。每次操作后核对选中状态，再按指定时间读取背景、文字和图标颜色。普通模式逐毫秒采样 0 至 100 ms，减少动效模式采样 1 和 100 ms。受控组 55,620 点，自动切换组 44,496 点。透明度直接比较，RGB 按两端较大的不透明度加权，实测最大通道误差 1 个色阶。该测试使用可控时钟，不测帧率或截图像素。

#### 工具栏实时动效开销

运行 `pwsh -NoProfile -File verify/toolbar-live.ps1`。需要 Python psutil。脚本临时在本地 Skia 软件后端提交前采集时间和 Save 按钮底色，退出时恢复无采样代码的后端源码。Windows 后台独立进程，dev 构建，100% 缩放，680 × 228 工具栏外观页。按正常、减少、减少、正常的顺序串行运行。每轮预热 550 ms 和 8 次输入，再每 80 ms 输入一次，共 48 次悬停、按下、松开或移出事件。等待 300 ms 后观察 1.2 秒空闲期。数据保存在 `.local/toolbar-live/results.json` 及各轮原始记录。

#### ToolbarRadioGroup 与纵排命令

`./gallery.ps1 toolbar-radio` 演示单选组及图标在上、文字在下的命令。RToolbarRadioGroup 接收一组唯一、非空的 value。默认更新组的 value，受控模式下使用 controlled 并在 value-requested 中决定是否回写。示例刻意拒绝 Center，以便观察焦点和选中状态的区别。子项使用 radio-button 角色，组使用 Slint groupbox，仍需验证平台读屏行为。ToolItem.stacked 开启纵排命令，需同时提供 text 和 icon。

`./verify/toolbar-radio.ps1` 对照浅深色、两个方向、三种组尺寸的 12 组页面，逐步核对 8 次按键及 3 次点击。基准页向三枚普通命令分别传 small、medium、large，实际渲染均为 96×52，原生示例统一使用普通命令默认尺寸。验收覆盖受控模式和纵排外观，未覆盖任意自定义图标尺寸和非受控组的独立读屏行为。

### Overflow

`./gallery.ps1 overflow` 使用 Resize 循环收窄与放宽操作条，Swap 交换两个格式命令。base/overflow.slint 中的 ROverflow 按 horizontal 或 vertical 主轴排列。默认 reserved-space 为 10px，等效 React 的 padding。用 extent 显式指定主轴尺寸。省略时横向文字命令按内容测量，图标按钮及纵向行高默认 32px。高 priority 后隐藏，pinned 始终保留，minimum-visible 设置可见数量下限。因此极窄时内容可能超出容器。from-start 反转同优先级的淘汰顺序，rtl 只镜像水平位置。非空 group 需要连续排列，每组可见时显示一条分隔线。

items 必须是可写模型，组件写入 hidden、position、divider、menu-index。通过 laid-out 回调读取布局完成时的结果。开启 observe-reorder 后，ROverflowReorderObserver 会合并行标识、数量、优先级、分组与尺寸变化，并重新计算。菜单命令通过 invoked(id) 返回。内置菜单以 max-menu-height 限制高度，默认 480px。尚未支持任意自定义子控件自动测量和非连续分组，长菜单未虚拟化。has-hidden-items 可为外部隐藏项预留按钮，只有外部项时使用 external-menu 回调。

`./verify/overflow.ps1` 对照真实 React Overflow 和 Slint 窗口，检查 8 组配置中各 12 次长度采样及一次就地交换，并用方向键选择隐藏命令。证据在 .local/overflow。React 作为布局基准，弹层选择单独在 Slint 中测试。

#### 长菜单与文字测量

`./gallery.ps1 overflow-long` 包含 16 个命令，Resize 切换长度，Open and resize 在弹层展开后自动更改长度。内置文字按钮按局部主题的字体、字号、字重、内边距、描边和图标间距计算主轴尺寸。显式 extent 优先。布局逐批执行，读取结果前应等待 busy 结束。

`./verify/overflow-long.ps1` 对照 React 的 300px 与 520px 容器、End 定位、Enter 提交和焦点返回，共 32 个浅深主题区域。另在原生窗口验证 Home、上下循环、滚轮、滚动后点击、Esc 和展开时重新布局。滚轮与 End 对比正文像素，排除仅键盘操作才显示的焦点环。测试仅覆盖水平、从左到右的长菜单。运行 `./verify/overflow-themes.ps1` 使用窗口事件回放九套主题，验证 144 个区域。行高与行间距分别来自菜单尺寸和 spacingVerticalXXS，评分按 React 测得的菜单项实际位置裁切。

### Accordion

运行 `node reference/accordion-spacing.cjs` 对比 React 行内标题与 Slint 标题的左右留白。288 组覆盖九套主题、四档尺寸、两种方向、可选图标及两种展开箭头位置。无图标一侧采用 `spacingHorizontalM`，图标外侧采用 `spacingHorizontalMNudge`，图标与文字之间采用 `spacingHorizontalS`。测试不比较字形。

运行 `./verify/accordion-inline.ps1` 在 Windows 100% 缩放下对比 Web 浅色、Web 深色、Studio、Studio Ocean 的左右两种布局。每组回放 11 次按键和 4 次点击，采集 5 帧，共检查 432 个标题、图标和正文区域。使用 `-Replay` 可复用本地 React 截图和操作序列，基准变化后应重新生成。

使用 `python reference/accordion-dpi.py 125` 在独立桌面上比较指定缩放。可选 100、125、150、175、200，追加 `--replay` 可复用对应缩放的 React 基准。脚本核对物理尺寸并按缩放换算点击坐标和裁剪区域，截图不做缩放。每次只运行一档。

`AccordionEntry.icon-path` 接收 20 × 20 坐标系的单色 SVG 路径数据，优先于 `icon` 图像。路径随前景色绘制，避免分数缩放时图像边界取整引起的偏移。

运行 `node reference/accordion-order.cjs` 对比 React 的 288 次开合请求、事件快照与展开状态。额外的 Slint 测试覆盖 56 行中连续 54 行禁用时的线性与循环导航。展开项统计和焦点查找分别分批执行。刷新期间发出的开合请求按顺序等待统计完成，替换列表会取消原列表的待处理请求与焦点查找。

受控模式下，在 `toggle-requested` 回调中调用一次 `self.accept-toggle();` 即可接受当前请求。省略调用会保留原状态。重复调用或在回调外调用无效。无论宿主是否接受，`open-items-requested` 都提供本次建议的值列表。Slint 回调中使用 `self.enqueue-request(index);` 排队，当前事件发送完成后再处理，避免直接调用 `request` 形成静态循环。宿主异步更新时可自行修改各行的 `open` 并调用 `synchronize()`。

`./gallery.ps1 accordion` 展示四档标题尺寸、两种箭头位置、带图标与禁用标题。base/accordion.slint 的 RAccordion 通过可写 items 模型读写 open。multiple 决定能否多开，collapsible 决定是否允许关闭最后一个已展开项。默认不接管方向键，可配置 linear 或 circular。禁用标题跳过 Tab，禁止关闭的最后一个展开标题仍可聚焦。reduced-motion 可关闭箭头和面板动效。

toggle-requested(index,next) 给出目标项和预期状态，宿主可读取 items 中的 value。controlled 模式默认保留当前状态。宿主原地写入一批 open 后调用 synchronize() 重算打开数量。内置列表渲染文本正文，可单独组合 RAccordionHeader 和 RAccordionPanel 并为自定义内容传入 content-height。自定义交互子项应随 open 关闭键盘入口。

`./verify/accordion.ps1` 对照锁定的 React 包与 Slint 实际窗口。测试覆盖 8 组配置，每组含 11 步键盘和 4 次点击，比较展开集合、回调记录、键盘焦点、标题、图标与面板。当前样例未独立覆盖所有配置的笛卡尔积，动画中间帧与独立上下文 Provider 尚待验证或补齐。

#### 内联标题与受控模式

`./gallery.ps1 accordion-inline` 使用 inline 标题，宽度由文字、图标、箭头和容器限制共同确定。示例宿主接受 General 和 Advanced 的开合请求，刻意拒绝 Files。linear 模式到达首尾时不循环。Slint 1.19 没有直接设置 Text 行高的属性，多行标题与正文按 Fluent 行高分行裁剪。右对齐的自动换行正文补偿换行空格，手工断行或不依赖空格换行的文本可设 hard-breaks。该方案适合短面板，长文会增加排版工作量，尚未验证多语种复杂断行与性能。

`./verify/accordion-inline.ps1` 在浅深色和左右布局中逐步对照 11 次键盘操作与 4 次点击，并测量 5 帧的标题、图标和正文。基准覆盖三行英文标题及两行英文正文、受控接受与拒绝、首尾导航和禁用项。

### Card

`./gallery.ps1 card` 展示四种外观、三档尺寸、横竖布局与选择状态。base/card.slint 提供 RCard、RCardHeader、RCardPreview 和 RCardFooter。preview-size 指定贴边预览在主轴上的尺寸，默认有图时为 96px。RCard 为子内容留出内边距与预览空间，调用方按 gap 排列标题、正文和页脚。RCardHeader 的 action-width 给自定义操作留出位置。

selectable 开启选择，controlled 由宿主回写 selected，interactive 另发 activate。锁定 React 版本的隐藏复选框在空格释放时通过 click 和 change 各通知一次，RCard 因此发出两次同值 selection-change，但只更新一次 selected。需单次执行的业务逻辑应监听 selected 变化。RCardFooter 的 selectable 与父卡片同步时，Enter 不执行内部命令，鼠标点击可独立触发 invoke。

`./verify/card.ps1` 在两种主题与两个方向中各测试 12 张卡片。逐步检查键盘、鼠标、禁用和嵌套按钮的回调与选中集合，对照初始、焦点、选择、悬停、按压与点击后六帧。该样例未覆盖所有外观与方向、尺寸的笛卡尔积。完整 focusMode 分组导航和屏幕阅读器仍待验证。

#### 浮动操作与自动高度

`./gallery.ps1 card-action` 展示 RCardStack。它按子项的首选高度、预览高度、间距和内边距计算卡片高度，支持条件插入内容，适合纵向排列。子项应给出可计算的首选高度，避免反向依赖卡片总高度。水平预览与复杂嵌套布局尚未单独验收。

设置 floating-icon、floating-label、floating-size，监听 floating-action。示例沿用 React 中阻止冒泡的独立图标按钮，激活只记录操作，不会删除卡片。可选卡片启用浮动按钮后，Tab 进入按钮，空格激活，Enter 被锁定版本的卡片拦截。示例宿主接受第一和第三张卡片的选择请求，拒绝第二张。选中第一张后自动插入正文，高度从 136px 增至 164px。

`./verify/card-action.ps1` 对照四种主题及方向组合的焦点、回调、选中集合和三张卡片实际高度。六帧分别测量卡片、预览、标题、按钮和页脚。当前浮动操作支持图标按钮，尚未覆盖任意浮动插槽和与正文重叠时的事件路由。

### SpinButton

`./gallery.ps1 spin` 展示四种外观、中小尺寸、上下限、只读、无效和禁用状态。base/spin.slint 的 RSpinButton 按 step 处理方向键，独立的 step-page 默认 1，设置上下限后 Home、End 可跳到边界。未指定边界时使用 ±10³⁰ 作为浮点哨兵。省略 precision 时按 step 推算 0 至 6 位小数（内部以 -1000 表示自动）。显式 precision 限定在 -6 至 6，-1 舍入到十位，-2 舍入到百位。步进先限幅，再与当前值比较，最后舍入，因此显示文字不变也可能触发 value-requested。首次编辑时记录未格式化的原始数值文本（空值记作 `null`），提交时与该文本比较。数值为 5、显示为 `5 px` 时，重新输入 `5` 不触发 display-requested。Enter、失焦和 Escape 清除编辑快照。运行 `node reference/spin-precision.cjs` 可在后台对照 React 与 Slint 的显示文本和按单精度比较的回调序列。按住箭头首次等待 300ms，逐渐缩短到 80ms。箭头步进限制在上下界内，手工录入允许超出范围，符合锁定版本的非受控模式。

value-requested 用于逐次步进通知，display-requested 用于 Enter 或失焦提交原始文本。controlled 模式由宿主回写数值或格式化 display-value。连续按住时通过 value-requested 发出步进请求，调用方自行管理编辑事务。Escape 放弃编辑。极值精度和读屏仍待专门验收。

`./verify/spin.ps1` 在四组主题及方向配置下分别对照 32 个控件、6 帧和每组 27 次按键或点击，输出 .local/spin。

#### 空值、单位与受控数值

`./gallery.ps1 spin-value` 使用 empty 区分空值和数值 0。空值可通过 display-value 显示 Auto 等文本。首次步进以 minimum 为起点，未指定下限时从 0 开始，再按步长计算并限制到范围。受控模式下宿主在 value-requested 或 display-requested 中更新 value 和 empty，未回写即保持原值。原始输入由 display-requested 传出，非受控模式下识别 3px、2e1ms 等十进制前缀，纯非数字输入恢复原值。带后缀的前缀扫描最多 64 个字符，支持前导空格或制表符，不承诺覆盖 JavaScript 的所有空白字符、无限值或任意长度输入。

`./verify/spin-value.ps1` 逐步比较 Chrome 与 Slint 的 8 个输入框文本及完整事件序列。浅深色和左右布局各 28 次按键，初始与最终帧分别检查文字、局部字形和按钮。右到左显示使用方向标记，标记只用于失焦后的渲染，不写入编辑内容。混合方向输入时的光标、选区及异步受控回写仍需验证。

### Fluent v9 色板

运行 `./gallery.ps1 swatch`，用 `pwsh -NoProfile -File verify/swatch.ps1` 串行比较 Chrome 和 Slint 的 16 组状态。每组包含方形、圆角、圆形三行，覆盖 20、24、28、32 px 四种规格及浅深主题、LTR 和 RTL。每次按键核对焦点、事件序列和选中值，鼠标点击核对事件和选中值。截图覆盖初始、键盘和点击结束帧。结果在 `.local/swatch`。

`base/swatch.slint` 的 RSwatchPicker 接收 SwatchItem 列表，scale 从 0 到 3，shape 从 0 到 2。compact 把间隔从 4 px 缩到 2 px。设置 picture 切换为图片，empty 保留空位，disabled 跳过键盘导航。受控模式由调用方在 selection-change 中更新 selected-value，重复选择也会上报。三个示例共用同一选中值。

已提供 RSwatchPickerProvider，默认采用方向键模式。强制颜色通过下述 Chrome 模拟对照。禁用阴影用半透明图层近似，虚线按四档尺寸生成。独立色块的键盘焦点由容器管理。当前色板验证覆盖 100% 缩放。

#### 单行色板焦点

方向键模式下，首次 Tab 进入首个可用项，首次 Shift+Tab 进入最后一个可用项。离开后再次进入会恢复上次焦点。全部禁用时跳过整组。已实例化的行会在色块重新启用时通知容器，独立组合 RSwatchPickerRow 时应将 `available` 回调连接到 Provider 的 `item-available()`。按需创建的行在初始化时也会检查可用性。

运行 `pwsh -NoProfile -File verify/swatch-entry.ps1`。Chrome 与无窗口 Slint 分别在色板前后放置焦点目标，验证方向键和逐项 Tab 两种模式、正反向进入、左右布局、无禁用项、首项禁用、两端禁用及全部禁用。32 组共 856 步逐步核对焦点、选中值和回调。空格按下时不选择，释放时触发一次。焦点离开后取消原按压，在新项收到重复按键时重新开始。单独按 Escape 保留按压，按 Enter 则立即选择并取消待释放的空格，避免重复触发。Enter 重复按键逐次触发。另测模型增删、受控值与同长度原位更新，包含 36 项全部禁用后启用第 29 项。追加 `-Replay` 复用 Chrome 数据。该脚本不做截图评分。

#### 逐项 Tab 色板

在 RSwatchPicker 设置 `focus-mode: SwatchFocusMode.tab;`。Tab 与 Shift+Tab 按模型顺序移动并跳过禁用项，方向键和 End 不移动焦点。空色块允许聚焦，不能选择。Enter 按下或空格释放时选择有效色块。默认 `SwatchFocusMode.arrow` 保留容器导航。自定义 Provider 组合使用 RSwatchPickerRow 时需连接 focus-mode、tab-focus、tab-select、pointer-focus 和 blur-sequence，参考 base/swatch.slint 末尾。直接放置的独立色块仍由宿主管理焦点。

运行 `pwsh -NoProfile -File verify/swatch-tab.ps1` 后台对照真实 React 网格，追加 `-Replay` 复用基准。Web 浅深主题、LTR 和 RTL、四档尺寸共 16 组，288 步、3216 个区域通过，含空色块外沿，最大 MAE 5.8947 以下。输出在 `.local/text-lcd/swatch-tab`。本项使用 Windows 100% 缩放、圆角和四列布局。已有网格基准可用 `node reference/swatch-grid-input.cjs 0 --keys-only` 无窗口复测默认方向键，编号 0 至 15 每组 30 步。

运行 `pwsh -NoProfile -File verify/swatch-tab.ps1 -Pointer` 比较逐项 Tab 模式的鼠标与键盘操作。按下可用色块立即转移焦点，移出松开取消选择并保留焦点，随后 Tab 从该位置继续。空色块可获得焦点，禁用色块清除组内焦点。点击已选项再次触发选择。用 `focused` 查询焦点是否在组内，`show-focus` 仅表示键盘轮廓是否可见。16 组、368 步、4080 个区域通过，包含悬停、按下、拖出、重复点击和图像色块，最高 MAE 为 5.8946。输出在 `.local/text-lcd/swatch-pointer`。后台回放通过 Slint 窗口事件注入指针操作。

#### 色板强制颜色

`SwatchSystemColors` 可通过 `RSwatchPicker.system-colors` 传入，默认关闭。颜色和图像保留原色，悬停与按压采用 `colorBrandStroke2Hover` 和 `colorBrandStroke2Pressed`。禁用图标、图片透明边缘、空色块虚线和焦点轮廓分别取系统的 GrayText、ButtonFace、CanvasText 和 Highlight。手动组合 Provider 时将该属性传给行和独立色块。

Windows 宿主可按需引入 `host/system_colors.rs`。启动及收到 `WM_SETTINGCHANGE`、`WM_SYSCOLORCHANGE` 时调用 `system_colors()`。成功后把 `active` 与同名 RGB 字段传给色板，使用 `slint::Color::from_rgb` 转换各通道。开启时把窗口底色设置为 `canvas`，关闭时恢复主题背景。读取失败时保留上一次有效结果。接口只读，不安装消息钩子。

运行 `pwsh -NoProfile -File verify/swatch-tab.ps1 -Forced` 在 Chrome 模拟强制颜色，Slint 使用对应的测试配色。浅深配色、双向布局、四档尺寸共 368 步、4080 个区域通过，最高 MAE 7.0642。截图与评分在 `.local/text-lcd/swatch-forced`。仅覆盖 100% 缩放下的圆角网格，未切换真实 Windows 高对比度开关。

#### 网格色板

运行 `./gallery.ps1 swatch-grid`。设置 RSwatchPicker 的 columns 为正整数即可按列数分行，默认 0 保留单行模式。RSwatchPickerRow 通过 start 和 count 从共享模型取出一行，末行可缺项。方向键左右循环并跳过禁用项，垂直方向在首末行停止。空位可以获得焦点，按空格和回车均不提交。Home 和 End 采用锁定版本 Tabster 的屏幕横坐标判断，RTL 下可能保持原位。

`pwsh -NoProfile -File verify/swatch-grid.ps1` 用真实 React grid 的焦点、选中值和事件作为预期。样例每行四列，第二行第三项禁用。第三列从第一行向下跳到第三行，再向上到第二行第四项。该结果只验证了当前等宽布局，任意不规则行、连续多行禁用和原生辅助技术网格语义尚未验证。图像与逐区域结果写入 `.local/swatch-grid`。

### Fluent v9 颜色通道

运行 `./gallery.ps1 channels` 预览同步的色相、饱和度、明度、不透明度与透明度。用 `pwsh -NoProfile -File verify/channels.ps1` 在Chrome 和 Slint Skia Software 串行重放。比较 16 种浅深主题、方向、横纵布局和形状组合，逐步核对 HSVA 与回调次数，初始、键盘、点击和拖动结束时分别计算轨道及圆钮的像素误差。结果位于 `.local/channels`。

`base/channels.slint` 导出 Hsva、ColorChannel、RColorSlider 和预设 alpha 通道的 RAlphaSlider。h 取 0 到 360 度，其余分量为 0 到 1。保留独立色相可避免灰色切换时丢失原色相。受控模式设置 controlled 并在 color-change 中更新共享 model。transparency 对 alpha 通道执行反向换算。指针行程参照 Chrome 默认 range 内部滑块的 16 px 宽度，圆钮外径通常为 22 px，键盘聚焦后为 24 px。

运行 `pwsh -NoProfile -File verify/channel-steps.ps1` 无窗口核对键盘步长，追加 `-Replay` 复用 Chrome 数据。覆盖步长 1、2.5、7、40，横竖方向及双向布局。五个通道共 1364 个状态通过，包含饱和度、明度、不透明度和透明度逐个整数百分比扫描。逐步对照 range 输入值、HSVA 模型和回调次数。

`value` 表示原始通道值，`range-value` 表示浏览器按步长对齐后的输入值。色相、饱和度和明度以零为起点，不透明度和透明度以当前值为起点。End 落在范围内最后一个有效步长。React 有时因百分比浮点回写而对同一值分别发出 input 和 change 回调。键盘和指针路径对可精确表示的常见二进制分数复现这一行为，不保证任意小数步长、极小数值或宿主拒绝回写时的回调次数相同。

运行 `pwsh -NoProfile -File verify/channel-steps.ps1 -Pointer`，追加 `-Replay` 复用 `.local/channel-steps/pointer.json`。五个独立滑块共享受控 HSVA 模型，覆盖四种步长与横竖、左右布局。每项 21 步，含点击、拖过两端、原位重复点击、拖出再返回及松开。逐步核对输入值、模型、焦点及回调计数，16 组 1680 步通过。鼠标释放时仅在终值与按下前不同且触发浮点回写差异时追加 change 回调。

运行 `pwsh -NoProfile -File verify/channel-steps.ps1 -Touch`，追加 `-Replay` 复用 `.local/channel-steps/touch.json`。Chrome 使用 CDP 单指事件，无窗口 Rust 程序按 Slint 1.19.1 的 InternalEvent::Touch 回放。16 组共 1680 步，逐帧核对 HSVA、回调次数与焦点，含 160 次取消。轻触不主动取得键盘焦点，取消保留当前颜色，下一次正常结束沿用上次提交值判断 change。未测试实体触摸屏、多指或窗口外的系统中断。

### ColorArea 指针、触摸与键盘

运行 `pwsh -NoProfile -File verify/area-contact.ps1`，追加 `-Replay` 可复用本地 Chrome 采样。无头 Chrome 与不显示窗口的 Slint 分别执行 LTR、RTL 下的鼠标左键、右键、中键及单指触摸，共 2,570 步。另有 50 步键盘验证，逐步检查方向键切轴后 Tab 与 Shift+Tab 的焦点顺序、Home/End 和 PageUp/PageDown 的目标轴及边界回调。默认尺寸覆盖全部输入类型，左键另测 200×200 容器中的 300×300 最小区域及 RTL 溢出、301×319 奇数尺寸、400×400 全部半百分点舍入边界和 300×300 直角命中。按 React v9 的物理坐标处理越界拖动，逐步比较 HSVA、累计回调次数与选择区焦点。覆盖松开和触摸取消，不验证系统右键菜单或多指手势。

Slint 1.19.1 会把单指取消转换为普通松开。需要区分取消和松开的 Winit 宿主应启用 `slint/unstable-winit-030`，从顶层 Slint 文件导出 `RChannelTouch`，在现有窗口事件过滤器中调用 `host/channel_touch.rs` 的 `observe`，回调调用 `ui.global::<RChannelTouch>().invoke_cancel()`，随后继续传播事件。示例见 `verify/text-lcd/channel-touch.rs`。无此通知时，取消可能触发一次额外的松开回调。验证程序直接注入事件，单独传入相应触摸阶段，未通过真实操作系统消息链路。`i-slint-core` 和 `serde_json` 仅在验证程序启用 `channel-touch` 时直接引入。

图片对照使用 100% 缩放及默认步长。不同 DPI 和强制颜色尚未验收。React 透明轨道样式引用外部透明底纹，截图未显示棋盘格，Slint 当前使用主题背景。此页验证通道联动，ColorPicker 与 ColorArea 在下节单独验证。

### Fluent v9 二维颜色选择器

运行 `./gallery.ps1 color-area` 查看色域、色相和不透明度的联动。原生组件在 `base/color-area.slint`，可独立使用 RColorArea，也可以使用组合 RColorPicker。show-hue 和 show-alpha 控制滑轨可见性，transparency 切换透明度，四个 label 属性由宿主提供本地化文案，area-height 默认 300 px。受控模式下，调用方在 color-change 中更新 model。色域和滑轨共用 Hsva，不通过 RGB 往返转换。

指针坐标按选色区外框计算，四舍五入到百分之一并限制到有效范围。锁定的 React 版本在 RTL 下镜像渐变和圆钮，指针处理仍按距左边缘的位置计算。方向键每次移动一个百分点，达到边界仍上报。Home 和 End 作用于当前获得焦点的轴，重复到达同一边界时不会重复上报。切换方向键只改变下次 Tab 进入的轴。

运行 `pwsh -NoProfile -File verify/color-area.ps1`。8 组主题、方向和形状组合逐步核对 HSVA 及回调次数，包括重复边界键、Tab 切换、滑轨点击、拖出边界与重新进入。每组在 5 个时点对比色域、边角、两条滑轨及各自圆钮。结果存放于 `.local/color-area`。当前组合使用固定顺序，未覆盖 React 的任意子组件插槽。尚未验证屏幕阅读器、触摸取消及多 DPI。

### Fluent v9 标签与标签列表

运行 `./gallery.ps1 tabs`，四组列表共用受控选中值。覆盖表中的 Tab 与 TabList 对应 `base/tabs.slint` 的 RTab 和 RTabList。

TabItem 的 value 用于选中与回调，label 用于文字和辅助标签，icon 与 selected-icon 用于常规图标和选中图标。disabled 可单项禁用。列表的 scale 取 0、1、2，appearance 可选 transparent、subtle、subtle-circular、filled-circular。vertical 切换方向，rtl 控制排列及指示条位置，reserve 默认按半粗体预留文字空间。controlled 模式由宿主在 tab-select 中更新 selected-value。select-on-focus 启用聚焦即选中，重复激活仍可上报。Tab 进入时优先聚焦选中项，方向键循环跳过禁用项，Home 与 End 跳至首尾。

运行 `pwsh -NoProfile -File verify/tabs.ps1`。24 组样例覆盖浅深主题、LTR 与 RTL、横纵方向和三种尺寸。小号样例启用聚焦即选中。每组核对 13 次按键后的焦点名称、选中值与事件序列，5 次点击后核对选中值与事件序列。初始、键盘和点击结束截图按 React 标签边界计算误差，结果在 `.local/tabs`。当前验证使用 100% 缩放及英文文本。文字标签的完整键盘焦点外框、悬停按下截图及多 DPI 仍待补齐。

#### 纯图标和滑动指示条

使用 `./gallery.ps1 tab-icons`。TabItem 的 label 留空，accessible-name 提供可访问名称，icon 与 selected-icon 使用实际 SVG。图标按固有宽度居中，大号占位 24 px，20 px 图标保留原尺寸。普通标签的指示条按前后标签位置和尺寸变化，使用 Fluent.duration-slow 及 Fluent.curve-decelerate-max。宿主可设置 reduced-motion 跳过动画。圆形外观使用背景与描边标记选择状态。

`pwsh -NoProfile -File verify/tab-icons.ps1` 覆盖 24 组，分别截图初始、悬停、按下及切换后状态中的目标区域。取消按下通过焦点与选择事件核对。React 读取选中项伪元素的时长和曲线，Slint 在切换前、中、后采样指示条中心，结果在 `.local/tab-icons/motion.csv`。采样时刻受窗口捕获延迟影响，不作为逐帧曲线或耗时测量。测试会临时移动鼠标，请避免同时操作。

### Fluent v9 侧栏导航

运行 `./gallery.ps1 nav`。在 `base/nav.slint` 中，RNav 通过 NavEntry 模型组合 RNavSectionHeader、RNavDivider、RNavItem 和 RNavCategory。每个分类包含 RNavCategoryItem 和 RNavSubItemGroup，后者用 RNavSubItem 显示子项。NavLink 的 value 必须在列表内唯一，label 传本地化文字，icon 与 selected-icon 分别提供普通和选中图标。没有选中图标时沿用普通图标和文字色。

small 将行高从 40 px 改为 28 px。展开组按打开顺序保存在 open-categories 字符串列表。非受控模式需要可写列表。选中子项后收起分组，选中标记移至父项，重新展开后恢复子项的半粗体。受控模式开启 controlled 后，由宿主在 item-select(value, category) 中更新 selected-value 和 selected-category，在 category-toggle(category, open) 中更新展开状态。Tab 遍历可见按钮，Enter 和空格激活。宿主处理实际路由。

运行 `pwsh -NoProfile -File verify/nav.ps1`。16 组样例覆盖浅深主题、LTR 和 RTL、两种密度及单组和多组展开。通过窗口标题核对焦点、当前可见选择、展开集合和事件序列。按 React 元素边界比较标题、按钮、图标、分隔线和选中指示条。结果在 `.local/nav`。当前仅验证 100% 缩放下的按钮式单层分组，该套截图不验证受控宿主、链接语义、长文换行、辅助技术和多 DPI。

运行 `pwsh -NoProfile -File verify/nav-motion.ps1`。Chrome 暂停 Tools 分组的 Web Animations，按 1 毫秒步长采集高度、透明度和箭头角度。Slint 在未显示的窗口实例中使用动画时钟采样，对照两种密度、双向的展开与收起。在同一个 ±3 毫秒窗口内，要求同一参考帧的高度误差小于 0.5 逻辑像素、透明度误差小于 0.007、角度误差小于 1 度。分组用 200 毫秒，收起结束后卸载。箭头用 150 毫秒，展开与收起分别使用不同曲线。另查减少动效时的即时端点。测试读取导航总高度和同状态下单独挂载的子组件属性，未比较动画中间帧像素、快速反向和屏幕阅读器语音。

使用 `pwsh -NoProfile -File verify/nav-dispatch.ps1` 可在不移动系统指针的情况下验证同一批场景。脚本向 Slint 窗口直接分发按键和指针事件，逐步核对真实窗口标题并抓取客户区画面，输出在 .local/nav/dispatch-scores.csv 和 dispatch-proof.png。加 `-Replay` 时复用此前生成的 React 数据。此路径不验证系统级鼠标路由和捕获。

Windows 无障碍对照使用 `pwsh -NoProfile -File verify/nav-uia.ps1`，依赖播报章节中的 comtypes。脚本在锁定版 React 中采集按钮顺序、aria-current、aria-expanded 和事件记录，再通过 UI Automation Invoke 操作同一组原生按钮。LTR、RTL 各测单组和多组展开，44 个状态共核对 280 次按钮名称和说明。输出在 `.local/nav-uia`。当前不包含分拆按钮、抽屉和语音朗读。

RNavProvider 的 navigation-label 用于标识容器。分类和普通项均保留原生按钮调用。受 Slint 1.19.1 的 Winit 后端限制，Windows ExpandCollapse 的 Collapse 没有转发给 Slint，声明为可展开节点还会失去 Invoke。当前分类通过 Invoke 切换两个方向，并在 FullDescription 报告展开、折叠和当前页状态。此实现不提供 UIA ExpandCollapse 接口。RNavItem 的 current-description、expanded-description、collapsed-description 可覆盖可翻译的默认文字。

#### 应用入口与菜单按钮

运行 `./gallery.ps1 nav-app`。在 `base/nav-app.slint` 中，RAppItem 通过 activate 通知宿主切换应用，RAppItemStatic 显示没有 Tab 停靠点的静态标题。两者共用图标间距、RTL 布局和 16 px 半粗体文字。示例在容器起始侧外扩 6 px，对应 React 的负外边距。RHamburger 继承 RFluentButton，默认使用 Navigation20Filled，宿主提供本地化 aria-label，并在 activate 中切换抽屉。菜单按钮保留三档宽度，图标保持 20 px，键盘焦点线为 1 px。

运行 `pwsh -NoProfile -File verify/nav-app.ps1`。8 组浅深、方向和密度组合逐次检查 Tab、Enter、Space 与点击回调，分别截图初始、各入口键盘焦点、悬停、按压状态。分区得分与拼图在 `.local/nav-app`。使用 100% 缩放和按钮行为，未覆盖 href 链接、长文字换行与实际抽屉开合。

### 内联导航抽屉

运行 `./gallery.ps1 nav-drawer`。菜单按钮关闭抽屉后，可用窗口边缘的按钮重新打开，选择保存在外层模型。正文支持上下键在普通导航项之间循环，跳过标题和分隔线，按 Enter 激活。普通 RNav 仍默认用 Tab 遍历。

`base/inline-drawer.slint` 提供 RInlineDrawer，设置 available 为容器可用宽度，open 由宿主控制，at-end 与 rtl 一起决定左右位置。可通过 custom-width 调整宽度，separator 显示内侧分隔线。滑入与滑出使用不同的主题缓动曲线，reduced-motion 可跳过动效。宿主按需预留布局空间。

`base/nav-drawer.slint` 提供 RNavDrawer、RNavDrawerHeader、RNavDrawerBody 和 RNavDrawerFooter。导航抽屉默认宽 260 px，显式使用 small 规格时同时设置 custom-width 为 0px，得到 320 px。small 布尔属性单独控制行密度。通过 entries、selected-value、selected-category 绑定导航数据，item-select 通知路由，open-change 通知关闭。示例的页眉包含关闭按钮，正文有静态应用标题及可滚动列表，页脚固定一项。

`pwsh -NoProfile -File verify/nav-drawer.ps1` 串行对比 16 组样例，每组覆盖打开、点击、上下键循环、确认、关闭、重开和页脚选择。按整窗、抽屉、边缘、按钮、文字、选中指示和图标分别计算误差。结果见 `.local/nav-drawer`。当前验证使用 100% 缩放，默认宽度与普通密度配对，320 px 与紧凑密度配对。该组未覆盖浮层、底部位置、分组内方向键、关闭时卸载及中间动画帧。

`RNavProvider`、`RNav`、`RNavDrawerBody` 和 `RNavDrawer` 支持分别控制分组展开、选中值和选中项所属分组。启用 `controlled-open-categories`、`controlled-selected-value` 或 `controlled-selected-category` 时，组件仍发送 `category-toggle` 和 `item-select` 请求，由调用方更新对应字段。统一用 `open-categories` 保存有序分组值。默认允许同时展开多组。运行中修改 `multiple` 保留已有顺序和展开状态。单组模式下再次点击列表首项会全部收起，点击其他分组则只保留该组。调用 `toggle(i)` 传入条目下标。多组模式下同时展开 32 组及以上时，按点击顺序保存分组值和当时的模式，在查找索引完整后执行，回调可能延后。可通过 `updating` 观察索引或队列是否仍在处理。运行 `pwsh -NoProfile -File verify/nav-control.ps1`，按 Chrome 点击坐标回放 20 种组合，逐步核对 164 个状态及回调记录，涵盖正反展开顺序、模式切换、子项、普通项和页脚。另以 25 组检查有序删除和外部模型行替换，以 31、32、33、65 和 129 组检查连续切换、模型反转、回调次序及最终展开顺序。大列表用独立状态模型核对。

运行 `node reference/nav-latency.cjs` 测量分组切换耗时。Windows、Slint Node 解释器、Winit 和 Skia Software、100% 缩放。窗口未显示，关闭动效，每组一个子项。向 RNav 注入指针按下和释放，单次操作交替收起和展开，连续操作在同一轮发出八次点击，交叉操作依次点击前四行两轮。每种情况预热两轮，统计八轮。每轮校验回调顺序、分组状态与最终高度。

长列表焦点跟随另运行 `pwsh -NoProfile -File verify/nav-scroll.ps1`。Chrome 无头采样，Slint 在未显示的窗口实例中回放，均无需激活桌面窗口。追加 `-Replay` 可复用本地 Chrome 数据。普通行、带固定按钮的双操作行和默认展开的分组（标题及 11 个子项）各覆盖四组配置。逐步对照 Tab、上下键、Home 和 End 后的焦点行、固定按钮焦点及滚动偏移，共 336 步，偏移容差为 1 个逻辑像素。分组标题与首个子项之间保留抽屉行间距，组内子项连续排列。未测展开动画期间连续按键。

### 通用抽屉与浮层

运行 `./gallery.ps1 drawer`。示例用 RDrawer 组合 RDrawerHeader、RDrawerHeaderNavigation、RDrawerHeaderTitle、RDrawerBody 和 RDrawerFooter。将内容放到 RDrawer 内部，使用 body-width 获取扣除内边距的可用宽度，body-height 指定滚动内容高度。设置 open 控制显示，back、close、dismiss、accept-action、cancel-action 由宿主处理。标签文字由调用方提供。返回按钮和次要按钮的文案为空时隐藏对应按钮。

默认是浮层，亦可直接导入 ROverlayDrawer。遮罩使用 colorBackgroundOverlay，面板使用 shadow64。浮层开启后优先聚焦返回按钮，无返回按钮时聚焦关闭按钮。Escape 和点击遮罩均请求 dismiss。设置 overlay 为 false 使用内联模式，宿主负责主内容让位。at-end、rtl 决定两侧方向，bottom 开启底部布局。RInlineDrawer 单独使用时传入 available 和 available-height。reduced-motion 关闭滑入与淡入动画。

`pwsh -NoProfile -File verify/drawer.ps1` 在 540 × 440、100% 缩放下比较浅深、LTR 与 RTL、起始侧、结束侧、底部以及浮层、内联共 24 组。重放返回、关闭、重新打开、Escape、外部点击与保存，核对事件并比较稳态画面。脚本只给测试窗口发送鼠标消息，不移动桌面指针。图像、原始事件与分区结果在 `.local/drawer`。当前只验证 small 尺寸。复杂嵌套弹层、屏幕阅读器语义、任意头尾插槽和长文本布局仍需验证或补齐。正文示例为单行文字。

#### 浮层抽屉键盘焦点

`RDrawer` 和 `ROverlayDrawer` 的 `modal-type` 支持 `DrawerModalType.modal`、`alert`、`non-modal`。默认模态支持遮罩点击关闭，警告模式保留遮罩并忽略遮罩关闭操作。非模态覆盖式抽屉仍在打开时接收焦点，无遮罩，也不强制循环 Tab。设置 `overlay: false` 时保留外部焦点。覆盖式抽屉的无障碍名称默认来自标题，也可用 `surface-label` 指定。内嵌导航使用 `RNavDrawer.navigation-label`。

按播报章节准备 comtypes，运行 `pwsh -NoProfile -File verify/drawer-uia.ps1`，追加 `-Replay` 复用 Chrome 基准。Windows 后台原生窗口覆盖五种配置和两个方向，共 62 步。核对名称、角色、模态状态与组件焦点，包含 Escape、重开及抽屉外点击。组件焦点从示例窗口标题读取，不代表系统前台焦点。使用仓库 Winit 补丁映射 dialog、alertdialog 和 navigation。Chrome 的普通内嵌容器为 generic，AccessKit 会过滤 GenericContainer，故使用具名 UIA Group。两侧原始值保存在 `.local/drawer-uia/native.json`。

运行 `./gallery.ps1 drawer-focus`。从 Open 按钮开始，Tab 和 Shift+Tab 在抽屉内循环。初始焦点为返回按钮，无返回按钮时为关闭按钮。有页脚时末项优先使用次操作，否则使用主操作。无页脚且正文有可聚焦控件时，宿主应设置 body-has-focusable、绑定 body-last-focused，并在 focus-body-last 回调中聚焦正文末项。正文中间控件继续使用 Slint 自身的焦点顺序。

关闭时 RDrawer 触发 restore-focus，宿主在该回调中调用触发按钮的 restore-focus(true)。React 参考页用 useRestoreFocusSource 和 useRestoreFocusTarget 显式配对。未配对的普通 React 抽屉关闭后未观察到自动返回按钮的行为。

运行 `pwsh -NoProfile -File verify/grid-traversal.ps1` 对照 DataGrid 的 row_unstable 和 none 焦点模式，覆盖单选、多选、无选择列、可排序和静态表头、浅色 LTR 与深色 RTL。Tab 从最后一个选择单元格移到 Next 按钮，Shift+Tab 和 Key.Backtab 反向返回表格并逐项移回表头。排序后直接点击 Next 再反向进入时，焦点从表格最后一项开始，不受先前聚焦的表头影响。Slint 解释版和 Rust 编译版各对照 928 个 React 状态，逐步检查焦点行列、排序和选择状态。追加 `-Replay` 复用 Chrome 基准。

运行 `pwsh -NoProfile -File verify/drawer-focus.ps1`，默认在未显示的 Slint 窗口中关闭动效并回放。追加 `-Viewer` 使用原版查看器，可能激活窗口。覆盖 LTR、RTL、完整与精简页眉、带与不带页脚的 8 组组合。默认路径分别用 Shift+Tab 和 Key.Backtab 回放 130 步，共 260 次比较。逐键比较实际焦点与事件字符串，关闭后检查能否再次进入抽屉及移动到外部按钮。结果保存在 `.local/drawer-focus/focus.csv`。尚未验证触发器在关闭前被删除的场景。

运行 `./gallery.ps1 drawer-nested` 查看两层抽屉。将内外两层放在同一个窗口的同级节点上，内层放在后面，让内层遮罩覆盖外层。通过内层的 `restore-focus` 将键盘关闭后的焦点还给外层触发按钮。遮罩关闭时由 `backdrop-closed` 调用外层的 `resume-after-backdrop()`，让外层接收下一次 Tab 或 Shift+Tab 并定位到末项。警告模式点击遮罩保持打开。

运行 `pwsh -NoProfile -File verify/drawer-nested.ps1`，加 `-Replay` 可复用 Chrome 基准。对照两个方向、普通或警告内层、有无页脚，共 8 组 148 步。每步检查打开层数、焦点和累计回调，覆盖循环遍历、正文操作、Escape、关闭按钮、遮罩和重复进入。该组使用减少动效设置。尚未验证跨窗口嵌套。

运行 `pwsh -NoProfile -File verify/drawer-hit.ps1` 对照动画期间的命中与焦点，追加 `-Replay` 可复用基准。Chrome 仅暂停内层面板与遮罩的动画，Slint 分别设置入场和退出时间。在 250ms 动画的 65ms、180ms 采样，核对面板横坐标（偏差小于 1 个逻辑像素）、点击前焦点和点击后回调。普通与警告模式、LTR 与 RTL 共 32 次点击，另检查退出完成后的 16 次重开和 4 次 Slint 实时时钟退出。

开启动效时，覆盖式抽屉在退出结束后才发送 `restore-focus` 或 `backdrop-closed`，中途重开会取消待处理的焦点恢复。关闭动效时立即恢复。退出中仍可点击内层可见按钮，遮罩继续挡住外层。普通模式下再次点击退出中的遮罩仍可请求关闭，宿主处理重复请求时应检查当前状态。

正文控件可以动态移除或禁用时，将 `body-focus-key` 绑定到当前焦点项的稳定标识，没有正文焦点时传空字符串。`body-target-unavailable(key)` 根据宿主模型判断原目标是否已移除或不可聚焦。焦点目标消失且没有转移到抽屉其他操作时，覆盖式抽屉请求 `restore-focus`，保持打开。普通 Tab 移动及未聚焦项的增删不触发恢复。

运行 `pwsh -NoProfile -File verify/drawer-dynamic.ps1`，可加 `-Replay` 复用 Chrome 记录。32 组 564 步，覆盖模态、非模态、左右方向、两种页眉、有无页脚和正文末项插入、移除与禁用。逐步核对焦点、开合及累计回调。非模态末项向外 Tab 时，测试宿主提供一个代表浏览器文档边界的焦点目标，验证 Shift+Tab 返回末项。标准控件不添加占位焦点，原生宿主决定抽屉外的 Tab 顺序。

### Fluent v9 对话框

运行 `./gallery.ps1 dialog-v9`。覆盖表中的 Dialog 改为 `base/dialog-v9.slint` 的 RFluentDialog，组合 RDialogSurface、RDialogBody、RDialogTitle、RDialogContent 和 RDialogActions。RDialogTrigger 在激活时通过 request 通知宿主。open 由宿主管理，chosen 表示主操作或次操作，request-close 区分 triggerClick、escapeKeyDown、backdropClick。宿主决定是否关闭及还原焦点，示例在按 Escape 关闭时恢复键盘焦点框。

DialogMode.modal 支持点击遮罩关闭，alert 忽略遮罩点击，non-modal 不绘制遮罩并在标题末端显示关闭按钮。模态和警告模式在两个操作按钮之间循环 Tab 焦点。start 将操作区放在阅读方向起点。RTL 对英文标题及正文应用方向标记，传入字符串保持不变。

运行 `pwsh -NoProfile -File verify/dialog-v9.ps1`。在 760 × 420、100% 缩放下组合浅深、方向、三种模式和操作区位置。逐步核对焦点、开关和事件，分区对比打开、键盘聚焦、Escape 后、点击外部及保存后五帧。结果在 `.local/dialog-v9`。为短标题和纯文本内容。尚未完成任意子控件插槽、嵌套对话框、动画及完整辅助技术语义。

### 对话框响应式布局与滚动

用 `./gallery.ps1 dialog-fit` 打开示例。窗口宽度不超过 480 逻辑像素时按钮纵向排列。高度低于 360 时整个对话框滚动，操作按钮获得焦点时滚到末尾，Home 和 End 可切换首尾。更高的窗口固定标题和操作区，仅正文可滚动。

运行 `pwsh -NoProfile -File verify/dialog-fit.ps1`，比较浅深主题、双向布局、480/481 和 359/360 边界及长短正文。100% 缩放下共 32 组、64 帧，逐帧核对表面滚动偏移，352 个可见区域各自要求 RGB 平均绝对误差小于 10。对照图左侧 React、右侧 Slint，结果在 `.local/dialog-fit`。本套按键测试焦点在操作按钮上，未模拟正文滚轮。RTL 尾随空格补偿仅覆盖单段英文软换行，混排和多段文字需另测。

### Spinner 多行标签

运行 `./verify/spinner-wrap.ps1`，在 100% 缩放下核验四种文案、浅深主题、两种方向和八种尺寸。中文用例显式指定 Microsoft YaHei 以匹配Chrome 的回退字体，宿主仍需按语言指定合适字体。16px 微软雅黑基线补偿仅在 100% 生效。768 个圆环区域通过，640 个文字区域仍有 204 个未达标，测试保持失败。对照图和逐项数据位于 .local/spinner-wrap。固定高度容器会裁剪超出范围的行。

### Toast 通知

`./gallery.ps1 toast` 展示 RToast、RToastTitle、RToastBody、RToastFooter 和 RToastTrigger。通知默认宽 292px，支持 info、success、warning、error、无图标，支持反色和 RTL。设置 heading、message、subtitle、trigger、primary 和 secondary。action 的索引 0、1、2 分别对应标题链接、页脚第一和第二链接。返回 true 保留通知，否则触发 dismiss 和 closed。宿主可写 open 重新显示。示例中 Open 保留通知，Undo 与 Dismiss 关闭。

`pwsh -NoProfile -File verify/toast.ps1` 用锁定包的 ToastContainerContextProvider 注入 intent 和 close，逐项比较实际 React 组件与 Slint 窗口。八组测试核对点击、阻止关闭、Tab 后 Enter、关闭事件和剩余通知画面。328 个区域中 318 个通过，深色背景的 Dismiss 在两组左到右场景中共 10 处超过门槛，脚本保持失败。结果在 .local/toast。队列与计时另测。尚未覆盖实时播报、任意子控件及多行操作链接。

### Toaster 队列和计时

`./gallery.ps1 toaster` 预览六个位置。RToaster 的 dispatch(data) 使用默认位置 bottom-end 和 3000ms 时长。enqueue(data, position, priority, lifetime) 单独配置并返回 id，负时长常驻。顶部新项在上、底部新项在下。limit 为所有位置共享的可见上限。已显示项不会被抢占，排队项按 priority 从小到大、同值按到达顺序补位。每批检查 32 项，超出时继续下一批。

update(id,data,lifetime) 更新内容并重置时钟。pause(id,true) 暂停，传 false 继续。paused 用于全局暂停。宿主将 window-active 绑定至窗口激活状态后可启用 pause-on-window-blur。通知区操作链接获得焦点时全部暂停。Delete 关闭当前项，Escape 关闭当前可见项并保留队列。卸载记录在事件循环中分批回收，其他通知保持原 ID。

`pwsh -NoProfile -File verify/toaster.ps1` 先运行官方 Toaster 与 useToastController，记录六位置、关闭前后、Delete、Escape、队列次序、暂停和悬停。再回放 Slint 窗口，使用 React 链接坐标点击。原生悬停用鼠标捕获防止 Windows 立即发送离开消息，未覆盖无按键悬停。独立重测计时可运行 `./verify/toaster-live.ps1`，需先生成 .local/toaster/behavior.json。测试按 900ms 运行时长加 1100ms 暂停时长核验，允许总计 1950–2200ms。图像比较为动画完成后的静态画面。读屏器实际朗读仍需验证。

### Toaster 动效

程序调用 `dismiss(id)` 只处理可见项，排队项保留。`dismiss-all()` 同时清空等待队列。两者在可见项卸载时发送 `unmounted`，不发送 `dismissed`。用户关闭、Delete 和超时走 `close(id)`，先发送 `dismissed`。Escape 对应 `close-visible()`，关闭可见通知后，等待项依次补位。

运行 `node reference/toaster-status.cjs` 对比 React 状态回调。Slint 在独立桌面分别关闭动效和启用减少动效模式，检查底部单条及双条可见通知的事件顺序、等待项补位和清空后重新派发。

运行 `node reference/toaster-status.cjs --positions`，按完整动效时长检查六个位置和七条通知混排，共 38 个检查点。Escape 按到达顺序发送关闭事件。批量退出完成后按 bottom、bottom-start、bottom-end、top-start、top-end、top 的顺序卸载，顶部同一位置内从新到旧，底部从旧到新。脚本比较事件顺序和可见通知集合，未测量逐帧位移。

通知区的 `priority` 默认为 0，`dispatch(data)` 继承该值，`enqueue(data,position,priority,lifetime)` 显式覆盖。排队项按优先级数值从小到大补位，同值按到达顺序，支持负数和小数。退出动画开始后，新通知可直接使用释放的名额。每次卸载最多为一条排队通知预留补位名额，即使其他通知仍在退出。运行 `node reference/toaster-priority.cjs` 比较 React 与 Slint 在正常排队和退场中新增通知时的显示顺序以及 queued、visible、unmounted 的完整回调顺序。

React 9.75.0 的 CollapseDelayed 在入场时被关闭也会从完整高度和不透明状态开始退场，因此提前关闭可能出现短暂跳变。运行 `pwsh -NoProfile -File verify/toaster-motion.ps1 -Interrupted` 检查入场第 100、300、450 ms 的中断。每组对比关闭前的画面和 9 个退场时间点，共检查 60 个通知与相邻项区域。使用 `-Replay` 可复用 React 截图。

运行 `node reference/toaster-retention.cjs` 在 Windows 独立桌面测试常驻通知与临时通知。关闭动效并由宿主接管播报，顶部和底部各创建并关闭 128 条临时通知，等待回收后断言只剩 1 条常驻记录。另测 48 条通知的排队顺序、过期 ID、焦点、清空后立即重新派发。日志 `.local/toaster-retention.log` 的 RSS 包含 Node、Slint 和渲染器，不代表单控件内存。

运行 `node reference/toaster-retention.cjs --clocks` 对比 React 与 Slint 顶部和底部通知的有效计时。移除前一条通知应保留当前倒计时，暂停时间不计入有效时长。更新内容时即使时长相同也重新计时，暂停期间更新则从恢复时重新计时。目标 700 ms，单端容差范围 640–850 ms，双端差值不超过 100 ms。日志见 `.local/toaster-clocks.log`。

将 `RToaster.window-active` 绑定到宿主窗口的激活状态。`ToastData.blur-policy` 默认使用 `ToastBlurPolicy.inherit` 继承通知区的 `pause-on-window-blur`，也可以用 `pause` 或 `ignore` 覆盖。React 9.75.0 即使设置 `pauseOnHover=false` 也会在悬停时暂停。鼠标离开或启用失焦暂停的窗口重新激活，会恢复临时暂停，但手动暂停需要 `pause(id,false)` 恢复。显式恢复同时解除临时暂停。

运行 `node reference/toaster-retention.cjs --pauses` 对照 12 组场景。Chrome 使用鼠标操作和合成窗口事件，独立桌面中的 Slint 使用指针事件和宿主激活属性。每组两端计时差须在 100 ms 以内。

通知进入显示队列的可见区或更新可见内容时，`RToaster` 通过 `announce(text,urgent)` 提供标题、关闭操作、正文、副标题和底部操作的拼接文本。焦点在同一位置的通知组内时暂停新播报。默认普通信息使用 polite，成功、警告及错误使用 assertive。`ToastData.politeness` 可显式覆盖。内置实时区域每条保留 500ms，忽略与当前播报相同的文本，等待中的紧急通知优先，同级先进先出。应用自行处理播报时设 `external-announcer: true`，避免重复朗读。

运行 `node reference/toaster-announce.cjs` 对照 React 回调，并独立检查 Slint 等待队列、最新内容和优先级。测试未采集读屏器音频。

RToaster 跟随 Tokens.motion-enabled、motion-speed 及 reduced-motion。普通入场用 200ms 展开高度与外边距，再用 400ms 淡入。退场先淡出再收起。减少动效时两段分别缩短至 1ms，保留入场淡入前 200ms 和退场收起前 400ms 的延迟。animated 为 false 时直接切换。sample-time 仅供确定性采样，默认 -1ms 运行实时动画。系统偏好需由宿主写入主题。

dispatch 后触发 queued，入场完成触发 visible 并启动 timeout。单条关闭时先触发 dismissed，动画完成后触发 unmounted 并释放容量。showing 不包含正在退出的 leaving。批量关闭和入场中途反向的逐条事件与焦点尚未完整验收。

运行 `pwsh -NoProfile -File verify/toaster-motion.ps1`。用 Chrome 主线程动画避免合成线程在 1ms 采样时跳帧，核对 React Web Animations 的时长与延迟。36 帧同时检查通知本身和相邻通知的移动，72 个区域要求 MAE 小于 10。完整高度时额外核对信息图标相对稳定帧的墨色强度，与 React 透明度差须小于 0.04。verify/toaster-phases.ps1 另测两条限流排队和一条减少动效通知的实时时序。证据保存在 .local/toaster-motion。

### Toaster 键盘焦点

Gallery 的 toaster 示例选用 F6 进入最近一条通知。快捷键由宿主配置，调用 focus-latest()，通过 restore-focus 回调将焦点交还原控件。上下箭头在同位置按屏幕顺序循环，Tab 从容器进入操作链接并在当前通知内循环。关闭有焦点的通知后，焦点在退场完成时转到剩余通知中最近的一条，可以跨位置。Escape 清空通知并返回。鼠标点击关闭不会给下一条通知绘制键盘焦点框。

运行 `pwsh -NoProfile -File verify/toaster-focus.ps1`。在 React 的 shortcuts.focus 和 Slint 宿主均绑定 F6。顶部与底部各测浅深两套主题，逐步核对 48 次焦点去向、44 帧的卡片和外圈共 88 个区域，最后四个返回帧核对通知区域已清空。宿主原控件仅比对焦点归属。产物在 .local/toaster-focus。退场期间插入通知仍需专项验收。

### Toaster 多链接键盘操作

运行 `./gallery.ps1 toaster-actions`，按 F6 进入通知。Tab 依次访问 Dismiss、Open、Undo，再回到 Dismiss。Shift+Tab 从第一个链接返回通知容器，再按一次进入最后一个链接。缺失的链接会跳过。focused-action 为 -1 表示没有操作链接聚焦，0、1、2 分别表示标题链接、页脚第一和第二链接。Open 的回调阻止关闭，Enter 和空格均可激活。Escape 返回示例的原控件，此时 Enter 可再次显示通知。

执行 `pwsh -NoProfile -File verify/toaster-actions.ps1`。覆盖浅深、双向、标题链接有无及第二个页脚链接有无的 16 种组合。201 步逐次核验焦点与操作记录，560 个区域检查链接及通知外圈。首组在 1800ms 时限内聚焦链接，保持 2050ms 后仍可用空格激活。此处只验证聚焦期间暂停，未测移焦后的剩余时间。截图和 CSV 位于 .local/toaster-actions。链接裁切包含焦点下划线及其周边，和静态 Toaster 字形区域的范围不同，不能替代静态测试。

### Table 表格与受控排序

`./gallery.ps1 table` 同屏显示 medium、small、extra-small。点击表头或按 Tab 聚焦后用 Enter、空格切换排序。RTable 组合 RTableHeader、RTableHeaderCell、RTableBody、RTableRow、RTableCell 和 RTableCellLayout。传入 columns 与 rows，每行 cells 数量应与列数一致。默认按等宽列布局，支持主文字、单行副标题、媒体图标、截断、brand 与 neutral 行外观。flex 对应 React noNativeElements。以 Chrome 标准模式为准，默认 HTML 表格与 flex 普通行均继承 Body1（14px / 20px），extra-small 字号 12px，仍继承 20px 行高。

用 `python -X utf8 reference/table-static.py` 在独立桌面复测默认状态。浅深主题、LTR/RTL、HTML/flex 共八种组合，每种覆盖三种尺寸。按 React DOM 实测的行、单元格、媒体及行底边比较 520 个区域。默认主题下 medium 和 small 行的最小高度分别为 44px 和 34px，另加 1px 分隔线。带副标题的 small 行实际为 37px。React 基准须显式声明 HTML doctype，避免 Chrome 怪异模式将普通表格重置到 16px 和 normal 行高。

sortable 开启排序触发，sort(column,direction) 通知宿主重排 rows。sorted-column 和 direction 可读写。示例采用三列预建顺序索引，实际数据排序和本地化比较交由宿主处理。

`pwsh -NoProfile -File verify/table.ps1` 核对浅深、双向及两种布局。48 帧逐步检查第一张表的排序列、方向和完整行序，3152 个区域包含表头、单元格、行、图标及 384 条独立底边。输出在 .local/table。当前只验证 100% 缩放的等宽样例。无障碍对照范围见下节，鼠标状态和长文截断尚待专项验证。

### Table 与 DataGrid 无障碍

通过 `RTable.aria-label` 或 `RFluentDataGrid.aria-label` 指定表格名称。可排序的列标题包含独立排序按钮，表头报告排序方向，单元格名称按主文字、说明顺序组合。RTL 仅镜像几何位置，保留模型列序。普通表格的行不自动命名，数据网格按列序汇总行名称。

Windows 测试使用 `tools/windows-lcd.py` 生成的 Winit / AccessKit 适配层，将 Slint 1.19.1 的 groupbox 及内部角色标识映射为表格、网格、行、列标题和单元格。未接入此适配层的宿主仍会暴露分组角色。无需向用户界面重复添加表格名称的可见文字。

按播报章节准备 comtypes 后运行 `pwsh -NoProfile -File verify/table-uia.ps1`。Chrome 采集 React 9.75.0 无障碍树及 aria-sort，Windows UI Automation 在非激活后台窗口中调用排序按钮，检查层级、名称、左右位置、行序与排序方向。覆盖原生 HTML 表格、flex 表格和无选择列数据网格，各含 LTR 与 RTL。每组检查初始、首列升序、降序及切换至第二、第三列，共 30 个状态。同一命令另验证 62 个选择状态。通过 UIA Toggle 和 SelectionItem 操作选择列，检查单选、重复选择、多选、部分选中、全选和清空。Table 的单选表头保留空白单元格，DataGrid 的单选表头保留列名，两者均无全选控件。网格数据行按 React 的列顺序合成名称，选中状态通过选择单元格及其子控件核验。可选的 Windows 验证补丁为普通单元格和列头提供 Grid、GridItem、Table 和 TableItem 接口。有效但未挂载的行返回 UIA_E_ELEMENTNOTAVAILABLE。请将 RVirtualDataGrid.selected-indices 绑定到当前排序、筛选后模型中选中记录的零基索引，去重并与 record.selected 同步更新。每个屏外选中项只创建一个轻量行节点，不挂载单元格。名称依次取 selection-label、首格文本或记录 ID。未绑定时 Selection 仅报告可见选中行。SelectionItem 测试覆盖双向布局中的行和选择单元格操作、滚动及屏外取消选择。Windows x64 测试还验证跨页追加选择和独立移除。已有基准缓存时运行 `pwsh -NoProfile -File verify/table-uia.ps1 -Replay`。100、1000、5000 行分别启动独立开发构建进程，各执行两轮全选与清空。`.local/table-uia/selection-memory-*.json` 先记录工作集和私有提交量（MiB），随后逐次记录耗时（毫秒）及上述两项内存计数。时间包含 UIA 轮询与选择枚举。第三次全选后，exclusive_ms 记录从对末尾屏外行调用 SelectionItem.Select 到确认仅保留该逻辑行的耗时。可选 Windows 适配器向多选 RVirtualDataGrid 派发一次替换请求。应用需同步 selected-count，并按顺序处理 select-all(false) 和 select-row(id,true)。控件在清空前保存行 ID，若已仅选中目标行则跳过重复变更。模型批量变更时一次性重置，屏外无障碍存储随选中行数增长。未验证行头和读屏语音输出。

`TableRecord.selection-label` 用于提供选择列的人类可读名称，省略时回退到记录 ID。表头的 `select-label` 可由应用本地化。普通表格将名称传给选择控件，数据网格把名称放在选择单元格上。无选择列时不把记录 ID 加入行名称。

### Table 独立桌面交互复测

Windows 下从仓库根目录逐条运行，每条为独立的一轮。默认先用无头 Chrome 记录 React 标准模式的参考结果，再在不切换到前台的 Win32 独立桌面启动 PowerShell 和 Slint。测试按进程 ID 获取窗口，核对窗口标题中的交互状态后用 PrintWindow 截图。追加 `--replay` 可复用同版本、同样例的 React 记录，修改基准、依赖或数据后须重新采集。

```powershell
python -X utf8 reference/table-interactive.py --provider
python -X utf8 reference/table-interactive.py --suite table-actions
python -X utf8 reference/table-interactive.py --suite table-select
python -X utf8 reference/table-interactive.py --suite table-combined
python -X utf8 reference/table-interactive.py --suite table-resize
```

各组结果见 `.local/<组名>/scores.csv`。每个区域的 RGB 平均绝对误差均须小于 10。主题组 table-provider 包含基础组 table 的 48 帧，统计时只计主题组。主题扩展样例只比较初始帧，键盘排序覆盖 Web 浅深主题。列宽组用 Node 驱动 Slint 输入，覆盖拖动及键盘调宽。以上检查不代表辅助技术或全部缩放比例通过。

### Table 选择列

用 `./gallery.ps1 table-select` 查看三种密度下的多选和单选。RTable.selection 可取 none、multiple 或 single。选择列宽 44px，最小行高 32px。subtle 在未选中且没有悬停或焦点时隐藏指示器。单选表头保留空位。多选表头依据 selected-count 和 selectable-count（默认 rows.length） 显示未选中、部分选中或全选。单行由 TableRecord.selected 和 disabled 控制。宿主在 select-row(id,value) 与 select-all(value) 中更新数据并同步 selected-count，按稳定 ID 保存选择。单选互斥和禁用行的全选策略由宿主决定。

运行 `pwsh -NoProfile -File verify/table-select.ps1`。浅深、双向和两种布局共 8 组，每组按 React 坐标点击 13 次，含行内容、选择控件、全选和排序。112 帧逐步核对六张表的行序和选中状态。7560 个可见区域分开统计，168 个零高度单选表头另验留白。结果位于 .local/table-select。多选键盘与禁用行见组合测试。单选键盘、辅助技术对混合状态的读取和持续悬停仍待验证。

### DataGrid 按稳定行 ID 选择

将 [host/table_selection.rs](host/table_selection.rs) 作为 Rust 模块引入应用。使用 `Mode::Single` 或 `Mode::Multiple` 创建一次 `TableSelection`。模型变化时将所有可选行的唯一字符串 ID 按模型顺序交给 `set_rows`，包括视口外的数据。通过 `set_selected` 指定初始选择或受控值。

将 `select-row(id, true)` 映射至 `Action::Select`，false 对应 `Action::Deselect`。表头切换使用 `Action::ToggleAll`，显式清空使用 `Action::Clear`。本地状态调用 `apply`。受控模式先通过 `propose` 获取有序 ID，待外部提供下一状态时再调用 `set_selected`。单选下重复选择同一行保持选中。移除行后仍保留其选择键。全选按当前模型顺序补齐缺失项，再次切换全选会清空全部键，包括已移除行的键。

通过 `contains` 更新 TableRecord 的 selected 标志。将 Rust 同名方法的结果传给 RFluentDataGrid 或 RVirtualDataGrid 的 `selected-count`、`selectable-count` 和 `first-selected-present`。计数仅包含当前模型内的行。选择模型独立于回收的行组件，宿主负责绑定和刷新。

运行 `pwsh -NoProfile -File verify/grid-selection.ps1` 对照 React useTableSelection 的 710 个快照，比较 Rust 选择顺序、成员、回调数据与 Slint 上下文标志。结果保存在 `.local/grid-selection.json`。

同一命令还在独立 Windows 桌面运行[原生输入探针](verify/text-lcd/grid-pointer.rs)，分别向 RFluentDataGrid 与 RVirtualDataGrid 回放 React 单元格坐标、空格键和行变化。552 个快照比较 Slint 绑定记录中的选中 ID、表头状态、回调次数和有序选择数据。鼠标点击后在已选单选按钮上按空格不重复触发选择，点击单选表头空白区域会释放网格焦点。结果见 `.local/grid-pointer/results.json`。

虚拟表格将 `selected-indices` 绑定到 `selected_indices()` 返回的零基位置。选择或模型发生变化时刷新，单纯滚动无需重建索引。若模型包含不可选行，请向 `set_indexed_rows` 传入按模型位置递增的可选行索引和 ID 对，保留中间空缺。筛选后使用当前展示模型的位置。

同一脚本额外对照 256 行 React DataGrid 滚动容器和原生虚拟表格的 300 个快照。程序滚动、鼠标点击、反转、筛选和恢复后，逐项比较首个可见行、选中位置、绑定记录标志、表头与回调数据。窗口高度 260 像素时原生探针要求表体最多实例化 11 行。结果见 `.local/grid-scroll/results.json`。另有 Rust 测试覆盖 10 万个 ID 的稀疏选择和带不可选行的密集选择。测试未测量渲染耗时，也未模拟触摸惯性滚动。

### 大量选中行的虚拟表格渲染

使用 `tools/windows-lcd.py` 准备的 Windows AccessKit 适配器时，可在 RVirtualDataGrid 启用 `defer-selection-nodes: true`，同时保留 `selected-indices` 绑定。适配器在首次枚举表格的无障碍子节点前请求屏外选择节点。创建后这些节点在表格生命周期内持续可用。原版查看器和其他后端请保持默认关闭，否则无障碍客户端将无法读取屏外选择。

Windows 安装 comtypes 后执行 `pwsh -NoProfile -File verify/grid-render.ps1`。开发构建使用 640 × 400 的三列表格和 100% 缩放，每个独立进程采用按需生成的行模型，预热两次后采样 32 次跳转。计时截至 Skia 截图完成，不含屏幕呈现和哈希计算。`.local/grid-render` 中的 CSV 记录私有字节、工作集、行读取次数与表体哈希。内存不含业务应用存储全部记录的开销。性能对照在无障碍客户端连接前完成，另用 Windows UI Automation 查询 256 个选中行。可选 Windows 适配器按模型顺序返回选中项。测试在滚动后逐项核对名称，取消一个屏外行的选择并反转模型后再次逐项核对，最后单选屏外行并滚动至可见。可见行名称包含选择单元格和数据单元格，屏外节点依次取选择标签、首列文本或记录 ID。每个节点将标签、选择状态和启用状态绑定到独立于滚动位置的记录。启用 UI Automation 并全选 256 行后，640 × 400 测试窗口连续跳转四次，每次最多读取 14 行。测试还会原地修改并恢复屏外行的标签和禁用状态，核对两次变化。此上限仅针对行读取次数，枚举选择时仍需遍历选中节点。索引有序时，适配器在结果缓冲区内以线性时间调整可见行与前方屏外行的顺序。乱序输入可能需要单独排序。测试逐项核对倒序传入的 128 个稀疏索引，再用另一张全选 4,096 行的表格测量预热后九次 GetCurrentSelection 调用的中位耗时，计入 COM 封送，不含后续名称检查。激活无障碍后仍会产生随选中数量增长的节点开销。

### Table 列宽调整

`./gallery.ps1 table-resize` 中拖动表头边界。Tab 聚焦可调整的列后按 F2 进入键盘模式。左右键每次减增 20px，Shift 加方向键每次减增 5px。Escape、Enter 或空格退出并保留当前宽度。F2 是本项目对 React enableKeyboardMode 的示例绑定。锁定版本的鼠标水平增量和键盘增量在 RTL 中仍使用相同符号。

设置 RTable.resizable 开启。column-sizes 每项的 initial 与 minimum 均为内容宽度，默认 150px 和 100px。表头与正文的 boxes 共用 offset 与 span，span 含左右内边距。auto-fit 默认开启，按阅读顺序分配期望宽度、为其余列保留最小空间，剩余空间交给末列，不提供末列手柄。关闭后允许末列拖动。最小宽度总和超过可用宽度时由宿主按 content-width 设置滚动容器。set-column-width 和 reset-widths 支持程序调整。column-resized 报告最小宽度限制后的请求值，最终宽度读取 boxes，resize-ended 报告交互结束。

`pwsh -NoProfile -File verify/table-resize.ps1` 以 React useTableColumnSizing_unstable 为参照。100% 缩放，三列 flex 布局，600px 宽表格，760px 宽视口。8 组组合覆盖自动适配开关、浅深及双向。40 次拖动和 40 次键盘操作检查列宽、调整模式和排序次数，比较 88 帧的 1276 个非空区域。结果在 .local/table-resize。触屏、动态更换列、超大列数、辅助技术和原生 HTML table 布局的可变列宽仍需单测。

### TableCellActions 行操作

`./gallery.ps1 table-actions` 在三种密度中演示 Edit、Copy 和 Delete 图标按钮。示例只记录动作，不改动真实文件。TableRecord.actions 提供 TableAction 数组，每项包含 id、label、icon、disabled。action-column 指定逻辑列索引，默认第一列。actions-visible 固定显示。其余行在行悬停、按下或按钮获得键盘焦点时显示。按钮组按列尾对齐，位置根据行的绝对坐标取整到物理像素。在 RTL 中反转位置，保留逻辑 Tab 顺序。

RTable.action(rowId,actionId) 通知宿主，action-focus(rowId,index) 报告按钮焦点。操作按钮独立接收点击，禁用按钮也阻止点击穿透。普通行点击仍触发 activated。React 示例通过 stopPropagation 实现相同约定。

运行 `pwsh -NoProfile -File verify/table-actions.ps1`，比较 8 组浅深、双向和表格布局。逐帧检查焦点序号和事件记录，覆盖 Tab、Shift+Tab、Enter、空格、点击操作按钮和点击普通单元格。120 帧共 5760 个区域，额外检查 100% 缩放时键盘焦点框顶边两行像素。产物在 .local/table-actions。仍需验证持续悬停、非整数缩放以及列过窄时的内容覆盖。

### Table 选择、排序与行操作联测

`./gallery.ps1 table-combined` 同时展示选择框、可排序列、只读列和隐藏行操作。sortable-columns 可按列覆盖 sortable。若禁用行不参加全选，宿主需设置 selectable-count 并仅更新可选行。示例中 Assets 不可选，Edit 禁用，Copy 仍可用。点击操作按钮不会触发行选择。表头和选择框通过 header-focus 与 selection-focus 回传焦点，表头索引 -1 表示全选框。

Tab 先进入全选框、可排序表头，再逐行进入可用选择框和操作按钮。Shift+Tab 逆序跳过禁用项。选择框与操作按钮共享键盘焦点显隐条件。复用行和按钮实例以避免切换选择时丢失键盘焦点。外部数据主动重排时，保持相同行 ID 的焦点尚未专项验证。

运行 `pwsh -NoProfile -File verify/table-combined.ps1`，覆盖两种布局、浅深主题与双向布局。每组先记录初始状态，再回放 14 次键盘输入和 5 次鼠标点击。逐步比较行序、选中状态、操作回调记录、焦点归属和可见区域。输出在 .local/table-combined。

### DataGrid 默认单元格导航

运行 `./gallery.ps1 grid` 查看，`./verify/grid.ps1` 重新生成 React 和 Slint 对照。使用 `base/data-grid.slint` 的 RFluentDataGrid，行选择按 TableRecord.id 由宿主保存，宿主按 sorted-column 和 direction 投影 rows。列宽均分，首列保留给选择器。键盘焦点通过一个 FocusScope 管理，焦点行和列由 focused-row 和 focused-column 读出。行 0 为表头，列 0 为选择器，失焦返回 -1。RTL 沿用锁定版本 Tabster 对前后元素物理边界的判断，因此左右键在部分位置保持原位。

Windows 100% 下覆盖 Web 浅深色、LTR/RTL、单选和多选。selection-appearance 支持 brand、neutral 和 none，subtle-selection 在未选择的行隐藏选择器，悬停或键盘聚焦时显示。默认外观覆盖完整 8 组组合，neutral 和 none 各覆盖浅色 LTR、深色 RTL 的单选与多选，均开启 subtle-selection。共 16 组 432 帧，包含 128 次鼠标点击。逐步检查焦点、行顺序和选择，再按 React 实测边界比较单元格、16×16 选择图标、焦点轮廓和全帧。9072 个区域均低于 MAE 10，最大 7.5404，出现在浅色无背景的已选单选框。

### DataGrid 焦点模式

用 `./verify/grid.ps1 -Modes` 运行另外三种模式。Gallery 的 mode 接收 React 字符串，组件使用 GridFocusMode 枚举。整行聚焦时 focused-row 为正数、focused-column 为 -1。两者同时为 -1 表示已失焦。

| React focusMode | Slint focus-mode | 表体操作 |
| --- | --- | --- |
| cell | cell | 默认，按方向键移动单元格 |
| composite | composite | 上下键切换行，Enter 或右键进入行，Escape 回到行 |
| row_unstable | row-unstable | Tab 和 Shift+Tab 顺序访问行和选择框，点击文本聚焦整行 |
| none | none | 表体仅选择器进入 Tab 顺序，点击普通文本清除焦点 |

Windows 100% 下三种附加模式分别测试浅色 LTR、深色 RTL 的单选与多选。12 组 236 帧，逐步核验焦点、排序和选择，整行轮廓另行计分。4924 个区域均低于 MAE 10，最大 6.9427。此对照限于可排序表头、带选择列和纯文本数据的样例。

### 无选择列与焦点框像素对齐

运行 `./verify/grid.ps1 -Plain`。组件设为 `TableSelection.none` 后，列 0 不渲染，数据列继续从 1 编号。静态表头支持点击聚焦及 Tab 导航，空格和 Enter 不触发排序。覆盖四种焦点模式、可排序及静态表头、浅色 LTR 和深色 RTL，共 16 组 256 帧。

584px 等分三列后列宽为 194⅔px。RGridRing 按窗口绝对位置分别对齐每条边，再计算宽高。Windows 100% 下 188 处单元格焦点框区域的最大 MAE 从 6.1139 降至 0.8799。另对键盘步骤的左右直边各采样 148 次，取边界内外共 4px 宽并跳过圆角，296 处 MAE 均为 0。此结果仅适用于这些直边。共 3848 个区域低于 MAE 10。

### DataGrid 调整列宽

运行 `./gallery.ps1 grid-resize` 拖动表头分隔线。运行 `./verify/grid-resize.ps1` 对照 React。RFluentDataGrid 开启 resizable 后读取 column-sizes 的 initial 和 minimum，两者均为不含左右内边距的内容宽度。auto-fit 默认开启，保留后续列的最小宽度，末列填满剩余区域。关闭时支持拖动末列。选择列固定占用 44px。宿主可读取 boxes 和 content-width，调用 set-column-width 或 reset-widths，监听 column-resized 和 resize-ended。超宽内容的水平滚动由宿主提供。

Windows 100% 下以浅色 LTR、深色 RTL 分别测试有无选择列和两种适配策略。8 组共 104 帧，包含 40 次拖动。逐步比对各列宽度、是否排序、行顺序、行选择及焦点坐标。测试中点击第二列左侧 4px，再用键盘上下移动并连续排序两次。按 React 边界比较 1716 个控件区域及 48 个键盘焦点框，最大 MAE 2.739。此处只验证鼠标拖动和调整后的键盘导航。普通 Table 样例的 F2 调宽快捷键由使用方自定义，未作为 DataGrid 默认行为。

### DataGrid 单元格按钮组

用 `./gallery.ps1 grid-actions` 查看，`./verify/grid.ps1 -Actions` 复测。默认单元格导航下，TableRecord.actions 定义行操作，action-column 为从 0 开始的数据列序号，actions-visible 控制常显。聚焦操作列后按 Enter 进入组内首个可用按钮，Tab 和 Shift+Tab 循环并跳过禁用按钮，Escape 将键盘焦点交回原单元格。focused-action 返回组内按钮序号，未聚焦时为 -1。action(row-id, key) 返回行 ID 和操作 ID。按钮点击与行选择隔离，对照示例的 React 按钮调用 stopPropagation。

Windows 100% 下测试单选和多选各两组（浅色 LTR、深色 RTL）。98 帧逐步验证焦点位置、按钮、行选择和操作日志，共触发 24 次操作。2938 个区域最大 MAE 6.9427。按约 150ms 采样稳态外观，不代表焦点过渡逐帧匹配。当前仅验证每行一组常显图标按钮。跨组件反向进入、任意嵌套内容、读屏和多档缩放尚未验收。独立 Cell 导出与 ContextProvider 仍待实现。

### Tooltip

运行 `./gallery.ps1 tooltip`，悬停 Details 或用 Tab 聚焦。用 `./verify/tooltip.ps1` 对照 React。RTooltip 放在触发器之后的窗口覆盖层，anchor-x、anchor-y、anchor-width、anchor-height 为相对覆盖层的尺寸。绑定 hovered 和 focused，宿主在 Escape 时调用 dismiss()，弹出菜单展开时传入 expanded。按 relationship 将 trigger-description 或 trigger-label 接到触发器的无障碍属性。受控时设置 controlled 和 open，并处理 visible-change。

默认显示和隐藏延迟均为 250ms，移入提示本身会取消延迟关闭，失焦立即关闭。普通间距 4px，箭头高 6px，文本最大宽度 216px，外框最大宽度 240px。12 种逻辑方位支持主轴翻转及窗口内限位。短文本使用高分辨率字宽测量减少舍入误差。

Windows 100% 下测试每个方位的浅色 LTR、深色 RTL、有无箭头，交叉使用普通和反色。48 组 128 次可见性采样，其中 4 组包含移入内容、移出延迟、Tab、Escape、Shift+Tab 和失焦。64 帧可见截图共 224 个区域，最大 MAE 9.8073，弹层几何偏差不超过 1px。阴影使用两层 Slint 阴影近似 CSS 滤镜。未验收多提示切换、受控模式、触屏、读屏、跨窗口定位和多档 DPI。

### 独立 Label 与必填标记

运行 `./gallery.ps1 label`。RLabel 的 required 开启必填标记，required-text 默认为星号，可传入文字。间隔读取 spacingHorizontalXS，标记颜色取 colorPaletteRedForeground3。按文字自然宽度定位标记，宽标签在 RTL 下也让星号紧邻文字。RTL 中英文标签和英文标记构成连续 LTR 文本时显式设置 ltr-run。当前未自动推断复杂双向文本的顺序，也未实现任意 React 节点标记。标记本身不单独播报，必填语义由关联表单控件承载。

运行 `pwsh -NoProfile -File verify/label.ps1` 采集九主题、双向、三档尺寸、两种字重、禁用和必填组合。100% 缩放下，432 个标签外框和其中 324 个标记的横向位置及宽度与 Chrome 一致。向 Slint 分发 432 次点击，逐次核对回调，包括禁用与标记点击。测试没有覆盖系统鼠标路由、屏幕阅读器或窄宽度换行。数据位于 .local/label。

默认 RGB 阈值为 10，432 个整框中 26 个超差，432 个文字区域中 152 个超差，324 个标记区域中 5 个超差。区域互相包含。关闭 Chrome LCD 字体渲染时 1,188 个区域均通过，默认 RGB 断言仍返回失败。运行 `pwsh -NoProfile -File verify/fields.ps1 -StaticOnly` 复测原有 2,016 个表单静态区域。

### FluentProvider 表单默认外观

运行 `./gallery.ps1 input-defaults` 查看四列示例。React v9 的 `overrides_unstable.inputDefaultAppearance` 对应 `RFluentProvider.input-default-appearance`，支持 `outline`、`filled-darker`、`filled-lighter`。在 `.slint.in` 源文件设置后，`tools/provider.cjs` 为 RInput、RTextArea、RSelect、RSpinButton 生成绑定。嵌套 Provider 未指定时继承上层，指定后只影响自己的子树。控件显式绑定的 appearance 优先。直接加载未经过生成器的手写 Slint 文件时需自行传递设置。

示例依次为外层默认、跨文件继承、内层覆盖、控件显式覆盖。最后一列故意使用与外层不同的样式。运行 `./verify/input-defaults.ps1` 对照 Chrome，已有截图时可加 `-NativeOnly`。九主题、双向、三种外观共 54 帧，864 个区域全部低于 RGB MAE 10，最大值 3.9537。每个区域额外检查填充与顶部描边各一个像素，各通道偏差不超过 1。结果见 `.local/input-defaults/scores.csv`。本组使用 Windows 100% 缩放、固定尺寸及静态状态。

### Input 文字与图标前后缀

运行 `./gallery.ps1 input-slots` 查看 RInput 的 `before` 和 `after`。两者按阅读方向排列，RTL 时前缀在右。文字使用主题的 colorNeutralForeground3，禁用时使用 colorNeutralForegroundDisabled。外层间距和输入区内边距各自取值，Studio 主题也保留各自的令牌。

运行 `./verify/input-slots.ps1` 生成 Chrome 和 Slint 对照，已有完整 Chrome 截图时可加 `-NativeOnly`。Windows 100% 下覆盖九套主题、两个方向、六种外观、启用与禁用、三档尺寸，以及仅前缀、仅后缀和同时显示。216 帧共 1,944 个固定宽度输入框。按 React 实测的输入区边界裁切，整框、左侧、正文和右侧共 7,776 个区域的 RGB MAE 均小于 10，最大值 7.6438。结果在 `.local/input-slots/scores.csv`。此项覆盖静态文字和数字内容。

运行 `./gallery.ps1 input-icons` 预览图标，运行 `./verify/input-slots.ps1 -Icons` 复测。RInput 的 `before-icon` 和 `after-icon` 分别优先于同侧文字，随阅读方向换边，使用前后缀颜色。默认图标尺寸为 16、20、24 个逻辑像素。传入固定尺寸图标时用 `icon-size` 指定尺寸。示例使用 20 像素的 Search 和 Dismiss，两者只作装饰，无独立点击行为。

按内容布局时可绑定 `width: self.natural-width;`。宽度包含 Chrome 默认 20 字符输入区的参考宽度、内边距、描边和两侧内容。两组测试均采集 Chrome 未指定宽度时的矩形，并在 Slint 运行时切换主题、方向、外观和禁用状态后读取实际宽度。Windows 100% 下文字与图标共 3,888 个宽度偏差均不超过 1/64 像素。图标组另测固定宽度下的 7,776 个 RGB 区域，最大 MAE 为 6.5926。结果存放于 `.local/input-icons` 和 `.local/input-slots`。宽度参考值只校验了九套主题的默认字体和字号。其他字体和多档 DPI 需另测。

### Input 内的操作按钮

运行 `./gallery.ps1 input-actions` 查看带搜索图标和清除按钮的输入框。使用 `before-content-width` 或 `after-content-width` 为子控件留出宽度，并将子控件的 x 绑定到 `before-x` 或 `after-x`。自定义内容优先于图标和文字。用 `content-focused` 绑定子控件的焦点，监听 `dismiss-content-focus` 清除子控件焦点。`focused` 只表示文本编辑焦点，`focus-within` 包括已绑定的子控件。按钮的禁用状态和操作由调用方指定。

运行 `./gallery.ps1 input-leading` 查看前后各一个操作按钮的示例。设置 `before-button-icon` 后才创建小号 RFluentButton，默认占 24 个逻辑像素。传入 `before-button-label` 作为无障碍名称，通过 `before-button-enabled` 独立控制是否启用，监听 `before-activated` 和 `before-focused`。示例使用搜索图标，标准库不执行搜索。该按钮位于编辑器之前，加入原生焦点顺序。仅用 `before-x` 定位普通子控件只影响视觉位置。点击装饰区域时，宿主也可通过 `dismiss-content-focus` 清除外部控件的焦点。

运行 `node reference/input-actions.cjs` 对照 React 受控 Input 与 Slint 窗口。按 Chrome 实测坐标向窗口分发事件。LTR 和 RTL 共 22 组，覆盖正常、只读、输入禁用、前后按钮独立禁用及同时禁用。282 步逐次比较值、焦点目标、组内焦点及两个按钮的累计触发次数。包含装饰图标、正文空白、输入、按钮点击、回车、空格和页面内 Tab、Shift+Tab。双按钮示例按 Previous、前置按钮、输入框、清除按钮、Next 顺序导航，跳过禁用项。记录位于 `.local/input-actions/result.json`。未覆盖从窗口末尾切出、拖选或系统输入法。

### Input 单击与拖选

运行 `node reference/input-drag.cjs --paced` 采集 Chrome 基准并在 Slint 窗口分六次移动，每次等待 18 毫秒。运行 `node reference/input-drag.cjs --native` 使用已有基准连续分发事件。Windows 100% 缩放下，拉丁字母、中文和希伯来文各自组合 LTR、RTL、只读及可编辑状态，含 96 组双向拖选和 24 组边界单击。两轮各 120 组均通过。选区按 UTF-8 字节比较两个端点，并核对输入 z 后的完整文本。只在测试源码里读取 Slint 内部偏移。结果位于 `.local/input-drag`。

中文样例显式指定 `RInput.font-family` 为 Microsoft YaHei，其他样例使用 Segoe UI。此处不自动推断语言。单行普通文本的行方向与文字方向相反时，单击两端按行方向定位，拖动按实际字形位置确定端点。测量用字符数的四倍估计 UTF-8 字节上限，超过 65,535 时沿用原生处理。正文内部仍由 Slint 处理。未覆盖混合方向段落、跨行、滚动长文本、组合字符和系统输入法。

运行 `node reference/input-drag.cjs --shift` 单独验证 Shift 单击。先用单击确定起点，再按住 Shift 点击另一位置，检查选区两端和输入 z 后的值。重复单击同一位置时，两次事件相隔 600 毫秒，以免触发双击。Windows 100% 下 120 组通过，记录位于 `.local/input-shift/result.json`。此测试不包括已有非空选区的连续扩选。

### Windows 双击选词

RInput 可使用 [host/words.rs](host/words.rs) 的系统 ICU 分词。该文件只依赖 Windows SDK 的 icu.lib 和系统 icu.dll。应用按需引入，普通 Slint 预览不要求 Rust 或 ICU。每次文本改变时，宿主对同一个字符串调用 `words::boundaries(text)`，再将结果传入 `words::selection_ends(text, &offsets)`。把两个 i32 数组分别提供给 `word-boundaries` 和 `word-ends`，最后把原文赋给 `segmented-text`。不要在编辑后继续复用旧偏移。边界包含 0 和末尾的 UTF-8 字节数。选区终点按 Windows 行为计入词后的空格或制表符，长度比边界数组少一。

未提供边界、文本版本不匹配或行宽不足时，组件不启用分词处理。仅用于可完整显示、同一书写方向的普通短文本。宿主应对复杂双向混排、密码或正在组合输入的内容留空。该模式根据测量的光标位置处理鼠标选择。尚未验证组合字符、三击或第三方输入法。未提供 macOS 分词实现。

在 Windows 上运行下列脚本。带 `--words` 的测试会用 rustc 编译 [验证入口](verify/input-words.rs)，实测系统 ICU 输出并交给 Slint。通过 Chrome 获取实际选区和替换文本。可加 `--native` 重放已有 Chrome 数据。

| 命令 | 样例 | 通过 |
|---|---|---:|
| `node reference/input-drag.cjs --double --words` | 英文、中文、希伯来文，单击位置在正文或两端 | 48/48 |
| `node reference/input-drag.cjs --double --phrases --words` | 多词短语及末尾空格 | 48/48 |
| `node reference/input-drag.cjs --word-drag --words --paced` | 第二次按下后按词拖选 | 96/96 |
| `node reference/input-drag.cjs --words` | 拖选与单击 | 120/120 |
| `node reference/input-drag.cjs --shift --words` | Shift 扩选 | 120/120 |
| `node reference/input-drag.cjs --double` | 无宿主分词 | 24/48 |

按词拖选的对照记录在 `.local/input-word-drag`。英文、中文和希伯来文各覆盖两种排版方向、可编辑和只读模式、八条拖动路径。每条路径检查第二次按下、六次移动时的选区及方向，松开后再比较范围与输入 z 的结果。开始拖动后，词尾空格是否纳入选区取决于指针所在的词段。文字方向与段落相反时，边界处可能发生选区翻转或折叠。Slint 的双击回调在松开时触发，按词拖选需要在第二次按下时判断。启用分词后，由下一节的窗口设置控制判定。

#### Windows 双击设置

在窗口入口导入并导出 `base/inputs.slint` 的 `RInputClickSettings`。宿主在创建窗口和收到 WM_SETTINGCHANGE 时调用 [host/clicks.rs](host/clicks.rs) 的 `click_settings()`，把返回值逐一写入该窗口的同名全局属性。Rust 侧的调用示例如下，`window` 为已生成的 Slint 窗口实例，需引入 `slint::ComponentHandle`。

```rust
let settings = clicks::click_settings();
let target = window.global::<RInputClickSettings>();
target.set_interval_ms(settings.interval_ms);
target.set_width_px(settings.width_px);
target.set_height_px(settings.height_px);
```

[GetDoubleClickTime](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getdoubleclicktime) 提供毫秒间隔，[GetSystemMetrics](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getsystemmetrics) 提供以首次点击为中心的矩形宽高。控件将逻辑位移换算成物理像素，按横纵各不超过半个宽高判定。未绑定宿主时默认使用 500 毫秒和 4 × 4 物理像素的矩形。不会改写系统设置。

`node reference/input-clicks.cjs` 通过窗口事件验证分词输入框的双击选择和实际文字替换。100%、125%、150%、175%、200% 五档缩放下，启动时固定缩放的 45 组和窗口运行中更新的 55 组均通过，另有 400 次时间与距离边界断言。实测系统值为 480 毫秒、4 × 4 物理像素，其他配置只注入测试窗口。结果位于 `.local/input-clicks`，运行中更新的记录带有 `-runtime` 后缀。

两次按下之间更新间隔或矩形时，使用第二次按下时的设置。窗口实际缩放比例改变时，清除旧点击记录并重新测量文字边缘，切回原缩放也不会恢复旧点击。同一比例的重复通知保留点击记录。测试向 Slint 窗口分发 `scale-factor-changed` 并断言实际比例。未验证 Rust 应用接收 WM_SETTINGCHANGE 消息或在物理显示器间移动窗口。

各组目录位于 `.local/input-double`、`.local/input-phrases`、`.local/input-drag` 和 `.local/input-shift`，宿主结果为 `words.json`。纯 Slint 默认路径仍有 16 组中文和各 4 组拉丁、希伯来文字差异，失败保留在 `.local/input-double/result.json`，脚本返回非零退出码。

### 窄宽度下的 Label 与 Field

运行 `./gallery.ps1 field-wrap` 预览。RLabel 默认在可用宽度不足时按词换行，单行省略可显式设置 `wrap-label: false`。外层应使用标签的 preferred-height。RField 纵向布局将控件下移，横向布局按标签所在列和右侧内容的高度取较大值。横向标签由尺寸对应的顶部内边距定位。标签组和控件区在 RTL 中交换左右位置。

运行 `pwsh -NoProfile -File verify/field-wrap.ps1`，已有两组 Chrome 数据时可加 `-NativeOnly`。测试覆盖九套主题、两个方向、横纵布局、三档尺寸和三段英文。控件槽使用固定高度色块隔离排版误差。100% 缩放下，324 组表单、标签内容区和控件区的矩形与 React 完全一致，324 次点击标签末行均触发回调。每组整框、控件区和提示区通过默认 RGB 检查。324 个标签外框有 2 个超差，324 个标签内容区有 34 个超差，216 个必填标记全部通过。标记横坐标与 Chrome 实测最大偏差为 1/64 像素。区域重叠，脚本保留失败退出码。数据位于 .local/field-wrap。

### 多行验证消息与提示

运行 `./gallery.ps1 field-messages` 预览，运行 `./verify/field-wrap.ps1 -Messages` 复测。仅复测 Slint 时追加 `-NativeOnly`。测试在窗口显示后从长标签切换到短标签，检查字体不变时测量宽度是否刷新。验证消息与提示按主题行高占用整行，图标随字体基线定位。控件槽仍为固定色块。

Windows 100% 缩放下，九套主题、两个方向、横纵布局、三档尺寸和错误、警告、成功三种状态共 324 组。表单、标签内容、控件、验证消息、图标和提示的矩形均与 Chrome 一致，324 次标签点击通过。默认 RGB 下 2,268 个重叠区域中有 147 个 MAE 达到或超过 10，包括标签内容 120 个、标签外框 9 个、验证消息和提示各 9 个。整框、图标和控件区全部通过。数据位于 .local/field-messages。两组换行测试在 Chrome 关闭 LCD 字体渲染后均无超差，此项只用于诊断，默认 RGB 超差仍使测试失败。

换行时 RLabel 使用相同字体和字重绘制各行。布局变化时临时创建禁用且不可见的 TextInput，读取末行末端的坐标后移除。上方正文和末行使用同一段文字及断行规则，裁掉末行的占位标记后按主题绘制实际标记。若混合方向的长标记被拆分，按标准星号占位重新排版，完整标记可能伸出标签边界。

RField 支持单独设置标签的 `label-required` 和 `label-required-text`。前者默认跟随表单的 `required`，后者默认为星号。隐藏或替换标记不改变控件的必填状态。用 `label-font-family` 和 `label-break-before-required` 指定标签字体及标记前的断行策略。

运行 `node reference/label-languages.cjs` 对照 Windows Chrome 与 Slint 窗口的动态布局。覆盖英语、中文、日语、韩语、阿拉伯语，星号和英文自定义标记，宽度依次切换为 105、140、288、105 像素。另有 18 组在固定宽度下切换标签文字、隐藏或替换必填标记。共 58 组同时对照独立 Label 和含 Input 的 Field。标签高度、表单高度、控件顶部位置及必填状态一致，标记横坐标和宽度偏差不超过 1/64 像素。Slint 端使用 32 像素高的控件槽。Chrome 实际字体记录在 .local/label-languages/layouts.json。中文和日文样例显式设置 RLabel.font-family 为 Microsoft YaHei 和 Yu Gothic，其他样例使用 Segoe UI 及系统回退。中日韩样例还设置 break-before-required 允许在标记前断行。宿主需按内容指定这些选项。该测试不检查逐字像素、任意混排、极窄宽度或多档 DPI。

### InfoButton、InfoLabel 与 PopoverSurface

运行 `./gallery.ps1 info` 预览，`./verify/info.ps1` 重放。base/info.slint 提供三档尺寸的信息按钮和标签、文本说明、可复用的弹层表面。InfoLabel 的 activate 由宿主连接到相应字段。传入 viewport-width 和 info-max-width 约束水平位置与宽度。上方不足时改为下方。Enter、空格或点击打开，Escape 返回按钮，Tab 转到下一控件并关闭。使用原生 FocusScope，测试按窗口标题核对展开状态和触发按钮焦点。

运行 `pwsh -NoProfile -File verify/info.ps1 -RenderProfile text-lcd` 刷新 React 基准并验证原生窗口。运行 `pwsh -NoProfile -File verify/info.ps1 -RenderProfile text-control -Replay` 用同一程序关闭 LCD 复测。两个原生配置直接向 Slint 窗口发送键盘和指针事件，每步核对展开与焦点状态，再采集客户区。窗口状态不一致时记录警告并从该组第一步重放，最多三次。显式指定 `-RenderProfile viewer` 时仍用 Windows 消息回放，系统鼠标离开窗口可能影响悬停截图。

Windows 100% 下三档尺寸 × 浅色 LTR 和深色 RTL × 独立按钮与标签共 12 组 168 帧。中号弹层调整横向定位，大号多行文字单独对齐末行。弹层正文使用独立图层以匹配 Chrome 合成后的灰度文字。开启 LCD 后 600 个区域全部低于 RGB MAE 10，按钮最大 2.8550，标签 3.1960，弹层正文 4.8503。关闭 LCD 后 577/600 通过，23 个小号 Name 标签超标，最大 10.6022，保留失败退出码。对照图及明细位于 `.local/text-lcd/info` 与 `.local/text-control/info`。仅验证纯文本弹层和稳态截图。12 组均验证空白处点击关闭并返回触发器。任意富文本、强制颜色模式、读屏与多档缩放仍需补测。


### PopoverTrigger

运行 `./gallery.ps1 popover` 和 `./verify/popover.ps1`。base/popover.slint 的 RPopoverTrigger 组合原生 Fluent 按钮与 RPopoverSurface。可设置 open-on-hover、open-on-context、mouse-leave-delay、close-on-scroll 和可视区尺寸。宿主通过 child-focus、child-hover、focus-content、release-content 和 traverse-content 接入弹层子控件。宿主背景按下时调用 dismiss(false)，滚动时调用 scrolled()。普通弹层离开后默认等待 500ms 仅适用于悬停模式。示例按 React Portal 文档顺序处理 Tab，实际绘制在同一窗口内。

设置 `trap-focus: true` 时，将弹层内按钮的 `tabbable` 绑定到 `trigger.content-tabbable`，并把所有子项焦点合并到 `child-focus`。按钮可跳过 Tab 顺序，同时仍能通过程序或指针获得焦点。`traverse-content(back)` 负责内容内部的遍历，反向越过首项时由宿主定位末项，返回 true 表示已处理。未处理的 Tab 会回到 `focus-content(true)`。关闭自动聚焦时，触发按钮上已有的焦点不计入弹层刚打开后的进入事件。焦点先进入内容再移到外部时，默认发出 `focusin` 关闭请求。可通过 `close-on-focus-outside: false` 保持打开。

`RPopoverTrigger.surface-label` 设置弹层的无障碍名称，独立使用 `RPopoverSurface` 时可直接设置 `surface-label` 与 `modal`。普通弹层暴露为组。开启 `trap-focus` 后，仓库的 Windows Winit 补丁将弹层暴露为模态对话框，内部角色标记不会写入 AutomationId。未使用该补丁时，Slint 1.19.1 只提供组角色。子控件按声明顺序进入无障碍树。

按播报章节准备 comtypes 后运行 `pwsh -NoProfile -File verify/popover-uia.ps1`，可追加 `-Replay` 复用 Chrome 无障碍树。在普通与模态两种配置、LTR 和 RTL 两个方向下，后台原生窗口逐步核对 24 个触发按钮展开状态、8 次打开时的弹层名称、角色、IsDialog、模态标记及 16 个子按钮的名称和顺序，关闭后检查内容已移出无障碍树。该对照不验证实际读屏语音。

运行 `pwsh -NoProfile -File verify/popover-trap.ps1`，用无头 Chrome 和未显示的 Slint 窗口对照 16 组 220 步。反向移动分别使用 Shift+Tab 和 Key.Backtab 回放，共 440 次比较。覆盖受控与非受控关闭、单按钮、双按钮、正反向 Tab、Escape、自动聚焦开关和外部程序聚焦，逐步比对焦点、开合及事件记录。示例在 `gallery/only-popover.slint`，可开启 `trap` 和 `dual`。该回归不验证操作系统窗口间的焦点迁移或读屏播报。

运行 `pwsh -NoProfile -File verify/popover.ps1` 刷新 Chrome 基准并用 Windows 后台原生程序回放，追加 `-Replay` 可复用基准。默认使用 Winit、Skia Software 与 LCD 文字渲染。100% 缩放下，58 帧共 304 个区域，每个区域的 MAE 须小于 10。Shift+F10 和菜单键额外核对弹层四边及关闭后的触发按钮颜色。宿主背景 TouchArea 的 mouse-x 或 mouse-y 变化时调用 pointer-moved()，清除键盘右键操作产生的悬停色。结果在 `.local/text-lcd/popover`。同一程序追加 `-Replay -RenderProfile text-control` 关闭 LCD 后，右键箭头覆盖文字的两个区域分别由 6.4333 和 4.0017 升至 11.9417 和 10.7600，按原阈值返回失败。该结果只适用于对应渲染配置。原版查看器需显式指定 `-RenderProfile viewer`，可能激活窗口。

原版 Slint 分发路径运行 `pwsh -NoProfile -File verify/popover-dispatch.ps1`，加 `-Replay` 可复用 React 截图。Windows 100% 浅色 LTR 与深色 RTL，共 6 组 58 帧。点击、悬停和右键分别测试小号普通、中号反色和大号品牌色弹层。向 Slint 窗口分发事件并核对标题，再截取原生窗口。测试不会移动系统鼠标，不覆盖系统指针路由。窗口失焦会触发断言中止。完整回放中打开状态和焦点均匹配。

箭头按 React 的旋转正方形、主题小圆角及双层背景绘制。纯文字按钮直接在可用宽度内居中，右键触发后暂停悬停外观直至移动或关闭。运行 `pwsh -NoProfile -File verify/buttons.ps1 -StaticOnly` 回归 720 个按钮区域。原 46 帧弹层截图对照中，248 个区域有 246 个低于 MAE 10。右键箭头覆盖触发文字的两个区域从同一路径改动前的 18.1017、18.49 降至 11.9417、10.76。

完成窗口回放后运行 `node reference/popover.cjs --grayscale` 和 `python reference/popover.py --dispatch --diagnose`，另存关闭 Chrome LCD 字体渲染的 22 处箭头对照。上述两处降至 8.1033、8.2983。该结果只用于定位字体渲染影响，原版分发路径的 RGB 断言仍失败。尚未验证多层弹层、跨窗口 Portal、任意触发内容及多档 DPI。

### Listbox、Option 和 OptionGroup

设置 `disable-auto-focus` 可让列表初始没有活动项。鼠标按下时隐藏键盘轮廓，再次使用键盘时恢复，包括交给父级处理的按键。受控模式下由宿主根据 `option-select(index, value, selected)` 应用选择请求。

标准列表和 RListboxProvider 自定义布局共用 `focus-visible-index`，值为 -1 时隐藏焦点框。运行 `pwsh -NoProfile -File verify/listbox-focus.ps1` 在解释器与 Rust 编译版中重放 Chrome 的 2,240 个快照。仅验证解释器时运行 `node reference/listbox-focus.cjs`。测试分别切换自动聚焦、受控选择、单选与多选、LTR 与 RTL，逐步核对焦点、活动项、焦点框、实际选择及回调请求。

运行 `./gallery.ps1 listbox` 查看，`./verify/listbox.ps1` 重放。RListbox.items 为 ListOption 模型，包含 value、text、disabled、selected 和 group。连续相同的非空 group 合并显示组名。单选由 selected-index 记录，多选由各项 selected 记录，非受控多选需要可写模型。controlled 模式下宿主通过 option-select(index, value, selected) 回写选择，active-change(index) 单独报告活动项。模型顺序变化后宿主应同步索引。

默认单选从已选项开始，多选从首项开始。方向键可以聚焦禁用项，激活禁用项不改变选择。Home 和 PageUp 到首项，End 和 PageDown 到末项，Enter 和空格触发选择。复选框、单选勾号和键盘轮廓使用 Fluent 主题与图标。

Windows 100% 下浅色 LTR 和深色 RTL 分别验证分组与平铺、单选与多选，共 8 组 176 帧。逐步核对活动索引、实际焦点、选择位和回调顺序。首帧要求窗口已绘制，逐帧检测列表非空，并单测焦点上下边。2816 个区域最大 MAE 1.9323。

### 受控列表与 Windows 辅助功能

运行 `./gallery.ps1 listbox-scroll` 和 `./verify/listbox-scroll.ps1`。12 个选项显示在 164px 高的窗口区域，测试平铺和三组布局。首次布局后滚到活动项，保留 2px 的焦点轮廓空间。scroll-top 和 scroll-height 分别报告纵向偏移与内容高度。示例的宿主拒绝 File 12 的选择请求，活动项仍可移动到它，其他可用项正常回写。Windows 100% 下 8 组 168 帧逐步对照 React 的偏移、总高度、焦点、选择和回调。裁剪后只统计可见区域。

运行 `./verify/listbox-uia.ps1`。Slint 1.19.1 使用 list、list-item、accessible-item-selected 和 accessible-delegate-focus，Windows UI Automation 读取列表名称、条目顺序、启用状态、焦点和 SelectionItemPattern。5 项 × 4 步 × 单选和多选共 40 条记录。禁用项不提供选择接口，Selected 留空。Windows 原生 ListItem 与网页端 option 和 menuitemcheckbox 的角色体系不同。未实测屏幕阅读器朗读、动态替换数据、滚轮与触摸滚动、多档缩放和大规模虚拟化。

### List 和 ListItem

用 `./gallery.ps1 list` 预览，`./verify/list.ps1` 复测。RList.items 接收 ListRecord 数组。selection 可为 none、single 或 multiselect。单选绑定 selected-index，多选使用各项 selected。controlled 开启时，宿主通过 selection-change 回写。navigation 支持 none、items、composite，后者提供 enter-item 入口，复杂子控件的焦点仍需宿主处理。

点击文本或按 Enter 时先触发 action，prevent-selection 返回 true 可取消随后的选择。启用选择时，空格和复选框仅走选择路径。示例中 Assets 禁止选择，仍可执行行操作。Review 的行操作取消选择，空格仍能选择。Tab 离开后重新进入会记住活动行。

Windows 100% 下浅色 LTR 和深色 RTL，各覆盖两种导航配置及三种选择配置。12 组共 356 帧，按步核对逻辑焦点、选择与回调顺序。4808 个区域最大 MAE 2.0329。包括从复选框移回行时的系统焦点轮廓。此测试限于文字行和内置复选框。Slint 用共享 FocusScope 及 check-focus 表示复选框焦点，尚未验证独立子焦点的读屏语义、任意嵌套控件、多档 DPI 和受控回写。

### List 行内操作

运行 `./gallery.ps1 list-actions` 体验编辑、复制、删除三个图标按钮。示例只记录回调，不修改文件。通过 ListRecord.actions 传入 ListAction 数组，包含操作 ID、可访问名称、图标及禁用状态。使用 composite 导航，监听 action-click(value,id)。行内按钮独立于行选择，Assets 禁止选择且禁用复制。

右方向键从行进入首个可用操作。左右键按布局方向移动并跳过禁用项，Home 和 End 到达首尾可用项。Esc 返回行，上下键切换行。Tab 离开列表，Shift+Tab 返回记忆行。DataGrid 保留组内 Tab 导航。subtle 按钮图标悬停和按压使用 colorNeutralForeground2BrandHover 和 colorNeutralForeground2BrandPressed，文字保留中性色。

运行 `./verify/list-actions.ps1` 对照 React v9，追加 `-Replay` 使用已采集的 React 帧。Windows 100% 下使用不激活、置底的 Winit + Skia Software LCD 验证窗口，直接派发 Slint 事件。三种选择模式分别测试浅色 LTR 和深色 RTL，共 204 帧，逐步断言焦点、选择和事件顺序。5,744 个区域最大 MAE 2.4653，阈值为 10。另对 84 个键盘聚焦按钮的四角、直边和内部图标分别计算 MAE，每组均要求小于 10。100% 缩放下对小号按钮的 2px 圆角焦点描边补偿外缘覆盖后，圆角平均误差从 15.2083 降至 6.0694，最大 6.5833。直边最大误差为 0，内部图标最大 MAE 2.9874。分区数据位于 `.local/list-actions/focus-parts.csv`。

追加 `-DpiPercent 125` 或 `-DpiPercent 150` 独立采集对应缩放下的 Chrome 和 Slint 截图。每次只跑一档，构建跟踪 SLINT_SCALE_FACTOR，回放前检查 Slint 缩放值，输出到 `.local/list-actions-125` 或 `.local/list-actions-150`。脚本在逻辑坐标派发输入，按物理像素核对截图尺寸和误差。125% 时，24px 纯图标按钮内的 20px SVG 对应 25 个物理像素，左右和上下边距各 2.5 个物理像素。将留白包含在源图区域内并按两倍分辨率采样，避免图标起点取整。5,744 个区域的超差数从 2,847 降为 0，84 个焦点图标的最大 MAE 从 25.521 降至 1.8724。此设置会增加该尺寸图标的栅格缓存，进程实测见下表。150% 下 5,744 个区域最大 MAE 为 1.304，84 个焦点按钮的圆角、直边和图标最大 MAE 分别为 3.48、0.1923 和 1.4502。此轮截图范围为固定行和图标按钮，任意插槽及读屏仍需验证。

#### 125% 纯图标按钮内存

Windows 下运行 `python verify/icon-memory.py`，需要 Python 的 psutil 和本仓库 Windows LCD 构建环境。脚本在 `.local` 从当前按钮源码生成仅供验证的采样开关，正式组件接口不变。相同调试二进制、Winit + Skia Software、600×600 物理像素窗口，普通和双倍采样按正反序交替，四轮共 24 个独立进程串行运行。每个进程首帧后交替改色重绘 60 次，复用编辑、复制、删除三个 SVG。每次采样均持有一张快照。原始字节记录在 `.local/icon-memory.csv`。

#### 按钮反复创建和清空

运行 `python verify/icon-memory.py --cycle`，每种配置分别以正序和反序启动独立进程，连续 30 轮将按钮数从 0 改为指定数量再改回 0。追加 `--cycles 120` 单独延长 100 个按钮组。每轮检查初始化累计数、各按钮像素和清空后的全白快照。输出为 `.local/icon-cycle.csv` 和 `.local/icon-cycle-120.csv`。奇数帧显示按钮，偶数帧清空，帧 0 为空窗口基线。

动态列表使用 `RList.replace-items(next, previous-to-next)`。每行使用唯一且稳定的 value，第二个参数按旧索引提供新索引，删除填 -1。例如 [A,B,C] 替换为 [C,A] 时传 [1,-1,0]。普通 items 赋值仍按索引定位。行内操作使用行内唯一且稳定的 id。换位时按 id 恢复按钮焦点和键盘焦点框状态。删除焦点行、删除或禁用焦点按钮会清除焦点。操作换位时由定时器逐个查找，恢复焦点需要后续事件循环。非受控单选同步重定位，受控单选由宿主提供新索引，多选随新记录提供 selected。运行 `pwsh -NoProfile -File verify/list-replace.ps1` 在后台核对三种选择模式下的 123 步，覆盖行和按钮重排、按钮激活、删除、禁用及清空。对照按钮的 :focus-visible 状态，不测焦点框像素。追加 `-Replay` 使用缓存的 React 数据。

### Carousel 轮播

运行 `./gallery.ps1 carousel` 或 `./gallery.ps1 carousel-images`。默认展示循环宽幅导航，支持拖动、前后切页、直接点选和播放暂停。默认播放间隔 4000 毫秒。Tab 进入导航组时聚焦当前页，左右键按布局方向移动焦点，Home 和 End 定位首尾，Enter 或空格确认。非循环到达边界时，对应箭头禁用，点击箭头到达边界会把焦点交给反向箭头。

按需导入 base/carousel.slint。RCarousel 接收 slides、labels 和可选 thumbnails，缩略图须按页一一对应。active-index 从零开始，controlled 打开后由宿主响应 index-change(index,reason) 回写。playing 和 playback-change 控制播放状态。wide 切换两种行内布局，brand 切换指示器颜色，rtl 翻转布局与方向键。reduced-motion 关闭滑动补间。RCarouselViewport、RCarouselSlider 和 RCarouselCard 支持插入内容。

- `./verify/carousel.ps1` 比较圆点导航。
- `./verify/carousel.ps1 -Images` 比较缩略图导航。
- `./verify/carousel-motion.ps1` 分别在 LTR 和 RTL 下验证拖动、播放一次、暂停及等待超过一个间隔后的页码和事件。

Windows 100% 下每种导航各测浅色 LTR 和深色 RTL，普通行内非循环与宽幅循环共四组。每种导航 72 帧，760 个区域，最大 MAE 8.0713。逐步检查逻辑焦点、页码和事件顺序。图片使用同一份本地 landscape.svg。缩略图的 ButtonFace 背景与焦点框依据Chromium 的默认按钮样式实现。移动过程只检查事件和终点。滑动曲线、拖动惯性及循环跨边界过渡仍与 Embla 有差异。尚未验收受控回写、读屏播报及多档 DPI。CarouselProvider 尚未独立实现。

#### 叠加导航

| React layout | Slint 配置 | Gallery 参数 |
| --- | --- | --- |
| overlay | overlay 开启，wide 和 expanded 关闭 | carousel-overlay |
| overlay-wide | overlay 和 wide 开启 | carousel-overlay-wide |
| overlay-expanded | expanded 开启 | carousel-overlay-expanded |
| overlay-expanded 配合缩略图 | expanded 开启并提供 thumbnails | carousel-overlay-images |

使用 `./gallery.ps1 carousel-overlay-expanded` 热预览。叠加时视口使用全部高度，展开模式的前后按钮垂直居中，播放按钮位于逻辑起始侧底部。空白区允许拖动穿过导航层。只需开启 expanded 即可切换到展开布局。

分别执行 `./verify/carousel.ps1 -Overlay` 和 `./verify/carousel.ps1 -Overlay -Images`。每轮使用 360 × 180 视口，测三种布局的浅色 LTR 和深色 RTL。逐帧确认 React 按钮占位没有重叠，焦点装饰不计入占位，视觉误差包含完整焦点框。覆盖固定四页，未测窄窗口溢出。

`./verify/carousel-motion.ps1` 从导航控件之间的空白处开始拖动，覆盖宽幅行内与三种叠加布局的两个方向。`./verify/carousel-motion.ps1 -Reset` 在展开模式启用 1200 毫秒自动播放，约 700 毫秒后手动切页，分别使用下一页按钮和导航点。旧时限过后应停在手动所选页，新的间隔到期后自动前进一页，暂停后再等 1500 毫秒确认没有额外事件。两个方向均通过。
 Windows 100% 下，圆点和缩略图叠加导航各测 112 帧、1200 个区域。最大 MAE 分别为 3.9722 和 3.8347，均低于 10。

#### 等宽多卡分组

运行 `./gallery.ps1 carousel-groups`。示例用 360px 视口展示七张宽 104px 的平面卡片。自动分为三页，中间页左右各露出 24px 相邻卡片，最后一页贴齐内容末端。

RCarousel 的 card-width 为 0px 时每张卡片占满视口。group-size 为 0 时按可容纳的卡片数自动分组，正整数指定每次滚动的卡片数量。align 支持 start、center 和 end，whitespace 开启时允许首尾留白。page-count、active-index、index-change、labels 和 thumbnails 均按页计算。视口能容纳全部内容且关闭留白和循环时只有一页。固定分组下，多个页码可能对应同一个滚动位置，仍可独立选中。循环时按较短距离跨越首尾，拖动时整组卡片共用一个偏移量。

运行 `./verify/carousel.ps1 -Groups`。Windows 100% 下八种配置各测浅色 LTR 和深色 RTL。合计 104 帧、1420 个区域，最大 MAE 1.1777。逐步核对焦点、所选页、事件顺序及可见卡片边界。边界使用 Slint 截图的背景色变化位置与 React DOM 的取整坐标比较。测试为等宽平面卡片，覆盖自动分组、固定 1 至 3 张、首尾留白及循环回绕。本组未测视口连续缩放，未逐帧验证滑动轨迹。

#### 浮起轮播

运行 `./gallery.ps1 carousel-elevated` 预览。RCarousel.elevated 对应 React appearance="elevated"。组件内侧按 spacingHorizontalL 留出 16px，外侧间距由父布局设置。示例使用 392px 外框和 360px 内容区，保持与平面示例相同的内容坐标。卡片使用 borderRadiusXLarge 和 shadow16，两卡之间使用 spacingHorizontalXXL。圆角只裁切内容，外框负责裁切轨道，卡片阴影可以延伸进留白。自动分组计入卡片间距，轨道末端没有额外间距。

使用 `./verify/carousel.ps1 -Elevated` 验证。React 端等待滑块和卡片的 transform 连续五帧稳定，以免循环回绕尚未完成就截取画面。首帧和返回首页后的卡片坐标必须一致。六组等宽配置分别测浅色 LTR、深色 RTL，包含自动和固定分组、不同对齐方式、留白与循环。Windows 100% 共 74 帧、1563 个区域，含上下阴影、左右留白、间距、圆角和导航按钮。最大 MAE 2.2954，阈值 10。此测试限于行内导航与实色卡片，未覆盖图片裁切、浮起与叠加布局组合和动画中间帧。

#### 异宽卡片和视口变化

运行 `./gallery.ps1 carousel-mixed`。RCarousel.card-widths 接受按卡片顺序排列的逻辑长度数组，例如 `[88px, 152px, 112px, 180px, 96px, 100px, 156px]`。宽度限制为视口宽度以内，缺失或非正值使用 card-width 的规则。直接替换数组会触发重算，宿主原地更新模型内容后可调用 refresh-widths()。Slint 端按指定宽度计算，尚未从任意子组件自动测量内容宽度。first-card-index 表示当前组第一张卡片的零基索引，group-count 表示本组张数。侧边露出的相邻组卡片不计入本组。

自动分组按顺序累加宽度和间隙，遵循 Embla 的 2px 容差。示例前三张卡片总宽 352px，平面视口从 349px 增至 350px 时，首组由两张变成三张。固定分组按张数截断，使用每组实际跨度计算对齐。异宽布局每批处理最多 64 项，组装完成后更新起点和分组数组。等宽布局沿用直接计算。

- `./verify/carousel.ps1 -Mixed` 在 Windows 100% 测试 12 组平面和浮起布局，涵盖浅色 LTR、深色 RTL、自动与固定分组、首尾留白、循环和三种对齐。通过 React announcement 回调读取分组，逐步核对页码、焦点、事件、首卡索引与本组张数。72 帧、1302 个区域通过，最大 MAE 2.0811。
- `./verify/carousel.ps1 -Resize` 在同一窗口改变轮播内容区宽度，依次为 360、349、350、351、280、261、262 和 360px。四组共 32 帧、549 个区域通过，最大 MAE 3.6146。此项仅测首页离散宽度变化，未测连续拖动窗口、非首页缩放、超过 64 张卡片或多档 DPI。

### 菜单链接和分段操作

运行 `./gallery.ps1 menu-split` 试用 Guide、Save / Copy 和 Build / Run。RMenuActionList 提供独立列表的焦点管理。RMenuPopover 复用相同的行布局和分段方向键规则。MenuEntry.href 非空时可使用 RMenuItemLink。监听 navigate(url) 处理实际跳转，invoked(id) 仍会报告命令标识。示例使用页内锚点并阻止默认跳转，不会打开外部页面。

将相邻两条命令的第二条标为 split-end，RMenuSplitGroup 会把它们排在同一行，按第二条文字宽度预留空间。每条保留独立的焦点和禁用状态。左右键在同组操作间移动，RTL 镜像方向。上下键按操作顺序移动。Home 和 End 到达首尾。Enter 和空格可激活链接或命令。禁用命令可聚焦但不执行，禁用链接仅悬停时不会夺取焦点。

运行 `./verify/menu-split.ps1`。测试在独立桌面向 Slint 发送指针事件和 Windows 键盘消息，不移动桌面鼠标。链接可通过首字符搜索获得焦点，聚焦后输入其他字母不会继续跳转。传入 `-Scale 125` 测试 125% 缩放，可用 `-Replay` 复用该档浏览器截图。Windows 下浅色 LTR、深色 RTL 分别测试 Copy 可用和禁用。每档四组共 200 帧，逐步断言焦点与事件顺序。每档 2440 个区域，100%、125%、150%、175% 和 200% 下最大 MAE 分别为 4.6477、4.0756、4.4184、4.9030 和 3.8974，均低于阈值 10。每档另查 8 处静态分隔线，单通道最大差值不得超过 2。浏览器坐标仅在转换为物理像素时取整。已复测 menu-choice、menu-scroll 和 cascade。分段子菜单、系统链接打开、读屏和 200% 以上缩放尚未验收。

通过 `MenuEntry.sub-text` 添加第二行文字。默认主题下行高由 32px 增至 46px。分段操作共用较高一侧的高度，链接保持单行。单色图标可通过 `MenuEntry.icon-path` 传入 20 × 20 视图中的 SVG 路径命令。非空时优先使用路径，否则使用 `icon`。移出时即使焦点保留也会恢复常规图标颜色。

运行 `pwsh -NoProfile -File verify/menu-split.ps1 -Multiline -Scale 125`。每档检查 200 帧、3440 个区域，包括副标题、快捷键和图标。最后一次移出时，两个渲染端的图标像素都必须分别恢复到初始值。100%、125%、150%、175% 和 200% 下最大区域 MAE 分别为 5.6868、5.3242、6.7532、5.5858 和 6.8032。

### MenuTrigger 与焦点返回

运行 `./gallery.ps1 menu-trigger`。从 `base/menu-trigger.slint` 导入 RMenuHost 和 RMenuTrigger。窗口内容最外层用一个 RMenuHost 包住所有兄弟控件，使 Escape 关闭后的悬停状态能在指针直接跳到其他区域时清除。未包裹时仍能打开菜单，但关闭后可能需要移动指针才恢复悬停底色。

RMenuTrigger 支持普通按钮、arrow 箭头按钮、open-on-context 右键定位、open-on-hover 延时打开、禁用态及 open-change、invoked、change-value、navigate 回调。鼠标打开会激活首项，键盘操作显示焦点框。链接导航由宿主处理。触发器当前组合 RFluentButton，尚未覆盖任意自定义触发子元素。

RMenuTrigger 展开时，Tab 关闭菜单并移到下一控件，Shift+Tab 移到上一控件，Escape 将焦点还给触发按钮。组合控件可保持 RMenuPopover.traverse-on-tab 关闭，自行处理焦点移动。

启用 `open-on-context` 后，按 Shift+F10 或菜单键以焦点按钮中心为锚点打开菜单。鼠标右键仍以点击位置为锚点。单独按向下方向键、回车或空格不会打开右键菜单。

运行 `pwsh -NoProfile -File verify/menu-traversal.ps1` 对照 React，分别核验 Slint 解释版和编译版在 390 个状态下的焦点与回调顺序，覆盖两种反向 Tab 输入、重新展开、拆分组左右移动和选择。每次按字母都从下一项重新查找。例如依次按 S 和 C，焦点依次移到 Save 和 Copy。链接项获得焦点时不发起字母查找。在 Guide 上按回车或空格时，测试将浏览器地址片段与 Slint 的 navigate 回调参数对照，并检查调用记录和激活后的焦点。禁用链接保留焦点且不导航。设置为持续展开的菜单在导航后保持打开。

`pwsh -NoProfile -File verify/menu-trigger.ps1` 在 100% 缩放下对照 React 和 Slint，比较打开状态、焦点、菜单项索引、调用顺序与截图。原始结果在 `.local/menu-trigger`，proof.png 左侧为 React，右侧为 Slint。

菜单项选择后是否关闭由 RMenuTrigger 或 RMenuPopover 的 `persist-on-item-click` 及 MenuEntry.persistence 控制。默认 inherit-policy 继承菜单设置，复选项与开关默认保持打开。keep-open 和 dismiss 可以单独指定。示例的 persist 模式中，New 可连续执行，Copy 执行后关闭并返回触发按钮。

`verify/menu-trigger.ps1` 默认重新采集 React 基准，再用 Slint 1.19.1 Window.dispatchEvent 将指针与按键直接送入 Winit + Skia Software 原生窗口。按键值取自 Slint Key，截图仍读取实际窗口。八种情形共 102 帧、612 个区域，逐帧核对事件顺序，每个区域的 RGB 平均绝对误差须小于 10。浅色和深色下还会逐边检查键盘打开的右键菜单，React 基准左上角为 (88, 49)，尺寸为 196 × 144。已有同版本基准时可单跑 `pwsh -NoProfile -File verify/menu-trigger-native.ps1`。测试期间切换活动窗口仍可能影响焦点。可选 -WindowMessages 通过 Windows 消息交叉验证，-PhysicalPointer 会移动系统鼠标，检测到用户移动时停止。默认路径不移动系统鼠标。

### DataGrid 单元格和按列排序

从 `base/data-grid.slint` 导入 RDataGridCell、RDataGridHeaderCell、RDataGridSelectionCell 和 GridCellFocus。三个组件与 Table 共享绘制实现，组合行和表头均已使用。列索引从 0 开始，不含选择列。

- RDataGridCell 按 column 从 cells 读取内容，boxes 匹配时使用对应列宽，否则均分 available。独立使用可选 cell、group 或 none。group 通过 enter-group 请求宿主把焦点移入操作组，完整网格的操作组由 RFluentDataGrid 管理。
- RDataGridHeaderCell 同时检查 grid-sortable 与 comparable。RFluentDataGrid 的 sortable-columns 可禁用指定列，例如 `[true,false,true]`。省略的列默认允许比较。全局 sortable 关闭时所有列均不可排序。实际数据排序由宿主处理。
- RDataGridSelectionCell 根据 header、selection、row-selected、all-selected 和 some-selected 选择单选、多选、部分选中或隐藏。change 返回请求的新值，宿主更新模型。

`node reference/grid-cells.cjs` 检查独立组件。运行 `pwsh -NoProfile -File verify/grid.ps1 -Partial` 比较 React 和原生网格中可排序列与静态列共存时的键盘和点击操作。已有对应 React 基准时，可用 `pwsh -NoProfile -File verify/native-replay.ps1 -Suite grid-partial` 直接重放，另支持 table-select、grid、grid-actions、grid-modes、grid-plain 与 menu-trigger。测试对疑似窗口失焦的场景最多完整重放两次并输出警告。复现焦点问题时应检查警告及各步标题。

### SplitNavItem

运行 `./gallery.ps1 nav-split`。RSplitNavItem 可从 base/nav-split.slint 单独导入，也可以通过 RNav 的 NavLink.split 配置主项或子项。action、menu、toggle 是按钮的无障碍名称，空字符串省略对应按钮。可设置独立图标、提示文字和初始 checked。使用提示时将 window-width 和 window-height 绑定到窗口尺寸。抽屉与导航都转发 secondary(value,kind,checked) 和 split-focus(value,index)。主导航激活走 item-select。菜单按钮发出请求，由宿主提供菜单内容和定位。可见按钮按操作、菜单、切换顺序分配索引，主项为 0，失焦为 -1。

`pwsh -NoProfile -File verify/nav-split.ps1` 重新采集 React 和 Slint 原生窗口，验证 Tab、Enter、空格、指针悬停、点击、选中、切换值、焦点与事件顺序。八组测试覆盖三按钮共存和每个按钮单独使用，含左右布局、浅深色及两种密度。嵌套子项和提示见下方专项对照。

在 `NavLink.split` 上设置 `toggle-controlled: true` 后，`checked` 由宿主维护。键盘或鼠标切换只通过 `secondary(value,"toggle",next)` 请求新值。分别设置 `action-disabled-focusable`、`menu-disabled-focusable` 和 `toggle-disabled-focusable`，可以让对应按钮保留焦点和行悬停背景，同时阻止操作。普通按钮的 `pointer-over` 只表示指针是否位于命中区域，`over` 还受可用性和代理悬停影响。

运行 `pwsh -NoProfile -File verify/nav-split.ps1 -States` 对照固定未选中、固定选中、全部辅助按钮可聚焦禁用，以及逐个或全部普通禁用，覆盖 LTR 浅色与 RTL 深色。14 组 214 个状态、1284 个区域通过，最高区域 MAE 为 2.0446，阈值为 10。

在 `NavSplit` 中用 `action-disabled`、`menu-disabled`、`toggle-disabled` 分别禁用按钮。普通禁用保留占位和行悬停，Tab 与 Shift+Tab 跳过该按钮，点击会清除行内焦点。对应的 `*-disabled-focusable` 保留焦点能力。两种禁用均不触发辅助命令。测试包含从导航移出并反向返回。

运行 `pwsh -NoProfile -File verify/nav-split.ps1 -Dynamic` 检查聚焦时禁用、空格抑制、双向 Tab 跳过、恢复后重新激活，以及受控固定按钮三次请求和延迟回写。8 组 114 个状态、684 个区域通过，最高区域 MAE 为 2.0446。对照图在 `.local/text-lcd/nav-split-dynamic/proof.png`。

更新现有项时，使用 `nav.entries[i] = entry` 原位更新，整体替换列表可能重建行并丢失焦点记录。在刻意保留按钮焦点的外部表面，宿主应在指针按下时调用 `RButtonInput.pointer-down()`（从 `base/fluent-buttons.slint` 导入），这样会隐藏键盘焦点框，下一次键盘激活时恢复。示例见 `gallery/only-nav-split.slint`。

四套脚本默认用 Windows 后台 Rust 窗口和 LCD 渲染，`-Replay` 复用已采集的 React 数据。结果在 `.local/text-lcd/nav-split`、`.local/text-lcd/nav-split-states` 和 `.local/text-lcd/nav-nested`。

运行 `./gallery.ps1 nav-nested` 查看分类内的分离式子项。子项选中时使用加粗文字，不绘制顶层蓝色标记。辅助按钮支持键盘聚焦、悬停提示和 Escape 关闭。运行 `pwsh -NoProfile -File verify/nav-split.ps1 -Nested` 对照四种组合，逐帧检查焦点、切换状态、事件、父分类、子项、按钮与提示区域。共 68 帧、520 个区域。此项覆盖普通分类容器，滚动抽屉另见下方专项对照。



### 滚动抽屉中的提示

运行 `./gallery.ps1 nav-edge`。将鼠标从行文字移到右侧固定按钮，滚动至末行后重复操作。RNavDrawer 在滚动视口外绘制提示，并按窗口宽度限制横向位置。抽屉放在窗口原点，available 和 available-height 分别绑定窗口宽高。列表滚动、抽屉开合或分类切换会清除提示。未配置页脚时，内容末端保留 25px。支持 scroll-offset、scroll-to-top()、scroll-to-bottom()。当前匹配 Chrome 对照中的隐藏滚动条，滚轮可用，未提供可拖动滚动条。未验证提示跨窗口、触摸及非整数缩放。

`pwsh -NoProfile -File verify/nav-edge.ps1` 采集 4 组 React 基准并驱动 Slint 窗口。React 直接设置滚动位置，Slint 派发滚轮事件。测试逐帧核对滚动距离、标题分隔线、内容区、首末行按钮、提示、移开后的区域及伸出抽屉的部分。Windows 100% 缩放下 24 帧共 148 个区域。对照图与结果在 .local/nav-edge。已有基准时分别运行 `./verify/native-replay.ps1 -Suite nav-edge` 与 `./verify/native-replay.ps1 -Suite nav-drawer`，后者覆盖普通抽屉开合、选择与焦点移动。

### FlatTree 和树项布局

### 树行内操作

运行 `./gallery.ps1 tree-actions` 查看行内编辑和删除示例。TreeNode.actions 接收 TreeAction 列表，每项提供 value、label、icon 和可选 disabled、disabled-focusable。label 用作按钮的无障碍名称。操作区显示期间替换 aside，按需创建 24 × 24 逻辑像素的 subtle 图标按钮。RFlatTree.action-invoked(rowValue, actionValue) 通知宿主，示例仅显示最近事件。

TreeNode.action-visibility 使用 TreeActionVisibility.automatic、shown 或 hidden。自动模式按悬停和键盘焦点切换，常显模式保留操作区，隐藏模式保留 aside 并跳过按钮导航。RFlatTree.action-visibility-change(rowValue, visible) 在自动显示意图改变时通知宿主，受控模式仍由宿主决定是否更新属性。此回调合并连续相同意图，不提供 React DOM 原始事件。若当前聚焦的按钮被隐藏，取消按压并清除焦点，避免松开空格后触发命令或让 Enter 落到所属行。

Gallery 支持 alpha-visibility 和 beta-visibility 分别设置两行。运行 `node reference/tree-actions-controlled.cjs` 验证两种阅读方向的鼠标、键盘和操作区被移除时的行为。运行 `pwsh -NoProfile -File verify/tree-actions-pixels.ps1 -Controlled` 验证常显、交换、隐藏行焦点及右键跳过。三档缩放每档 32 对图、144 个区域，输出在 `.local/tree-actions/controlled-<缩放百分比>`。

Tab 从行进入操作区。普通树左右键循环，treegrid 设为 true 后右键还可从叶节点进入操作区。左右键按阅读方向移动，Enter 或空格执行操作。focused-action 为当前操作的零基索引，未进入时为 -1。键盘焦点由树管理。

运行 `node reference/tree-actions.cjs` 在后台比对 React 的行、操作焦点和回调序列，使用浏览器实测按钮中心点击原生控件。覆盖普通树和 treegrid、LTR 和 RTL、标准及紧凑尺寸。普通禁用项不参与键盘导航，点击只让所在行获得焦点。disabled-focusable 允许禁用项获得焦点，仍禁止执行。整组普通禁用时 Tab 跳出树。Shift+Tab 从操作区回到所在行，在同一行再次 Tab 会优先恢复之前的按钮。Gallery 可用 disable-edit、disable-delete 和 focusable-delete 切换测试状态。

当前仅支持图标按钮列表，单次导航最多同步检查 512 个候选项。任意自定义操作内容尚未完整验收。

运行 `python reference/tree-actions-uia.py` 在独立 Windows 桌面验证树行和按钮的焦点。RFlatTree 先按行索引委托焦点，RTreeItem 再委托给选择框或行内按钮。选择模式开启时选择框占第一个索引，按钮索引顺延。关闭选择模式时不创建选择框无障碍节点。Slint 1.19.1 原版 Winit 仅跟随第一层委托。要让 Windows UI Automation 识别行内按钮焦点，宿主需要启用 slint/accessibility 并使用 `tools/windows-lcd.py` 生成的本地 Winit 适配。验证覆盖 LTR、RTL 下的启用按钮、禁用按钮、单选、多选、复选与按钮共存五种组合，共 80 个状态。检查所属行、名称、焦点、按钮启用状态及选择框的选中与部分选中状态。Gallery 的 selectable 属性可开启组合示例。未验证实际屏幕阅读器播报。

运行 `pwsh -NoProfile -File verify/tree-actions-pixels.ps1`，在 Windows 独立桌面用 Winit 和 Skia Software 渲染 Gallery。脚本依赖Rust、Slint 1.19.1 对应的 Cargo 缓存、Chrome、reference 的 npm 依赖和 Python Pillow。可传 `-DpiPercent 125` 单测。按住行内按钮时，整行使用按压色，松开后恢复悬停色。浅深主题、LTR/RTL、两种尺寸各覆盖静止、行焦点、两个按钮焦点、悬停、按住和释放。100%、125%、150% 分别核对实际物理尺寸，每档 144 对图，704 个区域。检查首行、行外三逻辑像素的焦点框、尾部区和每个可见按钮，沿用树控件 RGB 平均绝对误差小于 10 的标准。输出见 `.local/tree-actions/<缩放百分比>/scores.csv` 与 `proof.png`，左侧 React，右侧 Rufluent。示例覆盖启用、普通禁用和可聚焦禁用图标按钮。对普通禁用按钮分别检查从键盘焦点切换到点击、纯鼠标点击两条路径。前者保留行焦点框，后者不显示焦点框，两者按住期间均显示整行按压色，不触发命令。未覆盖所有自定义主题。

### 树行导航

运行 `./gallery.ps1 tree`。从 base/tree.slint 导入 RFlatTree、TreeNode、RTreeItem、RFlatTreeItem、RTreeItemLayout、RTreeItemPersonaLayout。rows 是宿主提供的可见行顺序。level 从 1 开始，parent-index 是可见父行的零基索引。open-change(value,open) 请求宿主更新分支和可见行，invoked(value) 通知叶项激活。示例保留已折叠祖先下的子分支状态。普通布局提供前后图标和附注，人员布局支持头像、姓名和描述。
- RFlatTree 将 Alt + ← 和 Alt + → 交给宿主处理，保持节点焦点和展开状态。运行 `node reference/tree-history.cjs` 在后台对照 React FlatTree，逐键检查 LTR、RTL 下的焦点、展开分支和可见行数，并确认宿主能收到快捷键。另验证连续首字母、跨层级回绕、修饰键、数字、下划线、25 种空白及 Unicode 大小写边界。


按锁定 React 版本，左右排版均用右方向键展开或进入首个子项，左方向键收起或返回父项。上下移动，Home 和 End 跳转，Enter 激活。在未启用选择时空格不切换展开状态。选择模式见下节。当前尚未覆盖行内操作、按前缀查找、长列表虚拟化和完整树形辅助技术语义。Slint 暂用 list 与 list-item。

`pwsh -NoProfile -File verify/tree.ps1` 采集实际 React FlatTree 与 Slint Gallery。Windows 100% 下四种组合的 76 个焦点、展开状态和可见行数检查通过。1,436 个区域中两处超过 RGB MAE 阈值 10，命令保留非零退出。深色小号 Studio 悬停和点击的 RGB MAE 为 10.8383，灰度 MAE 为 5.8635。对于该 React 区域，即使逐像素选择最佳中性灰，RGB MAE 仍至少为 9.7544。此诊断不改变验收阈值。见 .local/tree/font-diagnostics.csv。

Windows LCD 路径使用独立的 tree-lcd 程序。它读取与原生 Node 回放相同的按键和指针坐标，向自己的 Slint 窗口派发事件。PowerShell 在截图前后分别核对标题中的焦点、展开项、行数或勾选状态。窗口疑似失焦时从该用例第一步重新执行，最多三次，仍不一致则失败。测试中出现过间歇性失焦，原因尚未确定。

| 命令 | 交互状态 | LCD 通过区域 | 最大 RGB MAE |
|---|---:|---:|---:|
| `./verify/text-lcd.ps1 -Tree tree` | 76 | 1,436 | 2.9298 |
| `./verify/text-lcd.ps1 -Tree tree-search` | 80 | 1,452 | 2.8860 |
| `./verify/text-lcd.ps1 -Tree tree-select` | 100 | 2,576 | 8.9117 |

树容器使用 Slint 的 tree 角色，键盘焦点委托给当前行。Slint 1.19.1 原版 Winit 将行映射为 Windows ListItem。独立验证工程通过 `tools/windows-lcd.py` 校验并解包固定版本的 Winit，仅将最近无障碍父节点为 Tree 的列表项映射为 TreeItem。多选指示器通过 `accessible-value` 传递 mixed，补丁将该值映射为复选框的 Indeterminate。普通查看器和未采用补丁的宿主仍使用原版映射。部分选中通过可本地化的 `mixed-description` 写入 FullDescription，默认值为 partially checked。装饰图标与重复的行文字不另建节点。

`-Tree tree-select` 同步运行 Windows UI Automation。Rust 测试程序通过 tree-uia 特性按需启用 Slint accessibility。回放向自己的测试窗口发送模拟激活与焦点消息，同时读取 UIA 树、行名称和顺序、HasKeyboardFocus、ExpandCollapse、SelectionItem 与 FullDescription。四组 100 个状态共核验 508 条行记录，其中 254 条为单选。多选直接读取子复选框的 TogglePattern，并与行选择状态和说明交叉核验。实测 On 94 条、Off 152 条、Indeterminate 8 条。结果见对应目录下的 uia-0.csv 至 uia-3.csv。操作系统失焦时仍可能需要整组重试，不能据此推断屏幕阅读器的实际朗读。

以上使用 Windows 100% 缩放和水平 RGB 软件渲染。追加 `-Replay` 复用已采集的 React 数据，追加 `-Control` 关闭 LCD。基础树关闭 LCD 时，深色小号 Studio 悬停和点击均复现 10.8383，开启时均为 0.0274。评分输出分别位于 `.local/text-control` 和 `.local/text-lcd` 的同名子目录，阈值仍为 10。


### 树形单选与多选

运行 `./gallery.ps1 tree-select`。先用 Tab 聚焦，按空格选中折叠的 Studio，再用右方向键逐层展开。取消 Notes 后，Files 取消选中，Studio 变为部分选中。点击选择器只修改选择，点击分支文字只切换展开。将示例的 single 设为 true 可验证单选。

RFlatTree.selection 可选 none、single 或 multiselect。TreeNode.checked 和 mixed 由调用方提供，check-change(value,checked) 发出请求。选择器点击后 focused-index 为 -1，current 保留所在行。单选不会通过重复点选取消。复选框和单选按钮复用 base/selection-indicator.slint，表格继续通过 RTableSelectionCell 使用。

RFlatTree 的 focused-index 表示行焦点，focused-selector 表示选择框焦点，未聚焦时对应值为 -1。行上按下空格立即选择，点击选择框后按空格则在松开时提交。复选框保留焦点，单选框通过四个方向键在可见行间循环选择，RTL 下左右键反向。Home、End 和 Enter 在选择框上不触发行导航。点击行后恢复行操作。

运行 `node reference/tree-select-events.cjs` 在后台与 React 逐步比对行焦点、选择框焦点、展开项、可见勾选状态和选择事件序列，覆盖单选、多选、部分选中、子树折叠和两种阅读方向。

可选模型 base/tree-checks.slint 的 RTreeChecks.items 必须是含折叠后代的完整前序列表，TreeCheck.parent-index 使用完整列表的索引，根为 -1。与可见行的索引分开维护。调用 set-checked(index,value) 指定目标状态，或用 toggle(index) 按执行时的最新状态切换。索引无效时返回 false。忙碌及 committed 回调期间的请求按提交顺序排队，每批最多 32 步，后续批次由定时器执行。单选重复点击已选项不会产生新的 committed。busy 期间保持数据结构、顺序和选择模式稳定。RFlatTree 接入该模型时应绑定 selection-pending 到 checks.busy，并在 check-change 中按节点值映射到完整列表索引后调用 toggle。回调中的布尔值依据当前画面计算，不能预知队列中尚未执行的更新。模型逐项写入，若需原子刷新，宿主可在 committed 回调后统一发布可见行。外部已有选择模型时可直接接管 check-change。

运行 `node reference/tree-select-burst.cjs` 对照 React 的 useHeadlessFlatTree_unstable。98 个节点中连续发出 17 个选择意图，逐次核对提交顺序和全部节点的三态结果。另检查非法索引、指定状态和回调内追加请求。预热耗时单独记录，后续三轮计时含读取全部标记，不含真实窗口绘制。

- `node reference/tree-checks.cjs` 使用锁定版本 createNextFlatCheckedItems 比较 163 节点在 20 次更新后的 3,260 个标记，并验证越界、忙状态与提交次数。
- `pwsh -NoProfile -File verify/tree-select.ps1` 重新生成 useHeadlessFlatTree_unstable 真实交互基准，再对照 4 组 100 帧。Windows 100% 下 2,576 个区域通过，包含选择器中心 16px 区域。结果见 .local/tree-select。此专项没有覆盖非选择模式的两处既有文字差异。

### 树控件首字符查找

运行 `pwsh -NoProfile -File verify/tree.ps1 -Search`，用锁定版 React FlatTree 与原生 RFlatTree 对照。四种浅深色、尺寸及排版方向组合，共 80 个状态和 1452 个区域，焦点与展开状态一致，区域 RGB MAE 均低于 10。结果在 .local/tree-search 下，proof.png 左侧为 React，右侧为 Slint。

按英文字母、数字或下划线，从当前项的下一项开始循环扫描可见行，忽略大小写。每次按键独立匹配，连续按同一字母可轮换焦点。每批最多扫描八行。扫描未结束时，后续首字母、方向键、Home、End、Enter 和可用的空格选择按顺序执行，navigation-pending 表示仍有查找或输入待处理。行数据更新会从当前项重新开始未完成的扫描。失焦、鼠标点击行或选择框、清空数据会取消待处理操作。运行 `node reference/tree-navigation-burst.cjs` 对照 98 行列表的连续按键、焦点及选择事件，并检查原生取消行为。头像存在文字时，传入按当前方向计算的 initials。查找时自动忽略 ECMAScript 定义的前导空白，保留原文和零宽空格。自定义内容可用 TreeNode.search-text 指定查找文本。右到左排版的方向标记只应用于显示。

### 同窗主题对照

运行 `pwsh -NoProfile -File gallery.ps1 theme-grid` 查看树、头像、头像组、选择指示器及徽章的七套局部主题。运行 `pwsh -NoProfile -File verify/theme-grid.ps1` 复测 49 组主题隔离。详见 [主题规范](docs/15-theme.zh-CN.md)。

运行 `pwsh -NoProfile -File gallery.ps1 provider` 查看嵌套主题和显式覆盖。编辑 gallery/only-provider.slint.in 可热更新。运行 `pwsh -NoProfile -File verify/provider.ps1` 检查生成文件、运行时切换和主题隔离。支持范围见 [嵌套主题](docs/15-theme.zh-CN.md#嵌套-fluentprovider)。

### 徽章与计数器验收

运行 `pwsh -NoProfile -File verify/badges.ps1`。锁定版 React v9 在 Chrome 生成基准，Slint 1.19.1 通过 Winit 和 Skia Software 串行截图。当前对照在 100% 缩放下覆盖浅深色、三种 Badge 形状和两种离开办公室状态。计数徽章使用默认圆形。共检查 600 个 Badge、576 个 PresenceBadge、288 个 CounterBadge 可见区域，另核对隐藏项。每个可见区域 RGB MAE 必须低于 10，超标时脚本失败并写出 .local/badges/review.png。比较图左侧为 React，右侧为 Slint。

RCounterBadge 支持数字 count、overflow-count、show-zero、dot 以及优先于生成内容的 children 字符串。486 组独立行为测试逐项对比文本、可见性和高度，宽度允许 1 px 取整差异。这些行为测试不包含每种计数值的视觉对照。普通 count 与 overflow-count 使用 Slint float。需要保留 JavaScript 双精度时使用以下宿主入口。children 用于文字，原生内容槽用于组合多个 Slint 子组件。

#### CounterBadge 双精度数值

在进入 Slint 前将原始 f64 计数和上限交给 [host/counter.rs](host/counter.rs) 的 `counter_value(count, overflow_count)`。它在原精度上比较上限并格式化数字，无 GUI 或第三方依赖。将结果的 display 字符串与 zero 布尔值赋给从 base/badge.slint 导入的 CounterValue，再绑定到 RCounterBadge.precise-value。任一输入变化时重新计算。不要先转为 Slint float 再传回宿主，否则已丢失的信息无法恢复。display 为空时切换回原有数字接口。显式子内容、dot、show-zero 和无障碍标签仍由 Slint 控件处理。zero 独立记录原始数值是否为零，负溢出上限下也能正确隐藏零值。

`./gallery.ps1 counter-precision` 用模拟数据演示零值、溢出、小数和科学计数法，无需编译 Rust。执行 `./verify/counter-precision.ps1` 编译独立探针，用原始二进制位传输 70,499 组样本，对照 JavaScript 的比较及字符串化结果，检查六行 Gallery 数据，并将 174 个计数状态与 Chrome 中锁定版 React v9 的文字、可见性、宽高逐项对比。宽度沿用 1px 取整容差，明细保存在 .local/badges/precision.json。抽样通过不代表穷尽全部二进制浮点组合。

#### 自定义徽章内容

运行 `./gallery.ps1 badge-slots` 查看六档尺寸。RBadge 和 RCounterBadge 的 content-width 为负时使用内置内容，非负时使用显式子组件。零宽节点仍占用内容槽，计数为零也会保留自定义内容。通过 label 提供可访问名称。子组件可绑定 foreground、content-family、content-weight 和 content-size 继承外观。rtl 与 icon-after 共同决定图标的物理位置。窄尺寸和 dot 徽章的外框宽度固定，内容过宽时会溢出。

~~~slint
badge := RCounterBadge {
    label: "Unread"; content-width: 16px;
    for n in 2: Rectangle {
        x: n*10px; width: 6px; height: 6px;
        border-radius: 3px; background: badge.foreground;
    }
}
~~~

`node reference/badge-slots.cjs` 核对九套主题、六种尺寸、两种文字方向、三种图标配置、三档内容宽度和普通、零值、溢出、圆点四类状态。3,888 组逐一读取 React DOM 和 Slint 的尺寸、内容起点、图标起点、字号、字重、字体族首选项及文字颜色。Windows 下将 -apple-system 映射为 Segoe UI，未验证具体字体文件。数据保存在 .local/badge-slots/geometry.json。此项验证布局与样式，不覆盖任意子组件的内部图像。

6 px 忙碌图标以实心圆绘制。直径不超过 10 px 的圆形徽章用生成的 128 边轮廓减少小尺寸边缘误差。4 px 和 6 px 多字符计数文字使用字距补偿。多档缩放验收见下文。


#### 徽章多档缩放

Windows 运行 `pwsh -NoProfile -File verify/badge-dpi.ps1`，依次检查 125%、150%、175%、200%。100% 另运行 `pwsh -NoProfile -File verify/badges.ps1`。多档脚本使用 Chrome 的 deviceScaleFactor 和 Slint 的 SLINT_SCALE_FACTOR，分别创建页面和真实 Winit 窗口。静态 Viewer 截图无法确认缩放是否生效，因此使用 PrintWindow 捕获客户区。必须得到 1120×940、1344×1128、1568×1316、1792×1504 的对应尺寸。脚本会短暂显示测试窗口，不更改系统缩放。

每档检查 12 组画面、1464 个区域和 72 个隐藏计数项。沿用逐区域 RGB MAE 小于 10、绘制边界偏移不大于 1 物理像素。报告为 .local/badge-dpi/scores.csv，proof.png 是两端未缩放的代表性裁片。-NativeOnly 只复用已有 React 基准，正式复测省略该参数。-Scales 可传单档。每次运行报告只含选择的缩放。

分数缩放的 PresenceBadge 直接使用已锁定 SVG 中的单路径数据。RBadge 自定义图标可同时传 icon 和 icon-commands，路径坐标系应与图像原始尺寸一致。多路径图标仍可使用普通图像。非整数比例描边通过内外两条路径保留物理像素覆盖。文字基线和字距补偿针对 Windows Segoe UI 以及测试所用字号，其他字体和缩放环境需重新实测。

### TagPicker 标签选择器

运行 `pwsh -NoProfile -File gallery.ps1 tag-picker` 预览。输入 m 查找 Motion，方向键移动，Enter 选择，Escape 收起。输入为空时第一次按 Backspace 定位最后一枚标签，再按一次删除。按钮模式选择后保留展开状态。鼠标删除标签不画键盘焦点框。

`base/tag-picker.slint` 导出 RTagPicker、RTagPickerControl、RTagPickerInput、RTagPickerButton、RTagPickerGroup、RTagPickerList、RTagPickerOption 和 RTagPickerOptionGroup。父组件向 options 传入有序 PickerOption 列表，用稳定的 value 标识条目。相邻同名 group 共享标题。secondary 和 media 提供描述和图标。selected 接受有序 TagEntry 列表。宿主收到 option-select(value) 和 dismiss(value) 后更新选中模型以及对应选项的 selected 字段。query、open 支持双向绑定。输入触发 edited(query)，内置前缀匹配只改变活动项，列表过滤由宿主完成。独立示例的模型只演示三项可选、一项禁用。

控件需要传入 viewport-width 和 viewport-height 才能覆盖点击外部关闭的区域。列表优先在控件下方展开，下方不足且上方空间更大时向上展开，父容器应避免裁切。单个超宽标签、左右侧向弹出、完整辅助功能映射、其他外观和全部缩放比例仍需验证或实现。当前标签键盘位置通过组件内部索引管理。

运行 `pwsh -NoProfile -File verify/tag-picker.ps1` 重新生成 React v9 基准并通过 Slint 窗口事件回放。六组场景包括三种尺寸、明暗、RTL、按钮模式、鼠标、禁用项和实际键入字符。逐步比较展开状态、活动项、标签位置、选择顺序、输入文本及组件区域。结果位于 .local/tag-picker/proof.png 和 scores.csv。共享组件另运行 verify/tag-group.ps1 和 verify/tags.ps1。


#### TagPicker 长列表与多行标签

运行 `pwsh -NoProfile -File gallery.ps1 tag-picker-scroll` 查看靠近底边的 20 项分组列表。默认高度上限为 viewport-height 的 80%，未传视口高度时使用 400 px。面板与输入框相隔 2 px，横向限制在视口内。与当前 React 参考一致，当两侧都没有足够的垂直空间时，面板可能被窗口裁切。建议由宿主按需传入更小的 max-panel-height。

方向键到首尾停止。Home 和 End 定位首尾，PageUp 和 PageDown 每次移动十项，滚动保留焦点描边。panel-x、panel-y、panel-height、scroll-top 和 scroll-height 以逻辑像素返回。验证命令为 `pwsh -NoProfile -File verify/tag-picker.ps1 -Scroll`。对照覆盖窗口四边、中部、RTL、方向键、翻页和分组行高。每步先比较实际可见状态、面板位置、滚动值及内容高度，再对照窗口内可见区域。输出在 .local/tag-picker-scroll 下。

RTagPickerGroup 使用 Slint FlexboxLayout，按选择顺序换行，RTL 反转行方向。使用 1/64 逻辑像素的横向布局单位，保留前一枚标签的文字宽度小数。标签组占多行或剩余空间不足时，输入区另起一行。运行 `pwsh -NoProfile -File verify/tag-picker-wrap.ps1` 对照三档尺寸、250/300/344 px 宽、两种方向下的六枚预选标签。输出在 .local/tag-picker-wrap 下。此测试验证初始布局，未覆盖所有语言、动态窗口缩放和超宽单标签。

### TeachingPopover 教学弹层

运行 `./gallery.ps1 teaching`。默认双按钮下，主操作回调保留弹层，次操作关闭。清空 secondary 后主操作自动关闭。可由宿主在 action 回调中主动 dismiss。支持品牌色、横向与纵向按钮、RTL、Tab 循环及 Esc 返回。

`./verify/teaching.ps1` 在 Chrome 中以指针打开 React v9 弹层，对比 Slint Winit Skia Software 同状态的 16 组、160 个区域。另测 React 与原生关闭、重新打开、焦点顺序及单按钮与双按钮行为。原生另测 Escape 和外部点击。视觉范围限单行标题和正文、无媒体、100% 缩放，不包含键盘焦点框像素验收或轮播。

### 教学轮播

运行 `./gallery.ps1 tour` 查看三步教学。组件位于 `base/tour.slint`，通过 steps 传入唯一值、标题与描述，page 从 0 起。controlled 开启时由宿主响应 value-change 更新 page。finish 返回当前页值及键盘来源，宿主负责关闭。首步后退与末步前进均结束。导航组仅占一次 Tab，左右键随方向移动焦点，Home 和 End 定位，Enter 选中。

运行 `./verify/tour.ps1` 重建 React 基准并串行验收。浅深、品牌、居中与偏置、导航点与页码、双向布局及三页共 96 帧。100% 缩放下 1488 个区域通过，最大 MAE 6.21。React 和原生另测居中导航点的按键与点击。尚未覆盖媒体、动态增删、长文案、多 DPI 及读屏播报。

### 教学媒体区

`./gallery.ps1 tour-media` 查看三种媒体长度。RTeachingPopover、RTeachingPopoverBody 和 RTeachingPopoverCarousel 支持 media、media-alt 和 media-length。图片采用居中覆盖裁切，空图不占高度。轮播通过 page 绑定不同图片。自定义媒体可在 Body 内提供子项并指定 media-height。

`./verify/tour-media.ps1` 以 React v9 的实际 DOM 测量为准。Chrome 下 320、356、380 三种弹层宽度对应 286、322、346 的内容宽度。short、medium、tall 分别固定 117、176、288 高度，媒体后留 12 间距。100% 缩放下三张 SVG 共 72 帧、1188 区域通过，另验证三步切换后的弹层高度和按钮点击。此结果仅覆盖居中 cover 的静态图片。

### 教学轮播的局部主题

运行 `./gallery.ps1 tour-themes`。编辑 `gallery/only-tour-themes.slint.in` 后由 provider 生成器传递主题与方向。左侧固定 Web Light，右侧独立选择 scheme。弹层表面、箭头、阴影、标题、正文、关闭按钮、导航点、页码、操作与触发按钮均绑定局部主题。高对比度使用 colorTransparentStroke 的实际值。

运行 `./verify/tour-themes.ps1`。7 套内置主题 × 普通及品牌外观 × LTR 导航点和 RTL 页码共 28 帧。左侧按四组配置逐像素验证隔离，右侧与 React 独立窗口比较 434 区域。100% 缩放下全部通过。该测试使用独立启动的静态帧，未验证运行时连续切换或任意自定义令牌覆盖。

### 可继承的自定义主题

编辑 `tokens/variants.json`，每项用 extends 指定一个内置或自定义父主题，tokens 仅填写变更的 React 令牌。运行 `node reference/theme.cjs`，再用 `./gallery.ps1 variants` 预览。七套内置局部主题为 0–6，此后按 JSON 声明顺序编号。示例 studio 为 7，studioOcean 为 8。新增主题请追加，避免旧索引变化。负数和越界索引回退全局。RFluentProvider.theme-index 可以在运行时切换已生成的主题。生成器拒绝循环、未知令牌、无效父级和部分非法值。

颜色使用六位或八位十六进制、rgba 或 transparent。长度使用 px，时间使用 ms，缓动使用 cubic-bezier，阴影使用与官方相同的双层 rgba 格式。自定义字体使用字体列表中的首个字体，需在目标环境中可用。内置列表沿用 Windows 映射。仅已接入 Scoped 的属性会应用局部值，现阶段自定义继承在生成时展开，修改 JSON 需要重新生成。该流程不编译 Rust。

`./verify/variants.ps1` 读回 9 × 450 项原生值并按索引校验 81 个缓动表达式，测试 11 次索引设置与异常配置。Chrome 使用嵌套 FluentProvider 直接合并局部差异，Slint 使用生成后的局部主题，比较三张面板、三处正文和六个按钮。另运行 `./verify/provider.ps1` 验证嵌套作用域及热更新。

### 表单上下文和局部主题

运行 `./gallery.ps1 field-themes`。在 .slint.in 模板内，最近的 RField 或 RFieldContextProvider 传递标签、说明、错误和必填状态。显式设置的必填和错误状态优先。控件的 `description` 保留本地说明，`effective-description` 按校验消息、提示、本地说明的顺序合并，传给无障碍描述。Checkbox 和 Switch 将字段标签和自身文字组合为可访问名称，可用 `accessible-name` 覆盖。必填状态的传递不代替宿主校验。

横向 RField 即使省略标签也会保留 33% 的首列。纵向布局省略标签时移除整行，显式设置 `label-slot: true` 则为空标签保留内边距和可选的必填标记。将 `control-min-width` 绑定至 `input.natural-width` 可匹配浏览器中 Input 的固有最小宽度。校验消息和帮助文字与控件共用同一列。控件溢出时，左右两种文字方向均保持起始边缘对齐。

运行 `node reference/field-grid.cjs` 对照 Chrome 的 1,296 组布局，核对字段总高度、控件、消息、图标和帮助文字的位置与宽度。覆盖 Input 固有宽度、固定最小宽度、标签空值与省略、必填标记、三种尺寸和六种容器宽度。

运行 `node reference/field-associations.cjs`，对照 React 9.75.0 的 Input、Textarea、Select、SpinButton、Slider、Combobox、Dropdown、Checkbox、Switch、RadioGroup、SwatchPicker、TagPickerInput、SearchBox。三种尺寸、必填与可选、四种校验状态、有无本地说明和显式覆盖组合共 1,248 组。逐项读取 Chrome 的标签关联、aria-describedby 指向的文本、required 或 aria-required 及 aria-invalid，核对 Slint 对应属性。Combobox 和 Dropdown 跟随 Field 尺寸，SpinButton 和 Slider 保留自身尺寸，额外检查这四类及 SearchBox的高度或尺寸档位。记录在 `.local/field-associations/result.json`。该项不验证屏幕阅读器播报、复杂标签内容和原生控件树。

RField 在控件描述中先放校验消息，再放帮助文字，最后由提供器追加控件自身的说明。错误与警告消息默认使用即时播报区域，成功和中性消息只参与描述。可通过 `message-alert` 覆盖播报行为。空消息槽使用 `message-slot: true`。帮助文字不参与即时播报。

设置 `show-validation-icon: false` 会隐藏图标并移除对应的文字缩进。使用 12 像素的 `validation-icon` 图片替换状态图标，或在中性状态下显示自定义图标。`validation-icon-color` 可覆盖着色。空消息槽有图标时占用 12 像素及行间距。无内容的消息槽和帮助槽仅保留间距。通过 `hint-slot: true` 可保留空帮助槽。

运行 `node reference/field-icons.cjs` 对照 React Web 浅色主题的字段总高度、消息高度、起始缩进、图标可见性与坐标、帮助文字偏移。1,296 组覆盖三种尺寸、两种文字方向、横纵布局、四种校验状态、三种图标选择，以及消息和帮助槽的省略、空值与有内容组合。该测试核对布局，未比较图标像素。

通过 `validation-icon-path` 传入 12 × 12 视框中的 SVG 路径命令。非空路径优先于 `validation-icon` 图片。默认错误、警告和成功图标使用 [Fluent System Icons](icons/README.zh-CN.md) 的路径数据，在 Windows 分数缩放下保留亚像素位置。

运行 `pwsh -NoProfile -File verify/field-icons.ps1` 检查布局和像素。像素测试在独立 Windows 桌面使用 Winit 和 Skia Software 原生渲染，对照锁定的 React 基准。100%、125%、150%、175%、200% 五档缩放均覆盖九种主题和两种文字方向。每个区域的 RGB 平均绝对误差必须小于 10。630 项测量见 `.local/field-icon-pixels/scores.json`，编号 0–6 依次为错误、警告、成功、自定义图片、仅图标、隐藏及自定义路径。

同一命令还会读取 Chrome 无障碍树，对照 Input 的 120 组动态状态，包括描述、必填、无效状态与即时播报优先级。结果位于 `.local/field-associations/updates.json`。该测试未验证系统屏幕阅读器的实际播报。

Windows 下完成上述对照后运行 `python -I reference/field-uia.py`。脚本通过本地 Slint 查看器和 comtypes 在独立桌面重放 Chrome 用例，核对输入控件名称、FullDescription、标签节点数量及播报优先级。结果写入 `.local/field-associations/windows.json`。UI Automation 属性不代表屏幕阅读器实际发声。

`node reference/field-context.cjs` 校验六次属性组合下的嵌套、覆盖和隔离。`./verify/fields.ps1` 原有 2016 区域和横纵布局交互通过。`./verify/field-themes.ps1` 以 9 套主题、6 种外观、每主题一种尺寸验证 1530 区域，其中 1506 通过。高对比度 12px Name 标签的 24 个区域 MAE 10.355 超过 10，脚本保留失败。Input 按官方样式使用固定 1px 边框和 2px 焦点线，内边距、圆角及颜色使用局部令牌。

### Field 字体渲染对照

运行两组默认验收 `./verify/field-themes.ps1` 和 `./verify/field-controls.ps1` 后，可单独运行以下命令。诊断程序先核对两次 Chrome 采集的布局与用例完全一致，再用同一张原生截图比较两组 RGB 像素，结果保存在两套用例各自的 `rendering.csv`。

```powershell
node reference/field-themes.cjs --grayscale
node reference/field-controls.cjs --grayscale
python reference/field-rendering.py
```

默认 Chrome 下 2277 个区域中 28 个超标，均为 Label。关闭 Chrome LCD 字体渲染后，全部区域 MAE 小于 10，原先超标区域的最大值分别为 7.548 和 9.856。字体栅格化会影响结果。此诊断不能证明逐字形一致，默认验收仍按原阈值报告失败。

### Field 标签激活

运行 `./gallery.ps1 field-clicks`。在 `.slint.in` 中，若 RField 包含唯一可识别的静态控件且未写 `label-clicked`，生成器会绑定标签和必填标记。Input、Textarea、Select、SpinButton、Slider 和 SearchBox 获得焦点。Combobox 和 Dropdown 还请求展开。TagPicker 输入模式获得焦点并展开，重复激活保持展开。按钮模式与 React 一致，点击字段标签不触发按钮。Checkbox 与 Switch 复用自身切换逻辑，受控时发出变更请求，等待宿主更新值。禁用控件不响应常规标签操作。

自动绑定支持 Rectangle、HorizontalLayout、VerticalLayout、GridLayout、Row 和 FocusScope，以及由同一生成器处理的跨文件组件和导入别名。显式回调优先。多个候选、条件分支、循环或无法检查内部结构的手写封装应显式指定 `label-clicked`。RadioGroup、SwatchPicker 通过组标签传递名称，不自动激活组内选项。手写 Slint 可以直接调用 `activate-label()` 激活 Checkbox、Switch、Combobox 或 Dropdown。

标签上下内边距属于点击区域，行间距和列内剩余空白不触发标签操作。独立 RLabel 的 `activation-padding` 默认为零，RField 根据尺寸和排列方向传入对应内边距。运行 `node reference/field-hit.cjs` 对照 432 次边界点击及 288 次按下、移动和释放操作。

`node reference/field-clicks.cjs` 采集 Chrome 内的标签文字、星号与上下内边距位置，向 Slint 窗口回放，逐次比较焦点、勾选、展开及切换回调次数。Windows 100% 下十二种控件模式、LTR 和 RTL、启用与禁用，以及两类开关的受控模式，共 56 组 224 次点击通过。再运行 `node reference/field-clicks.cjs --native --wrapped`，使用相同坐标回放两层跨文件封装，另 224 次点击通过。两组结果分别保存在 `.local/field-clicks/result.json` 和 `.local/field-clicks/wrapped.json`。此项未验证触屏、系统弹出列表或屏幕阅读器操作。 Windows 原生测试窗口在独立桌面运行。

### 跨文件表单控件

`./gallery.ps1 field-controls` 使用两层封装和别名导入，源文件是 gallery/only-field-controls.slint.in 和 gallery/field-control.slint.in。生成器向包含字段消费者的组件按需传递 vm-field-context。RInput 和 RSelect 继承尺寸，RSearchBox 默认中号。三者继承标签、说明、错误和必填状态。RField 省略消息时不留空行，显式空消息使用 message-slot: true 保留 React 的 2px 行间距。

`node reference/field-context.cjs` 验证嵌套覆盖、隔离和 18 次跨文件状态切换。`./verify/field-controls.ps1` 核对九套主题三种尺寸下的控件高度、React required 与 aria 属性及原生视觉。743/747 区域通过，4 个小号标签超标，仍返回失败。独立窗口运行 `./verify/text-lcd.ps1 -Form field-controls`，再追加 `-Replay -Control` 复用同一批 React 截图关闭 LCD。Windows 100% 下关闭时复现相同的 4 个超标区域，最大 MAE 11.4391。开启时 747 个区域全部低于 10，最大 MAE 3.9134，原 4 个标签的最大 MAE 为 2.6120。原有 fields、search、select、select-group 回归通过。尚未验证读屏端必填播报或任意外部手写组件的自动继承。

对照实验中，默认 Chrome 有 5/162 个标签的 RGB MAE 达到或超过 10。单独关闭 Chrome 的 LCD 文字抗锯齿后，18 组布局的所有控件边界均未改变，162 个标签均低于 10，原先 5 项的最大误差由 11.439 降到 9.856。实验仅用于排查渲染差异，默认 Chrome 仍是正式验收基准。运行上述 field-controls 验证生成当前截图后，执行以下命令复测，逐项数据在 `.local/field-controls/grayscale/labels.csv`。

~~~powershell
node reference/field-controls.cjs --diagnose-grayscale
python reference/field-raster.py
~~~

### 单选组上下文

运行 `./gallery.ps1 radio-provider`。RRadioGroupProvider 与标准 RRadioGroup 共享选中、受控、必填和键盘逻辑。自定义排列在 .slint.in 内提供 options，子项 RRadio 以 group-index 对应模型顺序。提供非空唯一值。controlled 开启后 selected 只请求变更，由宿主回写 value。RTL 下反转左右键，上下键不变。禁用项从导航中跳过。

`./verify/radio-provider.ps1` 在 9 套主题 × 两个方向 × 启用与禁用的网格上核对 468 个区域，Chrome 与原生对照受控及非受控 32 步焦点、值及回调。另用 `./verify/radio.ps1` 通过窗口内事件回放三种标准布局 450 区域。均为 100% 缩放。尚未验证自定义跨文件单选项、动态移除聚焦项和读屏播报。

### 标签列表上下文

运行 `./gallery.ps1 tab-provider`。RTabListProvider 维护选中值、焦点、方向键、自动选择和指示线位置，RTabList 复用该逻辑。模板内使用 RTab 的 group-index 绑定 items 中的索引。指示线坐标要求标签共用排列坐标系。

`./verify/tab-provider.ps1` 使用 24 组 React 记录，在标准和自定义布局各回放 13 次按键和 5 次点击。两组各 1152 个 React 对照区域通过，最大 MAE 8.287。指示线移动期间整条标签栏作为一个图层重绘，静止时关闭图层缓存提示。标准与自定义布局 72 对帧逐像素一致，差异明细保存在 .local/tabs/provider-frames.csv。verify/tab-icons.ps1 通过窗口事件回放，960 个区域均达标，24 组动画均采集到中间位置。截图未覆盖跨文件自定义标签、非连续排列或动态删除。

运行 `pwsh -NoProfile -File verify/tab-replace.ps1`，追加 `-Replay` 复用 Chrome 记录。后台采集 16 组 React 序列，每组 41 步。空格松开时选择一次，长按不重复触发，按住期间焦点移到其他标签会取消本次选择。Enter 在按下及重复按下时触发。Slint 以数组替换和同一 ArrayModel 原地修改两种方式回放，每种分别测试逐步输入和修改后立即输入，共 2,144 个检查点。核对受控和非受控、方向键自动选择开关、横纵排列、LTR 和 RTL 下的焦点值、可选中标签及选择事件序列。替换 items 数组时，标签必须使用唯一稳定的 value。插入和重排按 value 恢复焦点，不额外触发选择。删除或禁用焦点标签时失焦，恢复同值标签可以恢复选中状态。长列表每次扫描 8 项，剩余项由定时器继续处理。恢复期间按输入顺序暂存方向键、Home、End、Enter 和空格，定位后按顺序处理。删除或禁用焦点标签、失焦或点击新标签时清空队列。原地修改使用 push、remove 和 setRowData，覆盖最长 24 项。立即输入用例将模型变更与随后的按键合并为一次检查。连续输入用例把 D 从首位移至末位并禁用 X，再连续执行后退、Enter、前进、空格、Home、Enter、End、Enter。关闭自动选择时应依次选择 W、D、A、D。检查最终焦点、选中项和完整选择事件序列。

标签组通过 aria-label 提供名称。每个自定义 RTab 应将 group-index 绑定到数据模型中的逻辑索引。标签项使用可选中状态，禁用项不提供选择操作。按播报章节准备 comtypes 后，运行 `pwsh -NoProfile -File verify/tabs-uia.ps1`，追加 `-Replay` 可复用 Chrome 无障碍树。Windows 后台验证覆盖横纵布局、LTR/RTL、自动选择开关共 8 组，逐步对照 64 个组状态、256 个标签的顺序、名称、启用和选中状态。水平 RTL 保持模型顺序，仅镜像标签位置。自定义布局中若标签位于占位容器内，需将 layout-offset 绑定到容器沿布局轴的偏移量。100% 缩放下分别比较 UIA 位置与宽高，每项容差 1 个物理像素。使用 Chrome 标签中心坐标回放 16 次点击，检查 64 个稳定后的指示线目标区间，端点误差最大 0.875 像素。该检查不测动画中间帧。另通过 UI Automation SelectionItem.Select 执行 8 次选择。窗口未激活，64 个焦点目标通过 Slint AccessKit 使用的焦点委托函数与 Chrome 对照，未验证前台系统键盘焦点或读屏语音。

运行 `pwsh -NoProfile -File verify/tab-transition.ps1`，追加 `-Replay` 复用 `.local/tab-transition/motion.json`。Chrome 采集 React 标签的实际边界和 ::after 变换矩阵，暂停 CSS 动画并指定采样时刻。Slint 在无窗口环境使用相同标签边界和受控动画时钟，比较 RTabListProvider 输出的位置与长度。覆盖横纵布局、LTR/RTL 和 80、152、96px 三种长度。第一个过渡在 30ms 时被打断，下一次切换从前一选中标签的边界开始。92 个常规动画样本和 12 个减少动效样本最大误差 0.022px，容差 1px。该误差仅表示几何参数。脚本同时在 Windows 100% 缩放下对照 Chrome 截图和 Slint Skia Software 的 RTab 快照。横向 RTL 以指示线右边缘为缩放原点，修复不同宽度之间切换时首帧偏移 60px 的问题。对 104 个样本分别检查指示线连续性、两侧各 2px 的保护区域和可见端点。端点最大偏差 1px，按两侧可见范围并集内的 3px 色带计算 RGB MAE，最大 2.5381，阈值为 10。明细见 `.local/tab-transition/pixels.csv`。追加 `-Replay` 需要已采集的 motion.json 和对应 strip 图片。受控时钟下的单帧快照未覆盖实时帧间隔和增量重绘残影。

运行 `python verify/tab-live.py` 串行测试 Windows 100% 缩放的真实 RTabList。脚本通过 `tools/windows-lcd.py --tab-trace` 在忽略目录临时插入采样代码，退出时重新生成常规后端。仅在后台验证窗口的 Skia Software 缓冲区提交前读取 7px 宽的色带，不采集桌面。每组执行五次切换，第一次在约 50ms 后中断。检查蓝色指示线连续、两侧各 2px 无多余蓝色像素、每段端点单向移动、稳定位置正确，并确认有缓冲复用和非全屏重绘。记录位于 `.local/tab-live`。frame 记录依次为微秒时间戳、首尾像素、断点数、越界像素数、缓冲年龄、局部损伤标志。step 记录下一目标和切换前的位置及长度。

| 方向 | 动画帧 | 复用且局部重绘 | 帧间隔中位数 ms | P95 ms | 最大 ms |
|---|---:|---:|---:|---:|---:|
| 横向 LTR | 191 | 191 | 6.931 | 7.296 | 7.670 |
| 横向 RTL | 191 | 191 | 6.944 | 7.229 | 7.542 |
| 纵向 LTR | 191 | 191 | 6.924 | 7.228 | 7.519 |
| 纵向 RTL | 190 | 190 | 6.949 | 7.236 | 7.571 |

此次 763 个动画帧没有触发上述残影或位置异常检查。统计只使用每次切换内部的相邻提交前采样，包含采样开销，不含两次切换之间的静止等待。该数据不能代表显示器实际呈现时间，也不能排除色带外的绘制异常。


### 折叠面板上下文

运行 `./gallery.ps1 accordion-provider`。RAccordionProvider 负责单项与多项展开、允许全部折叠、受控请求和键盘导航。RAccordionItemProvider 在 .slint.in 中用 group-index 指向 items，内部 RAccordionHeader 和 RAccordionPanel 继承该项状态。内容宽度使用 panel.content-width，避免 RTL 下重复计算内边距。窗口重新激活时保留键盘焦点显示。

`./verify/accordion-provider.ps1` 对照 React 记录，标准和自定义布局各回放 8 组、每组 11 次按键和 4 次点击。两种布局各 448 区域通过，40 对原生截图逐像素一致。另有 40 步受控线性导航验证请求值、方向、焦点及展开项不被组件自行更改。除原索引与目标开关状态回调外，open-items-requested(value,values) 提供本次操作值与建议展开列表的独立快照。多项新增时按字符串排序，删除时保留剩余顺序。初始展开项按模型顺序读取。受控模式由宿主回写。


运行 `./verify/accordion-order.ps1` 从 Chrome 获取 React 回调记录，再经 Slint 原生解释器验证 24 组 288 步。覆盖 8 项和 56 项、受控及非受控、快速请求、保留旧快照和模型替换。长列表分批处理，事件可能推迟到后续事件循环。模型替换或长度变化取消尚未提交的请求。输入需使用唯一字符串值。未验证非 BMP 字符和 JavaScript UTF-16 排序差异、跨文件标题以及移除焦点项后的焦点归属。

### 评分与局部主题

运行 `./gallery.ps1 rating-provider` 查看 9 套主题。左列使用 RRatingItemProvider 与逐个声明的 RRatingItem，右列使用 RRating。编辑 gallery/only-rating-provider.slint.in，工具会按最近的 Provider 补全图标、颜色、尺寸、读数和方向。每项 value 从 1 开始，按等宽连续排列。交互命中区域按 unit 和 maximum 划分，不支持任意间距。controlled 为真时 selected 仅请求变更，调用者回写 value 后才更新选中状态。interactive 为假时使用只读填充，enabled 为假时停用输入。

- `pwsh -NoProfile -File verify/rating.ps1` 用 Chrome 和原生事件回放对照四种尺寸、三种色调、两种主题的静态、悬停及键盘状态。247 个区域逐项要求平均通道绝对误差低于 10。
- `pwsh -NoProfile -File verify/rating-provider.ps1` 检查 9 套主题 × 两个方向 × 交互与只读 × 紧凑与常规的 72 对原生截图，并与 React 浅色品牌评分的 5 颗 RTL 星标对照。另测半星取整、悬停、禁用、受控请求、方向键。两列原生一致不能证明所有主题都和 React 一致。

### 面包屑导航的主题与尺寸

运行 `./gallery.ps1 breadcrumb-provider`，编辑 gallery/only-breadcrumb-provider.slint.in。RBreadcrumbProvider 给 RBreadcrumbButton、RBreadcrumbDivider 和 RBreadcrumbItem 传递 size、rtl 和 theme-index，子项显式设置优先。常规路径可直接使用 RBreadcrumb 的 items 和 navigate。按钮内边距包含透明描边，图标间距、文字、圆角、焦点和交互颜色读取局部主题。15px 字体使用零纵向偏移，已按 Windows 100% 的 Arial 样本验证。

- `pwsh -NoProfile -File verify/breadcrumb.ps1` 检查标准路径。Web 浅深色 × 双向 × 6 帧 × 21 个按钮与分隔符区域，共 504 项。
- `pwsh -NoProfile -File verify/breadcrumb.ps1 -Provider` 检查自定义组合，同样回放 Web 浅深色的键盘和鼠标，再检查另外 7 套主题的双向静态帧，共 798 项。每个区域单独要求平均通道绝对误差低于 10。测试向 Slint 窗口直接分发事件，不移动系统指针。

### 头像组与布局上下文

`./gallery.ps1 avatar-provider` 展示 RAvatarGroupProvider。设置 slots 为参与布局的槽位总数，用 RAvatarGroupSlot 的 group-index 指定从零开始的顺序。模板工具把组尺寸、方向、主题和布局传给槽位及其头像。默认采用 React 的 spread 分散排列。要沿用旧版堆叠效果，显式设置 `spread: false;`。饼图设置 `pie: true;`，展示前三个成员。普通业务可使用 RAvatarGroup 自动分组和创建溢出弹层，AvatarPerson 的 initials 和 tone 由调用方提供。

头像无障碍名称默认使用 `name`，缺省时使用 `initials`。有名称时按顺序追加在线徽章的 `badge-label`、活跃状态 active 或 inactive。显式设置 `aria-label` 可覆盖整个名称，`default-label` 可供条件绑定恢复默认值。`aria-hidden` 同时隐藏头像及其徽章的无障碍节点，照片、缩写文字和占位图标不单独朗读。徽章独立使用时也支持 `aria-hidden`。

`pwsh -NoProfile -File verify/image-uia.ps1 -Avatar` 对照 Chrome 无障碍树与 Windows UI Automation，测试 16 个头像在七组动态状态下的表现。覆盖八种在线状态、外出标记、自定义名称、照片、图标、隐藏和恢复，以及 16 至 128 逻辑像素的混合尺寸和双向布局。Chrome 依据 childIds 深度优先遍历，Windows 按 UIA 原始返回顺序读取，用 RawViewWalker 回溯最近的图片祖先。逐项核对 174 个图片节点的顺序、图片父节点索引、名称、相对边界和焦点能力，排除多余的缩写文本节点。徽章应为对应头像的子节点。结果见 `.local/avatar-uia/readback.csv`，Parent 为 -1 表示没有图片祖先。无障碍树遍历顺序不保证等于特定屏幕阅读器的朗读顺序，实际语音仍待验证。

`pwsh -NoProfile -File verify/avatar-provider.ps1` 对照 9 套主题、两个方向、11 种尺寸，各测 3 个分散头像、3 个堆叠头像、1 个饼图与 1 个溢出按钮。每项平均通道绝对误差须低于 10。复测 1,584 个区域全部通过，最大误差 9.943。Teams 高对比度小饼图最差为 9.940。半尺寸扇区单独处理字形基线和不足一个物理像素的描边，图片位置不变。另用 verify/avatar.ps1 与 verify/avatar-pie.ps1 检查标准组、姓名与配色、图片裁切、弹层和键盘操作。

### 自定义样本选择器

运行 `./gallery.ps1 swatch-provider`。在 gallery/only-swatch-provider.slint.in 里用 RSwatchPickerProvider 管理 items、columns、scale、shape、compact、rtl、theme-index 和 selected-value。RColorSwatch、RImageSwatch、REmptySwatch 通过从零开始的 group-index 指向同一模型。RSwatchPickerRow 可通过 start 绑定整行。布局使用固定列宽，模型和显示顺序应一致。标准 RSwatchPicker 共用这套导航与选择逻辑。controlled 为真时由调用者决定是否回写 selected-value。

- `pwsh -NoProfile -File verify/swatch-grid.ps1 -Provider` 在 Web 浅深色分别检查 4 种尺寸、双向布局和 3 个状态，再对另外 7 套主题检查初始画面。共 1144 个区域。去掉 -Provider 验证标准组件的 528 个区域。
- 每套交互测试按 Chrome 记录回放 16 组操作。每组核对 30 次键盘输入的焦点项、选择结果与回调序列，以及 5 次点击的选择结果和回调。截图前检查键盘焦点。测试不移动系统指针。
- `node reference/swatch-model.cjs` 包括空模型、超过一批的禁用项、重复选择、受控值、原地删除和更新。索引无效时重新查找可用项，空模型的索引为 -1。
- 圆角空白样本的虚线资源覆盖 3px、4px 和 9px 三种现有主题半径。其他自定义半径仍回退到 4px 的虚线。当前键盘测试针对默认的方向键模式。

### 消息栏上下文与自动换行

运行 `./gallery.ps1 message-provider`。RMessageBarContextProvider 统一管理意图、标题、正文、可用宽度与操作行布局。模板向 RMessageBarBody、RMessageBarTitle、RMessageBarActions 传递主题及相关字段。组合时把正文自然宽度、高度、按钮占宽与关闭区占宽绑定回父级，参考 gallery/only-message-provider.slint.in。标准 RMessageBar 已内置这些绑定。RMessageBarGroup 把局部主题传给各行和动画。

- `node reference/message-reflow.cjs` 从 Chrome 读取操作区换行状态和外框高度，检查 Web Light 与 Studio 两套主题、左右两个方向各 33 次宽度变化。132 次均一致。此项不验证长段正文的逐行断词。
- `pwsh -NoProfile -File verify/message-bar.ps1 -Provider` 对照九套主题、左右方向。每组回放初始状态、10 次 Tab、10 次交替 Enter 和空格、两次点击，逐步核对 React 回调记录。每组采集初始与首次 Tab 两帧，Windows 100% 下 414 个状态、1,476 个区域通过，RGB MAE 最大 5.427，阈值严格小于 10。其余输入步骤仅核对事件序列。
- 消息栏操作按钮按自身首选高度在行内居中。键盘聚焦时边框宽度切换为 1px，圆角按小、中、大尺寸选取，显式方形与圆形优先。在 Studio 与 Studio Ocean 中，小号按钮由 26px 收至 24px。这次对照覆盖小号操作按钮，未逐项检查所有形状与尺寸的组合。
- `-Replay` 复用已有 React 基准，`-RenderProfile text-control` 使用同一后台程序关闭 LCD。`.local/text-lcd/message-provider` 下的 scores.csv、proof.png 和 diagnostics.csv 分别记录区域误差、浅深色焦点示例和超标诊断。显式指定 `-RenderProfile viewer` 可运行早期 Node 和查看器对照，只有 Web 浅深色回放交互，其他主题仅检查初始状态。

### 表格与表头上下文

`./gallery.ps1 table-provider` 展示自定义表头与标准表体。编辑 gallery/only-table-provider.slint.in。RTableContextProvider 传递列、行、字号密度、布局、读写方向、主题、列宽与选择信息，RTableHeaderContextProvider 向列标题传递排序和比较能力。列头的 sort 调用 request-sort，表格在 controlled-sort 为真时只发出请求，调用者负责回写 sorted-column 和 direction。行模型的实际排序仍由调用方负责。标准 RTable 与自定义组合共用这些属性。

- `pwsh -NoProfile -File verify/table.ps1 -Provider` 检查三种密度、默认表格与 flex 两种布局、两个方向。Web 浅深色在初始、聚焦、升序、降序、切换焦点与按新列排序时逐帧核对，其他七套主题检查初始画面。共 4972 个区域，包含单元格、行、媒体和分隔线。去掉 -Provider 检查标准表格 3152 个区域。
- `node reference/table-control.cjs` 检查屏蔽排序列、受控请求、回写与非受控切换，以及 RTL 指针命中。表格原生模式的 normal 行高基于 Windows 100% 的 Segoe UI 和 Arial 实测值，其他字体尚未单独校准。

### DataGrid 的行列标识与排序

运行 `./gallery.ps1 grid-provider`。RDataGridContextProvider 提供选择、排序、列宽与焦点状态。RTableRowIdContextProvider 从 rows 解析 row-id，RColumnIdContextProvider 从 column-ids 解析 column-id 和对应列宽。组合模板见 gallery/only-grid-provider.slint.in。缺失项的 index 为 -1，内容隐藏，重新出现后恢复绑定。请使用非空、唯一的字符串标识。

- columns 提供显示文字，column-ids 等长时启用标识排序。读取 sort-id 和 sort-index 获取稳定标识与当前显示位置。省略 column-ids 时沿用 sorted-column 序号接口。controlled-sort 为真时，sort-requested 只提交列标识与方向，调用者回写 sort-id 和 direction。业务模型负责重排数据与保存每个标识的选择状态。
- 已知行列索引时传入 row-index 或 column-index，匹配后跳过扫描。没有索引提示的每个容器会观察整个模型的标识，适用于少量自定义行列。大列表应使用标准 RDataGridBody 或传入正确索引。大数据量下的性能尚未验收。
- `pwsh -NoProfile -File verify/grid-provider.ps1` 对照 9 套主题、双向布局，共 720 个单元格区域。Web 浅深色包含排序、换列、移除和恢复选中行、全选与受控排序请求。其余主题检查初始画面。另有 8 个原生模型状态，覆盖初始空集合、错误索引提示、原地替换、删除、恢复、RTL 和自定义列宽。
- `verify/grid.ps1 -Partial` 检查部分可排序列。`verify/grid.ps1 -Modes` 使用 Slint 窗口事件回放 composite、row_unstable 和 none 三种焦点模式。

### 大表与内存

运行 `python -X utf8 reference/grid-window.py` 在独立桌面验证等高和混合行高的 108 帧视觉对照及 18 组交互。运行 `pwsh -NoProfile -File verify/table-uia.ps1` 另检查双向布局下的 16 个虚拟网格状态。Windows 无障碍位置从 1 开始，表头占第一行，源索引 i 对应位置 i + 2。总行数包括表头。仅实际与视口相交的行暴露给无障碍树，预加载行仍保留在布局内。检查范围包括逻辑光标、行名称、位置、总数和滚动后的单选操作。后台测试不验证系统实际键盘焦点和读屏发音。语言、字体上下文和全选标签通过虚拟网格传给内部控件。

运行 `./gallery.ps1 grid-virtual`。base/virtual-grid.slint 是独立按需模块，RVirtualDataGrid 适合固定行高、列宽合计不超过视口的表格。三种密度均支持，默认上下各缓冲两行。通过 scroll-to 传入从零开始的行号，点击和键盘操作仍返回源模型位置与业务标识。长描述、不同高度的行或需要横向滚动的内容请使用原有表格布局。此示例使用单选。

- `pwsh -NoProfile -File verify/grid-virtual.ps1` 在 Chrome 和 Slint 比较 54 帧。Web Light、Web Dark、Studio，三个密度、两个方向，顶部、中间和底部共 2370 个区域。滚动位置由程序设置。
- `pwsh -NoProfile -File verify/grid-cost.ps1` 在 Windows Winit + Skia Software 100% 缩放下串行测试，结果位于 .local/grid-cost。grid-cost.cjs 用 8 个标识容器、100 至 5000 行，预热后记录六次模型替换。medianMs 为后五次从赋值到绑定结果正确的中位数。deltaMiB 为 Node 整个进程工作集相对预热后的增量。5000 行无提示时，逐条监听基线 144.55 MiB，32 条分组后 20.41 MiB。有正确索引提示时 4.14 MiB。自动查找仍是线性扫描，重排中位数 434.55ms，大表优先用窗口化或传入索引。
- grid-virtual.cjs 用两个独立进程对比每次重新赋值模型与持久模型 notifyReset。每个进程按 100、1000、5000、50000 行顺序递增，包含点击、激活窗口、键盘首尾跳转、删除和清空。使用按需生成记录的模型，不包含业务数据本身的常驻内存。publishMs 只计 JS 发布模型的同步耗时，不能代表可见帧延迟或 Rust 宿主性能。
- `node reference/grid-identity.cjs` 检查 18 个模型状态，包括跨 32 条分组的原地修改。

### 虚拟表格的混合行高

在同一列中混排单行正文和正文加一行描述时，向 RVirtualDataGrid 传入 description-prefix。其第 i 项为前 i 行中带描述的行数，每行最多计一次。三行中第一和第三行有描述时传入 [0,1,1,2]。排序、增删和编辑描述时同步更新前缀。省略或长度不等于行数加一时按等高计算。组件按局部主题的正文、描述行高及描边计算增量，二分定位，未覆盖任意多行换行或自定义媒体高度。

运行 pwsh -NoProfile -File verify/grid-virtual.ps1，然后运行 node reference/grid-virtual.cjs mixed。100% 缩放下 Web Light、Web Dark、Studio 双向三种密度，等高及混合共 108 帧，4668 个区域 MAE 全部小于 10，最大 6.239。另有 18 组原生跳转、点击、Ctrl+End、空格、Ctrl+Home 和下移通过，滚动位置以 Chrome 实测行边界为准。

### 嵌套树上下文

运行 pwsh -NoProfile -File gallery.ps1 tree-provider。RTreeProvider 传递局部主题、方向、密度、外观、选择模式和受控事件。RTreeItemProvider 提供当前节点，同一节点的布局复用其层级，显式传入子节点时增加一级。RTreeRootReset 重置子树深度，新 RTreeProvider 持有独立事件和选择设置。显式回调优先。使用 row-step 排列普通行，子树顶部间距和相邻行间距来自 spacingVerticalXXS。这个示例按受控方式演示勾选，未覆盖任意节点的级联选择与键盘导航。

运行 pwsh -NoProfile -File verify/tree-provider.ps1。Chrome 的真实 Tree、TreeItem、TreeRootReset 对照原生组件，Web Light、Web Dark、Studio，双向、两种密度、勾选与未勾选共 24 帧。在 100% 缩放下检查缩进、选择标记和文字共 360 区，最大 MAE 2.786。另测原生左右方向下 16 次点击，包含局部回调覆盖、嵌套选择隔离和重新展开。此项不代表所有 Tree API 已对齐。

### 导航上下文与主题行高

运行 pwsh -NoProfile -File gallery.ps1 nav-provider。RNav 与 RNavProvider 共享选择和展开逻辑。RNavCategoryProvider 的 group-index 指向 entries 中的分组，RNavCategoryItemProvider 传递打开状态。使用 nav.is-open(value) 查询分组是否展开。受控模式由调用方响应 item-select 和 category-toggle 更新模型。用条件节点卸载折叠的 RNavSubItemGroup。当前仅显式组合的导航示例验证了指针交互，尚未验证整个导航的键盘注册与焦点移动。

运行 pwsh -NoProfile -File verify/nav-provider.ps1。Chrome 与原生在 100% 缩放下各回放 6 组，每组初始帧加 7 次点击，覆盖 Web Light、Web Dark、Studio，包含两种方向、密度及展开策略，未作全排列。逐帧核对事件、当前项、所属分组、展开列表、首行高度及末行位置。另测每组切换受控后一次点击只发请求。231 个行区域最大 MAE 2.058。行高由 lineHeightBase300 加两倍 spacingVerticalXS 或 spacingVerticalMNudge 得到，Studio 为 30 或 42 逻辑像素。

### 导航键盘基准

运行 pwsh -NoProfile -File gallery.ps1 nav-keys 查看启用方向键的 RNav。普通 Nav 默认按 Tab 和 Shift+Tab 遍历。抽屉正文启用 arrow-navigation 后，Up 和 Down 循环遍历可见项，Home 和 End 定位首尾。展开分组时逆向进入最后一个子项，折叠后跳过子项。标题和分隔线不参与移动。

运行 pwsh -NoProfile -File verify/nav-keys.ps1 重新采集 React Nav 和 NavDrawerBody 的键盘记录并串行回放。普通 RNav、显式 RNavProvider 组合各 4 组 16 步，抽屉正文使用的 RNav 方向键模式 4 组 23 步。220 次核对包含焦点、所属组、累计回调、打开分组和根据状态推导的选中项。Chrome 在激活后等待 350 毫秒再测稳定状态。原生窗口测试将每次组合键同步派发，前后发送激活事件以隔离桌面焦点抢占。未涵盖动画中途导航、窗口间焦点交接、抽屉正文与页脚之间的 Tab 边界。

### 抽屉正文的 Tab 停靠点

RNavDrawer 和 RNavDrawerBody 默认 tabbable 为 false。正文主导航项共享一个 Tab 停靠点，鼠标和方向键更新返回位置，Tab 离开正文，Shift+Tab 从页脚返回最近聚焦的主项或展开的子项。tabbable 为 true 时按可见项逐个遍历。独立 RNav 默认保留逐项 Tab。请为导航项提供非空且唯一的 value。

运行 pwsh -NoProfile -File verify/nav-drawer-keys.ps1 生成 Chrome 实测序列并串行回放。12 组共 232 步，逐步核对焦点、选择值与选择事件，含默认和逐项两种模式、嵌套模式、鼠标切换后继续键盘移动。缓存回放使用 -Replay。回放使用未显示的 Slint 窗口和原生事件循环，不重试输入。另运行 verify/nav-keys.ps1 -Replay 的 220 步回归通过。未测拆分按钮的次级操作、动态删除焦点项和动画中途的 Tab 顺序。


### 抽屉拆分项

运行 pwsh -NoProfile -File verify/nav-drawer-split.ps1，使用 -Replay 可复用 Chrome 记录。用例设置 DrawerDemo 的 split 并组合 has-action、has-menu、has-toggle。默认模式记住拆分项内部的焦点位置，逐项模式允许 Tab 在按钮之间切换。上下键按主项、操作、菜单、固定按钮顺序移动，跳过缺失项，反向进入从最后一个可用按钮开始。菜单按钮仅在导航模式下将上下键交给导航。

20 组 344 步检查焦点、事件、选中状态和固定回调值，包含七种非空组合的两种 Tab 模式，全按钮组合另覆盖双向和两种密度。另有普通及嵌套抽屉 232 步。两组原生回放均使用不显示的窗口，直接向 Slint 事件循环派发输入，隔离真实桌面焦点与按键，不含 Windows 窗口间的激活行为，也未验证实际菜单弹出后的焦点返回。

### 拆分导航项的命令菜单

运行 pwsh -NoProfile -File gallery.ps1 nav-menu。按需导入 base/nav-menu.slint 中的 RSplitNavMenu，传入 commands 并监听 command、change-value 和 navigate-link。单行独立导航可打开 standalone-cycle，在首尾按钮间循环。多行时由调用方处理 navigate。普通 RSplitNavItem 沿用外部 menu-request 接口，无需导入菜单组件。

运行 pwsh -NoProfile -File verify/nav-menu.ps1。React 以 SplitNavItem 的 menuButton 渲染 MenuTrigger 和 MenuPopover，采集 4 组 30 步的实际焦点、菜单可见性、命令序列及点击坐标。原生 Slint 事件循环不显示桌面窗口，按同一顺序回放，共 120 步通过。包含 Escape、Enter、空格、上下循环、Home、End、Tab、Shift+Tab、点选及点击外部。示例采用单行、三个次级按钮和三条命令。尚未覆盖跨窗口弹层、多行抽屉内组合的焦点衔接及像素级对照。

### 菜单列表的局部主题与键盘交互

运行 pwsh -NoProfile -File gallery.ps1 menu-themes。RMenuListProvider 管理焦点、悬停、方向键、首字母搜索和激活请求。模板内的 RMenuList 自动接收上下文，显式属性优先。宿主根据 change-value(name,id,checked) 更新受控 items，复选项按值切换，单选项由宿主保证同组互斥。RMenuActionList 复用相同逻辑。整组选择结果可通过 checked-value-change 接收。

运行 pwsh -NoProfile -File verify/menu-themes.ps1。Chrome 采集九套主题、双向、两种初始勾选状态，36 帧各六行，按 React 行边界分别核验勾选区、标签区和快捷键区。100% 缩放下 648 区最大 MAE 4.778。Web Light、Web Dark 和 Studio 双向共 102 步键盘核对，覆盖禁用、链接、复选、单选及首字母循环。另用 verify/nav-menu.ps1 -Replay 验证 120 步菜单弹层交互。上述视觉数据只覆盖列表，未包含弹层阴影、级联菜单或开关动画。


### 菜单分组选择与快照

RMenuListProvider、RMenuActionList、RMenuPopover、RMenuTrigger 和 RSplitNavMenu 提供 checked-value-change(name,values)，values 为该组变更后的字符串数组。复选和开关按选择顺序追加，取消后再勾选放到末尾，单选只保留一个值。每次请求使用独立数组，旧快照可保留。禁用项和普通命令不会产生选择回调。

默认 controlled-checks 为 true，宿主接收请求后决定是否回写 checked 和 checked-order。初始顺序不同于显示顺序时，为已选项提供从 1 开始的 checked-order，相同序号按模型顺序。设为 false 时组件更新可写行模型。按 name 分组，组内 id 唯一。直接使用行模型时结果只含当前条目。需要跨页选择时请使用下方 RMenuProvider。超过 32 行的收集可能跨事件循环完成，连续请求按顺序处理，替换模型时取消尚未完成的收集。不要依赖整组回调与 invoked 在同一帧触发。

运行 node reference/menu-order.cjs 采集 React 基准并验证，或使用 --native 回放已有基准。verify/menu-themes.ps1 已纳入该项。Windows 默认在独立桌面回放 Slint 操作。另有 80 步首字符搜索对照，覆盖 Ctrl+A、Alt+A、Shift+A、数字和未命中。搜索从下一项开始并循环，可聚焦禁用命令，不改变勾选值。独立列表和保持展开的弹出菜单另有 200 步键盘验证。Enter 每次按下时激活。空格在松开时激活当前焦点项，包括按住期间用方向键移动后的新焦点项。禁用项不触发命令。每步对照焦点、勾选状态、命令记录及勾选值回调。八种配置共 128 步列表对照，另以同一组 React 记录在 RMenuTrigger 内回放 64 步键盘选择。覆盖非空与空初值、多个独立分组、受控拒绝、禁用、重复选择、快照保留、78 项列表连续输入和替换模型。


### 跨页菜单选择

运行 pwsh -NoProfile -File gallery.ps1 menu-provider。勾选 Grid 后使用 Filter 隐藏该项，选择 Guides 和 Large，再通过 Show all 恢复。Grid 与 Guides 同时保留，Small 因同组单选切换被取消。Options 弹层和页面列表共享同一组值。

在 .slint.in 中用 RMenuProvider 包裹 RMenuActionList、RMenuListProvider、RMenuTrigger 或 RMenuPopover。entries 只需传入当前页，checked-values 为按选择顺序排列的 MenuCheckedValue 数组，每对 name 和 id 唯一。初始勾选来自 checked-values。checked-value-change(name,values) 返回当前组所有选中值，包括当前页没有的值。默认自动更新，controlled-checks 为 true 时由宿主回写。与直接使用行模型的 controlled-checks 默认值不同。已显示窗口按每 8 行一组监听 entries 和 checked-values 的原地变更，合并刷新。未显示的窗口可能尚未实例化监听器，此时原地修改同长度模型后需调用 refresh()。busy 期间可继续提交用户请求，队列按点击时的组名和标识处理。超过 64 项的构建或选择处理分批完成。

运行 pwsh -NoProfile -File verify/menu-provider.ps1 采集 React MenuList 基准并回放。四种配置分别走列表选择和触发器弹层键盘输入，104 次对照检查切页前后状态、回调顺序和历史快照，另测 16 批连续操作中途换页与 8 次外部值替换。测试覆盖同名值跨组、受控拒绝、禁用项和 142 个未展示的额外值。弹层使用相同的 React 列表选择记录，不涉及跨窗口行为。


### 菜单分组与子菜单指示

运行 pwsh -NoProfile -File gallery.ps1 menu-groups。模板中的 RMenuGroupContextProvider 通过 heading 设置原生分组的可访问名称，并将标题文字和 header-id 传给内部 RMenuGroupHeader。生成器默认使用实例名加 -label，同一模板多次实例化需要跨实例唯一标识时可显式提供 header-id。RMenuTriggerContextProvider 向内部菜单项传递 has-submenu 与 expanded。显式 has-submenu 优先，兄弟项不继承。该上下文负责指示和展开语义，实际弹层仍由菜单组件管理。

运行 pwsh -NoProfile -File verify/menu-groups.ps1。React 使用相同的两个 Provider，采集标题标识、四项箭头状态和 DOM 边界。九套主题、双向、两种触发器设置的 36 次上下文切换和 468 个视觉区域通过，最大 MAE 3.311。分隔线的占位高度按 12 逻辑像素加主题细描边计算。未用屏幕阅读器验证实际播报。

verify/menu-provider.ps1 还在已显示的原生窗口测试 19 个条目和 9 个选值的等长原地变更，覆盖跨块交换、替换选值、标签和禁用状态更新，检查刷新不产生选择事件。

### 列表框上下文与主题

运行 pwsh -NoProfile -File gallery.ps1 listbox-provider。RListboxProvider 管理键盘焦点、活动项、选择及受控请求。模板中的 ROption 用 item-index 关联 items 数组，自动获得文字、禁用、单选或多选、焦点与点击回调。ROptionGroup 可自定义分组。标准 RListbox 继承上述逻辑并负责滚动和可见区域定位。自定义布局需自行安排滚动容器。

运行 pwsh -NoProfile -File verify/listbox-provider.ps1。Chrome 采集九套主题、双向、单选与多选、有无分组共 72 种组合。标准与显式组合两种列表分别通过 72 项高度核对及 264 个交互状态，交互采样覆盖 Web Light、Web Dark、Studio 的分组列表。显式组合的初始截图按 React 实测边界检查 792 个选项文字、勾选标记和组标题区域，最大 MAE 4.693。高度由显示后的原生窗口读取，输入回放隔离桌面焦点。该项不覆盖组合框编辑、弹出定位及系统读屏。

### 可编辑组合框

运行 pwsh -NoProfile -File gallery.ps1 combobox。base/combobox.slint 中 RComboboxProvider 管理选项模型、单选和多选、自由输入、前缀匹配、展开与活动项。REditableCombobox 使用原生文本编辑和内联列表。输入前缀时保留所有选项，方向键可定位禁用项，但不能选中。使用新组件时在宿主空白区域点击处理里调用 dismiss()，列表默认向下展开，可通过 above 和 max-list-height 显式控制方向及限高。

运行 pwsh -NoProfile -File verify/combobox.ps1。四组 React Combobox 与 Slint 的 92 个状态核对焦点、展开、输入值、活动项和选择事件。输入回放使用未显示窗口。浅深主题中各包含单向和反向布局，测试组合中单选使用浅色、多选使用深色。初始和输入 r 后两种视觉状态按相同数据单独渲染，68 个局部区域最大 MAE 1.318。该脚本的展开态视觉检查仅覆盖中号 outline。前缀匹配与 TagPicker 共用 `base/query-text.slint`，按 ECMAScript trim 规则处理首尾空白，保留原始输入和内部空格。

同一脚本还运行 `node reference/combobox.cjs --editing` 与 `node reference/combobox-input.cjs --editing`，四组共 284 步。普通字符按键请求展开，`input(s)` 更新文字和活动匹配项，单独调用不会请求展开。关闭时空格插入文字，Enter 展开。展开后继续键入时保留空格，方向键导航后按空格选择。单选选择后关闭，多选保留列表。直接插入对照使用 Chrome insertText 与 Slint 的 input 函数，未覆盖系统输入法提交。

### 组合框主题与垂直定位

运行 pwsh -NoProfile -File gallery.ps1 combo-themes 查看样例。运行 pwsh -NoProfile -File verify/combo-themes.ps1 重新采集 React 并对照 Slint，加 -Replay 可复用本地 React 基线。100% 缩放下，7 套官方主题和 2 套自定义主题组合四种外观、三种尺寸、正常／错误／禁用、双向布局与占位／已填，共 1,296 个收起状态。文字、图标、上边、下边、起始边和填充共 7,776 个区域均满足 MAE < 10，最大 6.65。对照图位于 .local/combo-themes/proof.png，左为 React，右为 Slint。

将 viewport-height 绑定到所在窗口的可用高度即可自动选择上下方向。下方不足且上方更宽裕时向上展开，空间相等时优先向下，above 可强制向上。320、240、180 三种视口高度下共 15 个位置的列表顶边和高度与 React 一致。尚未验证水平避让、跨窗口弹出、中文输入法和多 DPI 下的这组组合。

### Spinner 局部主题

RSpinner.theme-index 默认 -1 跟随全局，0 至 8 按局部主题解析圆环颜色、描边、文字颜色、字体、字号、字重和行高。可显式指定 label-font-family。运行 pwsh -NoProfile -File verify/spinner-themes.ps1 采集 React 与 Slint 在 100% 缩放和半周期下的九套主题、双向布局、八种尺寸与六种标签配置。Teams 高对比主题的品牌底色与反色文字同为白色，样例双方均为反色列指定黑底，避免将不可见文字计作一致。

.local/spinner-themes/proof.png 按主题展示 16、32、44px 的左至右样例，左 React、右 Slint。scores.csv 覆盖全部尺寸和双向布局。864 个背景与 864 个圆环区域通过，720 个文字区域的可见墨迹边缘最大差 1px。仍有 40 个 Teams 高对比文字区域 MAE 达到或超过 10，脚本保留失败退出。边缘测量基于相对背景的亮度差超过 24 的像素，不能替代原始像素对照。

文字诊断随 verify/spinner-themes.ps1 一起运行。Chrome DevTools Protocol 读取每个标签实际采用的系统字体及 PostScript 名，Slint 通过测试时注入的只读属性提取 caption 参数。对于 SegoeUI-Semibold 且字重 600 的 Chrome 记录，按 Segoe UI 家族的 600 字重比较。fonts.json 中 720 条记录的家族、字号、字重、行高、文字颜色及内容一致。最大排版宽度差 0.015625px，水平起点差 0.0078125px。Slint 侧读到的是字体请求参数，不能由此断言底层选用的字体文件相同。

scores.csv 中 mae 为默认 Chrome 对 Slint，gray_native 为 Chrome 禁用 LCD 文字对 Slint，gray_chrome 为两种 Chrome 设置互比。文字平均 MAE 依次为 8.243、5.355、8.369，达到或超过 10 的数量分别为 40、0、70。测试仅覆盖 Windows 100% 缩放下的 Loading。灰度结果用于排查，默认 Chrome 仍为验收依据。

### CarouselProvider 与卡片定位

base/carousel.slint 中 RCarouselProvider 持有活动页、循环、受控选择、播放计时和事件。独立使用时传入 pages，将自定义按钮的 enabled 绑定到 can-previous 或 can-next，调用 select-page-by-direction(true) 返回上一页，false 前往下一页。select-page-by-index 从 0 开始。enable-autoplay 控制播放，reset-autoplay 重置运行中的计时，suspended 临时挂起计时。RCarousel 继承同一实现。含自定义焦点控件的宿主在卡片获焦时调用 select-card(卡片序号)，有效序号返回所在页并发送 focus 事件。变宽布局在测量时同步生成反向索引，等宽布局直接计算。

运行 pwsh -NoProfile -File verify/carousel-provider.ps1 采集 React 上下文并在 Slint 回放，-Replay 复用采集。全宽、120px 等宽和混合宽度分别结合双向布局与循环开关，12 组共 156 步的页数、活动页、返回值和事件历史均匹配。另有独立 Slint 测试覆盖暂停、恢复、播放末页回绕、重复启用和受控请求。此项不验证 DOM 焦点事件自动绑定、播放间隔与 React 的时间误差或过渡帧。

### DialogProvider 与弹窗生命周期

运行 pwsh -NoProfile -File gallery.ps1 dialog-v9。RDialogProvider 通过 trigger 和 dismiss 接收请求，open-change 在更新前通知宿主，prevent-default 返回 true 可取消默认更新。受控时由 external-open 决定实际状态。unmount-on-close 默认开启，使用 if state.mounted 控制子树生命周期。关闭后通过 restore-focus 将焦点交还宿主。保留挂载时将 RFluentDialog.focus-surface 设为 true，打开后先聚焦表面。

保留挂载时，React v9 9.75.0 在关闭后仍允许 Enter 激活透明按钮，Tab 也能切换内部焦点。需要这种行为时，显式设置 RDialogProvider.retain-keyboard 为 true，将 RFluentDialog.retain-keyboard 绑定到 provider.preserve-focus，并像样例一样让宿主空白区覆盖整个窗口以接收指针事件。此模式可能触发不可见的保存操作。默认保留挂载策略仍恢复触发器焦点，默认生命周期仍在关闭后卸载。

`RFluentDialog` 默认用标题作为无障碍名称，`surface-label` 可指定独立名称，`description` 对应补充说明。正文按独立文本暴露，避免把排版测量和裁剪副本重复交给读屏软件。独立使用 `RDialogSurface` 时显式传入名称与 `mode`。使用仓库的 Windows Winit 补丁时，普通与非模态对话框映射到 dialog，警告对话框映射到 alertdialog。只有非模态对话框不设置模态标记。未使用补丁时 Slint 1.19.1 仅提供分组角色。

按播报章节准备 comtypes 后运行 `pwsh -NoProfile -File verify/dialog-uia.ps1`，追加 `-Replay` 可复用 Chrome 无障碍树。后台原生窗口对照三种模式、两个方向、默认卸载及显式保留键盘的挂载方式，共 12 组 72 步。LTR 使用标题，RTL 同时覆盖自定义名称与说明。核对 IsDialog、ARIA 角色、模态状态、名称、完整说明和正文与按钮的读取顺序。首次打开之前不暴露弹窗。保留键盘的用例中，Escape 后 Chrome 在焦点仍位于弹窗内时继续暴露内容，另行对照这一状态。该测试未验证真实读屏语音。

运行 pwsh -NoProfile -File verify/dialog-provider.ps1，加 -Replay 复用本地 React 基线。回放 184 个原有步骤和 135 个扩展步骤，扩展组直接读取 React 上下文的 open 与 DOM 挂载情况。保留挂载组显式开启键盘兼容，覆盖关闭后 Enter、Tab、点击原保存位置和重新打开。319 步的开关、挂载、事件历史和按钮焦点一致。另有三个原生用例确认未开启兼容时关闭后按 Enter 会重新打开而不会保存。结果位于 .local/dialog-provider/results.json，数组按打开、挂载、事件历史、按钮焦点排序。测试采用 Chrome 减少动效设置，未验证离场动画中的输入。

### PopoverProvider 与触发器

运行 pwsh -NoProfile -File gallery.ps1 popover。RPopoverTrigger 继承 RPopoverProvider，独立使用时通过 set-open、toggle-open、hover、scrolled 和 focus-changed 转发宿主事件。受控模式设置 controlled 与 external-open，requested 报告目标状态和事件类型，外部确认后再改变展开与焦点。open-change 保留单布尔参数。鼠标离开默认等待 500ms，进入内容区会取消等待。外部滚轮由宿主空白区转发，右键模式或 close-on-scroll 开启时才关闭。

运行 pwsh -NoProfile -File verify/popover-provider.ps1，或加 -Replay 复用 React 数据。Chrome 及未显示的 Slint 窗口分别接收鼠标、按键和滚轮事件。三种触发方式、受控与非受控、双向布局及滚轮关闭选项共 24 组，284 步的展开状态、按钮焦点与回调历史一致。右键模式下，Shift+F10 和菜单键以触发按钮中心为锚点发出 contextmenu 请求，回车和空格不打开弹层。Escape 发出 keydown 关闭请求。受控模式下，宿主更新 external-open 后才转移或恢复焦点。点击组部分样例禁用自动聚焦。悬停组将延迟设为 350ms，验证移入面板后等待 420ms 仍展开、离开 440ms 后发出关闭请求。结果见 .local/popover-provider/results.json。此项未验证触摸移动、跨窗口焦点约束及动效帧。

### DrawerProvider 与滚动分隔线

运行 pwsh -NoProfile -File gallery.ps1 drawer-provider 查看可滚动的工作区选择示例。RDrawerBody 提供 scroll-height、client-height 和 scroll-top，RDrawerProvider 将三者转换为 none、top、middle、bottom。溢出不超过 1px 时不显示分隔线。滚动到顶部时只显示页脚上边线，距离底部不超过 2px 时只显示页头下边线，其余位置两者均显示。RDrawer 内部自动绑定，独立组装时将 header-line 与 footer-line 分别绑定到页头和页脚的 scroll-line。分隔线高 1px，使用 colorNeutralStroke1、durationNormal 与 curveEasyEase。

运行 pwsh -NoProfile -File verify/drawer-provider.ps1，加 -Replay 复用 Chrome 基线。内联及覆盖式、起始侧及末端侧及底部、浅色左向右与深色右向左共 12 组。156 步中视口高度、偏移、状态、上下分隔线最终透明度均匹配，覆盖溢出边界与内容缩短。Chrome 完成过渡后采样，Slint 对照使用减少动效。另有窗口滚轮输入检查顶部、中间、底部、返回顶部。未显示窗口的读数不用于评估动画中间帧。结果位于 .local/drawer-provider/results.json。

### 无障碍播报

运行 pwsh -NoProfile -File gallery.ps1 announce。base/announce.slint 中 RAnnounceProvider 可由宿主接管 notify。RAriaLiveAnnouncer 实现 say、alert 和 announce，直接发送时按 React ariaNotify 的优先级规则同步触发 delivered。priority 大于 1 为紧急，显式传 0 时需设置 explicit-priority。未指定优先级时 polite 优先于 alert。Slint 的两个 accessible-live-region 文本节点交替更新，连发时每 50ms 发布一条，避免同一帧的重复内容被覆盖。

batch-mode 模拟 DOM 回退，按批次标识替换待处理项，按 Fluent 优先队列的堆数组顺序拼接。每轮保持 500ms，空队列清除文字。模式应在创建组件时选定。回退已过滤空字符串，纯空白字符串仍与 React trim 处理有差异。

运行 pwsh -NoProfile -File verify/announce.ps1。Chrome 分别记录 ariaNotify 调用和实际 DOM live region 变更，Slint 回放 18 条直接通知、5 批合并消息。覆盖优先级、同批替换、重复及四语文本。Windows 扩展验证先运行 python -m pip install --target .local/announce/python comtypes==1.4.13，再运行 pwsh -NoProfile -File verify/announce.ps1 -Windows。通过 UI Automation 调用本次启动的示例窗口按钮，验证两次保存分别更新不同节点，断线消息 LiveSetting 为 2，保存与上传完成为 1。结果在 .local/announce 下。未验证 Narrator 或其他屏幕阅读器的实际发声。

### Portal 与挂载点

运行 pwsh -NoProfile -File gallery.ps1 portal。编辑 gallery/only-portal.slint.in，生成器先解析逻辑父级的主题、方向等绑定，再把 RPortal 移至目标容器末尾，浮层可以越过源容器裁剪。默认挂在当前组件根部，可在 Window 模板直接声明窗口级浮层，也可以由子组件指定外层挂载。RPortalMountNodeProvider 的 mount-node 指定默认目标，RPortal 自己的 mount-node 优先。目标容器在接收浮层的模板中命名。位置相对于目标，parent 也指向目标，引用原触发器请使用其名称。示例显式在关闭动作中恢复触发器焦点。

原生编译步骤使用 RPortal 与 RPortalMountNodeProvider 原名。可将 if 和 for 放在 RPortal 或其外层容器上。支持嵌套 RPortal。内层默认继承最近的 RPortalMountNodeProvider，显式 mount-node 只改变当前层的目标。目标须在同一组件内且位于被移动的浮层之外。RPortal 和 RPortalMountNodeProvider 均可使用 `mount-node: root.move-right ? other : host;`，在后一个分支继续串联条件，或用 root 指向窗口。相同目标保留局部状态，切换目标时重新挂载。需要保留的数据应放在逻辑父级。打开 Portal 示例的 show-moving-panel 后点击 Move 可切换目标。编译器按嵌套顺序保留父层条件、循环项和索引。随浮层移动的表达式可使用 root 属性和循环变量，不能跨挂载边界引用另一循环实例的局部兄弟元素。测试将同一组 72 次 React 点击分别在浮层嵌套和普通容器嵌套中回放。动态 Provider 对照按目标设置 key 的 React 实现。React 9.75.0 中未设置 key 的 Provider 切换目标时可能保留无法点击的旧浮层，测试将这组轨迹单独保存到 .local/portal/unkeyed-provider.json。144 次动态点击覆盖直接修改 mountNode 和按目标设置 key 的 Provider。尚不支持浏览器虚拟父节点的完整事件冒泡。手写 .slint 需自行把浮层放入目标容器。自动生成与热更新沿用 tools/provider.cjs。

在 .slint.in 的 RPortalMountNodeProvider 中声明 `capture-click(id)` 或 `bubble-click(id)`。捕获沿逻辑父级由外向内执行，返回 true 会阻止按钮激活。激活后按相反顺序冒泡，直到某个处理器返回 true。按钮设置 `stop-click-propagation` 可保留自身操作并阻止冒泡。物理挂载容器不会收到逻辑点击。

设置 disabled-focusable 后，Button、ToggleButton、CompoundButton、MenuButton 和 SplitButton 的两个操作区向祖先传播点击，自身不激活、不切换状态、不开启菜单。鼠标点击、每次按下 Enter 和松开空格时各传播一次。失焦会取消等待松开的空格操作。enabled 为 false 时也遵循相同规则。

禁用的按钮式链接不派发点击。禁用的锚点和 span 仍向祖先传播鼠标点击，链接自身不激活。设置 disabled-focusable 后，三种链接均传播鼠标点击，键盘操作不触发点击。

编译器连接浮层内直接声明的 RLink、RFluentButton、RToggleButton、RCompoundButton、RMenuButton 和 RSplitButton 的两个操作。用 `click-id` 和拆分按钮的 `menu-click-id` 指定稳定标识，默认使用无障碍标签。Gallery 的 Move 按钮通过 `route` 展示最近一次事件顺序。测试对照鼠标、Enter、空格和禁用状态。浮层中直接声明的 TouchArea 也参与传播，包括未绑定 clicked 的区域。click-id 默认采用元素名称，匿名区域默认为空字符串。clicked 中提前 return 仅结束当前处理器，阻止冒泡需设置 stop-click-propagation。移出区域再松开会取消点击。直接声明和跨文件嵌套封装的目标分别对照同一组 407 条 React 事件轨迹，覆盖重复点击和取消操作。使用 tools/provider.cjs 构建入口，编译器沿 .slint.in 导入关系按实例连接回调。浮层外的同组件实例仍执行自身处理器，不触发浮层监听器。手写 .slint 组件可以声明或继承以下两个回调。激活前调用 capture，返回 true 时取消操作，激活后调用 bubble。构建器监听声明变化并识别导入别名，不改写手写文件。构建器沿相对 .slint 路径解析本地继承、导入的基类和具名重新导出。直接声明、模板封装、手写组件和重新导出的子类各对照 407 条 React 事件轨迹。移除任一回调后，重新构建会解除生成的绑定。该机制不拦截原始指针事件。

```slint
export component ActionTile inherits Rectangle {
    callback route-capture(string) -> bool;
    callback route-bubble(string);
    callback activate();
    TouchArea {
        clicked => {
            if root.route-capture("tile") { return; }
            root.activate();
            root.route-bubble("tile");
        }
    }
}
```

子组件可直接声明匿名 RPortal，并设置 `mount-node: @outer;`，由父模板中最近的 RPortalMountNodeProvider 动态指定目标。未指定时挂到父组件根节点。参见 [Gallery 示例](gallery/only-portal.slint.in) 中的 MovingPanel 与 PanelContainer。

跨多层组件传递时，在每个中间组件中用 RPortalMountNodeProvider 包裹命名的子组件实例，并设置 `mount-node: @outer;`。编译器为引用的属性生成只读别名，并将回调转发给原始组件。遇到就近指定具体目标的 Provider 时停止向外传递。先运行 `node reference/portal.cjs`，再运行 `node reference/portal-input.cjs`，用同一组 React 点击轨迹核对跨一层和跨三层的表现。

请为子组件实例命名，放在条件和重复器之外，将显示条件写在子组件的 RPortal 上。用 `root.property` 和 `root.callback()` 访问子组件公开接口。接收端无法访问子组件私有成员和局部兄弟节点。分文件时用 tools/provider.cjs 一起编译相关 .slint.in 模板，父模板需要导入 RPortal 及浮层内容使用的名称。生成器会在移动浮层前解析所属组件的主题和阅读方向。

运行 pwsh -NoProfile -File verify/portal.ps1。React 实测 body、Provider 默认容器及显式容器，九套主题、双向布局下 108 步开关、点击计数和按钮焦点均匹配，100% 缩放下 216 个面板、按钮、文字和边缘区域均通过 MAE < 10，最大 8.783。对照图 .local/portal/proof.png 左 React，右 Slint。另验证未知目标、循环、条件作用域及嵌套 Provider 选择。

### PositioningConfigurationProvider

运行 pwsh -NoProfile -File gallery.ps1 positioning，四个按钮切换方向。编辑 gallery/only-positioning.slint.in。RPositioningConfigurationProvider 的 configure 纯回调接收 PositionOptions，返回修改后的配置。生成器为同一模板内的 RPositioner、RPopoverTrigger 和教学浮层绑定最近的配置，显式 effective 优先。手写 Slint 也可直接绑定 effective。位置相对视口，before/after 随方向镜像，主轴偏移为正时远离目标，pinned 禁用翻转，仍允许沿交叉轴平移。默认 Popover 偏移包含箭头高度，覆盖配置时自行预留。

运行 pwsh -NoProfile -File verify/positioning.ps1。React usePositioning 在 520×340 视口内组合四方向、五对齐、两种文字方向、11 组尺寸与边界条件，440 组横纵坐标和宽度同时与 Slint 定位器及 Popover 计算值匹配。覆盖固定方向、间距、覆盖目标、匹配宽度和视口内边距。verify/popover-provider.ps1 -Replay 的 284 步交互回归通过。当前未覆盖自定义裁剪祖先、任意候选顺序、自动限高及多 DPI 下的箭头像素对照。

### PresenceGroup 离场与重排

运行 pwsh -NoProfile -File gallery.ps1 presence。RPresenceGroup.keys 接收稳定且唯一的字符串标识，按 items 渲染，alpha(entry) 提供淡入淡出的透明度。首屏直接显示，删除时在原顺序中下一个保留项之前暂存离场项，末尾没有保留项时追加到尾部。重排不重置已存在项的动画，离场结束前重新加入会取消旧的移除计划。默认使用 200ms、curveEasyEase，减少动效为 1ms。业务数据应保留至对应 key 离开 items，并按 key 保存编辑状态。Slint 重复项按位置实例化，不保证重排后保留子控件内部状态。未显示窗口内原地改写同长度模型时应调用 refresh()。合并按每批 64 步分段处理，键查找最坏为平方复杂度，尚未验收大列表。

运行 pwsh -NoProfile -File verify/presence.ps1，或加 -Replay 复用 React 样本。React PresenceGroup 搭配 createPresenceComponent 的 200ms 淡入淡出，按 Web Animations API 时间采样，与 Slint 测试时钟比较 92 帧共 331 个元素的键顺序及透明度，最大绝对误差小于 0.000004。额外通过原生计时器回放按钮、快速移除及恢复，显示窗口验证模型增删改。测试没有测量屏幕实际帧率或任意自定义动画。

### 标识前缀与 React 服务端渲染

运行 pwsh -NoProfile -File gallery.ps1 identity。RIdPrefixProvider.prefix 为嵌套 RId 提供最近的命名空间，RId.prefix 默认 fui-，非空 provided 优先。把 value 绑定到控件 accessible-id。每个 Slint 窗口的序号独立，跨窗口定位应同时使用窗口标识。显式 ID 仍占用序号，改变前缀不会改变已分配的序号。未自动为所有现有控件分配 ID，动态列表重排仍应由宿主提供稳定标识。

运行 pwsh -NoProfile -File verify/identity.ps1，按播报一节安装 comtypes 后可加 -Windows。五次作用域与显式 ID 变更共 20 项与 React 一致，另检查 64 个原生序号和两轮 Windows UI Automation 按钮标识。前缀模板位于 gallery/only-identity.slint.in。

reference/render-root.jsx 在 React DOM 基准端使用官方 SSRProvider 和 RendererProvider。reference/render-server.jsx 每次渲染独立创建 Griffel 缓存并输出 HTML 和样式，reference/render-client.jsx 在目标文档中接管原有节点。verify/identity.ps1 默认同时验证服务端稳定输出、浏览器接管、样式数量、标签关联、输入保存、主题切换和离线页面加载。产物在 .local/rendering 下。仅加 -Replay 时跳过 Web 重新采集。两个 Web Provider 不计入 Slint 原生映射。catalog/coverage.md 与 .local/coverage.html 区分原生入口和 Web 基准，均不表示整体验收通过。

[Unicode 与 UTF-8 规范及复测](docs/encoding.zh-CN.md)

### Toast 与 Spinner 像素对齐复测

Windows 100% 缩放下，Toast 在左至右布局中以右边缘定位关闭链接，避免对带小数的文字起点重复取整。verify/toast.ps1 的 328 个区域最大 MAE 8.867，verify/toaster.ps1 的 240 个区域最大 MAE 3.673，队列和交互断言通过。Toaster 启动标题等待上限从 500ms 改为 3s，交互等待和像素阈值不变。

Spinner 单行文字以中心定位，换行时沿用文字方向的起始边。verify/spinner.ps1 的 3392 个区域全部通过。verify/spinner-themes.ps1 剩余 40 个 Teams 高对比文字区域超差，verify/spinner-wrap.ps1 剩余 20 个中文 20px 换行区域超差。两项脚本均保持失败退出。Chrome 实测使用 MicrosoftYaHei-Bold，Slint 请求 700 字重未改善中文误差，未以改变字号或字距规避。

### Persona 局部主题和排版

RPersona.theme-index 传递至头像、状态标记和四行文字，并从当前主题读取字号、行高、字重、颜色与头像间距。运行 pwsh -NoProfile -File verify/persona.ps1 -Themes 重新采集 React 与原生结果，-Replay 复用已有 React 数据。九主题、两种方向、头像或仅状态、一行或四行、六档尺寸和六种排列，共 6480 条文字数据。Windows 下 CSS 首项 -apple-system 按 Segoe UI 比较，未核验最终字体文件。使用 32 倍字体测量原生文字前进宽度，并结合控件实际对齐属性换算文字起点。字体参数、颜色、行高和纵向布局一致，横向起点及宽度最大差 0.015625px。

运行 `node reference/persona-languages.cjs` 或 `./verify/persona-wrap.ps1`。Windows 100% 下用中、英、日、韩各一组四行文案，交叉五档宽度、三档尺寸、三种文字位置和两种媒体，360 组逐项比较组件总高、媒体及四行文本槽的纵坐标和高度。报告位于 `.local/persona-languages/result.json`。该项验证纵向布局，未比较多语逐字像素。

运行 `./gallery.ps1 persona-languages` 查看四语示例。使用 `.slint.in` 和 `tools/provider.cjs` 时，`RFluentProvider.lang` 可跨文件传给封装中的 `RPersona`，局部指定的语言优先。直接编写普通 Slint 时可显式绑定 `RPersona.lang`。语言不会自动改变文字方向。测试还会动态切换 9 组语言值，检查嵌套作用域及显式覆盖。

默认 Web 主题下，简体中文（zh、zh-CN、zh-SG、zh-Hans）选 Microsoft YaHei，日语选 Yu Gothic，其他语言使用 Segoe UI 及系统回退。显式字体和主题字体优先。中日韩语言默认允许词内换行，其他语言或未指定语言时默认 `keep-words: true`，用普通空格分隔的最长单词估算最小列宽。可单独指定 `font-family` 和 `keep-words`。`keep-words` 仅适用于 Persona。语言选字也适用于 `RText` 及其 17 种排版样式，按组件选择基础字体，等宽和数字字体仍按各自主题配置。运行 `node reference/provider.cjs` 检查语言切换、嵌套作用域及字体优先级。该检查验证字体绑定。默认 Web 字体下，纯可打印 ASCII 文案仍用 Segoe UI。Persona 各行分别选择基础字体，显式设置的自定义字体优先。

`node reference/text-language.cjs`（已接入 `verify/provider.ps1`）通过 Chrome CDP 读取 React Body1 实际使用的字体，并对照 Slint 的首选字体及首选宽度。四种语言中 28 个纯 ASCII 样例检查字体与宽度，另外 12 个单字体亚洲文字样例检查宽度，误差均小于 1px。另有 8 个多字体混排样例，Windows 100% 下首选宽度误差从 0.125–9.5px 降为 0，原生截图文字外接框均相同。运行 `node reference/text-language.cjs --pixels` 加验 RGB，当前 5/8 通过，中文 1 项、英文 2 项仍超出 MAE 10 阈值。默认检查宽度、外接框及日语和韩语环境下的简体汉字缺字回归。参见 `.local/text-language/result.json`。在 `.slint.in` 中，Provider 编译器为 RText 及其排版样式的 ASCII 与中日韩混排字面量生成 `font-runs` 和 `font-flow`。动态文本需同步传入原文及 `tools/provider.cjs` 的 `fontRuns(text)`、`fontRuns(text,true)` 两份模型。默认基础字体从左到右排版时，单行保留完整片段测宽，窄列按英文单词及中日韩字符换行。不换行的窄列沿用原生省略逻辑。Shift JIS 和 EUC-KR 字符集仅用于估计日、韩字体覆盖，不等同于读取已安装字体的字符映射。其他文字系统、复杂标点、非 ASCII 空白及 Persona 多行居中尚未完整验证。运行 `./gallery.ps1 persona-languages` 查看独立文字和 Persona 四行示例。

运行 `node reference/text-flow.cjs left`、`node reference/text-flow.cjs center` 和 `node reference/text-flow.cjs right` 对照 Body1 窄列排版。Windows 100% 下，中、日、韩、英四种环境分别测试四段混排文案和 54、68、80、96、110、150px 六档宽度。按 Fluent 的 `align` 属性分别验证 start、center 和 end。288 个总高度与 Chrome 一致，576 行有色像素的左右边界误差均不超过 1px。详见 `.local/text-flow/report.json`、`.local/text-flow-center/report.json` 和 `.local/text-flow-right/report.json`。编译器为混排字面量生成 `flow-boxes`，测量英文单词并按全角估算中日韩字符，每行仅在词间计入空格。动态模型未提供行框时使用 Flexbox，行末空格可能影响对齐。该项验证换行和边界，未判定逐像素颜色。

在三个方向的命令后追加 `--edges`，可额外验证中西文混排中的英文连字符、超出列宽的单词、首尾空格与连续普通空格。使用 54、68、80、96、110、130px 六档列宽，左右留出空间检查溢出。英文单词中两个字母之间的半角连字符允许在其后换行。首尾空格不占宽度，连续普通空格合并，原始无障碍文案保持不变。单词超宽时从左边界绘制，避免居中或右对齐产生负偏移。新增 288 个区域、516 行边界通过，结果在 `.local/text-flow-edges*`。这些样例不涵盖数字范围、软连字符或通用 Unicode 断行规则。

追加 `--latin` 验证纯英文单词溢出、多词换行、英文连字符和普通空格折叠。四种语言环境、三种对齐、四条文案和六档列宽共 288 个区域、432 行文字，结果保存在 `.local/text-flow-latin*`。检查区域向左留出 28px，能识别居中或右对齐时的错误负偏移。单个无连字符英文长词使用原生文字首选宽度，多词文案由编译器或宿主提供分段。保留原始文字作为无障碍标签。单行省略模式和多行自动换行使用不同逻辑。

追加 `--punct` 验证顿号、全角逗号、句号、全角圆括号和角引号。四种环境、三种对齐、四段文案和六档列宽共 288 个区域、450 行文字，结果在 `.local/text-flow-punct*`。报告保留 Chrome 实际字体和逐字符坐标。相邻中日韩字符和标点组合断行，左括号跟随后字，右括号与句读跟随前字。Yu Gothic 和 Noto Sans SC 在行末仅差半个字宽即可容纳全角右圆括号时收窄，Malgun Gothic 角引号按实测 1169/2048 em 计算。仅验证 Windows 默认字体下的指定组合，不保证其他字体、标点与拉丁字符直接相邻或多重嵌套标点的断行。宿主需使布局参数 `lang` 与控件所在作用域一致，变更语言时重新生成行框。

动态文案可在 Node 宿主中复用 `tools/text-layout.cjs`。每个 UI 线程创建一次测量器，使用 Slint 自身的字体测量和 `RText.next-word` 断行。文案、可用宽度、字号、字重、斜体或行高改变时重新计算。宽度和行高使用逻辑像素，调用方同步设置控件的相应属性。该工具仅服务于宿主，基础组件和独立 Gallery 不依赖 Node 运行时。

```js
const layout = require('./tools/text-layout.cjs')(slint);
const options = {lang: "zh-CN", width: 68, fontSize: 14, lineHeight: 20, fontWeight: 400};
const data = layout('東京 Tokyo 42', options);
// 组件对外暴露 text、font-runs、font-flow、flow-boxes 时可直接更新
layout.applyTo(component, '東京 Tokyo 42', options);
```

`data` 中的 `text`、`runs`、`flow`、`boxes` 分别绑定上述四个属性。非混排文本也要更新空模型以清除旧状态。`node reference/text-rebind.cjs` 在同一实例执行 64 次切换，检查更新后立即读取的高度、模型清空与无障碍标签。三种对齐各 96 组经 `--load-data` 注入的结果另存为 `dynamic-report.json`，与 Chrome 比较高度及行边界，并与同轮静态 Slint 截图逐像素比较。Windows 100% 下两种 Slint 路径的截图一致。

#### Rust 宿主混排

按需引入 [host/text_layout.rs](host/text_layout.rs) 和同目录的 `text-ranges.rs`。模块只依赖 Rust 标准库。按字体、字号、字重和 DPI 提供英文单词及空格的逻辑像素宽度。可按需编译 [host/text-measure.slint](host/text-measure.slint) 并在 UI 线程复用一个不显示的 `RTextMeasure` 实例。示例中的 `probe` 是该实例，`column` 是当前可用宽度。

```rust
probe.set_sizepx(14.);
probe.set_weight(400);
probe.set_italic(false);
let model = text_layout::layout(text, "zh-CN", column, 14., 20., probe.get_space(), |word| {
    probe.set_word(word.into());
    probe.get_advance()
});
```

将 `model.runs` 和 `model.flow` 的 `kind`、`value` 分别绑定到 `font-runs` 和 `font-flow`。将 `model.boxes` 的 `left`、`top`、`extent` 绑定到 `flow-boxes`。原文、列宽、缩放或字体参数变化后重新计算，并同步替换三个模型。不含空格的纯 ASCII、不含已支持标点的纯非 ASCII 或超出当前字符集的文案返回空模型，交由原生文字处理。当前只实现从左到右的默认基础字体混排。

运行 `pwsh -NoProfile -File verify/text-host.ps1` 串行生成 React 对照、静态与动态 Slint 截图并验证 Rust 输出。`-Replay` 复用本地基准。验证通过独立 rustc 进程运行实际分段和布局，Node 仅负责采集 Slint 字宽、传入测试数据和调用原生查看器。312 组模型与 Node 结果一致，三种对齐共 1,152 组截图与静态 Slint 结果一致。报告在各 `.local/text-flow*` 目录的 `rust-report.json`。该命令仅验证模型与查看器路径，完整 Rust 窗口另行验证。更新字符集规则后运行 `node tools/text-ranges.cjs` 生成查询表。

#### 独立 Rust 窗口验收

运行 `pwsh -NoProfile -File verify/text-window.ps1`。仅验收程序使用 [独立 Cargo 工程](verify/text-window/Cargo.toml) 和锁文件，目标目录为 `.local/text-cargo`。Windows 100% 缩放、Winit 和 Skia Software，Slint 固定为 1.19.1。首次构建需备好 Rust 依赖和 Skia 预编译包。即使 Cargo 使用 `--offline`，Skia 构建脚本在本地没有对应包时也可能调用 curl 下载。日常 Gallery 和查看器热更新不进入该工程。

[窗口示例](verify/text-window/main.rs) 通过编译生成的 Rust 类型设置字号、字重和行高，直接调用同进程的 RTextMeasure。运行时重新分段并将三组 VecModel 写入同一窗口。四套各 96 个样例，按每帧 6 列共 64 帧，三种对齐共 192 帧。每次替换模型后立即调用 Slint 的 `take_snapshot`，不截取桌面。该验证覆盖同步模型更新和渲染，未测量系统合成器上屏延迟。

`-Replay` 复用此前生成的 React 与静态 Slint 截图，仍运行 Rust 窗口。`-Executable` 可指定已构建的同一程序。检查每个区域的高度和每行文字左右边界，并要求 Rust 截图与静态 Slint 的 RGB 像素一致。结果保存在 `.local/text-flow*` 下的 `window.png` 和 `window-report.json`。

Persona 支持为 `name`、`primary-text`、`secondary-text`、`tertiary-text`、`quaternary-text` 字面量生成分段。主标题覆盖姓名时只处理主标题。动态文案需同步绑定对应的 `primary-runs`、`secondary-runs`、`tertiary-runs`、`quaternary-runs` 以及对应的 `-flow` 模型，自定义插槽不绘制内置分段。显式指定 `font-family` 时编译器跳过自动分段。

`node reference/persona-mixed.cjs` 采集四种语言、三种文案组合的 React 与原生截图，检查 48 个文字槽内的字形外接框。Windows 100% 下四边偏差均在 1px 以内。加 `--pixels` 执行 RGB 验收，41/48 通过，剩余英语环境 4 个和中文环境 3 个文字区域超差。结果在 `.local/persona-mixed/scores.json`。

Slint 的首选字体属性不能证明实际逐字回退使用的字体。连字符、混排和无空格长单词未完整验证。

100% 缩放默认 Chrome 的 9072 个区域中 7998 个通过。头像和独立状态标记各 1296 个区域全部通过，最大 MAE 分别为 8.373 和 5.917。带状态遮罩的圆形头像在 1× 下将外圆绘制边缘内收 0.15 物理像素，保持内缘及组件尺寸。在线实心标记在 1× 下用原 SVG 路径绘制，6px 标记的路径每侧扩展 0.04 物理像素。独立头像组 1584 个区域、徽章 1464 个区域回归通过。剩余 1074 个超差区域均为文字，禁用 LCD 字体的诊断对照仍有 110 个超差。默认 Web 两主题完整行数测试 3988/4032，verify/persona-wrap.ps1 的换行与自定义头像测试 800/800。未放宽原有阈值。排版检查与像素验收独立，前两组像素检查仍失败。

九主题像素复测后运行 `python reference/persona-offsets.py --themes`。脚本读取超差区域，核对原位分数，再对原生截图的取样框沿两轴各移动 −1、0、1 像素，分别比较默认和禁用 LCD 的 Chrome 参考图。当前 1074 项均未因移动改善。灰度对照仍超差的 110 项全部来自主题 6 第三行 “Studio”，裁剪内非背景像素的外接框和各通道极值均一致。该结果仅排查整像素平移，不能排除字形内部定位、字距和抗锯齿差异。诊断不改写验收分数。

运行 `node reference/persona-advances.cjs` 对照九主题四行英文样例的逐字推进距离。完整 `verify/persona.ps1 -Themes` 包含该项，`-Replay` 不启动浏览器。Chrome 读取 DOM Range，Slint 按原字号重复 64 次测宽，保留后一字符再减去其宽度，计入相邻字偶距。16 种不同组合共 140 个字符位置，最大差值 0.015625px，要求低于 0.1px。结果写入 `.local/persona-themes/advances.json`。该测法针对这四段拉丁文字，不能直接推及复杂连字或双向文本。

主题 6 中上述 110 个黑底白字区域按 RGB 总和折算的平均白色像素数为 Chrome 默认 109.251、关闭 LCD 121.882、Slint 108.410。该数值描述亮度总量，不能证明逐像素相同，也不等同于字形透明度。尚无依据统一调整字距或加粗文字。

### 信息控件的局部主题与事件复测

RInfoLabel 将 theme-index 同时传给 RLabel 与 RInfoButton，按钮继续传给 RPopoverSurface。RPopoverTrigger 的 surface-radius 默认读取局部 borderRadiusMedium，仍可单独覆盖。按 React v9 源码保留弹层的 1px 边框和 12、16、20px 三档内边距。

运行 `node reference/info-styles.cjs`。Chrome 读取打开后的 computed style，Slint 通过临时插入只读属性读取组件值，无需修改发行接口。九套主题 × 三档尺寸 × 23 项，共 621 项一致。覆盖标签和提示正文的字体、字号、行高、文字 RGB，标签字重，按钮尺寸、圆角和选中图标 RGB，以及弹层圆角和背景 RGB。用例为单行 Name 和 Profile，未覆盖多行字距、透明度及所有状态。

`./verify/surface.ps1 info` 与 `./verify/surface.ps1 popover` 生成 Chrome 事件基线并直接向 Slint 窗口分发事件。已有 tests.json 时可加 -Replay。分别检查 168 和 46 步的焦点及开合状态，结果写入各自 .local 目录的 input.csv。该路径不覆盖系统窗口激活或截图。verify/info.ps1 与 verify/popover.ps1 均支持 -Replay，默认使用后台原生事件回放和窗口截图。旧查看器路径曾在信息按钮返回焦点、悬停弹层保持打开处出现失败。

### ProgressBar 局部主题回归

RProgressBar 与 RProgressField 接受 theme-index，默认 -1 继承全局设置。轨道、品牌色、错误、警告、成功和圆角从局部主题解析。显式设置 track 或 ink 仍优先。独立 Gallery 的 scheme 可取 0 至 8。

运行 `./verify/progress.ps1 -Themes`。Windows 100% 下用 Chrome 与 Slint Winit Skia Software 对比九套主题、双向布局、普通和减少动效模式，每个 3 秒周期取八个时间点。288 帧共 7,344 个区域通过。确定进度、平移、透明度脉冲的最大区域 RGB MAE 分别为 0.2975、0.1663、0.5083。带标签及验证消息的字段区域最大为 2.4336。文字阈值小于 10，进度条阈值小于 3。字段位置由 React 元素边界确定，Studio 和 Studio Ocean 的进度条位于 y=512，其他主题为 510。测试使用固定相位，不衡量实时帧率。

使用 `./verify/progress.ps1` 复测全局浅深色。两个命令均支持 -Replay 复用本版本生成的基准截图。

### Tooltip 局部主题与位置

RTooltip 通过 theme-index 读取局部字体、行高、圆角、背景、文字、边框及阴影颜色。按钮的首选高度根据主题行高、描边、图标和尺寸计算。提示框按高精度字宽定位，文字布局宽度向上对齐物理像素，避免窄边界意外换行。Gallery 支持 scheme 及 preview，后者用于固定显示。

运行 `./verify/tooltip-themes.ps1` 对照 React 与 Slint。Windows 100% 下九套主题、LTR 与 RTL、普通与反色、四种首选方位共 144 个受控样例，包含窗口顶部翻转和双行文字。540 个区域均通过 RGB MAE 小于 10 的条件，最高 9.151。坐标和尺寸最大差异 0.015625px。位置来自 Slint Node 解释器和 Chrome 元素边界，截图来自 slint-viewer 和 Chrome。使用 -Replay 可复用 Chrome 基线。

生成原有 tooltip 测试数据后可用 `node reference/tooltip-boxes.cjs --placements` 重放 12 种方位。已有 48 组基线中的 64 个可见矩形均在 1px 容差内。受控定位重放不验证悬停计时、键盘事件和其他 DPI。

### 标签与交互标签的主题对照

RTag、RTagGroup、RInteractionTag 与 TagPicker 各层传递 theme-index，默认 -1。标签描边对齐物理像素，圆形描边半径按中心线计算。双操作标签按主题描边宽度调整主操作、移除区域和分隔线。禁用的次操作保留上下边框。

分别运行 `./verify/tag-themes.ps1 tags` 和 `./verify/tag-themes.ps1 interaction-tags`。基准由 Chrome 实际渲染 React 组件，按 DOM 边界外扩 1px 对照 Slint 原生截图。可加 -Replay 使用现有 React 基准。Windows 100% 下九套主题、左右排版、圆角和圆形各 36 帧，包含三种尺寸、三种外观、图标、头像、双行、选中、禁用与移除按钮。普通标签 2,736 个区域最大 RGB MAE 为 8.7702，交互标签 4,860 个区域最大为 9.4364，均低于 10。proof.png 左侧为 React，右侧为 Slint。

`./verify/tag-picker-wrap.ps1` 另测浅色 LTR、深色 RTL 三档尺寸和三种宽度下的换行。18 帧共 432 个区域通过，最大 MAE 9.905。换行测试未覆盖所有局部主题。上述视觉回归为静态对照，未验证九套主题下的移除事件、悬停、按压、焦点或其他 DPI。

### TagPicker 局部主题换行

运行 `./verify/tag-picker-wrap.ps1 -Themes`，复用 Chrome 基准加 -NativeOnly。九套主题 × 三档尺寸 × LTR/RTL × 250、300、344px 三档宽度，均载入六个标签。选择器左右留白按 spacingHorizontalM 和 strokeWidthThin 计算，输入区域高度取 lineHeightBase300 加两倍垂直内边距，展开图标使用 React 原生的 ChevronDownRegular 路径。

Windows 100% 下共 162 帧。RTag 按 64 倍字号测量文字宽度，使用 spacingHorizontalXXS 作为文本两侧内边距。组内自然宽度单行标签按 4 倍字号和布局尺寸排版，再用 0.25 倍变换绘制，以保留小数坐标。LTR 与 RTL 均使用字体原有字距。标签外框、点击区和多行标签不缩放。Slint Node 对照 Chrome 的 486 个外框、标签组和输入区矩形，坐标及宽高差均为 0。另用 `reference/tag-picker-labels.cjs` 读取每枚标签的矩形与文字盒横向起点和宽度，与 Chrome 扣除实际内边距后的布局对照，972 枚全部一致。结果在 .local/tag-picker-themes/labels.json。此检查不测字形墨迹和基线。旧缓存没有 labels 字段时先执行不带 -NativeOnly 的完整采集。

运行 `./verify/text-lcd.ps1 -Form tag-picker-themes`，追加 `-Replay -Control` 复用同一批 React 图片关闭 LCD。九主题 3,888 个区域开启 LCD 后全部通过，最大 MAE 4.5556。关闭 LCD 复现原版查看器的全部 70 个超标区域。972 个主文字区域的平均 MAE 从 7.7640 降至 1.0674。全局主题另运行 `./verify/text-lcd.ps1 -Form tag-picker-wrap`，432 个区域通过。

独立 slint-viewer 截图的 3,888 个区域中，3,818 个低于 RGB MAE 10。与采用 4 倍文字排版前相同区域逐项对照，74 个恢复通过，无新增超差。972 个文字区域的平均误差由 8.6034 降至 7.7640。仍有 70 个标签主文字区域超标，最高 12.6579，脚本保留失败退出码。全局浅深色样例 54 个矩形、108 枚标签布局和 432 个截图区域通过。九主题 Tag 和 InteractionTag 分别通过 2,736 和 4,860 个截图区域。上述结果未覆盖空选择、展开列表、动态键盘交互或多档 DPI。

运行 `node reference/tag-picker-wrap.cjs --themes --grayscale`，再运行 `python reference/tag-picker-wrap.py --themes --diagnose`。诊断先核对两组 Chrome 布局完全一致，再比较关闭 LCD 字体渲染时的截图。关闭 Chrome LCD 字体渲染后，972 个文字区域均低于 10，包括默认渲染下超标的 70 个。此结果说明字体栅格化影响验收，不能证明每个字形完全一致。结果另存 text-diagnostics.csv，不替代默认 RGB 验收。

### TagPicker 受控展开

`RTagPicker` 默认自行管理列表。设置 `controlled-open: true` 后，由宿主绑定 `open` 并处理 `open-change(bool)`。如果宿主不更新值，列表维持原状态。再次按方向键请求展开或按 Escape 请求关闭时，只要请求与当前状态不同，就会再次通知宿主。

列表展开时默认激活第一项。`disable-auto-focus: true` 可保持活动项为空，触发器仍持有键盘焦点，随后用方向键移动。React v9 9.75.0 在列表关闭且输入框为空时按 Enter，输入框和组合框处理器都会请求展开，因而收到两次 `open-change(true)`。按钮模式仅一次。宿主可以按目标状态处理重复请求。

`node reference/tag-picker-controlled.cjs` 比较三个选项下的展开状态、回调顺序、活动项文字和触发器焦点。32 组共 408 步覆盖输入框与按钮、初始开关、自动激活与手动导航，以及非受控、同步接受、拒绝和延迟确认。延迟组跨事件循环确认，覆盖等待期间再次按键、重复确认和宿主直接开关。乱序用例先应用后发的关闭请求，再应用先发的展开请求，列表跟随宿主最后写入的值。记录在 `.local/tag-picker-controlled/result.json`，常规键盘回归包含此项。

### TagPicker 键盘对照

运行 `./verify/picker-keys.ps1`。Chrome 生成事件轨迹后，Slint Node 向实际 Gallery 控件分发按下和释放事件。加 -Replay 可复用轨迹。两端都有后续 Tab 目标。36 组共 380 步，逐步比较展开、活动选项、标签索引、已选文字顺序、查询文本和焦点是否位于选择器内。九条路径各绑定一套主题和一种尺寸，交叉输入框与按钮、LTR 与 RTL。完整生成和事件重放均为 380 步一致。

禁用选项可以得到活动指示，按 Enter 不选中。输入框模式清空查询并关闭列表，按钮模式保持展开。重复选中已选值仍发出 option-select，Gallery 保留原值。移除单独通过 dismiss 处理。按钮支持前缀搜索和 500ms 字符超时。输入框按左键进入标签，组内按方向移动，到达边界时按右键可返回输入。

常规脚本还运行 `node reference/picker-keys.cjs --caret` 与 `node reference/picker-keys-input.cjs --caret`。116 组 658 步对照 LTR 和 RTL 下的查询、关闭、直接插入、空格选择、删除及跨标签移动。查询开头按左键或退格可进入末尾标签，关闭列表时清空查询。通过后续插入、删除和标签焦点判断光标行为，未直接读取 Slint 选区。RTL 文本位置由同字体隐藏输入框按需测量。混合双向长文本、鼠标拖选与组合输入仍待验证。

中文与重音字符用例给 Chrome 分发键盘事件并插入文字，Slint 端按下并释放对应字符。普通字符按键请求展开列表，单独触发 edited 仅更新查询和匹配。列表关闭或正在键入时，空格插入原文。方向键导航到活动项后按空格可选中该项。前缀匹配按 ECMAScript trim 的字符集合忽略首尾空白，保留内部空白与输入原文。长查询分批处理，后续编辑会替换尚未完成的匹配。

Chrome 单行输入会移除回车和换行，因而输入回放覆盖其余 23 种空白。原生回放另做 31 组查询比较，以 JavaScript 的 trim 和 toLowerCase 为基准，覆盖全部 25 种空白、内部空白、U+FDD0 与 U+FDD1、长空白和不应移除的字符。另检查未完成的查询被替换后活动项仍对应新值。

直接插入用例在 Chrome 调用 insertText。Slint Node 窗口事件没有输入法提交接口，回放时只在内存中的组件副本增加测试接口，写入输入框并触发实际 edited 处理器，不分发模拟按键。覆盖中文、重音字符和多字符文本在开关两种状态下的更新。该对照未验证系统输入法、读屏焦点或像素一致性。

### TagPicker 多语言和长列表

运行 `./verify/picker-keys.ps1 -Extended`，加 -Replay 复用 React 轨迹。Gallery 的 multilingual 开关启用多语言数据，long-list 使用 20 项列表。窗口标题为旧脚本保留前三项，键盘测试直接读取完整 initial 模型。示例在 20 项数据范围内查重并按值删除，RTagPicker 本身仍使用宿主提供的 selected 模型。原地删除时按模型长度校正标签焦点。

按钮过滤 Slint 的控制键和导航键，允许其他单字符参与前缀匹配。扩展对照包含左右排版、输入框与按钮、九个多语言首字符、重复字符与超时、长列表翻页及五项连续选择。44 组 308 步一致，另断言实际选中的文本与顺序。原有 36 组 380 步也一致。浏览器按钮用 KeyboardEvent，文本框用 insertText，Slint 使用窗口按键事件。未覆盖真实 IME、组合字符、补充平面字符或特定地区的大小写转换。

### TagPicker 展开面板

使用 `./verify/tag-picker-panel.ps1`，加 -Replay 复用 React 截图和事件轨迹。Gallery 的 preview 传给 default-open，keyboard-mode 指定首次展开时是否显示活动项轮廓。列表的活动索引与轮廓可见性单独维护，鼠标模式保留活动项以供键盘接续。选项行高、组间描边及内边距读取局部主题。

Windows 100% 下九套主题 × 双向布局 × 三种锚点，分别生成指针和键盘状态，共 108 对截图。短列表在上方或下方展开，长列表包含 20 项，面板高度限制为窗口的 80%。54 组弹层位置、宽高和内容高度与 React 相同。Slint Node 通过窗口内的指针移动初始化布局，不移动系统鼠标。18 组长列表共 324 步，逐步核对方向键、Home、End、PageUp 和 PageDown 后的活动项及滚动位置，最大滚动差 0px。

882 个截图区域 RGB MAE 均小于 10，最大 6.098。包含分组标题、禁用项、双行说明、媒体图标及首项焦点框四边。focus.png 左侧为 React，右侧为 Slint，每组上行为指针状态、下行为键盘状态。这里验证中号、默认展开和可见区域，未覆盖每次滚动后的截图、触摸滚动及其他缩放比例。

### Card 局部主题对照

运行 `pwsh -NoProfile -File verify/card-themes.ps1` 重新生成 React 与 Slint 截图，追加 `-Replay` 可复用本地 React 基准。Card、Header、Footer、浮动按钮与阴影共用 theme-index。横向标题在扣除上下内边距后居中，页脚文字按阅读方向贴末端对齐。

100% 缩放下，7 套官方主题与 2 套自定义主题分别测 LTR 和 RTL。18 个画面的 2144 个可见区域 RGB MAE 均小于 10，最大 8.3728。视口外的底边不计入。对照图位于 .local/card-themes/proof.png，左为 React，右为 Slint。窗口交互另测， card.ps1 和 card-action.ps1 因鼠标移动中断。

### Card 独立输入回归

运行 `pwsh -NoProfile -File verify/card-input.ps1`，已有 React 数据时可追加 `-Replay`。Chrome 采集真实点击和键盘序列，再由 slint-ui 向隐藏窗口派发事件，无需移动桌面指针。9 套主题各测双向布局，两页各 234 步。逐步核对选择位图与回调日志，浮动操作页另核对浮动焦点和三张卡片的动态高度。468 步通过。结果分别见 .local/card-input/input.json 与 .local/card-action-input/input.json。

另用 viewer 重建浮动操作页初始及点击后的选中状态，100% 缩放下 504 个区域 RGB MAE 最大 7.801。对照图 .local/card-action-input/proof.png 左侧为 React、右侧为 Slint，上行为高对比度初始状态，下行为 Studio RTL 展开状态。图标按钮宽度按 React 的 minWidth 和 maxWidth 分别固定为 24、32、40px。这里实测了小号浮动按钮。静态重建未覆盖按住、悬停和键盘焦点帧，Windows 原生消息路径仍由原有窗口测试负责。

### SpinButton 局部主题与输入

使用 `pwsh -NoProfile -File verify/spin-themes.ps1` 生成 React 基准并验证，追加 `-Replay` 可复用缓存。九套主题各测 LTR 和 RTL，含两种尺寸、四种外观、上下限、只读、禁用和无效状态。填充式边框使用 colorTransparentStroke 和 colorTransparentStrokeInteractive，在 Teams 高对比度中保留可见描边。按压焦点线使用 colorCompoundBrandStrokePressed。

100% 缩放静态对照共 2304 个区域，最大 RGB MAE 为 6.33。独立窗口逐步对比 Tab、方向键、翻页键、Home、End、步进点击、输入、回车、失焦与 Escape 的回调序列及全部 32 个输入值，486 步通过。未计入按压动画帧、长按连发和系统输入法。结果在 .local/spin-themes 下，proof.png 左 React 右 Slint，上排 Teams 高对比度，下排 Studio RTL。

### SpinButton 长按时序

运行 `pwsh -NoProfile -File verify/spin-uia.ps1` 对照 React 的 32 个数值输入框和 64 个箭头按钮，核对 Windows UI Automation 的 Spinner、RangeValue、名称、上下限、步长、只读及禁用状态，并实际调用 SetValue 和 Invoke。共享编辑逻辑由 RTextFieldCore 提供，内部 TextInput 不单独发布无障碍节点。RTextField 声明普通编辑框角色，数字输入和组合框由各自外层声明角色。测试同时核对普通和多行编辑框的中文写入、只读状态、密码标记及掩码。Windows 验证使用 `tools/windows-lcd.py` 生成的 Winit 补丁。另对照 8 个样例的 6 轮状态。Windows Value 提供实际文本（如 `Auto`、`8 px`），RangeValue 保留数值，空值时不暴露 RangeValue。React 未指定边界时 Windows 仍以 ±10³⁰ 表示对应范围端点。测试核对 UI Automation 数据，未验证具体读屏器的语音输出。

运行 `node reference/spin-hold.cjs` 串行采集 Chrome 和 Slint 的事件时间及请求值。加 `--replay` 可复用 Chrome 数据。覆盖 16 组短按、长按、移出、递减、空值、受控拒绝、上下限和初值越界。按下前以舍入后的显示数值是否等于边界决定箭头可用性。持续按住时沿用按下时的比较基准，达到边界后仍可重复请求同一值。Chrome 在按钮转为禁用后可能收不到松开事件，额外回调保存在 react.json 的 afterRelease 中。原生端松开即停止，明确保留这项行为差异。1700ms 长按按步值序列与回调节奏验收，受调度影响，末值可不同。事件时间从本次首次回调起算，松开后继续观察 330ms。结果在 .local/spin-hold 下。

锁定版本使用 300ms 初始延迟，之后按上一次延迟乘 0.78 递减。80ms 是插值在累计 1 秒时的值，后续仍继续递减。原生端采用 4ms 定时器下限。移出后停止，达到上下限不再空转。受控值拒绝时保留显示值，长按请求继续累加。

前 20 次回调比较累计时间差小于 50ms。1.7 秒长按单独检查两端连续步值、最终显示与各自末次请求一致、至少 50 次及尾段平均间隔 3.8 到 6.5ms。此次 Chrome 86 次，Slint 91 次，末值分别为 44 和 46.5，仍有调度差异。其余 8 组逐项比较回调及末值。该测试使用软件派发的指针事件，未覆盖物理触控板。

### Dialog 局部主题

运行 `pwsh -NoProfile -File verify/dialog-fit-themes.ps1`，可追加 `-Replay` 复用 React 截图。九套主题、双向布局各测 360×440 堆叠操作、720×440 起始侧操作和 720×440 非模态弹窗。局部主题传入表面、遮罩、阴影、标题、正文、关闭按钮及操作区。堆叠高度依据按钮首选高度计算，RTL 正文用放大测量的空格宽度校正换行位置。

100% 缩放下 54 帧共 540 个区域 RGB MAE 均小于 10，最大 5.736。对照图 .local/dialog-fit-themes/proof.png 左 React 右 Slint。独立运行 `pwsh -NoProfile -File verify/dialog-provider.ps1 -Replay` 复核原有 319 个交互状态。该交互集未按九套主题展开，主题截图未包含长内容滚动或动画过渡。

### Dialog 长正文滚动

运行 `pwsh -NoProfile -File verify/button-border.ps1` 检查 Studio 和 Studio Ocean 小号按钮在 100%、125%、150%、175%、200% 下的边框过渡。同步推进 Chrome 四条边的动画和 Slint 编译版时钟，聚焦和失焦各取 13 个时间点，共 260 次比较。检查由布局推算的物理边框宽度和总高度，未对照栅格化后的边缘颜色。两套主题均先将过渡起止宽度换算为整数物理像素，插值后逐帧向下取整。

运行 `python -I verify/dialog-traversal.py` 串行验证九套主题。每套主题在独立 Windows 桌面上运行，超时为 270 秒。结果保存在 `.local/dialog-scroll-traversal-<编号>/`。脚本核对主题、模式、方向和窗口尺寸的 216 种组合，共比较 2,160 次焦点和滚动状态。追加 `--replay` 可复用全部 React 基准。

快速序列在按键后等待 60ms。运行 `node reference/dialog-scroll.cjs --traversal --theme=7 --settled` 单独验证 Studio 稳定状态，Chrome 和 Slint 在每次按键后分别等待 500ms 和 225ms，均超过 100ms 的边框过渡时长。100% 缩放时，Studio 按钮失去键盘焦点后按主题时长保留 1px 边框，再恢复 2px。短窗口只在边框高度变化的范围内恢复底部对齐。此项检查焦点和滚动位置，未覆盖分数缩放下的中间帧像素。

运行 `node reference/dialog-scroll.cjs --traversal` 单独验证模态、警告和非模态对话框。默认使用 Web 浅色主题，可用 `--theme=0` 到 `--theme=8` 选择主题。分别在双向布局和四种窗口尺寸中显示 24 行正文。对 120 个 React 状态分别使用 Shift+Tab 和 Key.Backtab 回放，共 240 次比较，核对焦点及内外两层滚动位置。高度低于 360px 的非模态布局从关闭按钮直接移到首个操作，反向返回关闭按钮时外层滚回顶部。模态和警告对话框在操作按钮之间循环。追加 `--replay` 可复用采集结果。

运行 `node reference/dialog-scroll.cjs` 串行采集并比较 Chrome 和 Slint，追加 `--replay` 可复用 React 数据。9 套主题、LTR 与 RTL、400×420、680×280、400×300、680×360，共 72 个模态窗口。每个窗口显示 24 行正文，依次检查打开、Home、滚轮下移 96、滚到底、回移 64、End、Home、滚到顶、Tab。逐步比较外层 scroll-offset、正文 content-offset 及焦点，648 个状态一致。Tab 后两端均等待 500ms 采集稳定值。使用 `--probe` 可单独检查 Chrome 自定义主题下的按钮高度和滚动上限。结果见 .local/dialog-scroll/results.json。

使用同字体的单行实际测量高度计算行数，避免把 24 行 Arial 正文算成 25 行。键盘焦点按钮采用 1px 边框，堆叠时按各自高度求和，横排取较高按钮。该测试未比较动画中间帧、触摸惯性和非模态长正文。

### 非模态 Dialog 正文焦点

运行 `node reference/dialog-scroll.cjs --non-modal`，追加 `--replay` 可复用 React 采样，追加 `--sample` 仅运行独立的 8 例子集。完整集沿用上面的九主题、双向、四窗口尺寸和 24 行正文。每例执行打开、滚轮下移 96、End、Home、Tab、End、Home、Tab、连续三次 Shift+Tab。焦点和两层滚动偏移在 792 个状态下与 React 相符。测试输入和结果分别在 .local/dialog-scroll-nonmodal/tests.json 与 results.json。

常规窗口的正文溢出时可通过 Tab 聚焦，content-focused 可供宿主读取。Home 和 End 在正文聚焦时控制内部滚动。矮窗口滚动整个弹窗，正反向切换按钮时同步显示对应操作区。Shift+Tab 从关闭按钮回到外部 Open 触发器。模态 648 步和 Provider 319 步另行回归通过。此测试核对稳定位置与焦点，未测焦点环像素、触摸惯性或滚动动画中间帧。

### Dialog 弹窗动效

运行 `node reference/dialog-motion.cjs` 采集 Chrome Web Animations 关键帧、缩放与透明度，并对照 Slint。追加 `--replay` 可复用 .local/dialog-motion/tests.json。普通、警告和非模态弹窗分别测进出各 16 个时间点，96 组最大绝对误差 0.00000342。非模态没有遮罩。另测实时开关、减少动效、退出期间重新打开的挂载状态。采样对比动画属性，未逐帧比较渲染像素，也未验证反向中断的曲线连续性。

RDialogMotion 按 React motion 的 250ms 曲线独立计算弹窗和遮罩进度，缩放范围 0.85 至 1。条件挂载时设置 appear，Provider 与弹窗应共享 animated，关闭后保留绘制直至退出结束。默认关闭立即禁用输入。显式 retain-keyboard 仍遵循先前的焦点保留约定。静态主题截图开启 reduced-motion 采集最终布局，避免 viewer 捕获进入动画的起始帧。540 个静态区域和 319 个减少动效交互状态通过。

### Dialog 动效中断和截图

运行 `node reference/dialog-reverse.cjs`。三类弹窗各测两个方向，在 135ms 切换。锁定 React 会创建新的动画并从端点播放，Slint 同时重启完成计时器。另测实时反转、Escape 主按钮焦点环保留及重开清除。Provider 的 319 步回归通过。

运行 `node reference/dialog-frames.cjs`，可用 `--replay` 复用基准。对模态、非模态各测进出 10、60、125、200、240ms。Chrome 暂停动画，Slint 在 .local/dialog-frames 的临时副本注入等效采样时刻和 Escape 前的默认焦点目标。图像测试独立于键盘路径。初次对照 140 个区域中 138 个低于 RGB MAE 10，模态进入 60ms 和 125ms 标题分别为 13.241、17.361，纵向偏移约 1px，当时测试返回失败。proof.png 左 React 右 Slint，scores.csv 保存所有分数。

### Dialog 缩放基线复验

新增 `node reference/dialog-frames.cjs --dense`，每个方向从 10ms 到 240ms 每隔 10ms 取样。关闭阶段仅对标题启用缓存。缩放期间仅为 100% DPI 的 Segoe UI 20px 标题补偿 0.3px，不调整静止位置。重新采集后的常规 140 个区域与加密 672 个区域均通过 RGB MAE 小于 10 的门槛，两套采样部分重叠。最高 9.912，接近阈值。独立回放静态主题 540 个区域、动效属性 96 个时间点及反向切换均通过。

加密输出在 .local/dialog-frames-dense 下。Chrome 不同轮次在相同时间点也可能产生不同的文字栅格，曾在早期非模态进入 125ms 样本观察到差异。这里仅覆盖100% 缩放、浅色、LTR 和固定窗口尺寸。

### Toast 与 Toaster 局部主题

运行 `pwsh -NoProfile -File verify/toast-themes.ps1` 或 `pwsh -NoProfile -File verify/toaster-themes.ps1`，已有 React 数据时可追加 `-Replay`。Toast 标题行高固定为 20px，正文、链接、意图图标和阴影读取局部主题。RTL 页脚链接在末端对齐。Toaster 沿用 React motion 固定的 200ms 折叠和 400ms 淡入淡出时长，单独运行 `verify/toaster-motion.ps1` 可复测。

六个停靠位置、双向布局和九套主题下，八条通知及移除第七条后的 1080 个区域均通过，最大 RGB MAE 4.797。Slint 在临时页面关闭动画后调用 dismiss，React 以实际关闭后的元素坐标为准。Toast 另测默认与反色外观，144 步输入通过，包含阻止关闭、Tab、Enter 和点按。1476 个视觉区域中 1446 个低于 10。页脚第一项以 64 倍字号测量文字宽度，第二项启用 RLink 的 fractional-position，以 4 倍文字布局和 0.25 倍变换保留小数横坐标，纵向中心仍对齐物理像素。自定义主题 Undo 的 20 个区域恢复通过。高对比度反色链接仍有 30 个超差，最大 12.549，脚本保留失败返回值。

运行 `node reference/toast.cjs --themes --grayscale` 后执行 `python reference/toast-themes.py --diagnose`。诊断核对两组 Chrome 布局一致，再以关闭 LCD 字体渲染的 Chrome 截图对比原生截图。540 个链接区域最大 MAE 为 7.196，数据见 .local/toast-themes/link-diagnostics.csv。scores.csv 中的 gray_mae 是默认截图转换为亮度后的差异，两种指标均不替代 RGB 验收。

### List 局部主题与行内操作

运行 `node reference/list-themes.cjs` 生成 React 基准，随后运行 `pwsh -NoProfile -File verify/list-themes.ps1 -Replay` 复测。也可以省略 -Replay 由脚本先采集基准。九套主题、LTR 和 RTL、无选择、单选与多选，分别覆盖普通行和含编辑、复制、删除按钮的复合行。行内小图标按钮固定宽 24px，主题描边变厚时行高随按钮增加，避免行距累积误差。

108 个初始列表高度与 React 一致，1818 个初始视觉区域 RGB MAE 最大 2.806。3438 步输入逐项核对焦点行、复选框焦点、选中状态和回调序列，复合行另核对焦点按钮索引。覆盖禁用选择、跳过禁用操作、阻止选择和正反向 Tab。截图为 100% 缩放的初始状态，未覆盖每步焦点环像素及多行换行。结果在 .local/list-themes 下，proof.png 中每组左 React 右 Slint。

### 四语 List 与 UTF-8 回归

运行 `./gallery.ps1 encoding` 查看混排与勾选菜单。运行 `./verify/encoding.ps1` 复验文本链路。运行 `./verify/list-themes.ps1 -Wrap` 比较英、中、日、韩多行列表，追加 `-Replay` 可复用本地基准。ListRecord.font-family 可指定行字体，未指定时继承 Scoped.face-base。中文及日文样例采用 Microsoft YaHei UI，韩文保留主题字体的系统回退。

108 组多行列表的 702 步高度与交互检查通过。自定义主题中 Arial 15px 的实际行距与声明值存在偏差。List 使用 16 行测量实际行距，普通行共享主题字体测量结果，单独指定字体的行按自身字体计算。100% 缩放复测 1818 个视觉区域全部通过，最大 RGB MAE 7.606。单行列表 3438 步与 1818 个视觉区域回归通过。多行结果位于 .local/list-wrap。

### Carousel 局部主题与导航

运行 `node reference/carousel-themes.cjs` 采集 React 基准，再运行 `pwsh -NoProfile -File verify/carousel-themes.ps1 -Replay` 验证。九套主题、LTR 与 RTL 各测六种组合，涵盖内联、宽内联、覆盖、宽覆盖、展开覆盖、圆点和缩略图。卡片、阴影、导航和自动播放按钮使用局部主题。导航栏按按钮和缩略图自然高度布局，播放按钮使用 colorTransparentStroke 保留高对比度描边。

100% 缩放下 108 帧共 1044 个初始视觉区域通过，最大 RGB MAE 9.498。减少动效时逐步核对焦点索引、当前页和回调顺序，1584 步通过。另跑 `verify/carousel-provider.ps1 -Replay` 的 156 个状态通过。结果在 .local/carousel-themes 下，proof.png 每组左 React 右 Slint。未覆盖九套主题下拖拽过程、定时播放时序和不等宽卡片重排。

### Carousel 鼠标拖拽

在仓库根目录运行 `node reference/carousel-drag.cjs`，先用 Chrome 采集 React 的当前页和回调序列，再在 Slint 原生窗口回放相同的鼠标轨迹。已有基准时可加 `--replay`。结果在 `.local/carousel-themes/drag-result.json`。

Web 浅色主题下，LTR 和 RTL 各 23 组，共 56 次拖拽。覆盖短划、停顿、反向、回到起点、连续拖动、首尾限制、循环跨页、不等宽卡片及关闭首尾留白后多个页码共用吸附点。每次释放后分别比较当前页码和累计回调序列，56 次均通过。

默认将 Chrome 的鼠标事件相对时间传入 pointer-time，以隔离调度误差。另跑 `node reference/carousel-drag.cjs --replay --live` 按采集的时间调度事件，使用原生时钟，结果写入 drag-live.json。两种模式均记录计划与实际派发时间。旧版无时间记录的缓存需要重新采集。实时测试仍可能受调度抖动影响。按 170 毫秒采样段估算鼠标惯性，二分查找实际页面的吸附位置。测试只验证上述轨迹的落点和事件，不验证触摸、临界速度或逐帧运动轨迹。

### Carousel 自动播放

运行 `pwsh -NoProfile -File verify/carousel-icons.ps1`。Chrome 对照锁定的 React v9，Rust 编译同一份 Carousel Gallery，在后台发送输入并采集窗口客户区。九套主题、LTR 和 RTL 各 10 个状态，覆盖 Tab、空格按下和松开、Enter、悬停、按下、释放、移出与再次点击。窗口标题核对焦点、页码和事件，图标及整按钮按 React 实际边界比较。播放时采用选中背景、前景和描边，按压及悬停优先。Windows 100% LCD 下，180 个状态、360 个区域通过。图标最大 RGB MAE 3.6950，整按钮最大 6.0202。此项使用 30 秒翻页间隔，单独核验切换后的稳定画面。

同一脚本加 `-Mode mixed` 检查混合卡宽的 72 个状态和 1,302 个区域，加 `-Mode resize` 检查视口宽度切换的 32 个状态和 549 个区域。两套均通过。三种模式分别生成 React 基准，已有对应基准时可加 `-Replay`。结果在 `.local/text-lcd/carousel-icons`、`.local/text-lcd/carousel-mixed`、`.local/text-lcd/carousel-resize`。缩放测试只改变轮播视口的逻辑宽度，不切换系统 DPI。

`RCarouselProvider` 与 `RCarousel` 的 `controlled` 管理页码，`playback-controlled` 单独管理播放。非受控时使用 `default-playing` 设置初始播放状态。受控时把 `playing` 绑定到宿主状态，点击播放按钮或调用 `enable-autoplay(on)` 请求改变状态时通过 `playback-change(on)` 通知宿主。请求值与当前值相同则不通知。宿主可以忽略请求或稍后确认。确认前按钮、图标和计时器都跟随已确认值，宿主直接更改绑定不会重复发出请求。

`node reference/carousel-playback.cjs` 先从锁定的 React 基准采集状态，再向未显示的 Slint 测试窗口发送指针事件。追加 `--replay` 可复用基准。使用 600 毫秒间隔，LTR 和 RTL 各测默认播放与受控播放，共 32 步。覆盖未确认的连续请求、延迟确认、宿主主动停止和重新播放。比对 React 的 aria-pressed、播放与暂停 SVG 路径、页码和回调记录，以及 Slint 的嵌套按钮选中值、图标选择、播放值、页码和事件。结果位于 `.local/carousel-playback/result.json`。此测试不比较图标的栅格化误差。

`node reference/carousel-autoplay.cjs` 先运行 Chrome，再向未显示的 Slint 测试窗口发送操作。用 `--replay` 复用本地 Chrome 记录。结果保存在 `.local/carousel-themes/autoplay-result.json`。测试采用 500 毫秒间隔，Web 浅色 LTR、Web 深色 RTL 各测可拖动循环和不可拖动非循环，四组共 68 步。页码、累计回调、播放按钮选中状态均与 React 一致。采样覆盖鼠标与焦点交叠、两种离开顺序、手动跳到末页后计时重置、自动回绕和主动停止。未测后台窗口节流与毫秒级误差。

`playing` 表示用户选择的播放状态。悬停、拖动或内容区焦点会临时暂停，不触发 `playback-change`。三者全部解除且宿主未设置 `suspended` 时重新计时。导航按钮获得焦点不会暂停。嵌入可聚焦控件时需将内容区焦点状态绑定到 `RCarousel.viewport-focus`，独立视口使用 `RCarouselViewport.child-focus`，测试用 FocusScope 模拟宿主焦点绑定。

### Toolbar 局部主题与焦点

运行 `pwsh -NoProfile -File verify/toolbar-themes.ps1`，加 `-Replay` 可复用 React 采集。100% 缩放下，九套主题、三个尺寸、横纵布局、LTR 和 RTL 共 108 帧。图标工具栏 864 个区域 RGB MAE 均小于 10，最大 3.222。2376 步键盘与鼠标操作逐步比对焦点、选中项和回调。禁用按钮点击后再按 Enter 不触发原焦点按钮。用 `focused` 判断工具栏是否持有焦点，`index` 保留导航位置。

同窗放置 18 个工具栏，与相同坐标独立绘制的结果逐像素比较。九套主题全部通过。结果见 `.local/toolbar-themes/grid.png`、`scores.csv` 和 `input.json`。本组未覆盖文字堆叠、其他缩放或所有交互态的截图。

### Toolbar 图文堆叠与多 DPI

Windows 运行 `pwsh -NoProfile -File verify/toolbar-stack.ps1`。加 `-Replay` 可复用 Chrome 的截图和布局数据。以 Winit 和 Skia Software 的窗口客户区实际像素比较，校验物理尺寸，遇到未绘制帧重试。九套主题、LTR 和 RTL、100%、125%、150%、200% 共 72 帧。每帧检查 7 个按钮、4 个图标和 4 个文字行区域，共 1080 项，最大 RGB MAE 5.932，阈值 10。结果在 `.local/toolbar-stack`，proof.png 左 React 右 Slint，保留原始像素。该组只检查初始状态。

`ToolItem.icon-path` 接受 20 × 20 视口的单色 SVG 路径数据，优先于 `icon`。使用 Slint Path 以保留小数坐标，图片和彩色资源仍用 `icon`。运行 `node reference/toolbar-paths.cjs` 从已锁定的八个 Fluent SVG 生成 Gallery 所需路径。堆叠高度使用图标高度、主题行高、上下内边距和描边。React 示例中三个 Save 按钮都按中号绘制，标准主题高度为 52，Studio 为 56 个逻辑像素。

### Toolbar 多 DPI 交互态

在 Windows 上依次运行 `node reference/toolbar-stack.cjs --states` 与 `pwsh -NoProfile -File verify/toolbar-stack.ps1 -States -Replay`。前者以 Chrome 捕获 React 交互态，后者通过 Slint Node 窗口接口发送键盘及指针事件，按物理像素读取原生窗口。可加 `-Only 52` 单独采集指定编号，再用 `python reference/toolbar-states.py 52` 比较。

九个主题分别覆盖 LTR、RTL 和 100%、125%、150%、200% 缩放。每组依次测试单选项选中焦点、方向键移动、Tab 切入命令组、空格按住、悬停另一命令时保留焦点、鼠标按下、悬停禁用命令。检查按钮、图标、文字行和保留焦点的按钮，另校验填充采样点 RGB 与焦点边缘。键盘焦点使用 1 像素边框、主题细描边内阴影与主题透明描边外轮廓。按住空格时仅保留内阴影。结果在 `.local/toolbar-stack/state-scores.csv` 和 `states-proof.png`，左 React 右 Slint。该组按稳定帧比较，不测动画时序。  504 帧共 1296 个区域通过，最大 RGB MAE 6.482，阈值为 10。

### Toolbar 颜色过渡

依次运行 `node reference/toolbar-motion.cjs` 和 `node reference/toolbar-motion-input.cjs`。Chrome 通过 Web Animations API 暂停工具栏 Save 按钮的过渡并逐毫秒读取计算颜色。Slint 向独立 RToolbarButton 派发真实指针事件，读取实际动画时钟、背景、文字和图标颜色。九主题分别覆盖正常及减少动效模式的移入、按下、松开、移出，共 72 段。背景与文字按 durationFaster 和 curveEasyEase 过渡。高对比主题悬停和按压颜色相同，不产生多余过渡。减少动效时 React 为 0.01 毫秒，Slint 按 0 毫秒执行。宿主通过 reduced-motion 传入偏好。

完整回放运行 `pwsh -NoProfile -File verify/toolbar-motion.ps1`。加 `-Replay` 使用已有 Chrome 数据。正常过渡以 Slint 的 animation-tick 为时钟，与相同毫秒的浏览器颜色比较。样本数随调度变化。透明度直接比较，RGB 差值按两端较大的不透明度加权，每个通道允许 1 个色阶。主题索引切换直接同步颜色，避免首帧残留上一个主题。

反转基准在 Chrome 中分别将悬停与按下过渡暂停在第 25、50、75 毫秒，再移出或释放鼠标，检查反转前后颜色连续。Slint 使用真实指针事件和注入的采样时钟，在反转后 0 到 100 毫秒逐毫秒读取。背景和文字独立计算已走过的缓动比例，按该比例缩短反向过渡，混色时采用预乘透明度。九套主题共 54 组、5454 次采样，最大通道误差 1。结果位于 .local/toolbar-stack 下的 motion.json、motion-result.json、reverse.json 和 reverse-result.json。反转测试验证的是属性随时间的变化，不代表显示器能逐毫秒显示每帧。

### Drawer 与 NavDrawer 局部主题

运行 `pwsh -NoProfile -File verify/drawer-themes.ps1`，加 `-Replay` 可复用 React 采集。100% 缩放下，九套主题分别覆盖 LTR 与 RTL，NavDrawer 包括两种密度和两侧打开方向，Drawer 包括内联和覆盖模式以及起始侧、结束侧、底部三种位置。合计 180 帧，每帧检查 9 个组件区域和整窗。1800 项 RGB MAE 均低于 10，最大 4.587。用 Chrome 采集的按钮中心坐标回放 Slint 事件，504 步累计回调一致。结果见 `.local/drawer-themes` 下的 proof.png、scores.csv、input.json，图中左 React 右 Slint。

Drawer 的标题、导航、正文、页脚、按钮、遮罩和阴影从父级传递 theme-index。宿主插入的正文也需显式绑定同一主题。Studio 下页眉与页脚使用按钮首选高度。显式侧边分隔线保留 1 个逻辑像素，未显示时按主题细描边留位。

另行回放已有基准 `verify/drawer-provider.ps1 -Replay`、`verify/nav-drawer-keys.ps1 -Replay`、`verify/nav-drawer-split.ps1 -Replay`，分别通过 156 步滚动状态、232 步导航和 344 步拆分操作。这三组未扩展到九套主题。初始截图不覆盖多 DPI 和开关动画。

### Drawer 开关动效

运行 `pwsh -NoProfile -File verify/drawer-motion.ps1`，加 `-Replay` 复用 Chrome 采集。面板位移和透明度使用 Fluent 的进入减速和退出加速曲线，遮罩单独线性渐变。两层阴影按面板进度缩放偏移、模糊半径和颜色透明度，再与面板一同合成淡入淡出。四种尺寸的持续时间分别为 250、300、400、500 毫秒。sample-time 默认负值使用实时动画，非负值用于采样，表示从当前进入或退出阶段开始经过的时间。

内联与覆盖模式、四个尺寸、三个位置、LTR 与 RTL、开与关共 96 段。在 Web 浅色 LTR 和 Studio RTL 上比较 Chrome Web Animations 与 Slint 的 960 个时间点，检查位置、尺寸、面板及遮罩透明度。另检查减少动效时的终态。原生实时回放四个尺寸的开关，按毫秒时间截断范围和采样时钟比较。小号抽屉在 50、125、200 毫秒采集 72 帧，比较整窗、面板、边缘阴影区域和关闭时的触发按钮，252 个区域最大 RGB MAE 3.178，阈值为 10。见 .local/drawer-motion 下的 proof.png、input.json、live.json 和 scores.csv。多 DPI 动效尚未验证。

### Drawer 动效反转

`verify/drawer-motion.ps1` 同时执行反转验收。单独运行 `node reference/drawer-reverse.cjs` 采集基准，再运行 `node reference/drawer-motion-input.cjs --reverse` 复测。反转基准需要时请先用 `node reference/drawer-motion.cjs` 生成普通开关数据。

锁定版本的 React 在方向改变后丢弃旧动画，面板和遮罩从新方向的起点按完整时长播放，因此中途改变方向会出现位置跳变。Slint 同步重置阶段时间和完成计时器，避免上一个方向的计时器提前结束新动画。覆盖 4 种尺寸、内联和覆盖模式、开转关与关转开。起始侧 LTR 在 25%、底部 LTR 在 50%、结束侧 RTL 在 75% 处反转。48 组共 288 个 Chrome 对照点通过。实时回放另记录属性写入到 Slint 处理变更的延迟，限制在 16 毫秒内。1060 个实时采样与同一时刻的采样模式一致。结果在 .local/drawer-motion/reverse.json 和 reverse-result.json。本组每段只反转一次。

覆盖式抽屉在面板透明度首次大于零后将焦点交给返回按钮，无返回按钮时交给关闭按钮。用 `pwsh -NoProfile -File verify/drawer-focus.ps1` 对照 React 的 Tab、Shift+Tab、Escape、Enter 与重新打开过程，加 `-Replay` 可复用 Chrome 基准。窗口创建等待和按键响应等待分开计时。标准、紧凑、有无页脚及 LTR、RTL 共 8 组，130 步核对焦点与累计回调。


### 颜色选择器局部主题回归

`RColorPicker` 将 `theme-index` 传给二维色板、色相滑轨、透明度滑轨和阴影。默认值 -1 继承应用主题。透明度底纹使用本地绘制的 10 × 10 SVG，React 测试页拦截远程底纹请求并使用同一资源。此对照覆盖平铺位置、裁剪、渐变和合成，未独立验证远程位图的每个像素。

运行 `pwsh -NoProfile -File verify/color-themes.ps1` 生成 React 基准并串行回放 Slint。九套主题分别组合左右方向和方圆外观。每例核对 24 步 HSVA 与回调计数，在初始、键盘调整、切换焦点、点击、拖动后各比较 10 个区域。使用 `-Replay` 复用 React 截图与输入序列，追加 `-Only 22` 可单独排查第 22 号用例。完整对照图与评分位于 `.local/color-themes/proof.png` 和 `.local/color-themes/scores.csv`。




### Switch 开关

运行 `./gallery.ps1 switch` 查看中号和小号开关、标签在前、在后和在上方的排列。单独引用 `base/switch.slint`，原有 `base/selection.slint` 入口继续导出 RSwitch。默认由组件维护 checked。受控模式设置 controlled 并在 change(value) 中更新数据源。禁用时设置 enabled 为 false，需保留键盘焦点时可设 disabled-focusable。空格键释放触发一次切换，Enter 不切换。

运行 `pwsh -NoProfile -File verify/switch.ps1` 对照九套 React 主题、两种文字方向和自然宽度、固定 152px 宽度两种布局。覆盖滑轨、标签、初始勾选、禁用、点击、Enter、空格和外部赋值。前置标签配合显式宽度时，React 输入命中区锚定在容器末端，可能与可见滑轨错开。需要完整点击滑轨时优先采用自然宽度。开关的长标签与动态状态以以下独立脚本验收。


### Checkbox 复选框与切换控件验收

运行 `./gallery.ps1 checkbox` 查看两种尺寸、方形与圆形、标签在前与在后、禁用及三态。直接引用 `base/checkbox.slint` 可独立加载 RCheckBox。原有 `base/selection.slint` 继续导出该组件。

- `mixed` 为真时优先显示部分选中，用户激活后转为已勾选。非受控模式同时清除 mixed 并更新 checked。受控模式设置 controlled，在 change(value) 中自行回写 checked 和 mixed。toggled() 保持兼容。
- `required` 显示必填标记。表单提交校验由使用方负责。原生无障碍接口提供 checkbox、勾选布尔值和 mixed 文本，尚未验证屏幕阅读器能否正确朗读部分选中。
- `./verify/checkbox.ps1` 使用锁定的 React 版本采样九套主题、双向布局、48 个组合。每组用真实点击和按键回放 144 步，逐步检查全部控件的值与累计回调次数。
- `./gallery.ps1 toggle-wrap` 和 `./verify/toggle-wrap.ps1` 同时展示和验证开关与复选框。178px 宽度下检查英文长标签换行与短标签的必填标记，按浏览器测得的根元素、标签、图形、星号边界裁切。多行长文本与星号同时出现时，原生布局预留末端宽度，尚未对齐浏览器行内排版的全部换行情况。
- 分别运行 `./verify/toggle-states.ps1 -Kind checkbox` 和 `./verify/toggle-states.ps1 -Kind switch`。使用窗口事件逐帧对照第一行可用控件的 Tab 焦点、悬停、按下与释放。外框区域包含控件外侧 2px。截图在状态稳定后采集，未测量动画中间帧。


### Slider 滑块

运行 `./gallery.ps1 slider` 查看两种尺寸、水平与垂直方向、负值区间、小数步进及禁用状态。按需导入 `base/slider.slint`，原来的 `base/selection.slint` 继续导出 RSlider。用 `theme-index` 绑定局部主题。设置 `controlled` 后在 changed(v) 中回写 value。

- 未设置 step 时，键盘与指针按 1 取值，轨道不显示分隔线。正步进从 minimum 起算。ticks 可单独关闭分隔线。间距小于 1px 时省略分隔线，避免为密集数值区间创建大量不可区分的图元。
- 竖直方向从下向上增大。RTL 下仅横向滑块左右方向反转。绘制时按 React 的内圆半径限制端点，指针按 Chromium 的 16px 输入圆钮映射。
- changed(v) 用于即时预览，released(v) 用于释放时提交。按键改值后立即提交。拖动中禁用控件会触发 canceled()，由调用方恢复快照。
- `pwsh -NoProfile -File verify/slider.ps1` 采样九套主题与两种文字方向。逐步核对全部滑块的数值与回调次数，比较初始、两次 Tab 焦点、两次按压、最终状态的控件、轨道和圆钮区域。追加 -Replay 复用 React 数据。


### Slider 缩放与 Windows 辅助功能

默认 100% 缩放。通过以下命令串行运行五轮，每轮分别使用 Chrome 的 deviceScaleFactor 和 Slint 的 SLINT_SCALE_FACTOR，不修改系统显示设置。各档的 React 基准、原生截图、输入轨迹、分区评分分别位于 .local/slider、.local/slider-125 等目录。不要跨缩放比例复用截图。

```powershell
foreach ($percent in 100,125,150,175,200) {
    pwsh -NoProfile -File verify/slider.ps1 -Percent $percent
    if ($LASTEXITCODE) { throw "Slider $percent failed" }
}
node reference/slider-proof.cjs --all
```

打开 `.local/slider/comparison-all.html` 查看全部 540 组实测截图。每档包含九套主题、左右文字方向和六个状态，共检查 5184 个区域、3528 步输入与 18 次拖动中禁用。滑轨刻度保留小数位置，外沿覆盖在轨道上层，圆钮偏移先按逻辑像素取整。分档渲染可检查高 DPI 抗锯齿，尚未验证跨显示器移动时的动态缩放。

按播报章节安装 comtypes 后运行以下两项 Windows 原生测试。

- `pwsh -NoProfile -File verify/combo-uia.ps1` 以无头 Chrome 采集 Fluent React 单选、复选和可编辑组合框，再通过后台 Windows UI Automation 验证 LTR 与 RTL 各 24 个状态、只读及禁用输入框和禁用选项拒绝操作。Value.SetValue 对照 React 文本替换行为，涵盖收起与展开时的搜索、中文、数字、清空和取消。编辑时取消原选择保留新文本。Windows 补丁区分可编辑组合框与按钮式下拉框，隐藏重复 Edit 节点并保留数字字符串。覆盖展开、选择、再次展开和折叠，核对显示值、选项顺序、启用及选中状态。复选下拉框使用菜单与 menuitemcheckbox 语义，单选使用列表与选项。折叠动作和复选菜单映射依赖 `tools/windows-lcd.py` 的 Winit 补丁。加 `-Replay` 复用 React 数据。
- `pwsh -NoProfile -File verify/slider-uia.ps1` 在后台串行采集 React 和 Windows UI Automation 数据。LTR 与 RTL 各检查 16 个普通滑块、颜色选择器的 4 个通道和 5 个纵向通道，逐项对照名称、方向、范围、当前值、步长和启用状态。30 次 RangeValue.SetValue 写入后分别核对全部通道，包括 alpha 与 transparency 联动，另验证 8 次禁用写入不改变数值。加 `-Replay` 可复用 .local/slider-uia 中的 React 初始状态。
- `pwsh -NoProfile -File verify/toggle-uia.ps1` 默认使用带 Winit 补丁的 Rust 工程，追加 `-Viewer` 可单独对照原版查看器。两种模式各检查 48 个复选框和 24 个开关的角色、名称、状态及启用性，逐个切换 36 个可用控件，每步核对整页状态。另对 36 个禁用控件逐个发出 Toggle 请求，检查整页状态不变。原生模式每次读状态前检查窗口样式和前台句柄。开关在 Windows 上为带 Toggle 的按钮。16 个部分选中复选框在原版查看器中为 Off，在补丁版中为 Indeterminate。两者均通过 FullDescription 提供可覆盖的 mixed-description，默认值为 Partially checked，切换到选中后清空。未测试真实读屏播报。
- Windows Rust 宿主可单独采用无障碍修正。先运行 `cargo fetch --manifest-path verify/text-window/Cargo.toml` 缓存 Slint 1.19.1，再运行 `python -I tools/windows-lcd.py --uia-only`。在宿主工作区根清单的 `[patch.crates-io]` 下将 `i-slint-backend-winit` 的 path 指向生成的 `.local/windows-lcd/i-slint-backend-winit-1.19.1`，启用 Slint 的 backend-winit 和 accessibility 特性。此模式无需引入 Skia 补丁。依赖路径相对宿主清单解析，构建前须先生成目录。

### Checkbox 与 Switch 的多 DPI 对照

在仓库根目录运行 `pwsh -NoProfile -File verify/toggle-dpi.ps1 -Percent 125`。将百分比依次替换为 100、125、150、175、200，串行执行。首次运行使用锁定的 React 组件在 Chromium 中生成截图和区域坐标。仅在 React 基准、浏览器版本与字体未改动时，可加 `-Replay` 复用同档基准，重新捕获 Slint 窗口。测试会移动自己的窗口，运行期间请保持桌面可见。

每档覆盖九套主题、左右两种阅读方向、三张样例页。对照图和逐区域误差保存在 `.local/toggle-dpi-百分比/` 中。每档 54 对图，共检查 1,656 个控件、1,656 个指示器、1,656 个标签和 180 个必填标记。每个区域要求 RGB 平均绝对误差小于 10。区域存在包含关系，统计数不能直接当作控件数。

静态换行示例关闭开关过渡，避免主题切换时截到中间色。生产控件仍尊重动效设置。此检查只覆盖静态视觉，键盘、指针与辅助功能需另行运行交互和 UIA 测试。

### 复选框和开关的表单接口

`RCheckBox` 与 `RSwitch` 提供 `default-checked` 初值和 `checked` 当前值。复选框另有 `default-mixed` 和 `mixed`。初值在 Slint 中是当前值的默认绑定，首次内部写入后解除。若由宿主管理状态，请绑定当前值并设置 `controlled: true`，由 `change` 回调更新模型。

宿主提交时先检查各控件的 `value-missing`，再按界面顺序将 `submits-value` 为真的控件的 `name` 和 `value` 追加到表单。允许同名多值。默认值为 `"on"`，显式空字符串会保留。未命名控件不提交，但仍可参与必填校验。混合态按未选中处理。普通禁用控件不参与校验或提交，开关的 `disabled-focusable` 对应 React 的 aria-disabled，阻止切换，但仍参与表单。

在仓库根目录执行 `node reference/toggle-form.cjs`，逐项比较 Chrome 中 React 输入框的 checked、indeterminate、必填有效性和 FormData 与 Slint 的状态及提交条目。覆盖初始状态和两次点击，不覆盖浏览器表单重置或网络提交。

### 单选组表单与键盘行为

RSelect、RCheckBox、RSwitch 和 RRadioGroupProvider 通过 `will-validate`、`value-missing`、`custom-error`、`valid` 及 `validation-message` 提供校验状态。设置非空 `custom-validity` 可覆盖必填提示，赋空字符串清除。大列表需等待 Select 完成解析或 RadioGroup 完成索引。

提交时调用 `check-validity()`，每次校验失败都会触发 `validation-failed`。禁用控件跳过校验，隐藏提示并保留自定义错误。可聚焦的禁用 Switch 仍参与校验。RadioGroup 按组校验一次，以第一个可用选项为校验目标。

运行 `node reference/choice-validation.cjs` 对照 Chrome 的英文、简繁中文、日文和韩文提示。600 个快照覆盖必填、可选、禁用及自定义错误的设置与清除。

`RRadioGroup` 和 `RRadioGroupProvider` 共用表单接口。省略 `name` 时在同一窗口内生成稳定且独立的名称。需要跨窗口或跨会话稳定的字段名时请显式传入。用 `default-value` 指定初值，用 `value` 读取当前值。如果要预选值为空字符串的选项，另设 `default-empty-value-selected: true`。受控模式由宿主在 `selected` 回调中同步 `value` 和 `empty-value-selected`。

宿主重置表单时调用 `reset-form()`。非受控组静默恢复默认选项，保留焦点。已禁用的选中项不提交。下一次激活与重置前最后记录的选项比较，因而不能只根据当前勾选状态判断是否触发回调。受控组保留宿主值。

`selected-index` 表示选中项，`index` 表示键盘导航项。已选的禁用项可以满足组的必填要求，但不会提交。整组禁用或所有选项禁用时不阻止表单提交。宿主检查 `value-missing`，仅在 `submits-value` 为真时追加名称和值。长列表使用分批扫描，模型更新后应等同步完成再读取结果。

运行 `node reference/radio-form.cjs` 对照 Chrome 中真实 React 表单的有效性、选中项、提交条目、完整回调值序列和键盘焦点。两种实现各运行 43 组用例，包括连续重置和双向布局。自动名称比较前缀、稳定性及原生同窗唯一性，不要求浏览器和 Slint 分配相同编号。另运行 `pwsh -NoProfile -File verify/radio.ps1` 和 `pwsh -NoProfile -File verify/radio-provider.ps1` 核对指针、焦点和自定义布局。

### 多行文本框与表单

运行 `pwsh -NoProfile -File gallery.ps1 -Page textarea` 可独立预览并热更新。组件位于 `base/inputs.slint`。用 `size`、`appearance`、`theme-index`、`rtl` 和 `rows` 设置尺寸、外观、主题、方向和行数。默认两行。默认禁止拖动调整大小。将 `resize` 设为 `horizontal`、`vertical` 或 `both` 开启拖动。父级管理尺寸时启用 `controlled-resize`，由 `resized` 回调接收建议宽高并更新父级布局。

`RInput` 和 `RTextArea` 支持 `default-value`、`name`、`required`、`read-only` 和 `enabled`。提交时检查 `value-missing`，并按 `submits-value` 追加名称和当前值。只读字段可以提交，禁用字段不提交。纯空格满足文本必填条件。外部验证状态 `invalid` 独立控制错误样式。

运行 `pwsh -NoProfile -File verify/text-fields.ps1` 对照 React 的 84 组初始表单状态、24 组拖动尺寸变化和 1,620 个静态多行文本框视觉区域。仅验证 100% 缩放，拖动用例核对最终尺寸，未比较拖动手柄像素。随后执行 `node reference/text-fields-proof.cjs` 生成离线对照页 `.local/text-fields/textarea.html`。

### Select 默认值和表单

`RSelect` 使用 `index` 表示选中项，`value` 返回选项值。非受控使用 `default-value` 设置初始值。要显式指定空字符串，请同时传 `has-default-value: true`。未指定默认值时自动跳过禁用选项及禁用组。显式默认值可以指向禁用项，浏览器不会将它写入表单。长列表分批查找，等待 `resolving` 变为假后再读取提交状态。受控模式直接绑定 `index` 并处理 `selection-changed`。

必填单选框在没有选中项、或选中首个直属的空值占位项时报告 `value-missing`。分组内的空值和后续的空值均可满足必填条件。若 `submits-value` 为真，宿主将 `name` 和 `value` 追加到表单。禁用字段、未命名字段、禁用选项及禁用组的选项均不提交。

将最终显示文本写入 `SelectOption.label`。导入 HTML 选项的子文本时，每次更新模型可调用 [option_label](host/option_label.rs) 或 [optionLabel](host/option-label.cjs) 折叠 HTML 空白字符并保留不换行空格。显式标签和提交值保持原样。RSelect 的显示、无障碍朗读和键入搜索共用此标签。

执行 `node reference/select-form.cjs`，用 Chrome 的 React Select 核对 332 组案例、1,150 个快照中的选中索引、标签、值、必填校验、FormData 和回调记录，并在键盘操作时检查焦点。运行 `pwsh -NoProfile -File verify/select.ps1` 和 `pwsh -NoProfile -File verify/select-group.ps1` 检查键盘、弹层、分组和指针操作。两套脚本默认在 Windows 独立桌面运行。

在 Chrome 中，展开列表并按方向下键高亮选项后，Enter、Escape、Alt+↑、Alt+↓、Tab 和 Shift+Tab 都会提交选项并保留焦点。空格和 F4 让列表保持展开。左右方向键保留高亮项。PageUp 和 PageDown 每次移动可见行数减一行（默认 19 行），计入分组标题并跳过禁用项。收起后再按 Tab 或 Shift+Tab 才会移走焦点。

宿主重置表单时调用 `RSelect.reset()`。它关闭弹层、清空搜索记录，且不触发 `selection-changed`。非受控模式恢复初次挂载的默认项。没有默认项或默认项已移除时，自动选择第一个可用项。初始属性应在创建控件的同一事件轮次传入。按值受控时，重置先按原生表单规则选择，操作后重新应用受控值。宿主以相同值重新渲染时可显式调用 `synchronize-value()`。按索引受控时由宿主重置索引。动态列表测试使用位置作为 React 选项键。

按值受控时设置 `controlled: true;`，绑定 `controlled-value`。如值可能为空字符串，同时设置 `has-controlled-value: true;`。按值受控时不要再绑定输入索引。替换选项时按值查找第一个匹配项，缺失时显示首个自身未禁用的选项，恢复后重新匹配。禁用选项或禁用组中的选项不提交。分批查找期间 `resolving` 为真。非受控模式下 `default-value` 只在初始挂载时应用，初始列表为空时也不会在后续加载时重放。

### SearchBox 表单与清除行为

`RSearchBox` 用 `default-value` 指定初始值。启用 `controlled` 后，宿主绑定 `value` 并在 `edited` 中接受或拒绝候选值。点击清除先发出 `dismissed`，再发出空字符串编辑请求。Escape 仅在可编辑且有文字时发出空字符串编辑请求。点击只读框的清除按钮不会修改文字，焦点会留在搜索框内的按钮上。用 `input-focused` 区分文本输入焦点和整个搜索框的 `focused` 状态。

输入区按回车时，禁用或 `value-missing` 为真的字段不会触发 `submitted`。只读输入仍可提交。宿主按 `submits-value` 读取 `name` 和 `value` 并负责整个表单的校验。未提供名称不影响回车回调。

运行 `node reference/search-form.cjs` 对比 Chrome 和 Slint 的值、必填状态、FormData、事件顺序和焦点。Slint 用独立窗口实例注入事件，不请求系统前台焦点。真实窗口检查运行 `pwsh -NoProfile -File verify/search.ps1` 及 `pwsh -NoProfile -File verify/search.ps1 -Rtl`，覆盖浅深色、四种外观、三档尺寸、清除按钮及焦点线。

### Slider 表单和步进

使用 `default-value` 设置初值。与 React Slider 的 CSS 进度和 HTML range 输入项一致，`value` 保留宿主的数值，`input-value` 反映按范围和步长处理后的输入值。步长以 `minimum` 为起点，默认步长为 1。未指定步长时不画刻度。

RSlider 在启动时读取 `default-value`，首次计时器触发后固定初值。后续宿主更新请绑定 `value`。重置表单时保留当前值。默认通过 `changed` 交付变更，单独绑定 `input-changed` 会取代默认转发。共用处理器时只需绑定 `changed`。

若 `submits-value` 为真，宿主追加 `name` 与 `form-value`。未命名或禁用时不提交。受控模式下，宿主可在 `changed` 中接受请求。原始值不在刻度上且宿主拒绝更新时，键盘操作可能依次报告请求值与还原后的刻度值。仅需一次撤销记录时以 `released` 为提交边界。

运行 `pwsh -NoProfile -File verify/slider-grid.ps1` 串行对照 Chrome、Slint 解释器及 Rust 编译版。编译版不显示窗口，检查 339 项初值与表单值回读，另从 Chrome 前一状态分派 1,040 次按键，覆盖水平、垂直及两种文字方向。84 组连续拖动共 1,512 个快照，逐步核对表单字符串和累计回调序列，包括边缘起拖、越出轨道、受控接受与拒绝。精细步长直接将指针距离换算成刻度编号，避免反向拖动时先换算为浮点值再取整的误差。下限和步长可用六位以内小数表示且缩放后数值、跨度及步长小于 2²⁴ 时采用整数刻度计算，避免跨零残差、终点少一步和中点误舍入。超出时回到浮点计算，仍受单精度限制。

运行 `node reference/slider-form.cjs`，通过 376 组用例的 5,852 个快照对照 Chrome 的输入值字符串、FormData、回调来源及完整序列。输入槽、表单重置及默认值更新由解释器验证。测试包括越界、非整数步长、正负区间、受控接受与拒绝、双向布局和垂直方向。数值回调按单精度比较，表单字符串逐字比较。

### SpinButton 表单与显示值

`RSpinButton` 用 `default-value` 设置初始数值，`default-empty` 表示初始值为 null。受控模式下以 `value` 和 `empty` 表示当前数值与空状态。传入 `display-value` 可显示带单位的文本。若非空数值也需要显示为空字符串，显式设置 `has-display-value: true`。

浏览器按文本输入框提交 SpinButton。宿主先检查 `value-missing`，在 `submits-value` 为真时追加 `name` 和 `form-value`。后者保留编辑中的文本和显示单位。只读字段允许提交，禁用字段不提交。要取得数值模型，请读取 `value` 与 `empty`。

RSpinButton 编辑草稿时依次触发 `input` 和 `input-changed`。数值步进使用 `value-requested`，文本提交使用 `display-requested`。Enter 在编辑处理后触发 `submit-requested`，只读输入也可请求提交。宿主决定是否提交，调用 `check-validity()` 并处理 `validation-failed`。表单重置时调用 `reset-form()`，保留草稿和自定义错误。

使用 UTF-16 长度限制和正则校验时，接入 RTextEditing 的 utf16-length、limit-edit 和 pattern-mismatch 回调。参见[表单测试](reference/spin-form.cjs)和[编辑辅助函数](host/editing.cjs)。

运行 `node reference/spin-form.cjs` 对照 React 输入框的实时文本、回调顺序、长度、正则、自定义错误、必填校验、提交次数和 FormData。覆盖 126 组用例，每组检查 44 个状态。另运行 `verify/spin-value.ps1`、`verify/spin.ps1`、`verify/spin-themes.ps1` 验证真实窗口交互和主题截图。

### Rating 的选中值和表单

`RRating` 和 `RRatingItemProvider` 接受 `default-value`、`value`、`controlled` 和 `name`。省略名称时自动分配同窗独立的字段名。鼠标悬停只改变 `preview`。选中值按最接近的半星计算，只有对应的单选项存在时才进入表单。例如 2.25 显示为 2.5 星，在整星模式下没有对应选项，在半星模式下提交 2.5。宿主检查 `submits-value` 后追加 `name` 和 `form-value`。重复点击已选项不会取消评分。需要清空时将 `value` 设为 0。

运行 `node reference/radio-entry.cjs --rating-hold` 对照 448 个评分检查点。16 组序列覆盖整星和半星、初始值 0 和 3、左右布局以及受控和非受控模式。每一步核对焦点评分、表单值和完整变更序列。按住空格后移动焦点再返回，即使在同一轮事件中也会取消待提交的评分。连续按下、松开一次最多触发一次变更。

`focused-index` 表示从 0 开始的焦点项序号，失焦时为 -1。受控模式下方向键可以移动焦点，即使宿主没有接受新的分数。按空格在松开时确认选择。整星与半星切换时，焦点跟随同一分值。移除焦点项会清除焦点并取消等待松开的空格操作。

首次计时器触发时记录初始值。使用 `default-value` 初始化，后续受控更新绑定 `value`。调用 `reset-form()` 恢复底层单选项，不触发 `selected`。显示评分和表单选项此时可能不同，提交时读取 `checked-value` 和 `form-value`。新挂载的选项可增加重置目标，重置时按选项顺序取最后一个仍存在的默认选中项。缩小上限会移除更高分值的目标，切回整星会移除半星目标。

运行 `node reference/rating-form.cjs` 通过 70 组用例的 2,144 个快照对比 Chrome 的选中项、焦点、FormData 和完整回调序列，覆盖整星和半星、双向布局、受控和非受控、重复点击、越界与未选中。自动名称比较前缀，不要求编号一致。

### Fluent Dropdown 和可编辑 Combobox

两种控件均支持 `default-open`、`controlled-open` 和 `disable-auto-focus`。使用受控模式时将 `open` 绑定到宿主状态，`open-change(bool)` 发送变更请求。宿主未接受时保持当前状态。宿主主动更新 `open` 时同步活动项，不重复请求。关闭清除活动项，设置 `disable-auto-focus: true` 后，展开时可保持无活动项，方向键继续导航。

`node reference/tag-picker-controlled.cjs --combo` 使用同一套受控交互脚本分别实例化 React Combobox、Dropdown 与对应的 Slint 控件。32 组 408 步覆盖初始开关、自动激活、同步接受与拒绝、延迟和乱序确认，逐步检查触发器焦点、展开状态、活动项文字和请求序列。记录保存在 `.local/combo-controlled/result.json`。本组使用三个固定选项。已加入 `verify/combobox.ps1`。

单选时用 `default-selected-value` 指定默认选项的 `value`，用 `default-value` 单独指定触发器初始文字。只设置前者时文字初始为空。即使开启 `disable-auto-focus`，再次展开也优先定位到已选项。动态列表应使用稳定、唯一且非空的选项值。非受控单选按值恢复已选项，活动项在重排时跟随原值。若移除活动项，默认尝试激活第一项。列表为空时清除活动位置。查找每批至多检查八项。使用 `controlled` 和 `selected-index` 时，索引由宿主随列表同步更新。

`node reference/combo-items.cjs` 覆盖两种控件、初始开关、默认选中和自动激活共 16 组 392 步。对比 React 的触发器文字、展开状态、活动项、选中标记及选择回调，包含跨批次重排、删除、清空和恢复。结果在 `.local/combo-items/result.json`，纳入 `verify/combobox.ps1`。

多选列表可用 `default-selected-options` 设置初始值数组。非受控模式下，非空数组自动启用按值记录选择。初始无选项时显式设置 `value-selection: true` 可启用相同行为。选项值应唯一且稳定。通过 `checked(i)` 读取当前行是否选中，选择操作不会写入共享模型行。移除后重新加入相同值会恢复勾选。Dropdown 选择时按选项注册顺序汇总文字。重排保留已有顺序，新增、改名或重新挂载的选项排到末尾。列表变动不改写已显示的摘要，下一次选择时再计算。Combobox 多选时保留独立的输入区。受控模式继续使用宿主维护的行选择状态。

`node reference/combo-items.cjs --multi` 的 16 组 392 步核对多选、活动项、触发器文字和选择回调。通过 Slint ArrayModel.setRowData 原地修改一行的显示文字，并测试整表重排、清空及恢复。结果在 `.local/combo-multi-items/result.json`，已纳入常规回归。

两组用例还分别在同一个 ArrayModel 上通过 splice 插入首行、remove 删除行、setRowData 替换并恢复选项值。行数不变时，控件会检查活动行及非受控单选行的值是否仍然对应。目标值暂时缺失时按每八行一组监听变化，以便在数据恢复后重新定位。按值管理的多选 Dropdown 也使用分组监听维护注册顺序，并保留一份注册记录，内存随列表长度增长。

`node reference/combo-items.cjs --burst` 与追加 `--multi` 的版本各 16 组 72 步。连续三次替换 67 行模型，立即按上方向键和 Enter。定位活动项期间暂存导航和确认按键，完成后按顺序处理，关闭时取消剩余按键。记录在各自目录的 burst-result.json。用例使用唯一、非空的值，验证最终状态和选择回调，长期运行的内存趋势仍需验证。

#### 多选 Dropdown 短时负载

运行 `node reference/combo-load.cjs --repeat`，结果位于 `.local/combo-load/repeat.json`。每个规模使用三个独立进程串行测量，表中为各指标中位数。Windows、Slint Node、Winit Skia Software、100% 缩放，显示窗口但列表收起。先预热八行，随后连续替换 60 次完整 ArrayModel，选项值不变，每轮文字更新，提交后等待 16 ms。停止更新后选择最后一项，再追加首项，核对显示文字和回调。

运行 `node reference/combo-load.cjs --verify` 单独检查追加至九项、取消选择、逆序换表后的摘要和选中状态。该模式增加额外操作，不参与上表统计。

更新间隔包含模型创建和主动等待。

`base/combobox.slint` 导出 `RFluentDropdown` 和 `REditableCombobox`。前者使用按钮式触发和按前缀查找，后者允许编辑文字。运行 `pwsh -NoProfile -File gallery.ps1 -Page fluent-dropdown` 查看单选、清除和多选。

选项使用 `ListOption`，显示 `text`，通过 `option-select` 返回索引、选项值和选中状态。清除单选时索引为 -1。多选使用模型的 `selected`，Dropdown 按选项顺序拼接显示文字。可编辑 Combobox 在多选后保留空输入区。显式空白初始文字需传 `has-default-value: true`。在受控模式下由宿主同步选中项。

表单按 `submits-value` 决定是否提交 `name` 和 `form-value`。Combobox 提交输入文字，Dropdown 的触发按钮不直接提交。若业务需要提交选项 ID，请在宿主中单独处理。原生 Dropdown 复用了只读文本编辑区域，按钮的辅助功能语义仍需专项验收。

- `pwsh -NoProfile -File verify/dropdown-focus.ps1 -Editable -DpiPercent 125` 对照可编辑 Combobox，另可选 100 和 150。每档九套主题、三种尺寸、两个方向各 Tab 一次，54 帧共 216 项检查。清除图标不单独进入 Tab 顺序。除整框、图标和底线外，单独核对选区主色。selection-fill 与 selection-ink 默认取 Windows Chrome 实测叠加色及白色，可由宿主替换。16px Arial 的大号输入框按 Chrome 默认 20 字符固有宽度估算，窄容器中图标可能伸出外框。选区使用主题行高，Windows Arial 按 hhea 字体度量补偿行间距。selection-bounds.csv 记录每帧 React 与 Slint 的选区主色外接矩形。上下边界要求完全一致，左右边界误差不超过 1 个物理像素。此检查覆盖 Review 全选，其他字体、部分选择与输入法组合文本仍需单独核验。截图目录使用 combobox-focus 前缀。
- `pwsh -NoProfile -File verify/dropdown-focus.ps1` 通过 `-DpiPercent 100`、`125` 或 `150` 分轮验证 Dropdown 触发器与清除按钮的 Tab 焦点。Chrome 同时设置进程缩放与页面像素比，校验实际 CSS 边框宽度。后台 Winit 在启动时核对缩放因子。每档九套主题、三种尺寸、LTR 与 RTL 共 108 帧。逐帧检查整个控件、清除图标及周边 2 CSS px 和底部焦点线宽度的条带，RGB 平均绝对误差须小于 10。加 `-Replay` 复用同档 Chrome 基准。输出位于 `.local/text-lcd/dropdown-focus`，高 DPI 目录后缀为 `-125` 或 `-150`。
- RTagPickerInput 按 `name` 提交输入框当前文字，RTagPicker 提供相同的 `form-value` 和 `submits-value`。已选标签不会额外提交，也不能代替必填文字。按钮模式不提交，禁用时不提交，只读时提交但不校验。调用 `check-validity()` 检查有效性。正则校验需要接入 RTextEditing.pattern-mismatch。表单重置保留查询文字和受控标签。
- 输入时先触发 `input-event`，再触发 `edited`。重复选择已有标签仍通知 `option-select`，宿主去重后添加，收到 `dismiss` 时移除。焦点位于标签时，字符键不更改查询文字，松开空格移除当前标签。长度限制 `min-length` 和 `max-length` 使用 UTF-16 码元，选区偏移使用 UTF-8 字节。按[表单测试](reference/tag-picker-form.cjs)接入 RTextEditing 的 utf16-length、limit-edit 和 emoji-backspace 回调。Slint 1.19.1 将按键文本规范化为 NFC。宿主需保留分解字符时，使用 `replace-draft(text)` 替换完整草稿。独立 RTagPickerInput 通过 `draft` 返回截断后的输入。调用 `reset-form()` 保留文字并清除用户编辑产生的最短长度校验。
- Rust 宿主在生成模块中从 base/inputs.slint 导出 RTextEditing 和 RLimitedEdit，引入[编辑适配器](host/editing.rs)，在每个窗口创建后调用一次 `editing::install(ui.global::<RTextEditing>())`。适配器接入 UTF-16 长度限制和光标修正，Windows 还通过系统 ICU 处理字素导航及表情删除。HTML 正则校验按[编译版回放](verify/text-lcd/tag-picker-form.rs)单独注册 [PatternValidator](host/pattern.rs)。回放通过可选的 picker-form 功能引入 regress 0.12.0 和 serde_json。
- 在 Windows 运行 `pwsh -NoProfile -File verify/tag-picker-form.ps1`，解释器和 Rust 编译版共用[测试页面](reference/tag-picker-form.slint)，分别对照同一轮 Chrome 结果。Rust 只接收配置与输入动作，JavaScript 逐步核对返回状态。
- 运行 `node reference/tag-picker-form.cjs` 对照 694 个表单、校验、标签和键盘事件快照。
- REditableCombobox 依次触发 `input-event`、`edited`，随后通知因输入而清除的选项。单选列表无匹配项时按 Enter 收起，仅自由输入模式保留草稿。只读时按字符键可以展开列表，文本保持不变。
- 调用 `check-validity()` 检查有效性，`reset-form()` 重置编辑校验并保留草稿。长度和正则校验需要接入 RTextEditing，示例见[表单测试](reference/combo-form.cjs)。
- 调用 `set-selection-offsets(anchor,focus)` 时使用 UTF-8 字节位置。仅在派发整段插入文本期间启用 RTextEditing.committing-text，确保长度截断后的光标位置正确。组合表情被截断后，退格键单独删除末尾悬空的零宽连接符。
- `pwsh -NoProfile -File verify/combo-form.ps1` 在解释器和 Rust 编译版中回放同一组 Chrome 用例。两端直接使用 RFluentDropdown 和 REditableCombobox，逐步对照 Chrome 的 aria-activedescendant 检查活动选项。选项焦点框由 focus-visible-index 控制，单独对照 React 中带有 data-activedescendant-focusvisible 的可见选项。Unicode 替换用例逐步比较选区两端的字节位置。
- `node reference/combo-form.cjs` 用 2504 个快照覆盖选项悬停、禁用行、跨行拖动、指针按下、移出与返回、触发区内外松开、清除按钮焦点、Alt 加上下方向键、Tab 和 Shift+Tab，比较 Chrome 的展开状态、文字、表单条目、必填、长度、正则、自定义错误、触发器焦点及回调顺序。单选 Dropdown 设置 clearable 并有选中项时，Tab 可到达清除按钮，Enter 或空格清除并返回触发器。clear-label 默认使用 Clear selection。可编辑 Combobox 的清除图标不单独进入 Tab 顺序。 可编辑组合框通过 expand-focused 报告展开按钮焦点，可用 expand-label 指定无障碍名称。未显示清除图标时，Tab 可到达展开按钮。Enter 或空格切换列表并将焦点移回输入框。Escape 收起已展开的列表。通过按钮收起时，默认恢复已提交的值，开启 freeform 则保留输入。
- `pwsh -NoProfile -File verify/combo-themes.ps1 -Dropdown` 检查九套主题下收起状态的三档尺寸、四种外观、双向布局和禁用及错误状态。
- `pwsh -NoProfile -File verify/combobox.ps1` 与 `pwsh -NoProfile -File verify/combo-themes.ps1` 验证可编辑版本及弹层位置。

### Combobox 部分选区与表情退格

依次运行 `node reference/combobox.cjs --partial` 和 `node reference/combobox-input.cjs --partial`。前者在无头 Chromium 中采集 React 记录，后者向未显示的 Slint 窗口派发按键。八种配置独立组合单选与多选、自由输入开关和两个方向，共 4,328 个状态。十组文本包括英文、中英混排、单个表情、组合重音、连接符表情、旗帜、希伯来语、阿拉伯语及后两者与拉丁字母混排。逐键比较焦点、展开状态、文本、活动项、事件和选区起止位置。对照程序把浏览器的 UTF-16 偏移转成 UTF-8 字节偏移，直接核对 Slint 的 selection-start-byte 与 selection-end-byte。整串注入用于准备文本，未测试输入法候选窗。

Windows 宿主可参照 [Rust 示例](verify/text-lcd/combo-uia.rs) 导出 RTextEditing，按窗口注册 [emoji_backspace、opposite_run 和 grapheme_span](host/words.rs)。Node 对应 [emojiBackspace、oppositeRun 和 graphemeSpan](host/editing.cjs)。后者提供 RTL 左右方向键所需的字素跨度，文本超过 65535 字节时返回零。回调以 UTF-8 字节计算光标之前的表情长度，返回零时沿用 Slint 退格行为。未注册回调的独立预览仍可运行，但可能分次删除旗帜和连接符表情。当前宿主对超出 65535 字节的光标位置也使用原生退格。未注册字素跨度回调时无法保证 RTL 向内移动与浏览器一致。

依次运行 `node reference/combobox.cjs --direction` 和 `node reference/combobox-input.cjs --direction`，额外验证 2,728 个状态。按住 Shift 扩选、退回起点、反向扩选，再松开 Shift 用方向键收起选区。浏览器 selectionDirection 与 Slint 的 selection-backward 逐键比较。Windows 使用 ICU 解析两端的双向嵌入级别，超过 65535 字节时按段落方向收起。Node 回放用字符类别和相邻强方向近似判断，未覆盖全部文字系统、双向控制字符或任意位置的混排导航。

### RadioGroup 与 Rating 的键盘进入顺序

在仓库根目录依次运行以下命令。每次都用锁定的 React v9 在无头 Chrome 中重新采集，再向隐藏的 Slint 窗口派发按键，不移动桌面指针。

```powershell
node reference/radio-entry.cjs
node reference/radio-entry.cjs --reverse
node reference/radio-entry.cjs --gap
```

逐步比较活动项、已勾选值和变更回调序列。普通路径 260 个状态，首次反向进入 100 个状态，中间选项禁用及评分回归 160 个状态。包含双向布局、整组未选、已有选中值、选中值被禁用和受控宿主拒绝写回。首次 Shift+Tab 进入未选组时聚焦最后一个可用项，之后再次进入时优先恢复有效选中项。移动焦点本身不发送选择回调。RadioGroup 扫描选项时记录可用顺序，按 Tab 可跳过禁用项。这三组样例验证五项单选组和四星半步评分。

#### 长列表及模型更新

```powershell
node reference/radio-entry.cjs --long
node reference/radio-entry.cjs --burst
node reference/radio-entry.cjs --burst --reverse
node reference/radio-entry.cjs --update
```

257 个单选项中仅 4 个可用。每项 value 应唯一。控件每批扫描 64 项，indexing 表示索引尚未完成。完成后方向键按缓存顺序移动并循环。扫描中的方向键和空格排队，失焦或重建模型时清空待处理操作。首次反向进入时等待扫描结束确定最后一个可用项。模型原地修改 value 或 disabled 时按原焦点值恢复仍可用的项目。

长列表逐键对照 88 个状态。两组扫描期间连续输入各 8 条轨迹，断言派发结束时索引仍未完成，扫描结束后比较焦点、勾选值和全部选择事件，不比较异步过程的每帧。原地切换禁用项的 80 个状态包含受控值未更新但焦点已移动的情况。

#### 扫描期间的焦点与性能

```powershell
foreach ($mode in '--late','--none','--leave') {
    node reference/radio-entry.cjs $mode
    if ($LASTEXITCODE) { throw $mode }
    node reference/radio-entry.cjs $mode --reverse
    if ($LASTEXITCODE) { throw $mode }
}
node reference/radio-scale.cjs
```

前六组共 48 条轨迹对照 React 的最终焦点、勾选项和完整事件序列。首个可用项位于第 162 项时，扫描尚未完成也可以从两侧进入。整组禁用时由原生焦点遍历跳过。方向键后立即 Tab 或 Shift+Tab 时，先处理排队的输入再决定去向。为限制同步开销，最多推进 128 步，每步扫描一批或处理一次排队输入。超出预算后失焦仍会清空剩余操作，尚未保证任意规模下都能完整提交。

Windows 隐藏窗口、Slint Node 解释器、仅 RRadioGroupProvider、两个可用项。129 项预热一次，每种规模及模式各五轮，单位为毫秒，取中位数。就绪组从设置模型到索引完成后再输入。提前组在扫描期间立即按 Tab、向右方向键和 Tab，检查焦点已离开且最终选中末项。

已有的 `node reference/radio-provider-input.cjs` 和 `node reference/rating-provider.cjs` 也使用隐藏窗口。前者依赖 `node reference/radio-provider.cjs` 生成的 React 记录。

#### RadioGroup 可选宿主索引

默认 model-revision 为 -1，直接打开 Slint Gallery 即可使用分批扫描。大列表可用 [Rust 实现](host/radio_index.rs) 或 [Node 实现](host/radio-index.cjs) 为同一份选项构建可用项顺序、行号到可用项序号的映射以及 value 到行号的映射。重复 value 会导致构建失败。参考 [Rust 示例](verify/text-lcd/radio-index.rs) 在窗口中转发 navigation-index 回调，并将 model-revision 设为非负整数。using-index 表示已经采用宿主索引。

使用宿主索引时关闭行级监听。调整顺序、增删选项、修改 value 或 disabled 后必须在同一轮更新中替换索引与模型，并递增 model-revision。仅修改 label 或图标无需重建。控件检查索引长度及已选项的值，无法识别所有同长度的陈旧索引。未提供索引时继续使用默认扫描。

```powershell
node reference/radio-scale.cjs
node reference/radio-scale.cjs --indexed
node reference/radio-entry.cjs --indexed
foreach ($mode in '--long','--reverse','--gap','--update') {
    node reference/radio-entry.cjs --indexed $mode
    if ($LASTEXITCODE) { throw $mode }
}
python -I tools/windows-lcd.py
cargo run --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features slint/accessibility --bin radio-index
```

编译版 Rust 示例独立验证 4097 行、重复值拒绝、Tab 和方向键选择。

#### RadioGroup 纵向滚动与实际绘制

在 RRadioGroup 设置 `scrollable: true;` 并指定宽高，纵向排列时会在 Flickable 内复用可见行和少量缓冲行。默认不启用，水平布局和自然高度列表沿用原布局。单行高度为 32px。scroll-top 和 scroll-height 分别提供滚动距离和内容高度。键盘导航保留完全可见的行，移出视口时尽量居中，末尾留出 2px 焦点描边。

运行 `pwsh -NoProfile -File verify/radio-viewport.ps1`。已有本版 Chrome 基准时可追加 `-Replay`。脚本在后台以 Windows 100% 缩放、浅色主题、240×160 视口和无可见滚动条的 React RadioGroup 对照编译版 Slint。分别载入 257 和 4097 项，使用 Rust 宿主索引。每种规模有 6 个可用项，两种文字方向各 17 帧。逐帧核对焦点、勾选值、滚动距离、内容高度、行位置、焦点提示状态和可见焦点竖边的物理像素。736 个单选标记与文字区域（含露出不足半行的部分）按 RGB MAE < 10 验收，实测最大约 5.53。

滚轮输入按逻辑像素派发，包括滚到两端、向下滚动 109px 后点击第六行，以及再滚 256px 后用方向键找回视口外的焦点。对照中点击后立即按方向键会移动焦点并滚动，但不会显示焦点框。点击后等待 1100ms 再按方向键会显示焦点框。RadioGroup 对组内点击采用一秒的指针模式，Tab 可提前恢复键盘提示。未模拟跨控件共享的指针计时或系统滚轮行数设置。

日志中的 first 从构建宿主索引到首张快照，后续计时包含按键、更新与截图，不含磁盘写入和显示器呈现。结果不能替代帧率。当前未测触摸惯性、动态高度或虚拟行的读屏遍历。数据和截图保存在 .local/radio-viewport。

#### RadioGroup 分数缩放

分别运行 `pwsh -NoProfile -File verify/radio-viewport.ps1 -Percent 125`，将百分比替换为 100、150、175、200。每档独立采集 Chrome 截图，之后可追加 `-Replay`。不在编译时固定 SLINT_SCALE_FACTOR，运行时设置缩放并核对截图物理尺寸。测试覆盖浅色主题、LTR 和 RTL、两种模型规模，每档 68 帧。

| 缩放 | 区域通过 | 最大 MAE 约值 | 竖边黑白掩码差异帧 | 竖边扫描线最大通道差 |
|---|---:|---:|---:|---:|
| 100% | 736/736 | 5.50 | 0 | 0 |
| 125% | 736/736 | 5.26 | 8 | 1 |
| 150% | 736/736 | 5.43 | 20 | 1 |
| 175% | 736/736 | 9.59 | 8 | 1 |
| 200% | 736/736 | 3.39 | 0 | 0 |

所有缩放均保留 RGB MAE < 10。每档取 36 条可见焦点框扫描线，要求非白像素位置完全一致。100% 和 200% 另要求灰度小于 128 的二值掩码完全一致。分数缩放下 Chrome 与 Skia 的半覆盖像素存在 127 和 128 的取整差异，默认要求扫描线每通道差不超过 1，仍报告掩码差异。追加 `-StrictMask` 可强制所有缩放使用完全一致的二值掩码，当前 125%、150%、175% 在该模式下未通过。此处的 1 级通道差仅针对竖边扫描线，不适用于整帧。

#### RadioGroup 虚拟行的 Windows 无障碍验证

运行 `pwsh -NoProfile -File verify/radio-uia.ps1`。已有本版 100% React 视口截图、选项清单和交互记录时可追加 `-Replay`。依赖与 Tabs 相同的 comtypes 环境。结果在 `.local/radio-uia/native.json`。

组提供选项总数，单选按钮使用模型中的逻辑索引。Slint 从零计数，Windows UI Automation 的 PositionInSet 从一计数。焦点委派根据逻辑索引定位已创建的虚拟行，不能用复用槽位编号代替。

257 项和 4097 项各测 LTR、RTL。32 个键盘状态对照 Chrome，另有 16 个 UIA 操作后状态，共 48 个状态。核对组名、可见行覆盖、选项名称、可用性、选中值、序号、总数和选择回调次数。重复选择和尝试选择禁用项不应新增回调。回放使用后台窗口，检查 Slint 内部实际委派目标和 UIA 树，未取得 Windows 前台键盘焦点。此结果不证明讲述人实际播报、屏幕外所有行可被直接枚举或读屏软件独立滚动列表。

#### Rating 的 Windows 无障碍验证

运行 `pwsh -NoProfile -File verify/rating-uia.ps1`。已有本版 React 记录时可追加 `-Replay`。验证依赖与 Tabs 相同的 comtypes 环境。React 数据和 Windows 结果保存在 `.local/rating-uia`。

RRatingItemProvider 以实际可选步数提供组内总数和逻辑序号。半星模式的 5 星组包含 10 个单选按钮，额外大号下每个半星宽 14px、高 28px。整星示例包含四个按钮，并通过 item-labels 指定中文名称。辅助技术执行选择时，焦点委派到对应评分，受控值仍由宿主更新。

100% 缩放下，单行与 61 px 宽多行布局、两个方向和受控开关共八种组合。多行布局包含三行半星和两行整星。每组 10 步键盘及鼠标操作，再使用 UIA SelectionItem.Select 执行三次选择，与 Chrome 对目标单选项的点击结果比较。104 个状态逐项核对组名、选项名称、可用性、选中状态、序号、总数、客户区矩形、Slint 委派焦点目标及回调记录。后台窗口不激活，未验证前台系统焦点与讲述人播报。

#### RatingDisplay 文字、分组与图片名称

运行 `pwsh -NoProfile -File verify/rating-display.ps1`。有本版 React 记录后可追加 `-Replay`。测试依赖 Windows UI Automation、comtypes 和 RGB LCD 验证环境。首次运行先用 Node 生成 .local/rating-display/sample.slint，再构建独立验证程序。

评分按数值显示，星形填充单独计算。缺省评分或计数时不插入额外空格。value-text、count-text 可以覆盖文字，显式空字符串隐藏对应内容。label 优先作为图片名称，缺省时使用可见评分和计数，不读出装饰分隔点或单独的星形。计数从十进制字符串分组，避免大整数经浮点运算损失末位。默认三位一组，宿主用 separator 指定地区分隔符。印度分组可设 lakh-grouping 为 true。其他数字系统或特殊地区规则由宿主传入 count-text，不自动探测系统语言。

基准覆盖 en-US、zh-CN、ja-JP、ko-KR、fr-FR、de-DE、hi-IN，两个方向各 15 例。210 组可见文字及名称通过 Slint 解释器对照，编译版名称和 Windows UIA 图片名称均通过 Chrome 无障碍树对照。Windows 100% 浅色中号、RGB LCD 客户区 406 个区域均低于 MAE 10，最大约 5.49。运行 `python reference/rating-display.py` 可单独检查非 LCD 离屏截图，该路径仍有 101 个区域超标，最大约 18.57。客户区结果不代表离屏路径也已通过。

#### RatingDisplay 离屏文字与颜色回归

`pwsh -NoProfile -File verify/rating-display.ps1` 会同时采集默认 Chrome 与关闭 LCD 文字的 Chrome 基准，并验证 Windows 客户区、RGB 离屏和灰度离屏。升级后首次执行不要传 -Replay。原有 RGB MAE < 10 判定保持不变。

[Windows 渲染补丁](tools/windows-lcd.py) 可选支持 RUFLUENT_SNAPSHOT_TEXT。在启动进程前选择，未设置时保持原始离屏行为。fractional 保留静态文字的水平亚像素位置，字形使用灰度抗锯齿。rgb 用于已知 RGB 水平排列的 Windows 不透明软件目标，内部采用 BGRA 和 RGBH 表面，读取时转为直通 Alpha 的 RGBA。透明背景仍走原路径。设备排列未知或需要透明合成时请勿假定 RGB。此配置独立于窗口的 RUFLUENT_LCD，不改变普通 Slint Viewer。编译版验证会在透明、不透明、再透明之间切换，检查红蓝通道、半透明红色、透明留白和文字颜色。

| 对照路径 | Chrome 基准 | 超标区域 | 最大 MAE |
|---|---|---:|---:|
| 原始灰度快照 | 默认 | 101/406 | 18.57 |
| 保留亚像素位置的灰度快照 | 默认 | 54/406 | 12.52 |
| 原始灰度快照 | 灰度 | 62/406 | 17.26 |
| 保留亚像素位置的灰度快照 | 灰度 | 0/406 | 6.86 |
| RGB 快照 | 默认 | 0/406 | 5.49 |
| RGB 客户区 | 默认 | 0/406 | 5.49 |

14 张 RGB 快照的 RGB 字节与对应客户区逐张一致。可分别执行 `python reference/rating-display.py --rgb --compare-client` 和 `python reference/rating-display.py --fractional --grayscale`。不带参数仍复测原始灰度快照与默认 Chrome 的差异。默认 Chrome 有四个文字区，即使每个像素选择最优灰度也无法满足阈值。该下界按每像素三个通道中最大值与最小值之差除以三，再对区域求平均得到。其余跨模式偏差不能仅凭该下界归因。

### RatingDisplay 窄容器回归

运行 `node reference/rating-wrap.cjs`。无头 Chrome 加载锁定的 React v9，Slint 在隐藏窗口内复用同一实例反复调整宽度。对照四种尺寸、48 至 240 px 七档宽度、双向排版、紧凑模式和文字显隐以及中英文长文案，共 360 组。首选高度须完全相同，评分与计数的左边缘和垂直中心容差为 1 px。中文文案传入 `lang: "zh-CN"` 以使用标准库的本地化字体。长文案另取 80 组原生 RGB 快照，以 React 实测行高分出 276 行，在两端文字墨迹的水平并集内逐行检查 RGB 平均绝对误差小于 10。原生截图和无障碍回归使用 `pwsh -NoProfile -File verify/rating-display.ps1 -Replay`。

### Rating 交互换行

运行 `node reference/rating-grid.cjs`。比较 React v9 与隐藏的 Slint 窗口在四档尺寸、三档容器宽度、两种方向和整星或半星模式下的 48 组布局。逐颗检查星形坐标，按浏览器单选框中心执行 360 次点击和预览检查，验证右方向键和末行空白区域。自定义 `RRatingItemProvider` 的子项可用 `item-x(i)` 和 `item-y(i)` 获取从零开始的星形坐标。指针进入组内空白时保留最后一次悬停预览，点击空白不会提交，离开整组后恢复已选值。原生单行和多行无障碍回归运行 `pwsh -NoProfile -File verify/rating-uia.ps1`。

### Switch 的 Windows 无障碍选区

运行 `pwsh -NoProfile -File verify/switch-uia.ps1`。依赖与 Rating 相同的 comtypes 环境，已有本版记录时可传 `-Replay`。默认浅色主题下，在同一窗口里依次切换 100%、125%、150%、175%、200% 后回到 100%。Chrome 通过 CDP 设置设备倍率，Slint 派发缩放事件。每一步检查原生客户区实际尺寸，并将 Chrome 的 input 矩形换算到物理像素，对照 Windows UI Automation 的客户区相对坐标。位置及尺寸各允许 0.5 个物理像素的整数舍入误差。覆盖两种方向、自然宽度和 152 px 定宽、三种标签位置、两档尺寸、开关及禁用状态。每组包括六次倍率设置、八次键盘操作和两次 TogglePattern.Toggle，每步检查 24 个开关的名称、启用状态、选中状态和矩形，共 1,536 次。窗口保持后台，不检查讲述人播报。标签单独响应点击。已有 Switch 基准记录时，运行 `node reference/switch-input.cjs` 在隐藏窗口重放交互。

`verify/switch.ps1` 与 `verify/switch-uia.ps1` 共用 Rust 验证程序，编译时需清除 `SLINT_SCALE_FACTOR`，避免 Slint 1.19.1 将倍率编译为常量。截图脚本仅在运行时指定 100% 倍率，在后台通过 RGB 快照验证九套主题。动态缩放验证不更改桌面设置，未覆盖真实跨屏移动。

### Switch 禁用焦点与变更请求

运行 `node reference/space-focus.cjs` 对照按钮、面包屑按钮、折叠标题、单选按钮、单选组、工具栏按钮、工具栏、普通和可选卡片。运行 `node reference/radio-entry.cjs --hold`，在 257 项单选组完成索引前回放 8 组按键序列。空格按下和松开均与方向键按顺序排队，切换焦点项时取消待触发操作，防止松开后重复选择新选项。按住空格时，焦点在同一轮事件里移走又返回也必须取消待触发操作。仅配置点击的普通卡片不把回车或空格转换为点击。可选卡片保留隐藏复选框的选择事件序列。

`node reference/switch-events.cjs` 使用 React 真实表单和隐藏 Slint 窗口，对照 16 组设置下的 432 个操作状态，包括 Tab、空格、回车、输入区和标签点击。逐步比较焦点、选中值、必填校验、是否提交及完整变更请求序列。该检查也由 `verify/switch.ps1` 运行。

锁定版本的 React 在 Chrome 中会取消 `disabledFocusable` 的点击默认行为，但 `onChange` 仍可能收到请求。对应的 `RSwitch.change` 会报告候选值。受控模式下每次点击都会请求，非受控模式下连续重复的相同请求仅报告首次。控件自身保持原选中值，不发出 `toggled`，键盘不会请求切换。宿主若要求禁用时禁止写入，应在处理请求时检查 `enabled && !disabled-focusable`。完全禁用且不可聚焦时不触发请求。

### Checkbox 三态交互与 Windows 选区

运行 `pwsh -NoProfile -File verify/switch-uia.ps1 -Checkbox`，复用 Switch 的后台验证流程和 comtypes 环境。已有对应 React 记录时可加 `-Replay`。React 基准的 48 个复选框包括方形和圆形、两档大小、前后标签、可用和禁用，以及未选、已选、混合三态。每个方向分别使用自然宽度和 116 px 定宽，五档动态缩放，64 帧共 3,072 次核对。使用实际 input 边界，位置和尺寸各允许 0.5 个物理像素的舍入误差。Windows 测试检查 CheckBox 类型、名称、启用状态和 TogglePattern 原始三态值，直接调用 Toggle 切换混合项。混合态映射依赖 `tools/windows-lcd.py` 生成的本地 AccessKit 补丁。

`node reference/switch-events.cjs --checkbox` 另测 324 个操作状态，覆盖受控与非受控、必填校验、表单提交、焦点和回调序列。分别比较混合态图标和底层输入的 indeterminate 状态。受控混合态在点击后可保留图标，同时清除底层标记。宿主重置表单时调用 RSwitch 或 RCheckBox 的 reset-form()。受控值由宿主管理，非受控输入静默恢复 default-checked。下一次点击若回到重置前最后一次记录的值，输入会切换，但不重复触发 change。未验证讲述人实际播报。

### Checkbox 多行必填标签

`gallery/only-checkbox-wrap.slint` 展示三档宽度、两档控件尺寸和前后两种标签位置。多行必填标签复用 RLabel 的段落测量，星号跟随最后一个词。RLabel 的 foreground 可由组合控件传入，默认沿用主题前景色，禁用态仍取禁用色。

`pwsh -NoProfile -File verify/switch-uia.ps1 -Checkbox` 还会对照七套内置主题和两套自定义主题、100% 缩放、双向排版下的 864 个中英日韩必填长标签。按控件、输入区、标签和必填标记检查 3,456 个区域，RGB 平均绝对误差须小于 10，必填标记墨迹边界容差为 1 个物理像素。另在隐藏窗口重放 3,456 次点击，验证星号、输入区下沿、标签和外侧空白。该专项未覆盖混合文字方向和跨屏缩放。

### Switch 多行必填标签

`gallery/only-switch-wrap.slint` 展示两档尺寸、三档宽度和三种标签位置。多行必填文字使用 RLabel 的行尾测量。标签位于上方时，React 的标签盒包含两侧内边距，点击范围会从容器末端多出两份水平内边距，RTL 时向左延伸。排列相邻控件时应为标签留出空间。

运行 `pwsh -NoProfile -File verify/switch-uia.ps1` 可复测。专项在七套内置主题和两套自定义主题、100% 缩放下检查 1,296 个中英日韩长标签样例的 5,184 个截图区域和 5,184 次点击。逐项比较整体、输入区、标签和星号的 RGB 平均绝对误差，阈值为 10。另检查星号墨迹边界，允许 1 个物理像素的抗锯齿偏差。浅色主题按红色墨迹定位，深色及高对比度主题在 React 的星号区域内按亮度识别，避免将正文的 LCD 边缘误判为星号。该专项关闭动画，检查稳定画面。

两种控件通过 `lang` 选择本地化字体，可用 `font-family` 覆盖。多行必填标签按语言调整星号前的换行机会。日文小假名和长音符前的断行提示仅用于排版，保留原始标签和无障碍名称。中文、英文、日文和韩文样例分别设置 `zh-CN`、`en-US`、`ja-JP`、`ko-KR`。脚本读取 Chrome 实际字体，记录在各自 `.local/*-wrap/actions.json` 中。韩文沿用 Segoe UI 的拉丁字符和系统韩文字体回退，结果依赖机器安装的字体。

## 分发边界

Cargo 库仅通过 `rufluent::avatar` 暴露头像函数和常量，不依赖 Slint。Slint 组件源码单独分发。导入组件时，编译器可能把组件实现和资源写入生成代码。即使不附带源码，也应检查最终交付物及其内嵌资源。

Slint 组件向调用者提供 Slint 类型、属性和回调。向用户开放 Slint API 的框架需要单独核查授权。[Slint 免版税许可 2.0](https://slint.dev/legal/royalty-free/) 对分发暴露这些 API 的应用设有限制。请核对实际编译器、运行时和目标平台适用的条款。将验证后端、修改过的依赖及 React 对照工具排除在应用包之外，若需分发请先核查各自的许可。

分发相应 MIT 材料时，保留[已发布预览版声明](licenses/rufluent-0.1.0-alpha.1.txt)及[早期源码声明](licenses/rufluent-mit.txt)。随第三方材料保留相应的 [Fluent UI 声明](licenses/)、[图标许可](icons/LICENSE.txt)及源文件中的单独声明。
