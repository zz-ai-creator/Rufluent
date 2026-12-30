import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,SplitButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const cases=[
  ['Save',{}],['Export',{appearance:'primary'}],['Small',{size:'small'}],
  ['Large',{size:'large'}],['Round',{shape:'circular'}],['Square',{shape:'square'}],
  ['Outline',{appearance:'outline'}],['Subtle',{appearance:'subtle'}],
  ['Clear',{appearance:'transparent'}],['Locked',{disabled:true}]
]
function Sample(){
  const [open,setOpen]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:16}}>
    {cases.map(([name,props],i)=><SplitButton key={name} {...props}
      primaryActionButton={{onClick:()=>window.events.push('P'+i)}}
      menuButton={{'aria-label':name+' options','aria-expanded':i===0&&open,
        onClick:()=>{window.events.push('M'+i);if(i===0)setOpen(v=>!v)}}}>{name}</SplitButton>)}
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
