import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, Toast, ToastBody, ToastTitle, Toaster,
  useToastController, webLightTheme, webDarkTheme,
} from '@fluentui/react-components'

const notices=[
  ['bottom', 'Export ready', 'Download the report.'],
  ['bottom-start', 'Folder shared', 'Three people have access.'],
  [undefined, 'Inbox', 'New messages'],
  [undefined, 'Upload', 'Try again'],
  ['top-start', 'Draft saved', 'Changes saved locally.'],
  ['top-start', 'Connected', 'Sync resumed.'],
  ['top-end', 'Event created', 'Review your calendar.'],
  ['top', 'Update ready', 'Restart to install.'],
]

function Page(){
  const [step,setStep]=React.useState(0)
  const {dispatchToast}=useToastController('board')
  function advance(){
    if(!step)for(const [position,title,body] of notices){
      const options={timeout:-1,intent:'info'}
      if(position)options.position=position
      dispatchToast(<Toast><ToastTitle media={null}>{title}</ToastTitle>
        <ToastBody>{body}</ToastBody></Toast>,options)
    }
    setStep(step%4+1)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{height:'100vh'}}>
    <div style={{position:'absolute',zIndex:1,top:224,left:20}}><Button onClick={advance}>Next</Button></div>
    <FluentProvider dir={step===2||step===3?'rtl':'ltr'} style={{height:'100%'}}>
      <div dir={step===2||step===4?'rtl':'ltr'} style={{position:'relative',height:'100%'}}>
        <Toaster inline toasterId="board"/>
      </div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
