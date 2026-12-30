import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Input, Textarea, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.events = []
window.eventTrace = []
const rows = []
const Editor = window.multiline ? Textarea : Input
for (const appearance of ['outline','filled-darker','filled-lighter','underline'].slice(0,window.multiline?3:4)) {
  for (const size of ['small','medium','large']) {
    const index = rows.length + 1
    rows.push(<div key={index} style={{display:'flex', gap:16}}>
      {['Normal','Disabled','Locked','Invalid'].map(mode=>{
        const label = mode+index
        return <Editor key={label} root={{style:{width:160}}} aria-label={label}
          placeholder={label} size={size} appearance={appearance}
          disabled={mode==='Disabled'} readOnly={mode==='Locked'}
          aria-invalid={mode==='Invalid'} defaultValue={mode==='Locked'?'Read only':''}
          onChange={(event,data)=>{
            const native = event.nativeEvent
            window.eventTrace.push({
              listener:'onChange', type:event.type, nativeType:native.type,
              target:event.target.getAttribute('aria-label'),
              currentTarget:event.currentTarget.getAttribute('aria-label'),
              value:event.target.value, payload:data.value, inputType:native.inputType,
              data:native.data, composing:native.isComposing
            })
            window.events.push([label,data.value])
            document.querySelector('output').textContent=window.events.map(([,value])=>value.replaceAll('\n','/')+'|').join('')
          }}/>
      })}
    </div>)
  }
}
createRoot(document.body).render(<FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
  style={{position:'relative',display:'flex',flexDirection:'column',gap:12,padding:16,height:'100vh',boxSizing:'border-box'}}>
  {rows}
  <output style={{position:'absolute',left:16,bottom:0,fontSize:10,lineHeight:'12px'}}/>
</FluentProvider>)
