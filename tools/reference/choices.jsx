import React from 'react'
import {createRoot} from 'react-dom/client'
import {Checkbox,Radio,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:300,boxSizing:'border-box'}}>
    <Checkbox label="Read" onChange={(_,d)=>window.changes.push(d.checked)}/>
    <Checkbox label="Write" defaultChecked/>
    <Checkbox label="Locked" disabled defaultChecked/>
    <Radio label="First" name="choice" value="first" defaultChecked/>
    <Radio label="Second" name="choice" value="second" onChange={(_,d)=>window.changes.push(d.value)}/>
    <Radio label="Disabled" name="choice" value="third" disabled/>
  </FluentProvider>)
