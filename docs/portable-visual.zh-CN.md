# 随库视觉对照

日常在仓库根运行以下命令。仅需 Python 和 Pillow，不需要 Chrome、Node 或 RuCache。

```powershell
python -B tools/visual_contract_test.py
python -B tools/portable_native_test.py
python -B tools/portable_visual.py verify
```

本阶段 CI 检查参考完整性与比较工具，尚未在托管机执行双宿主。不能用参考校验成功代替组件通过。

## Rust 双路径

按开发文档核实库、CLI 和本地依赖，准备 rufluent 库。使用与随库 TTF 字节相同的已注册 Windows 字体。工具只读字体注册项，不自动安装或替换。无匹配文件时禁止启动新采集。

```powershell
python -B tools/portable_native.py <ruvue.exe>
python -B tools/portable_native.py <ruvue.exe> --mode rvui --recheck <原采集目录>
```

默认依次使用 --dynamic-view 与 --release，分别要求 rvui-binary-v12 和 static-rust。普通开发 JSON 不计作 RVUI。每条路径使用一份矩阵和单宿主，四档独立起始，保留按键、焦点、禁用与 aria-pressed 断言。并行比较四档原始截图。复用 theme_regions 的原框及 gallery_pixels 的外扩 4 CSS px 和视口规则。另按 Chrome Range 逐项检查同文字字宽，防止固定按钮外框遮蔽回退。文件哈希和字宽属于联合证据，无法直接从当前原生树取得每个字形的字体文件名。

报告 comparison.json 写入打印的目录，失败保留采集和差异图。成功后删除临时原生截图。--recheck 只处理仍有完整采集的目录，另写报告，不得以事后安装的字体补记旧采集。对照板保持原组件专项独立执行。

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
