import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Combobox, Dropdown, Option, webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Page() {
  const [stage, toggle] = React.useReducer(x => (x+1)%4, 0)
  const editor = stage === 1 || stage === 2 ? 0 : -1
  const icon = stage >= 2 ? 0 : -1
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
    <Button aria-label="Toggle" onClick={toggle}>Toggle</Button>
    <Combobox aria-label="Color" tabIndex={editor} expandIcon={{tabIndex:icon,'aria-label':'Open Color'}}>
      <Option value="A">Amber</Option><Option value="B">Blue</Option>
    </Combobox>
    <Dropdown aria-label="City" tabIndex={editor}>
      <Option value="L">London</Option><Option value="R">Rome</Option>
    </Dropdown>
    <Combobox aria-label="Locked" disabled expandIcon={{tabIndex:0}}><Option value="X">X</Option></Combobox>
    <Button aria-label="After">After</Button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
