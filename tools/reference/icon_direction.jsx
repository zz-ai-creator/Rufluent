import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, ToolbarButton, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M4 4H16V16H4Z"/>
</svg>

const cases = [
  ["Add", {"size": "small"}],
  ["Drop", {"size": "small", "iconPosition": "after"}],
  ["Print", {}],
  ["Start", {"iconPosition": "after", "appearance": "primary"}],
  ["Copy", {"size": "large", "appearance": "outline"}],
  ["Cut", {"size": "large", "iconPosition": "after"}],
  ["Save", {"disabled": true}],
  ["Tools", {}],
  ["Open", {}],
  ["Find", {"iconPosition": "after"}],
  ["Stack", {"vertical": true}],
  ["More", {}],
  ["Text", {}],
]

function Column({suffix}) {
  return <div data-column="" style={{...stack, alignItems:'flex-start', width:224, gap:12}}>
    {cases.map(([title, props])=>{
      const Control = ['Open','Find','Stack','More'].includes(title) ? ToolbarButton : Button
      const label = ['Tools','More'].includes(title) ? undefined : title+' '+suffix
      return <Control key={title} {...props} aria-label={title+' action'}
        icon={title==='Text'?undefined:icon}>{label}</Control>
    })}
  </div>
}

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider dir={rtl?'rtl':'ltr'} theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div dir="ltr" style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <div style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Column suffix="A"/>
      <div dir="ltr"><Column suffix="B"/></div>
      <div dir="rtl"><Column suffix="C"/></div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
