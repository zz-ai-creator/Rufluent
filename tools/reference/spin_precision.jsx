import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, SpinButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const items = [
  ['Auto', 1.2345, 1e-7],
  ['Mantissa', 1.2345, 1.25e-7],
  ['Boundary', 1e-6, 1e-6],
  ['Small', 1e-7, 1e-7, 7],
  ['Negative', -1.25e-7, 1.25e-7, 9],
  ['Huge', 1e21, 1, 0],
  ['Normal', 1.25, 0.25],
]
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
    {items.map(([name, value, step, precision]) =>
      <SpinButton key={name} aria-label={name} defaultValue={value} step={step} precision={precision}/>)}
  </FluentProvider>
)
