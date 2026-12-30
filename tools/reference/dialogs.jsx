import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Dialog,DialogTrigger,DialogSurface,DialogBody,DialogTitle,DialogContent,DialogActions,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.changes=[]
function App(){
  const [log,setLog]=React.useState("")
  return <FluentProvider dir={window.rtlDialog?'rtl':undefined} theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:window.longReport?'100vh':520,background:window.dark?'#1f1f1f':'#fafafa',padding:40,boxSizing:'border-box'}}>
    <div style={{display:'flex',flexWrap:'wrap',gap:24}}>
      <Dialog modalType={window.modalType} onOpenChange={(_,d)=>{
        window.changes.push([d.type,d.open])
        setLog(s=>s+(d.open?'O':d.type==='escapeKeyDown'?'E':d.type==='backdropClick'?'B':'C'))
      }}>
        <DialogTrigger disableButtonEnhancement><Button>Open report</Button></DialogTrigger>
        <DialogSurface>
          <DialogBody>
            <DialogTitle action={window.titleAction
              ? <DialogTrigger disableButtonEnhancement><Button>Close</Button></DialogTrigger>
              : undefined}>Save changes?</DialogTitle>
            <DialogContent>{window.longReport
              ? Array.from({length:12},(_,i)=><div key={i} style={{height:48}}>Report section {i+1}</div>)
              : 'The report has unsaved changes.'}</DialogContent>
            {window.actionLayout==='split' && <DialogActions position="start"><Button>Help</Button></DialogActions>}
            <DialogActions position={window.actionLayout==='fluid'?'start':'end'} fluid={window.actionLayout==='fluid'}>
              <DialogTrigger disableButtonEnhancement><Button>Cancel</Button></DialogTrigger>
              <DialogTrigger disableButtonEnhancement><Button appearance="primary">Save</Button></DialogTrigger>
            </DialogActions>
          </DialogBody>
        </DialogSurface>
      </Dialog>
      <Button>After</Button>
      <span>Log {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
