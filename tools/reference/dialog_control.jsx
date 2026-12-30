import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Dialog,DialogTrigger,DialogSurface,DialogBody,DialogTitle,DialogActions,webLightTheme} from '@fluentui/react-components'

function App(){
  const [log,setLog]=React.useState('')
  const [open,setOpen]=React.useState(false)
  const [accept,setAccept]=React.useState(false)
  const request=(_,d)=>{
    setLog(s=>s+(d.open?'O':d.type==='escapeKeyDown'?'E':d.type==='backdropClick'?'B':'C'))
    if(accept)setOpen(d.open)
  }
  const allow=()=>{setAccept(v=>!v);setLog(s=>s+'A')}
  return <FluentProvider theme={webLightTheme} style={{padding:40}}>
    <Dialog defaultOpen={window.initial} open={window.nested||window.initial?undefined:open} onOpenChange={request}>
      {!window.triggerless && <DialogTrigger disableButtonEnhancement><Button>Open</Button></DialogTrigger>}
      <DialogSurface>
        <DialogBody>
          <DialogTitle>Outer</DialogTitle>
          <DialogActions>
            {window.nested?<Dialog onOpenChange={(_,d)=>setLog(s=>s+(d.open?'I':'X'))}>
              <DialogTrigger disableButtonEnhancement><Button>More</Button></DialogTrigger>
              <DialogSurface><DialogBody>
                <DialogTitle>Inner</DialogTitle>
                <DialogActions>
                  <DialogTrigger disableButtonEnhancement><Button>Back</Button></DialogTrigger>
                  <DialogTrigger disableButtonEnhancement><Button>Finish</Button></DialogTrigger>
                </DialogActions>
              </DialogBody></DialogSurface>
            </Dialog>:<Button onClick={allow}>Toggle</Button>}
            <DialogTrigger disableButtonEnhancement><Button>Close</Button></DialogTrigger>
          </DialogActions>
        </DialogBody>
      </DialogSurface>
    </Dialog>
    <Button onClick={allow}>Allow</Button>
    {window.trailing && <><Button onClick={allow}>Next</Button><Button disabled>Unavailable</Button></>}
    <span id="log">Log {log}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
