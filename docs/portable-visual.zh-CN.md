# 随库视觉对照

日常在仓库根运行以下命令。仅需 Python 和 Pillow，不需要 Chrome、Node 或 RuCache。

```powershell
python -B tools/visual_contract_test.py
python -B tools/portable_visual.py verify
```

本阶段 CI 检查参考完整性。独立的 Rust 宿主渲染和交互仍需走原有专项，不能用参考校验成功代替组件通过。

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
