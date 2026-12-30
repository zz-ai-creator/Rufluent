import React from 'react'
import {createRoot} from 'react-dom/client'
import {SpinButton, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.requests=[]
const cases=[
  ['Quantity',{defaultValue:2,min:0,max:5,step:.25,stepPage:2}],
  ['Disabled',{disabled:true,defaultValue:4}],
  ['Read only',{readOnly:true,defaultValue:3}],
  ['Small',{size:'small',min:0}],
  ['Limit',{max:5,defaultValue:5}],
  ['Default',{}],
  ['Underline',{appearance:'underline',defaultValue:-1}],
  ['Light',{appearance:'filled-lighter',defaultValue:7}],
  ['Dark',{appearance:'filled-darker',defaultValue:8}],
  ['Rejected',{value:3,step:.25}]
]
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,boxSizing:'border-box',height:'100vh'}}>
    {cases.map(([name,props])=><SpinButton key={name} aria-label={name} {...props}
      incrementButton={{'aria-label':name+' up'}} decrementButton={{'aria-label':name+' down'}}
      onChange={(e,data)=>window.requests.push([name,e.type,data.value,data.displayValue])}/>)}
  </FluentProvider>)
