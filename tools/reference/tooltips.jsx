import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Button,Tooltip,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.changes=[]
function App(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:260,background:window.dark?'#1f1f1f':'#fafafa',padding:'110px 64px 0',boxSizing:'border-box'}}>
    <div style={{display:'flex',gap:24}}>
      {['Save','Copy','Info'].map((name,i)=>
        <Tooltip key={name} content={['Save changes','Copy link','More information'][i]}
          relationship={['description','label','inaccessible'][i]}
          positioning={i===1?'below-start':'above'} appearance={i===1?'inverted':'normal'}
          onVisibleChange={(_,d)=>window.changes.push(name+(d.visible?'+':'-'))}>
          <Button>{name}</Button>
        </Tooltip>)}
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
