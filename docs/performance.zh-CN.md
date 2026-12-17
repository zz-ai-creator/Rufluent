# 性能测试工况

[English](performance.md) · [原生入口](../examples/performance/App.ruvue) · [React 入口](../tools/reference/performance.jsx) · [浏览器原始数据](../catalog/performance-react.json)

使用 800 × 600 浅色窗口、1× 缩放。顶部 Search 高 32 逻辑像素。下方 568 像素滚动区包含 100 行带稳定 ID 的按钮，每行高 32。初始标签从 Row 001 到 Row 100。点击任一行都在 Row 与 Item 之间切换所有前缀，保持 ID 不变。末行先阻塞脚本线程 100 ms 再更新。

安装 Chrome 后，在 tools/reference 执行 `npm ci` 和 `node performance.cjs`。使用生产构建和新启动的无头 Chrome 进程，启动时间不含打包。首次页面和后续三个页面共享上下文。页面就绪时间包括创建页面、注入脚本、字体就绪和两次动画回调。该指标无法证明磁盘冷启动时间或首帧呈现时间。

每页采集一秒空闲 CDP 指标，使用 DOM scrollBy 下滚十次再上滚十次，每次 160 像素。随后在 Search 逐键输入十个字符，点击 (400, 48)，滚至 2632 像素并点击 (400, 584)。操作时间包含驱动通信及两次动画回调。末次点击包含阻塞和批量更新。JS 堆不包含浏览器进程的全部内存。不能由此推断呈现延迟、丢帧、GPU 吞吐或原生性能一致性。

原生计时前，分别用双引擎执行[冒烟用例](../examples/performance/test.json)。

```sh
"$RUVUE" test examples/performance/App.ruvue --backend ruvis --ruvis-path "$RUVIS" --engine quickjs --scenario examples/performance/test.json --json
```

执行 `node performance.cjs full` 生成独立的[完整序列](../catalog/performance-full-react.json)。每页向下滚动 82 次 32 像素再滚动 8 像素，逆序返回顶部，输入 100 个 a，连续点击首行 100 次。每次都校验全部行标签。最后滚到底并点击第 100 行，触发阻塞并再次更新。

## Chrome 完整序列实测

运行 `python tools/performance.py` 从两份原始记录重新计算。Chrome 159.0.8154.59 启动耗时 458.42 ms。下表操作列为每页中位数和最近秩 P95，单位均为毫秒。空闲一秒后 JS 堆为 6.56–6.58 MiB。

| 页面 | 就绪 | 滚动 | 输入 | 批量更新 | 阻塞操作 |
|---|---:|---:|---:|---:|---:|
| 1 | 583.52 | 10.10 / 15.45 | 13.90 / 14.17 | 17.82 / 18.64 | 120.34 |
| 2 | 160.76 | 9.94 / 10.60 | 13.88 / 14.37 | 17.68 / 22.41 | 121.80 |
| 3 | 161.56 | 10.14 / 15.55 | 13.87 / 14.70 | 17.95 / 18.56 | 121.89 |
| 4 | 169.90 | 9.90 / 15.43 | 14.06 / 24.01 | 17.96 / 25.12 | 118.55 |

## 绘制诊断

在工作区根目录运行，需要 Python 和 Pillow。将 CLI 和 RUVIS 分别替换为可执行文件和渲染器源码目录。每个引擎单独运行。

```sh
python tools/performance_fixtures.py
python tools/performance_fixtures.py --check
python tools/performance_visual.py CLI RUVIS quickjs
python tools/performance_report.py quickjs
```

变体位于 `.local/m10/performance`。baseline 还原 6a2fd2c 的 Button，control 使用当前源码并改为本地导入。两者的十张 RGB 截图均须与正式入口完全一致。其余变体分别隔离透明填充、透明边框、直角、裁剪、透明文字和空文字。透明文字仍可能参与排版和栅格化。几何检查覆盖输入框和行框，空文字本身的字形宽度会变化。

每轮检查输入框、更新后的全部行、恢复后的首尾行、按钮事件参数顺序和输入值保留。视觉输出目录保留原始步骤和 PNG，报告按参考帧顺序记录差异像素数。这些检查仅验证正确性，不能说明帧延迟或阻塞期间能否滚动。

采集参考图后，使用候选构建运行 `python tools/performance_candidate.py CLI RUVIS quickjs`。脚本逐像素对照正式入口的十帧参考图并保存差异。复测另一个引擎时，全程使用 `v8`。

## Windows 桌面无障碍

使用[性能样例](../examples/performance/App.ruvue)构建的普通桌面程序。UIA 客户端独立运行，需要 Windows x64、带 WPF 的 .NET Framework 4.x 和 Python。请在仓库根目录执行，每次使用新的 JSON 路径。

```powershell
python tools/desktop_uia.py --build-only
python tools/desktop_calibrate.py
python tools/desktop_uia.py --pid 1234 --out .local/m10/desktop/inspect-01.json
python tools/desktop_uia.py --binary $app --exercise --out .local/m10/desktop/run-01.json
```

将 1234 替换为进程号，或将 $app 设为普通桌面程序路径。指定 PID 时保留原进程，指定程序时启动并关闭一次性实例。各引擎及渲染器在性能计时之外分别运行。实际 GPU 选择和回退情况由宿主证据确认，UIA 不能识别 GPU。

只读检查要求目标进程仅有一个可见的 Performance 窗口、一个名为 Search 且 ValuePattern 为空的编辑框，以及完整可见的前 17 行按钮。部分可见的下一行和系统标题栏会增加控件总数。交互模式通过 UIA 请求焦点，只向指定窗口发送键盘消息，检查数字 7、退格、Tab 和空格，再通过 InvokePattern 调用 Item 001。行名、焦点状态与事件通知分别验证。期间请勿操作该窗口。焦点事件订阅按进程过滤，不模拟全局键鼠输入。

校准使用独立的 WPF 窗口，并以错误的可访问名称作为反例。校准结果和应用证据分开保存。提前失败后未执行的检查仍属未验证。窗口消息不能证明物理键盘、输入法组合、读屏播报或上屏延迟。应用回调另有[原生场景](../examples/performance/test.json)。

### 桌面矩阵

构建目录应包含四组构建和打包审计 JSON、应用程序，以及存放冻结组件源码的 lib 目录。文件名采用 build-fluent-ENGINE-RENDERER.json 和 audit-fluent-ENGINE-RENDERER.json。引擎为 quickjs 和 v8，渲染器为 software 和 gles。默认与工作区源码核对。验证冻结提交时，对两条矩阵命令都添加相同的 `--revision COMMIT`。第一条命令不会编译或启动窗口。

```powershell
python tools/desktop_matrix.py $builds --verify-only
python tools/desktop_matrix.py $builds --out .local/m10/desktop/run-02
python tools/desktop_report.py .local/m10/desktop/run-02
```

工具核对源码、可执行文件和包内 DLL 哈希后，依次启动各应用。每轮单独保留清单、结果文件和汇总。只有焦点属性变化不能通过独立 UIA 焦点事件检查。执行失败和未执行的检查分别列出。

加上 `--pair-host` 可要求提供对应的 result-fluent-ENGINE-RENDERER.json。每个程序检查首轮及五轮复测的工况、渲染器、1× 下的 800 × 600 窗口和完成计数。此项把独立计时结果关联到 UIA 所用程序，渲染器信息仅来自计时运行。

键盘探针按下后等待 80 ms 再向目标窗口发送抬起消息。诊断参数 `--exercise --immediate` 会连续排入两条消息，不计入正式矩阵。结合 keyboardValue、valueLength 和焦点状态可以区分字符未写入与窗口失焦。托管 UIA 焦点回调、原生 UIA 焦点回调和 HasKeyboardFocus 属性变化分别记录。

### Windows 桌面结果

[UIA 实测记录](../catalog/desktop-uia.json)覆盖冻结提交 f7aa976 的四个程序。每个程序的 SHA-256 都与相应桌面计时程序一致。800 × 600 窗口把 Search 暴露为 Edit，另有 18 个行按钮，包含末尾部分可见的一行。四组均通过输入、退格、Tab、空格、焦点保持、InvokePattern、名称和值通知。Search 与 Row 001 的 HasKeyboardFocus 属性变化均已收到。两个目标的独立焦点事件在托管和原生 UIA 监听器中都未收到，四组均保留失败。输入法组合和读屏输出尚未验证。

独立的 QuickJS 软件对照按 0、80、80、0 ms 间隔发送按下和抬起消息，字段长度依次为 0、1、1、0。该结果表明窗口消息时序会影响探针结果，无法据此推断物理键盘丢字。汇总时可给报告命令增加 `--catalog NEW.json --timing A.json B.json C.json D.json` 并按顺序提供四份对照记录。矩阵未通过时仍生成报告并返回非零退出码。

### 监听器注册顺序

[焦点对照记录](../catalog/desktop-focus.json)保留了全部 16 次应用启动，使用与首轮相同的四个程序。两种模式都在首次查询控件树前订阅原生焦点事件。添加 `--listen-first` 时，父进程等待两个监听器都注册完成后才启动目标程序。另一种模式在窗口已创建后接入。探针独立查询当前焦点，并在进程和名称过滤前统计回调次数。

原生 UIA 在全部 16 次记录中均收到 Search 和 Row 001。托管监听器在启动前订阅的 8 次中均记录到两个名称，启动后订阅的 8 次均未记录到。启动前订阅的一次记录中，名称在断言超时后才出现，另一次在批量更新时按钮失焦。启动后订阅的一次回放在 Tab 步骤中断。完整检查通过率分别为 6/8 和 0/8。尚不能确认后接入客户端的通知可靠性。[首轮矩阵](../catalog/desktop-uia.json)在查询控件树后才订阅，单独保留该轮失败记录。

新版探针用 `managedRouting` 分别统计目标进程号尚未确定、其他进程、元素失效、目标进程匹配和缓存读取异常的回调。两个指定控件仍须分别收到焦点事件。早期记录没有这组分类计数。

在计时之外执行以下命令。矩阵和对照工具在存在失败时会返回非零退出码。即使检查未通过也保留每轮结果，每次运行使用新目录。

```powershell
$common = @($builds, '--revision', 'f7aa976', '--pair-host')
python tools/desktop_matrix.py @common --listen-first --out .local/m10/desktop/a1
python tools/desktop_matrix.py @common --out .local/m10/desktop/b1
python tools/desktop_matrix.py @common --out .local/m10/desktop/b2
python tools/desktop_matrix.py @common --listen-first --out .local/m10/desktop/a2
python tools/desktop_focus.py .local/m10/desktop/a1 .local/m10/desktop/b1 .local/m10/desktop/b2 .local/m10/desktop/a2 --out .local/m10/desktop/focus.json
```

### 候选窗口联合复验

[首组记录](../catalog/desktop-focus-candidate.json)与[独占前台复测](../catalog/desktop-focus-quiet.json)使用同一批重新构建的四个程序、冻结的 f7aa976 示例和同一探针。每组依次执行启动前、启动后、启动后、启动前订阅，每轮分别覆盖 QuickJS 和 V8 的软件及 GLES 窗口。按键保持 80 毫秒，21 项检查必须全部通过。

首组通过 11/16。两次空格未切换行名，两次输入后编辑框失焦（其中一次退格未通过），另一次未取得编辑焦点。未执行的检查单列为缺失。独占前台复测通过 16/16，其中启动后订阅 8/8。原生与托管监听器都收到了 Search 和 Row 001 两个名称。前台状态只在输入前采样，不能据此断定首组失败的原因。

这些结果仅覆盖单个探针在首次查询控件树前注册两个监听器的场景。另一客户端已遍历控件树后再接入、输入法组合与真实读屏仍待验证。候选程序没有复用旧程序的性能数据。
