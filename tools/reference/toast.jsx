import React from 'react'
import {createRoot} from 'react-dom/client'
import {Toaster,ToastTrigger,useToastController,Button,FluentProvider,Toast,ToastTitle,ToastBody,ToastFooter,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Notices(){
  const [history,record]=React.useState('')
  const {dispatchToast}=useToastController('updates')
  function show(file, body, intent){
    record(v=>v+file[0])
    dispatchToast(<Toast>
      <ToastTitle media={null} action={<ToastTrigger><Button size="small" onClick={()=>record(v=>v+'X')}>Close {file}</Button></ToastTrigger>}>{file}</ToastTitle>
      <ToastBody>{body}</ToastBody>
    </Toast>,{intent,timeout:window.timeout??-1,pauseOnHover:window.pauseHover??false})
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{position:'relative',display:'flex',height:'100vh',padding:24,boxSizing:'border-box',alignItems:'flex-start',flexDirection:'column',gap:20}}>
    <Button onClick={()=>show('Inbox','New messages','info')}>Notify</Button>
    <Button onClick={()=>show('Upload','Try again','error')}>Retry</Button>
    <Toaster inline toasterId="updates"/>
    <Button>After</Button>
    <span id="history">Requests {history}.</span>
  </FluentProvider>
}

function Sample(){
  const [history,record]=React.useState('')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{display:'flex',height:'100vh',padding:24,boxSizing:'border-box',alignItems:'flex-start',flexDirection:'column',gap:20}}>
    <div style={{width:292,display:'flex',flexDirection:'column',gap:20}}>
      <Toast><ToastTitle>Upload complete</ToastTitle></Toast>
      <Toast>
        <ToastTitle media={<svg width="16" height="16" viewBox="0 0 16 16"><path fill="currentColor" d="M2 2H14V14H2Z"/></svg>}
          action={<Button size="small" onClick={()=>record(v=>v+'O')}>Open</Button>}>New file</ToastTitle>
        <ToastBody subtitle="Shared today">Research notes</ToastBody>
        <ToastFooter>
          <Button size="small" onClick={()=>record(v=>v+'S')}>Save</Button>
          <Button size="small" onClick={()=>record(v=>v+'U')}>Undo</Button>
        </ToastFooter>
      </Toast>
      <Toast appearance="inverted">
        <ToastTitle>Offline</ToastTitle>
        <ToastBody subtitle="Last sync at noon">Reconnect to continue.</ToastBody>
      </Toast>
    </div>
    <Button>After</Button>
    <span id="history">Requests {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.live?<Notices/>:<Sample/>)
