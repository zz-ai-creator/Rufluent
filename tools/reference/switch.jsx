import React from 'react'
import {createRoot} from 'react-dom/client'
import {Switch,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:240,boxSizing:'border-box'}}>
    <Switch label="Read" onChange={(_,data)=>window.changes.push(data.checked)}/>
    <Switch label="Write" defaultChecked/>
    <Switch label="Sync" disabled/>
    <Switch label="Share" disabled defaultChecked/>
    <Switch label="Compact" size="small"/>
  </FluentProvider>)
