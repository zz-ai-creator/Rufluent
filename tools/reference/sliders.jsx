import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Slider,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const Helper=window.fluent?Button:'button'
window.log=[]
let tail=''
function logEntry(entry){
  window.log.push(entry)
  if(!window.fluent)return
  const [,kind,value]=entry
  if(kind==='request')tail='U'+value+'I'+window.log.at(-2)[2]
  if(kind==='change')tail+='C'+value
  document.getElementById('log').textContent='Events '+window.log.length+' '+tail+'|end'
}
for(const type of ['input','change'])document.addEventListener(type,e=>{
  logEntry([e.target.getAttribute('aria-label'),type,e.target.value,e.constructor.name])
},true)
function Range({name,...props}){
  return <Slider aria-label={name} {...props} onChange={(event,data)=>{
    logEntry([name,'request',String(data.value),event.nativeEvent.type])
  }}/>
}
const layout={display:'flex',flexDirection:'column',alignItems:'flex-start',padding:16,
  gap:12,height:'100vh',boxSizing:'border-box'}
function Demo(){
  const [coarse,setCoarse]=React.useState(false)
  return (
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={layout}>
    <Range name="Volume" min={0} max={10} step={coarse?2.5:.5} defaultValue={3.5} style={{width:240}}/>
    <Range name="Muted" disabled defaultValue={65} style={{width:240}}/>
    <Range name="Small" size="small" defaultValue={25} style={{width:240}}/>
    <Range name="Default" style={{width:240}}/>
    <Range name="Rejected" value={30} style={{width:240}}/>
    <div style={{display:'flex',gap:24}}>
      <Range name="Gain" step={coarse?2:1} vertical min={-5} max={5} defaultValue={0} style={{height:200}}/>
      <Range name="Narrow" size="small" vertical defaultValue={80} style={{height:200}}/>
      <Helper style={{alignSelf:'flex-start'}} onClick={()=>setCoarse(v=>!v)}>Change step</Helper>
    </div>
    {window.fluent&&<span id="log">Events 0 |end</span>}
  </FluentProvider>)
}
createRoot(document.getElementById('app')).render(<Demo/>)
