import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Popover,PopoverTrigger,PopoverSurface,webLightTheme} from '@fluentui/react-components'

function Example(){
  const [open,setOpen]=React.useState(false)
  const [accept,setAccept]=React.useState(false)
  const [log,setLog]=React.useState('')
  const record=x=>setLog(s=>s+x)
  const controlled=window.mode==='controlled'
  return <FluentProvider theme={webLightTheme} style={{padding:'150px 40px 0'}}>
    <div style={{display:'flex',gap:20}}>
      <Popover open={controlled?open:undefined} defaultOpen={window.mode==='initial'}
        onOpenChange={(_,data)=>{
          record(data.open?'O':'C')
          if(accept) setOpen(data.open)
        }}>
        <PopoverTrigger disableButtonEnhancement><Button>Details</Button></PopoverTrigger>
        <PopoverSurface aria-label="Information">
          <Button onClick={()=>{record('I');setAccept(a=>!a)}}>Inside</Button>
        </PopoverSurface>
      </Popover>
      <Button onClick={()=>{record('A');setAccept(a=>!a)}}>Allow</Button>
      <Button onClick={()=>{record('X');setOpen(o=>!o)}}>External</Button>
    </div>
    <span id="log">Log {log}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Example/>)
