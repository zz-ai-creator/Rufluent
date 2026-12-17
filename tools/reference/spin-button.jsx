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
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    {rows.map(({label,...props})=><div key={label} style={{display:'flex',alignItems:'center',justifyContent:'center',height:48}}>
      <SpinButton aria-label={label} {...props} style={{width:240,boxSizing:"border-box"}}
        onChange={(_,data)=>window.events.push({label,...data})}/>
    </div>)}
  </FluentProvider>)
