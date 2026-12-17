# 图片与头像

[English](images.md)

[独立示例](../examples/images/src/App.ruvue)需要支持原生 `img` 的 Ruvue。示例库和应用各自提供名为 `@assets/bands.png` 的资源。两者共用同一个公开组件，前两张图应显示不同色带。

`RImage` 接受数值像素宽高、`alt`、`block`、`bordered` 和 `shadow`。形状默认为直角，还可选圆角和圆形。默认适配由渲染器决定，`cover` 裁切填满，`contain` 完整显示。原始尺寸下，`center` 居中，`none` 左上对齐。非默认适配未指定宽高时请求占满父容器。

`RAvatar.image` 用字符串指定 React 图片插槽的来源。加载成功前保留姓名首字母或人物图标。两种组件均发送无参的 `load` 和 `error` 事件。尚未覆盖浏览器事件对象和完整 React 插槽配置。

## 复测

安装参考页依赖后，在仓库根目录运行[英文版命令](images.md#reproduction)。[Chrome 记录](../catalog/images-react.json)覆盖初始、切换、失败、恢复四种状态及浅深主题和两档缩放，每组连续五帧一致。原生测试核对加载事件、解码失败后的 AL、恢复及七个区域的逐像素差异。损坏的 PNG 用于触发失败。浏览器通过数据 URL 读取相同字节，跨包解析另由原生示例验证。

## 实测结果

[首轮记录](../catalog/images-initial.json)中，两种引擎均因透传路径在组件包中解析而触发七次错误。直接绑定属性改为按调用方解析后，[两个包](../catalog/image-origins.json)能显示各自的色带。同包诊断在构建目录中放置字节完全相同的组件与测试资源，独立检查解码和组件生命周期。

[QuickJS](../catalog/images-quickjs.json) 和 [V8](../catalog/images-v8.json) 的 16 组画面逐组一致，各自 80 个内部色点均与 Chrome 一致。每组主题和缩放先触发七次加载，再依次触发两次切换加载、两次解码失败和两次恢复加载。全部场景仍有像素差异。以 1× 首张裁切图为例，色带交界六列共 288 像素不同，坐标 (37,40) 的 Chrome 色值为 RGB (255,185,0)，原生为 (255,187,0)。阴影和损坏图片的替代显示也有差异。七个对照框不含外部阴影和操作区。精确检查未通过时，两条对照命令都会返回非零值。

[角色场景](../examples/images/roles.json)在首次截图之前验证七张图片的可访问名称和 Image 角色。

当前示例通过 Ruvue CLI 运行，清单用于解析组件包。独立 Cargo 桌面程序还需接入匹配的 Ruvue 运行时与构建依赖。应用构建脚本调用 `ruvue_build::compile()`，组件示例库需声明 `package.links` 并在构建脚本调用 `ruvue_build::export()` 传递依赖。
