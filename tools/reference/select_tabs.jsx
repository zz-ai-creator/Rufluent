import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Select, webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Page() {
  const [enabled, toggle] = React.useReducer(x => !x, false)
  const [history, record] = React.useReducer((s, value) => s+'['+value+']', '')
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
    <Button aria-label="Toggle" onClick={toggle}>Toggle</Button>
    <Select aria-label="Target" tabIndex={enabled ? 0 : -1} onChange={(_, data) => record(data.value)}>
      <option value="x" disabled>Unavailable</option>
      <option value="a">Alpha</option>
      <option value="b" disabled>Beta</option>
      <option value="c">Charlie</option>
      <option value="">Automatic</option>
    </Select>
    <Select aria-label="Disabled" disabled tabIndex={0}><option value="d">Delta</option></Select>
    <Select aria-label="After"><option value="e">Echo</option></Select>
    <span id="history">History {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
