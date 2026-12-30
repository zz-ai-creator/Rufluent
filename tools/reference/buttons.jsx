import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,ToggleButton,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.events=[]
const Control=window.toggle?ToggleButton:Button
const rows=[]
for(const appearance of ['secondary','primary','outline','subtle','transparent']){
  for(const size of ['small','medium','large']){
    const row=rows.length+1
    rows.push(<div key={row} style={{display:'flex',gap:16}}>
      {['rounded','square','circular','rounded'].map((shape,index)=>{
        const label='ABCD'[index]+row
        const state=window.toggle ? (label==='A11' || label==='A12' ? {checked:false,defaultChecked:true} : {defaultChecked:index!==0}) : {}
        return <Control key={label} {...state} disabled={index===3} appearance={appearance} shape={shape}
          size={size} onClick={event=>{
            if(window.toggle && label==='B14') event.preventDefault()
            window.events.push(label); document.querySelector("output").textContent=window.events.join("")}}>{label}</Control>
      })}
    </div>)
  }
}
createRoot(document.body).render(<FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
  style={{display:'flex',flexDirection:'column',gap:12,padding:16,height:'100vh',boxSizing:'border-box'}}>
  {rows}
  <output/>
</FluentProvider>)
