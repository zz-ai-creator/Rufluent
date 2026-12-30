import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Button, Switch, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.events=[]
const root=createRoot(document.getElementById('app'))
function Demo({enabled:external}){
  const [reversed,setReversed]=React.useState(false)
  const [log,setLog]=React.useState('')
  const enabled=window.fluent?reversed:external
  const note=mark=>setLog(previous=>previous+mark)
  function observe(event){
    if(event.bubbles&&event.target.type==='checkbox')note(event.target.checked?'+':'-')
  }
  const cases=[
    {label:'Sync',checked:enabled,required:true},
    {label:'Compact',checked:!enabled,size:'small'},
    {label:'Before',labelPosition:'before'},
    {label:'Above',labelPosition:'above',defaultChecked:true},
    {label:'Small above',labelPosition:'above',size:'small'},
    {label:'Off',disabled:true},
    {label:'On',disabled:true,defaultChecked:true},
    {label:'Locked',disabledFocusable:true},
    {label:'Rejected',checked:false}
  ]
  return <FluentProvider onChange={window.fluent?observe:undefined} theme={window.dark?webDarkTheme:webLightTheme} style={{
    display:'flex', flexDirection:'column', alignItems:'flex-start', padding:16, gap:12,
    boxSizing:'border-box', height:'100vh'
  }}>
    {cases.map(props=><Switch key={props.label} {...props}
      onChange={(_,data)=>{
        window.events.push([props.label,data.checked])
        if(window.fluent&&props.label==='Rejected')note(data.checked?'T':'F')
      }}/>)}
    {window.fluent&&<Button id="reverse" onClick={()=>setReversed(value=>!value)}>Reverse</Button>}
    {window.fluent&&<span id="status">{'Events '+log+'|end'}</span>}
  </FluentProvider>
}
window.renderSwitches=enabled=>flushSync(()=>root.render(<Demo enabled={enabled}/>))
window.renderSwitches(false)
