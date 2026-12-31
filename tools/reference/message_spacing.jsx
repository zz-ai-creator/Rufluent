import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,MessageBar,MessageBarBody,MessageBarActions,Button} from '@fluentui/react-components'

const custom={spacingHorizontalS:'14px',spacingHorizontalM:'20px',
  spacingVerticalS:'13px',spacingVerticalMNudge:'16px',spacingVerticalM:'25px'}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:16,boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <MessageBar layout="singleline">
      <MessageBarBody>Local files</MessageBarBody>
      <MessageBarActions><Button>Open</Button><Button>Sync</Button></MessageBarActions>
    </MessageBar>
    <MessageBar layout="multiline" intent="warning">
      <MessageBarBody>Review your files before the next backup.</MessageBarBody>
      <MessageBarActions><Button>Review</Button><Button>Retry</Button></MessageBarActions>
    </MessageBar>
    <MessageBar layout="multiline" intent="success">
      <MessageBarBody>All services are online.</MessageBarBody>
    </MessageBar>
    <MessageBar layout="singleline" icon={null}>
      <MessageBarBody>Local changes only.</MessageBarBody>
    </MessageBar>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
