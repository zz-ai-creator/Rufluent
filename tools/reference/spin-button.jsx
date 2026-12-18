import React from 'react'
import {createRoot} from 'react-dom/client'
import {SpinButton,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const rows=window.rows=[
  {label:'Amount',min:0,max:5,defaultValue:2,step:0.25,stepPage:2},
  {label:'Small',size:'small',min:0,defaultValue:0},
  {label:'Limit',max:5,defaultValue:5},
  {label:'Read only',readOnly:true,defaultValue:12},
  {label:'Disabled',disabled:true,defaultValue:7},
  {label:'Default'},
  {label:'Underline',appearance:'underline',defaultValue:9},
  {label:'Darker',appearance:'filled-darker',defaultValue:4},
  {label:'Lighter',appearance:'filled-lighter',defaultValue:3}
]
window.events=[]
function Controlled(){
  const [amount,setAmount]=React.useState(2)
  const record=(label,data)=>{
    window.events.push({label,...data})
    if(label==='Accepted' && data.value!==undefined) setAmount(data.value)
  }
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <SpinButton aria-label="Accepted" value={amount} step={0.25} onChange={(_,data)=>record('Accepted',data)}/>
    <SpinButton aria-label="Rejected" value={2} step={0.25} onChange={(_,data)=>record('Rejected',data)}/>
    <button onClick={()=>setAmount(3)}>Restore</button>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(window.controlled ? <Controlled/> :
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    {rows.map(({label,...props})=><div key={label} style={{display:'flex',alignItems:'center',justifyContent:'center',height:48}}>
      <SpinButton aria-label={label} {...props} style={{width:240,boxSizing:"border-box"}}
        onChange={(_,data)=>window.events.push({label,...data})}/>
    </div>)}
  </FluentProvider>)
