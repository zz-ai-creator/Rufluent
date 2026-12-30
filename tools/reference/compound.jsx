import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,CompoundButton,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const glyph=<svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><path fill="currentColor" d="M8 8H32V32H8Z"/></svg>
const cases=[
  ['Create','New file',{}],
  ['Send','By email',{appearance:'primary',icon:glyph}],
  ['Disabled','No access',{disabled:true}],
  ['Review','Read only',{disabledFocusable:true}],
  ['Save','Draft',{size:'small',shape:'square',appearance:'outline'}],
  ['Share','Copy link',{size:'large',appearance:'subtle',icon:glyph,iconPosition:'after'}],
  ['Open','Folder',{appearance:'transparent'}],
  ['Close','Window',{shape:'circular'}],
  ['Reset',undefined,{}],
  ['Publish',<span>To team</span>,{'aria-label':'Publish now'}],
]
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12,padding:16}}>
    {cases.map(([label,detail,props],i)=><CompoundButton key={label} {...props}
      secondaryContent={detail} onClick={()=>window.events.push(i)}>{label}</CompoundButton>)}
  </FluentProvider>)
