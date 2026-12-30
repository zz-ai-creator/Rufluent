import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {FluentProvider, SpinButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

// The accepting parent requires a complete decimal. The local editor uses Fluent's parser.
function decimal(text) {
  const source = text.trim()
  if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(source)) return
  const value = Number(source)
  if (Number.isFinite(value)) return value
}

function Example() {
  const [bound, setBound] = React.useState(2)
  const fields = [
    ['Local', {defaultValue:2}],
    ['Accepted', {value:bound}],
    ['Rejected', {value:2}],
    ['Fixed', {value:2, displayValue:'2 kg'}],
  ]
  const listener = name => (event, data) => {
    const {value, displayValue} = data
    window.requests.push({name, type:event.type, displayValue:displayValue ?? null, value:value ?? null})
    if (name !== 'Accepted') return
    const next = value !== undefined ? value : decimal(displayValue ?? '')
    if (next !== undefined) setBound(next)
  }
  return <div style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
    {fields.map(([name,props]) => <SpinButton key={name} id={name} aria-label={name}
      min={0} max={9} step={0.25} {...props} onChange={listener(name)}/>)}
    <button type="button" id="Done">Done</button>
    <span id="bound">{bound}</span>
  </div>
}

const root = createRoot(document.getElementById('app'))
window.requests = []
window.resetExample = key => {
  flushSync(() => root.render(
    <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
      <Example key={key}/>
    </FluentProvider>
  ))
}
