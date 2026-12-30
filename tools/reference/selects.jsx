import React from 'react'
import {createRoot} from 'react-dom/client'
import {Select, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.events=[]
for(const type of ['input','change']) document.addEventListener(type,e=>{
  window.events.push([type,e.target.getAttribute('aria-label'),e.target.value])
},true)

function Demo(){
  const [value,setValue]=React.useState('a')
  const cases=[
    ['Local',{required:true}],['Locked',{disabled:true,defaultValue:'c'}],
    ['Bound',{value}],['Rejected',{value:'a'}],
    ['Empty',{defaultValue:''}],['Small',{size:'small'}],['Large',{size:'large'}],
    ['Underline',{appearance:'underline'}],['Light',{appearance:'filled-lighter'}],
    ['Dark',{appearance:'filled-darker'}],['Invalid',{'aria-invalid':true}]
  ]
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,boxSizing:'border-box',height:'100vh'}}>
    {cases.map(([name,props])=><Select key={name} aria-label={name} {...props}
      onChange={(e,data)=>{
        window.events.push(['request',name,data.value])
        if(name==='Bound')setValue(data.value)
      }}>
      <option value="a">Alpha</option>
      <option value="b" disabled>Beta</option>
      <option value="c">Charlie</option>
      <option value="">Automatic</option>
    </Select>)}
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
