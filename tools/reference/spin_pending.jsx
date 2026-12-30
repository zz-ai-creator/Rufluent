import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, SpinButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.requests = []
const inputs = [
  ['defaultNull', {defaultValue:null}],
  ['controlledNull', {value:null}],
  ['missing', {}],
]
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
      {inputs.map(([name,props]) => <SpinButton key={name} aria-label={name} {...props}
        min={3} max={7} displayValue="Pending"
        onChange={(e,d)=>window.requests.push([name,e.type,d.value??null,d.displayValue??null])}/>)}
    </div>
  </FluentProvider>
)
