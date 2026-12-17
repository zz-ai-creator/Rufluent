# 语言和字体

[English](locale.md) · 简体中文

采用应用级配置，优先解决 Windows 中英文混排和中文缺字。Slint 负责控件绑定和主题，系统宿主负责读取系统界面语言、校验字体及提供文字脚本提示。

## 直接使用 Slint

在入口引入并导出 `FluentFonts`。应用可以在根组件的 `init` 中设置一次 `FluentFonts.app-lang = "zh-CN";`。清空后跟随宿主传入的 `system-lang`。主窗口和其他独立窗口各自持有全局实例，需要分别初始化。该配置不翻译文案，不自动改变 RTL。

```slint
import { FluentFonts, RText } from "base/typography.slint";
import { RSwitch } from "base/switch.slint";
export { FluentFonts }

export component Example inherits Window {
    in-out property <string> system-lang <=> FluentFonts.system-lang;
    in-out property <string> app-lang <=> FluentFonts.app-lang;
    VerticalLayout {
        RText { text: "你好，Rufluent！"; }
        RSwitch { text: "自动保存"; }
        RText { text: "設定"; lang: "ja-JP"; }
    }
}
```

Slint 1.19.1 的纯声明组件没有 Windows 字体枚举入口。未接宿主且未指定语言时保留原有基础字体，缺字处理取决于渲染器。使用 `./gallery.ps1 locale` 可通过 PowerShell 传入当前界面语言。直接预览时也可以用 `--load-data` 传入根属性。纯 Slint 固定语言应用只需设一次 app-lang。

## Windows Rust 宿主

把 `host/locale.rs` 作为 crate 根部的 `locale` 模块引入。应用入口必须重新导出 `FluentFonts`。创建窗口后、首次显示前安装一次。多个窗口可以复用探测结果。详见 `verify/text-lcd/locale-probe.rs`。

```rust
use slint::ComponentHandle;
let settings = locale::SystemText::detect();
let ui = Example::new()?;
locale::install_system_text!(ui.global::<FluentFonts>(), settings);
ui.run()?;
```

系统语言来自 Windows 的 GetUserDefaultUILanguage，区域格式可能与界面语言不同。适配器对简中、繁中、日文、韩文的候选字体检查名称和代表字形。系统替代字体不算作匹配。没有可用候选时交给原生渲染器，无法保证缺少对应字体的系统能显示所有字符。宿主若提供动态字体首选项，可用 `locale::first_supported` 校验候选名称与 BMP 样本文字，避免把不存在的族名直接写入覆盖属性。字形探测只在配置阶段执行，普通文本变更只做脚本判断。非 BMP、复杂排版及多脚本混排仍依赖渲染器或已有分段排版。

## 配置优先级

- 语言依次取控件 lang、最近的 RFluentProvider.lang、FluentFonts.app-lang、FluentFonts.system-lang。支持大小写及连字符、下划线标签。局部属性留空时建议省略该属性。
- 基础文字的显式 font-family 优先，其次为局部 font-context、Scoped.ui-font、主题指定字体和 FluentFonts.base 及语言映射。专用的数字和等宽字体保持原主题规则。强制字体覆盖需由宿主确认字形覆盖范围。
- 默认西文字体是 Segoe UI。纯 ASCII 文本保留西文字体。简中、繁中、日文、韩文默认候选依次为 Microsoft YaHei、Microsoft JhengHei、Yu Gothic、Malgun Gothic。使用 Windows 适配器时，英文界面上的中文、假名、韩文也有脚本提示。仅有汉字而无语言信息时按简中处理。该提示只决定字体，不推断用户语言。
- `tools/provider.cjs` 在 `.slint.in` 模板中传递语言和字体，包括嵌套及经本地自定义组件中转的情况。直接编写 `.slint` 时全局默认自动生效，局部区域需显式传递属性或使用模板工具。Slint 的普通容器不会自动继承任意属性。
- 已接入文字及其排版变体、开关、复选框、标签、输入框、多行输入框、基础按钮和派生按钮、Persona 与评分文字。其他直接绑定主题字体的内部文字尚未逐一改造。


## 验证

- `node reference/locale-provider.cjs` 验证 29 类控件的 32 个字体绑定在六组系统语言下的应用切换、区域嵌套与控件覆盖。数字输入同时检查纯数字和带中文单位的显示值。
- `node reference/provider.cjs` 与 `node reference/theme.cjs --check` 检查主题、方向、字体及生成物一致性。
- `python -X utf8 reference/locale-probe.py` 使用独立桌面运行原生示例。验证无效字体、缺字字体、系统语言及应用切换，输出到 `.local/locale-*/`。需要 Windows、Rust、Slint 依赖缓存和 Pillow，需要可显示简体中文样本的候选字体。

### 表单混排预览

从仓库根目录运行以下命令。预览使用独立截图，检查单选、搜索、选择框、选项组、选项、可编辑组合框和数字输入。系统语言字段使用 Slint 的连字符拼写。

```powershell
[IO.File]::WriteAllText("$PWD/.local/forms-lang.json", '{"system-lang":"zh-CN"}', [Text.UTF8Encoding]::new($false))
.local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data .local/forms-lang.json --screenshot .local/forms-lang.png reference/locale-forms.slint
```

### 导航与反馈混排预览

`reference/locale-nav.slint` 在窗口初始化时设置一次 `FluentFonts.app-lang`。检查面包屑、标签页、徽章、链接、消息栏、加载提示、分隔线及对话框正文和操作。标题、正文和按钮各自按内容选择字体，测量与绘制复用同一字体。加载提示的 `label-font-family` 显式设置优先于区域配置。

```powershell
.local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --screenshot .local/locale-nav.png reference/locale-nav.slint
```

### 数据行与缩放

树节点的名称、说明和侧栏文字，表格的主文字和说明分别按内容选择字体。列表记录的显式 `font-family` 优先于区域字体。只有与共享测量字体匹配且未单独指定字体的列表行才使用共享行高系数。

折叠面板的标题和正文分别选择字体。Provider 编译器为静态记录生成 label-runs 和 body-runs，并通过 label-flow 和 body-flow 提供换行信息。动态模型也可提供这四个字段。从左到右排版时，标题和正文按混排后的行高分别计算高度。在 RTL 面板中，编译器用 label-ltr 和 body-ltr 标记方向明确的从左到右文本，单行中英文可保留各自字体并整体右对齐。双向混排与 RTL 自动换行沿用整段排版。静态字符串包含显式换行时，编译器会生成 label-paragraphs 和 body-paragraphs。每个 AccordionParagraph 包含 text、runs 和 flow。编译器分别用 label-source 和 body-source 记录标题和正文原文。文字变化时，控件忽略对应字段过期的混排、换行、方向和分段数据，暂用原生排版。提供匹配的数据或恢复原文后，控件重新使用这些数据。手动构造模型时，请把对应的 source 字段设为计算排版数据时的原文。留空时由调用方负责同步。每段独立换行，空段占一行高度。React 对照覆盖标题和正文的显式换行，并检查空行及下一项标题的位置。阿拉伯语换行调整依赖 ar 语言设置，排除纯 ASCII 和已标记为从左到右的正文。测试覆盖混有英文和数字的阿拉伯语，以及右对齐的中英文面板。窄面板测试逐行核对两行标题和两行正文的上下边界及右边界，与 React 的偏差不超过一个物理像素。

运行 `python -X utf8 reference/locale-data.py` 在 Windows 独立桌面上使用 Winit 和 Skia 渲染树、头像、列表、表格、数据网格与折叠面板。测试向窗口发送缩放事件并核对实际图像尺寸，分别在 100%、125%、150% 下检查 36 个区域的文字像素与边距。截图保存在 `.local/locale-data-<倍率百分数>.png`。同一命令使用本地 Chrome 和锁定的 Fluent UI React v9 9.75.0 渲染标准模式页面。每档比较上述 36 个区域及两个完整树行，共 114 项。RGB 通道平均绝对误差必须逐区小于 10，详见 `.local/locale-data-scores.csv`。125% 时窗口底部空白有半像素取整差，按原始物理坐标对齐，未缩放图像。通过区域检查仍需人工复核字形。

## 动态文字更新

对于 RText 和 Persona 的静态字符串，Provider 编译器将自动生成的字体分段、换行和文字位置绑定到实际显示值。修改某个字段时，仅停用该字段的旧数据，恢复原文后复用原排版。Persona 的主行按 primary-text 判断，包括默认从 name 取值的情况。手动提供的数据仍由应用负责同步。

运行 `python -X utf8 reference/text-live-hints.py` 在 100%、125% 和 150% 缩放下对比动态更新与新建控件的画面，并检查恢复原文后是否与初始帧一致。运行 `./verify/text-lcd.ps1 -Mixed` 对照 React 的 48 个 Persona 区域。标准预览器和可选的 Windows RGB 渲染器分别计分，后者用于 RGB 阈值验收。
