import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Tooltip,webLightTheme} from '@fluentui/react-components'

function App(){
  const [shown,setShown]=React.useState(window.mode==='initial')
  const [accept,setAccept]=React.useState(false)
  const [log,setLog]=React.useState('')
  const record=x=>setLog(s=>s+x)
  return <FluentProvider theme={webLightTheme} style={{padding:'110px 64px 0'}}>
    <div style={{display:'flex',gap:24}}>
      <Tooltip relationship="description" content="Save changes" showDelay={80} hideDelay={120}
        visible={window.mode==='local'?undefined:shown}
        onVisibleChange={(_,d)=>{record(d.visible?'O':'C');if(accept)setShown(d.visible)}}>
        <Button onClick={()=>{setAccept(!accept);record('A')}}>Save</Button>
      </Tooltip>
      <Button onClick={()=>{setShown(!shown);record('X')}}>External</Button>
    </div>
    <span id="log">Log {log}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
