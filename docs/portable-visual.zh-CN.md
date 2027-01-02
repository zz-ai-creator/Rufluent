# 随库视觉对照

日常在仓库根运行以下命令。仅需 Python 和 Pillow，不需要 Chrome、Node 或 RuCache。

```powershell
python -B tools/visual_contract_test.py
python -B tools/portable_native_test.py
python -B tools/portable_visual.py verify
```

本阶段 CI 检查参考完整性与比较工具，尚未在托管机执行双宿主。不能用参考校验成功代替组件通过。

## Rust 双路径

按开发文档核实库、CLI 和本地依赖，准备 rufluent 库。工具将随库 InterVariable.ttf 复制到 examples/themes/target/portable-font，采集前后核对 SHA-256。对照板通过 @font-face 以 PortableInter 别名加载，字重范围 100–900，无需安装系统字体。

```powershell
python -B tools/portable_native.py <ruvue.exe>
python -B tools/provider_typography.py <ruvue.exe>
python -B tools/portable_native.py <ruvue.exe> --mode rvui --recheck <原采集目录>
```

provider_typography.py 另跑 RVUI 1×、2× 的浅色、深色、恢复浅色场景。按 Chrome Project 字宽验证继承与兄弟节点隔离，并采样品牌文字和局部背景。

portable_native.py 默认依次使用 --dynamic-view 与 --release，分别要求 rvui-binary-v12 和 static-rust。普通开发 JSON 不计作 RVUI。每条路径使用一份矩阵和单宿主，四档独立起始，保留按键、焦点、禁用与 aria-pressed 断言。并行比较四档原始截图。复用 theme_regions 的原框及 gallery_pixels 的外扩 4 CSS px 和视口规则。另按 Chrome Range 逐项检查同文字字宽，防止固定按钮外框遮蔽回退。文件哈希和字宽属于联合证据，无法直接从当前原生树取得每个字形的字体文件名。

报告 comparison.json 写入打印的目录，失败保留采集和差异图。成功后默认删除临时原生截图，传入 --keep 可保留。--recheck 只处理仍有完整采集的目录，另写报告，不得以当前字体补记旧采集。对照板保持原组件专项独立执行。

## 参考范围

首板选取 Fluent UI React 9.75.0 的 Button、ToggleButton、禁用 Button 和 Label。每个深浅主题和 1×、2× 组合各建独立页面，依次采集静止、悬停、键盘焦点和空格切换，保留 16 张 PNG。实际盒、文本、焦点、按下状态、字体和五次稳定摘要在 observed.json。原有组件专项、门槛和历史图片不变。

tools/visual/fonts 下的 Inter Variable 来自 Ruvis tools/settings，随附 SIL OFL 1.1。Chrome 直接加载随库字节，CDP 逐控件检查实际自定义字体与字形计数。Rust 两路径也必须证明实际使用该字体后才能计作同源通过。

ru-visual-v1 清单覆盖参考源码、依赖锁、操作、环境、主题、尺寸、倍率、字体和文件摘要。文本源按 UTF-8 和 LF 核对，图片和字体按原字节核对。被测实现不进入参考输入摘要。缺件、损坏、回退或输入漂移均应报错，不会触发自动生成。

## 显式更新

在 Windows 上安装 Chrome 159，按 tools/reference/package-lock.json 执行 npm ci。回到仓库根执行以下命令。生成器只写入 target/portable-visual 下的新目录。先审查所有图片、状态和字体，再使用命令输出的清单 SHA256 操作。

```powershell
python -B tools/portable_visual.py generate
python -B tools/portable_visual.py verify --candidate target/portable-visual/<批次>/baseline
python -B tools/portable_visual.py remove --reviewed-sha <已入库清单的SHA256>
python -B tools/portable_visual.py replace --candidate target/portable-visual/<批次>/baseline --reviewed-sha <新清单的SHA256>
python -B tools/portable_visual.py verify
```

remove 将原目录移至忽略区，并打印位置。replace 拒绝覆盖已有目录。单独移除会令校验失败，需同步评审对应覆盖调整。不能因为 Rust 侧失败而替换参考。

## Provider 和窗口覆盖

以下命令从 Rufluent 根目录运行。使用同一提交构建的 CLI 和准备好的组件库。

```powershell
python -B tools/portable_native.py <ruvue.exe> --portal --keep
python -B tools/provider_windows.py <ruvue.exe>
python -B tools/provider_coverage.py <ruvue.exe> --standalone
python -B tools/gallery.py <ruvue.exe> git --matrix
```

- `--portal` 在 Provider 外定义带有不同字体的挂载点，借助 RPortal 渲染标准对照板。复用原 Chrome 图、字宽、交互和布局判定。复查时也要传入 `--portal`。
- `provider_windows.py` 需要交互式 Windows 桌面、支持按 HWND 截图的 Pillow 及 Windows PowerShell。它核对进程和 Win32 owner 关系，通过 UI Automation 操作本次启动的窗口。对照范围是上方 416×64 CSS px 的组件行。100% 和 200% 使用仓库参考图。125% 和 150% 需要 Chrome、Node 和 tools/reference 中的依赖，同时设置 Chrome 进程的 `--force-device-scale-factor` 和页面的 `deviceScaleFactor`，另行采集同倍率 React 静止帧，保存在本次输出目录。不会缩放旧图或修改系统 DPI。
- 桌面报告中 owner 表示父子窗口 RGB 差异，chrome 表示子窗口对 React 的差异。字体临时切回系统的帧没有匹配的 Chrome 参考，仅核对父子窗口和字体切换。父子窗口要求逐像素相同。子窗口对 React 有任一通道差超过 8 时也返回非零。
- `provider_coverage.py` 检查所有导出的模板和引用样式中的字体族，生成 inventory.json。默认补充 Gallery 之外的示例。`--standalone` 独立选择能引用全部导出的示例。每个示例运行浅色和深色两次，保存场景、原生树、截图与像素变化统计。引用覆盖包含条件模板及无直接绘制内容的上下文组件。明暗截图差异不能作为每个控件已经匹配 React 的证据。


### 按导出复核 React 截图

`python -B tools/component_pixels.py <manifest.json>` 在 `target/rust/component-pixels-*` 生成逐导出汇总 `exports.csv`、逐场景明细 `components.csv`、失败帧索引 `components.json` 和可查看原图与差异的 `index.html`。

清单是 JSON 数组。每组提供 `source`（示例入口）、`components`（该入口所覆盖的导出）、`directory`（本轮原生采集目录）和 `pairs`（沿用 gallery_pixels.py 的 React 参考、状态哈希指针、原生文件名、倍率与区域）。组合入口通过 `composedBy` 指明直接使用的父组件。派生示例的 `fixtures` 按相对路径记录摘要，并提供 `workspace`。复核需要保留原始场景、截图、宿主链接凭据和运行轨迹。

区域按组件外扩 4 CSS px 计算。每组必须覆盖明暗和 1×、2×。一个示例可能同时包含多个导出，故汇总中保留关联区域的全部失败，不能把各行相加作为独立失败数。整帧差异、操作断言、样式和可访问性还需分别检查原报告。
