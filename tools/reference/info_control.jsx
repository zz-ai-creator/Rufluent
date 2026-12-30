import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,InfoButton,Button} from '@fluentui/react-components'

function Probe(){
  const [open,setOpen]=React.useState(false)
  const [accept,setAccept]=React.useState(false)
  const [log,setLog]=React.useState('')
  function record(value){setLog(prev=>prev+value)}
  function request(_,data){
    record(data.open?'O':'C')
    if(accept)setOpen(data.open)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:'120px 40px 0',display:'flex',flexDirection:'column',gap:20}}>
      <div style={{display:'flex',gap:20}}>
        <InfoButton aria-label="Details" info="Reports" popover={{
          ...(window.initial?{defaultOpen:true}:{open}),onOpenChange:request
        }}/>
        <InfoButton aria-label="Locked" info="Private" disabled/>
        <Button onClick={()=>{setAccept(!accept);record('A')}}>Allow</Button>
        <Button onClick={()=>record('X')}>External</Button>
      </div>
      <span id="log">Log {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Probe/>)
