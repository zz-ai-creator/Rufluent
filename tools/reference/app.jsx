import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,Input,Select} from '@fluentui/react-components'
window.events=[]
const record=e=>events.push([e.type,e.target.value])
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{boxSizing:'border-box',height:200,display:'flex',flexDirection:'column',alignItems:'start',gap:16,padding:16}}>
    <Button disabled={window.locked} onClick={()=>events.push('save')}>Save</Button>
    <Input style={{width:200}} disabled={window.locked} aria-label="Name" defaultValue="Alex" onChange={record}/>
    <Select style={{width:200}} disabled={window.locked} aria-label="Mode" onChange={record}>
      <option>Auto</option><option>Manual</option>
    </Select>
  </FluentProvider>)
