import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Input, FluentProvider, webLightTheme} from '@fluentui/react-components'

window.historyLog = []
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={webLightTheme} style={{display:'flex',flexDirection:'column',alignItems:'start',padding:16,gap:16}}>
    {['Save','Locked','Send'].map(label=>
      <Button key={label} disabled={label==='Locked'} onClick={()=>window.historyLog.push(label)}>{label}</Button>)}
    <Input aria-label="Name" style={{width:200}} onChange={(_,data)=>window.historyLog.push('['+data.value+']')}/>
  </FluentProvider>)
