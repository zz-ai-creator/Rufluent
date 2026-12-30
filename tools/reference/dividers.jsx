import React from 'react'
import {createRoot} from 'react-dom/client'
import {Divider,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function examples(vertical) {
  return Array.from({length:8},(_,i)=>{
    const props = {vertical, appearance:['default','brand','strong','subtle'][i%4],
      alignContent:['center','start','end','center'][i%4], inset:i>=4}
    return <div key={i} style={{display:'flex',width:vertical?56:480,height:vertical?208:36,
      alignItems:vertical?'stretch':'center'}}>
      <Divider {...props}>{i===0||i===4?undefined:(vertical?'V':'H')+i}</Divider>
    </div>
  })
}
createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',boxSizing:'border-box',height:'100vh',padding:16}}>
    {examples(false)}
    <div style={{display:'flex'}}>{examples(true)}</div>
  </FluentProvider>)
