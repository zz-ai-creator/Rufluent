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
