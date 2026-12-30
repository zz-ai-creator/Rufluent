import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, SpinButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.requests = []

// Both controlled writers accept only the numeric member of Fluent's callback.
// The second writer corresponds to the Rust example's literal v-model:value.
function Example() {
  const [accepted, setAccepted] = React.useState(2)
  const [model, setModel] = React.useState(2)
  function listener(name, write) {
    return (event, data) => {
      window.requests.push({name, type:event.type, value:data.value ?? null,
        displayValue:data.displayValue ?? null})
      if (write && data.value !== undefined) write(data.value)
    }
  }
  const fields = [
    ['Local', {defaultValue:2}],
    ['Accepted', {value:accepted}, setAccepted],
    ['Rejected', {value:2}],
    ['Model', {value:model}, setModel],
  ]
  return <div style={{display:'flex',flexDirection:'column',padding:16,gap:12}}>
    {fields.map(([name, props, write]) =>
      <SpinButton key={name} aria-label={name} {...props} min={0} max={5} step={0.25} stepPage={2}
        onChange={listener(name,write)}/>)}
    <span id="bound">{accepted}:{model}</span>
  </div>
}

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}><Example/></FluentProvider>
)
