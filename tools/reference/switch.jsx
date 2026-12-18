import React from 'react'
import {createRoot} from 'react-dom/client'
import {Switch,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
const root=createRoot(document.querySelector('main'))
window.showControlled=()=>root.render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <Switch label="Local" onChange={(_,data)=>window.changes.push(data.checked)}/>
    <Switch label="Rejected" checked={false} onChange={(_,data)=>window.changes.push(data.checked)}/>
  </FluentProvider>)
root.render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:window.positions?320:240,boxSizing:'border-box'}}>
    <Switch labelPosition={window.positions?"before":"after"} label="Read" onChange={(_,data)=>window.changes.push(data.checked)}/>
    <Switch labelPosition={window.positions?"above":"after"} label="Write" defaultChecked/>
    <Switch label="Sync" disabled/>
    <Switch label="Share" disabled defaultChecked/>
    <Switch labelPosition={window.positions?"above":"after"} label="Compact" size="small"/>
  </FluentProvider>)
