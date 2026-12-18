import React from 'react'
import {createRoot} from 'react-dom/client'
import {ToggleButton,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
import {ChevronDownRegular} from '@fluentui/react-icons'

window.activations=[]
function record(e){
  const el=e.currentTarget
  window.activations.push([el.ariaLabel||el.textContent,el.getAttribute('aria-pressed')==='true'])
}
function App(){
  const [pin,setPin]=React.useState(false)
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{minHeight:'100vh',boxSizing:'border-box',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:8,padding:16}}>
    <ToggleButton onClick={record}>Save</ToggleButton>
    <ToggleButton defaultChecked onClick={record}>Local</ToggleButton>
    <ToggleButton disabled defaultChecked onClick={record}>Locked</ToggleButton>
    <ToggleButton disabledFocusable onClick={record}>Pending</ToggleButton>
    <ToggleButton checked={pin} onClick={e=>{record(e);setPin(!pin)}} isAccessible>Pin</ToggleButton>
    <ToggleButton checked={false} onClick={record}>Fixed</ToggleButton>
    <ToggleButton defaultChecked appearance="primary" size="small" onClick={record}>Primary</ToggleButton>
    <ToggleButton defaultChecked appearance="outline" onClick={record}>Outline</ToggleButton>
    <ToggleButton defaultChecked appearance="subtle" shape="square" onClick={record}>Subtle</ToggleButton>
    <ToggleButton defaultChecked appearance="transparent" onClick={record}>Text</ToggleButton>
    <ToggleButton defaultChecked appearance="primary" isAccessible size="large" onClick={record}>Contrast</ToggleButton>
    <ToggleButton aria-label="More" icon={<ChevronDownRegular/>} onClick={record}/>
    <ToggleButton icon={<ChevronDownRegular/>} iconPosition="after" shape="circular" onClick={record}>After</ToggleButton>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<App/>)
