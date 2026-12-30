import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,FluentProvider,MessageBar,MessageBarActions,MessageBarBody,MessageBarGroup,
  MessageBarTitle,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function App(){
  const [saved,save]=React.useState(false)
  const [visible,show]=React.useState(true)
  return <FluentProvider dir={window.rtl?'rtl':'ltr'} theme={window.dark?webDarkTheme:webLightTheme} style={{height:'100vh',padding:20,boxSizing:'border-box'}}>
    <MessageBarGroup animate={window.groupMotion} style={{display:'flex',flexDirection:'column',gap:16}}>
      <MessageBar key="sync">
        <MessageBarBody><MessageBarTitle>Sync</MessageBarTitle>{saved?'Changes saved.':'Ready to upload.'}</MessageBarBody>
        <MessageBarActions><Button onClick={()=>save(true)}>Upload</Button></MessageBarActions>
      </MessageBar>
      <MessageBar key="success" intent="success" shape="square">
        <MessageBarBody><MessageBarTitle>Connected</MessageBarTitle>All services are online.</MessageBarBody>
      </MessageBar>
      <MessageBar key="warning" intent="warning" layout="multiline">
        <MessageBarBody><MessageBarTitle>Storage</MessageBarTitle>Review your files before the next backup.</MessageBarBody>
        <MessageBarActions><Button disabled>Manage</Button><Button onClick={()=>show(true)}>Retry</Button></MessageBarActions>
      </MessageBar>
      {visible ? [<MessageBar key="error" intent="error">
        <MessageBarBody><MessageBarTitle>Offline</MessageBarTitle>Connection lost.</MessageBarBody>
        <MessageBarActions><Button appearance="subtle" onClick={()=>show(false)}>Dismiss</Button></MessageBarActions>
      </MessageBar>] : []}
      <MessageBar key="local" icon={null} layout="singleline"><MessageBarBody>Local changes only.</MessageBarBody></MessageBar>
    </MessageBarGroup>
  </FluentProvider>
}
function Update(){
  const [ok,set]=React.useState(false)
  return <FluentProvider dir={window.rtl?'rtl':'ltr'} theme={window.dark?webDarkTheme:webLightTheme} style={{height:'100vh',padding:20,boxSizing:'border-box'}}>
    <MessageBar intent={ok?'success':'error'} layout={ok?'singleline':'multiline'}>
      <MessageBarBody><MessageBarTitle>{ok?'Uploaded':'Unavailable'}</MessageBarTitle>{ok?'File saved.':'Upload failed.'}</MessageBarBody>
      <MessageBarActions><Button size="medium" onClick={()=>set(!ok)}>Toggle</Button></MessageBarActions>
    </MessageBar>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.update?<Update/>:<App/>)
