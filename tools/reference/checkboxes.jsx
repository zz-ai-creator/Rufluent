import React from 'react'
import {createRoot} from 'react-dom/client'
import {Checkbox, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const choices = [
  {label:'Updates',required:true},
  {label:'Archive',defaultChecked:true,size:'large'},
  {label:'Partial',defaultChecked:'mixed'},
  {label:'Circle',shape:'circular',defaultChecked:true},
  {label:'Round mix',shape:'circular',size:'large',defaultChecked:'mixed'},
  {label:'Before',labelPosition:'before'},
  {label:'Locked',checked:false},
  {label:'Off',disabled:true},
  {label:'On',disabled:true,defaultChecked:true},
  {label:'Mixed',disabled:true,defaultChecked:'mixed'},
  {'aria-label':'Options'}
]
window.events=[]
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{
    display:'flex',flexDirection:'column',alignItems:'flex-start',
    height:'100vh',boxSizing:'border-box',padding:16,gap:12
  }}>
    {choices.map((props,i)=><Checkbox key={i} {...props}
      onChange={(_,data)=>window.events.push([props.label||props['aria-label'],data.checked])}/>)}
  </FluentProvider>)
