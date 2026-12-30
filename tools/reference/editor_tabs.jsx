import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Input, Textarea, SpinButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Page() {
  const [enabled, toggle] = React.useReducer(x => !x, false)
  const [name,setName] = React.useState('')
  const [memo,setMemo] = React.useState('')
  const order = enabled ? 0 : -1
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
    <Button aria-label="Toggle" onClick={toggle}>Toggle</Button>
    <Input aria-label="Name" tabIndex={order} value={name} onChange={(_,d)=>setName(d.value)}/>
    <Textarea aria-label="Memo" tabIndex={order} value={memo} onChange={(_,d)=>setMemo(d.value)}/>
    <SpinButton aria-label="Count" tabIndex={order} defaultValue={2}/>
    <Input aria-label="Disabled" tabIndex={0} disabled/>
    <Input aria-label="After" readOnly/>
    <span id="history">Model {name}|{memo}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
