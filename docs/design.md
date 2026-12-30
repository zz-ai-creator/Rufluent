# Component design standard

[简体中文](design.zh-CN.md)

This standard applies to all Rust Rufluent components, examples and tests.

**CSS owns design. HTML owns native behavior. HTML and DOM define standard events. Vue organizes components and communication.**

Use CSS for typography, sizing, layout, color, interaction states, motion and responsive styling. Rust state supplies semantic variants. Keep the visual rules in shared stylesheets or scoped CSS.

Use `:disabled` for native disabled controls. For a focusable unavailable item, bind `aria-disabled` and a visual class to the same state. Check that keyboard navigation can still reach it, activation is suppressed, and hover and press preserve its unavailable styling, including icons and secondary text.

Use HTML elements for their native capabilities. Prefer a button, label or editor over a generic container with emulated input behavior. Preserve focus, keyboard activation, editing, form association and accessibility. Use Rust Web APIs for behavior beyond the native element. The following rules apply to every component.

1. **Fluent UI React v9** defines visual design, component names, variants, defaults, interaction and accessibility targets. Preserve named APIs with the R prefix. Share templates, tokens, CSS and behavior across variants. Prefer standard CSS and semantic HTML before custom rendering.
2. **HTML, WHATWG DOM and the applicable Web specifications** define native event names, types, targets, propagation, cancelability and default actions. Preserve the original live event. A component may not repurpose a native event name for a different payload or trigger. React synthetic event names are not the native contract.
3. **Vue 3 conventions** govern template shorthand, modifiers, slots, listener fallthrough, component messages and two-way binding. Reserve custom events for distinct component actions without a standard native equivalent. Document their payload and timing. Model update requests are separate from DOM events and do not bubble.
4. **Rust Web APIs** expose typed handlers and synchronous cancellation. Implement missing standard capabilities in Ruvue or Ruvis and add a minimal regression there. Keep component code free of synthetic redispatch, timing workarounds and coordinate or DPI corrections.

## Text editing

```html
<RInput label="Name" v-model="name" @beforeinput="guard" @input="edit" @change="commit"/>
<RTextarea label="Notes" v-model="notes" @input="edit" @change="commit"/>
```

| Listener | Rust argument | Meaning |
| --- | --- | --- |
| `@beforeinput` | `InputEvent` | Inspect an attempted edit. Call `prevent_default()` synchronously when cancelable. |
| `@input` | `InputEvent` | Read the edited text from `event.target().value`. |
| `@change` | `Event` | Observe a committed change, such as leaving a changed text field. |
| `@update:modelValue` | Model value | Accept or reject a proposed value independently of event delivery. |

A listener on the wrapper sees the native editor as target and the wrapper as current target. Read the editor value during dispatch. An unchanged focus cycle produces no additional change. A canceled edit produces no input. Enter in a textarea inserts a line break when allowed. For migrated consumers, move per-edit `@change` logic to `@input` and remove the second data argument.

## Verification

Use the [parity criteria](parity.md) for visuals. Record browser DOM events separately from React callbacks. Test cancellation, disabled controls, keyboard focus, bubbling, model acceptance and refusal, and repeated commits. Record runtime limitations separately. See the [event consumer](../examples/events/src/App.rv) and [test commands](development.md).

References: [HTML text controls](https://html.spec.whatwg.org/multipage/form-elements.html#the-textarea-element), [DOM events](https://dom.spec.whatwg.org/#events), [Input Events](https://www.w3.org/TR/input-events-2/), [Vue listeners](https://vuejs.org/guide/essentials/event-handling.html), [Vue component events](https://vuejs.org/guide/components/events.html).
