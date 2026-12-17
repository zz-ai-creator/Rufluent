import React from 'react'
import {createRoot} from 'react-dom/client'
import {Badge,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const colors=['brand','danger','important','informative','severe','subtle','success','warning']
const shapes=['circular','rounded','square']
const icon=<span data-mark="" style={{width:8,height:8,background:'#a855f7'}}/>
const cases=[
  ...['filled','ghost','outline','tint'].flatMap((appearance,k)=>colors.map((color,i)=>({
    appearance,color,children:appearance+' '+color,shape:shapes[(i+k)%3]
  }))),
  ...['tiny','extra-small','small','medium','large','extra-large'].map((size,i)=>({
    size,children:String(i+1),shape:'rounded'
  })),
  {icon,children:'Before'},
  {icon,iconPosition:'after',children:'After',size:'extra-large'},
  {icon}
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    {cases.map((props,i)=><div key={i} data-case={i} style={{display:'flex',height:40,alignItems:'center',paddingLeft:16}}>
      <Badge {...props}/>
    </div>)}
  </FluentProvider>)
