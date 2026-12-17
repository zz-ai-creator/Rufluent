# RButton、RInput 与 RSelect 验收

[English](m10-acceptance.md) · [复现指南](m10.zh-CN.md)

基准使用 Fluent UI React 9.75.0 与 Chrome 159.0.8154.59。[1×](../catalog/pilot.json) 和 [2×](../catalog/pilot-2x.json) 报告对比浅深主题共 44 组状态。12 个静止态外框的边缘误差均为零，396 个上边框、填充与底线采样全部精确一致。几何、间距与基线容差为 1 个逻辑像素。

| 检查项 | 实测结果 |
|---|---|
| Button | 键盘焦点描边四边均为 2 个逻辑像素。[系统默认轮廓](../catalog/css-paint.json)的色差与[显式 CSS](../catalog/css-border.json)分开记录。 |
| Input | Tab 全选 Alex，浅色选区底色 #3367D1、深色 #083CA6 均匹配。[8 项编辑器用例](../catalog/editor.json)包含只读和无效状态。 |
| Select | 聚焦和按压时直边与两行逻辑像素高的焦点线主体均精确一致。[6 项弹层用例](../catalog/popup.json)覆盖关闭、待提交值、重复触发、提交与布局。 |
| 文字 | [32 项字段测量](../catalog/field-ink.json)与 [8 项语言检查](../catalog/locales.json)覆盖文字定位及从右至左布局。 |

QuickJS 和 V8 各通过 6 项组件契约测试。10 条键盘路径的 21 项断言、12 条 Select 按键路径、6 条正反向 Tab 路径和 30 项高对比度检查均通过。

## 像素归因

1× 聚焦和按压时，浏览器在圆角外侧 (15, 142) 混入焦点色，原生保留静止态背景。按每通道半个量化单位求覆盖率交集，浅色为 11.90% 至 12.29%，深色为 12.01% 至 12.39%。报告保留双方 RGB 和覆盖率区间。2× 没有这一差异。[分类程序](../tools/regions.py)要求像素紧邻外框、距离仅一个物理像素、焦点线同色且各通道满足同一部分覆盖率。未归因的外侧差异会阻止通过。Chrome 系统菜单不进入网页截图，因此单列锚定弹层区域。文字、图标与圆角的栅格差异均保留在总数中。

## 基准稳定性

字体与有限动画就绪后，浏览器每隔两个动画帧采样。包括改值与[固定高对比度](../catalog/contrast.json)在内的 68 组基准，每组连续五张 PNG 哈希必须一致。出现波动时按哈希保留全部帧并停止对比。[初始样本](../catalog/contrast-initial.json)中，2× 禁用 Select 的部分边框为 #2CA92C。稳定采样后两种缩放均精确匹配 #2CAA2C。反例测试只改变第三帧。

先按复现指南采集主矩阵。RUVUE 指向 CLI 程序，RUVIS 指向渲染器源码目录。可选环境变量 `RUFLUENT_REUSE_PREVIEW=1` 允许复用已校验的程序，每个场景仍启动独立进程。

```sh
(cd tools/reference && node test-stable.cjs && node contrast.cjs && node editor.cjs && node popup.cjs)
python tools/contrast.py "$RUVUE" "$RUVIS"
python tools/editor.py "$RUVUE" "$RUVIS"
python tools/popup.py "$RUVUE" "$RUVIS"
python tools/contracts.py "$RUVUE" "$RUVIS" quickjs
python tools/contracts.py "$RUVUE" "$RUVIS" v8
python tools/test_regions.py
python tools/audit.py --require-parity
```

以上测试覆盖指定状态及两个固定选项。桌面输入法、读屏器、系统强制色、任意选项模型和系统菜单的精确外观仍需单独验证。
