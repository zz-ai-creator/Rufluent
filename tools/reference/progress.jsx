import React from 'react'
import {createRoot} from 'react-dom/client'
import {ProgressBar,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
function Limits(){
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <ProgressBar aria-label="Pending" color="error"/>
    <ProgressBar aria-label="Zero" value={0}/>
    <ProgressBar aria-label="Below" value={-4} max={10}/>
    <ProgressBar aria-label="Above" value={42} max={10}/>
    <ProgressBar aria-label="Zero max" value={0.25} max={0}/>
    <ProgressBar aria-label="Negative max" value={0.75} max={-10}/>
  </FluentProvider>
}
function App(){
  const [value,setValue]=React.useState(25)
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:16,padding:16,minHeight:200,boxSizing:'border-box'}}>
    <ProgressBar aria-label="Transfer" value={value} max={100}/>
    <ProgressBar aria-label="Empty" value={0}/>
    <ProgressBar aria-label="Half" value={0.5} thickness="large"/>
    <ProgressBar aria-label="Warning" value={3} max={4} color="warning" shape="square"/>
    <ProgressBar aria-label="Complete" value={1} color="success"/>
    <ProgressBar aria-label="Error" value={1} max={4} color="error"/>
    <Button onClick={()=>setValue(value+25)}>Advance</Button>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(window.limits?<Limits/>:<App/>)
