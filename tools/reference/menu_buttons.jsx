import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,MenuButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const glyph=<svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>
function Sample(){
  const [open,setOpen]=React.useState(false)
  const click=i=>()=>{window.events.push(i);if(i===0)setOpen(v=>!v)}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:16}}>
    <MenuButton aria-expanded={open} onClick={click(0)}>Actions</MenuButton>
    <MenuButton size="small" appearance="primary" onClick={click(1)}>Save</MenuButton>
    <MenuButton size="large" icon={glyph} onClick={click(2)}>Downloads</MenuButton>
    <MenuButton aria-label="More" onClick={click(3)}/>
    <MenuButton aria-label="Tools" icon={glyph} onClick={click(4)}/>
    <MenuButton menuIcon={glyph} appearance="subtle" onClick={click(5)}>Custom</MenuButton>
    <MenuButton disabled onClick={click(6)}>Locked</MenuButton>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
