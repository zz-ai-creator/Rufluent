# 模态对话框

[English](dialog.md) · [独立示例](../examples/dialog/App.ruvue) · [图库](../apps/fixtures/dialog/App.ruvue) · [React 记录](../catalog/dialog-react.json)

RDialog 为子触发器提供布尔模型，并在触发器请求切换时发出 openChange。RDialogTrigger 支持 label、appearance 和 disabled。在 RDialogSurface 外默认打开，在内部默认关闭。可使用 action 显式指定 open 或 close。RDialogSurface 内组合 RDialogBody、RDialogTitle、RDialogContent 和 RDialogActions。

[示例](../examples/dialog/Example.ruvue)将原生弹层尺寸设为测试窗口的 800 × 600。宿主负责遮罩，并通过 changed 转发原生关闭和触发器请求。弹窗通过弹性容器居中。最大宽度 600 px、内边距 24 px、间距 8 px 和内容负外边距均来自锁定版本的 React 样式。

[键盘用例](../examples/dialog/test.json)检查初始焦点、正反向焦点循环、Escape 和焦点恢复。对照测试另覆盖取消按钮、鼠标打开、点击遮罩、布尔事件序列、标题及正文排版、按钮位置和三处颜色采样，包含浅深主题及 1×、2× 缩放。

```sh
(cd tools/reference && node dialog.cjs)
"$RUVUE" test examples/dialog/App.ruvue --backend ruvis --ruvis-path "$RUVIS" --engine quickjs --scenario examples/dialog/test.json --json
python tools/dialog.py "$RUVUE" "$RUVIS" quickjs
```

点击遮罩关闭后，Chrome 在即时、100 ms 和 500 ms 采样中均聚焦文档主体，原生焦点返回 Open。测试保留该差异。React 的模态角色和标题关联已有记录，原生等价语义尚未验证。自动视口尺寸、自定义触发器、警告对话框、非模态行为及动效仍待补齐。采样一致不足以证明整图一致。
