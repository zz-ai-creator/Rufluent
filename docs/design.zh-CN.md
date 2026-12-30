# 组件设计规范

[English](design.md)

本规范适用于 Rufluent 所有 Rust 组件、示例和测试。

**CSS 负责设计，HTML 负责原生功能。HTML 和 DOM 定义标准事件契约，Vue 负责组件组织与通信。**

排版、尺寸、布局、颜色、交互状态、动效和响应式样式由 CSS 定义。Rust 状态提供语义变体，视觉规则放在共享样式表或组件作用域 CSS 中。

原生禁用控件使用 `:disabled`。需要保留焦点的禁用项应将 `aria-disabled` 和样式类绑定到同一状态。验证键盘导航仍能到达该项、激活操作无效，且悬停和按下时图标、主文字和辅助文字均保持禁用样式。

优先采用原生按钮、标签和编辑器，保留焦点、键盘激活、编辑、表单关联和无障碍行为。原生元素能力之外的交互使用 Rust Web API。以下规则适用于所有组件。

1. **Fluent UI React v9** 定义视觉、组件名称、变体、默认值、交互和无障碍目标。保留带 R 前缀的具名接口，同类控件共享模板、令牌、CSS 和行为。优先标准 CSS 和语义化 HTML。
2. **HTML、WHATWG DOM 及对应 Web 规范** 定义原生事件名称、类型、目标、传播、取消和默认行为。保留原始活事件。禁止用原生事件名表示不同的参数或触发时机。React 合成事件名称不直接映射到原生事件。
3. **Vue 3 约定** 用于模板简写、修饰符、插槽、监听器透传、组件通信与双向绑定。只有没有标准原生等价事件的组件特有行为才使用自定义事件，须记录参数与时机。模型更新请求独立于 DOM 事件，不冒泡。
4. **Rust Web API** 提供类型化处理器和同步取消。缺少标准能力时，优先在 Ruvue 或 Ruvis 通用层实现并补最小回归。组件内不得模拟派发、延时修正或按坐标和 DPI 补偿。

## 文本编辑

```html
<RInput label="Name" v-model="name" @beforeinput="guard" @input="edit" @change="commit"/>
<RTextarea label="Notes" v-model="notes" @input="edit" @change="commit"/>
```

| 监听器 | Rust 参数 | 含义 |
| --- | --- | --- |
| `@beforeinput` | `InputEvent` | 检查编辑意图，可取消时同步调用 `prevent_default()`。 |
| `@input` | `InputEvent` | 通过 `event.target().value` 读取本次编辑值。 |
| `@change` | `Event` | 监听内容提交，例如修改文本后移出焦点。 |
| `@update:modelValue` | 模型值 | 接受或拒绝新值，独立于 DOM 事件。 |

透传到组件根的监听器中，target 是编辑器，currentTarget 是组件根。应在派发期间读取编辑值。未修改内容再次失焦不重复触发 change。取消编辑不产生 input。多行文本允许换行时，Enter 插入换行。旧调用方应将逐次编辑的 `@change` 改为 `@input`，删除第二个数据参数。

## 验证

视觉对照遵循[验收规则](parity.md)。浏览器 DOM 事件和 React 回调分别记录。覆盖取消、禁用、键盘焦点、冒泡、模型接受与拒绝、重复提交。运行时限制单独记录。参见[事件示例](../examples/events/src/App.rv)和[测试命令](development.zh-CN.md)。

参考 [HTML 文本控件](https://html.spec.whatwg.org/multipage/form-elements.html#the-textarea-element)、[DOM 事件](https://dom.spec.whatwg.org/#events)、[输入事件](https://www.w3.org/TR/input-events-2/)、[Vue 事件处理](https://cn.vuejs.org/guide/essentials/event-handling)、[Vue 组件事件](https://cn.vuejs.org/guide/components/events)。
