import React from 'react'
import {createRoot} from 'react-dom/client'
import {Radio, RadioGroup, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.events=[]
function log(event,data){
  window.events.push([event.target.name,data.value])
}
function Demo(){
  const [size,setSize]=React.useState('m')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',
      height:'100vh',boxSizing:'border-box',padding:16,gap:16}}>
    <RadioGroup name="format" aria-label="Format" defaultValue={window.noDefault?undefined:"pdf"} required onChange={log}>
      <Radio value={window.noDefault?"":"pdf"} label="PDF"/>
      <Radio value="txt" label="Text" disabled/>
      <Radio value="csv" label="CSV"/>
    </RadioGroup>
    <RadioGroup name="size" aria-label="Size" layout="horizontal" value={size}
      onChange={(event,data)=>{log(event,data);setSize(data.value)}}>
      <Radio value="s" label="Small"/>
      <Radio value="m" label="Medium"/>
      <Radio value="l" label="Large"/>
    </RadioGroup>
    <RadioGroup name="mode" aria-label="Mode" layout="horizontal-stacked" value="read" onChange={log}>
      <Radio value="read" label="Read"/>
      <Radio value="edit" label="Edit"/>
    </RadioGroup>
    <RadioGroup name="archive" aria-label="Archive" disabled defaultValue="all" onChange={log}>
      <Radio value="all" label="All"/>
      <Radio value="recent" label="Recent" disabled={false}/>
    </RadioGroup>
    <Radio name="separate" value="other" label="Other" onChange={log}/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
