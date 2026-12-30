import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, MessageBar, MessageBarActions, MessageBarTitle, MessageBarBody,
  Toast, ToastTitle, ToastBody, ToastFooter,
  webLightTheme, webDarkTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M3 3H17V9H9V17H3Z"/>
</svg>

function Column(){
  return <div data-column="" style={{...stack,gap:14,width:300}}>
    <Toast>
      <ToastTitle media={null}>Connected</ToastTitle>
    </Toast>
    <Toast>
      <ToastTitle media={icon} action={<Button size="small">Open</Button>}>New file</ToastTitle>
      <ToastBody>Shared today</ToastBody>
      <ToastFooter><Button size="small">Save</Button><Button size="small">Later</Button></ToastFooter>
    </Toast>
    <Toast appearance="inverted">
      <ToastTitle media={icon}>Offline</ToastTitle>
      <ToastBody>Saved locally</ToastBody>
    </Toast>
    <Toast>
      <ToastTitle media={null} action={<Button size="small">Undo</Button>}>Updated</ToastTitle>
      <ToastBody>Changes saved</ToastBody>
    </Toast>
    <MessageBar intent="info">
      <MessageBarBody><MessageBarTitle>Sync</MessageBarTitle>Ready</MessageBarBody>
      <MessageBarActions><Button>Upload</Button></MessageBarActions>
    </MessageBar>
    <MessageBar intent="success" shape="square">
      <MessageBarBody><MessageBarTitle>Sent</MessageBarTitle>Saved</MessageBarBody>
    </MessageBar>
    <MessageBar intent="warning" layout="multiline">
      <MessageBarBody><MessageBarTitle>Draft</MessageBarTitle>Review settings</MessageBarBody>
      <MessageBarActions><Button>Edit</Button></MessageBarActions>
    </MessageBar>
    <MessageBar intent="error">
      <MessageBarBody><MessageBarTitle>Failed</MessageBarTitle>Try again</MessageBarBody>
      <MessageBarActions><Button>Retry</Button></MessageBarActions>
    </MessageBar>
    <MessageBar intent="info" icon={null}>
      <MessageBarBody><MessageBarTitle>News</MessageBarTitle>File available</MessageBarBody>
    </MessageBar>
  </div>
}

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Column/>
      <div dir="ltr"><Column/></div>
      <div dir="rtl"><Column/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
