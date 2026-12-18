import React from 'react'
import {createRoot} from 'react-dom/client'
import {Label,Checkbox,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.changes=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',height:120}}>
    <Label htmlFor="access" aria-label="Permissions">Permissions</Label>
    <Checkbox id="access" label="Access" onChange={(_,data)=>window.changes.push(data.checked)}/>
    <Label htmlFor="locked" aria-label="Restricted" disabled>Restricted</Label>
    <Checkbox id="locked" label="Locked" disabled/>
  </FluentProvider>)
