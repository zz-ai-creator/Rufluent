# 抽屉

[English](drawer.md) · [独立示例](../examples/drawer/App.ruvue) · [图库](../apps/fixtures/drawer/App.ruvue) · [React](../catalog/drawer-react.json) · [QuickJS](../catalog/drawer-quickjs.json)

RDrawer 负责共用面板布局。position 默认 start，另支持 end 和 bottom。size 默认 small（320 px），medium 为 592 px，large 为 940 px，full 占满对应方向的空间。面板尺寸受容器限制。RDrawerHeaderTitle 支持标题和可选 action 插槽。RDrawerBody 在 RDrawerHeader 与 RDrawerFooter 之间滚动。

ROverlayDrawer 提供遮罩，点击时发出 openChange(false)。使用方提供模态容器并管理可见性。RInlineDrawer 占用布局空间，支持 separator。示例采用 v-show 保留内联内容的挂载状态。[条件挂载复现](../examples/probes/LazySlots.ruvue)用于验证带响应式属性的组件在 v-if 初值为 false 时的初始化错误。默认卸载、自动视口尺寸、动效、无障碍命名、RTL 和焦点恢复仍待完成。

## 复测

安装 tools/reference 中锁定的依赖和 Chrome，在仓库根目录运行以下命令。

```sh
(cd tools/reference && node drawer.cjs)
python tools/drawer.py "$RUVUE" "$RUVIS" quickjs
python tools/audit.py --require-parity
```

测试窗口为 1024 × 720。浅深主题、1× 和 2× 共四组，每组检查 19 个状态。每组包含七种打开配置，每种配置要求浏览器连续五帧一致。检查项包括变化事件、三个操作按钮的位置和尺寸、标题字号与字重、焦点循环、可见性和纯色采样。整图像素差异单独保留。每组七次关闭均未通过无焦点断言，Chrome 焦点落到文档主体，原生窗口内仍有焦点。当前记录覆盖 QuickJS。
