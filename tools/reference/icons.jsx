import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'
import {ChevronDownRegular as Chevron} from '@fluentui/react-icons'

function Demo(){
  const [changed,setChanged]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',boxSizing:'border-box',padding:16}}>
    <div style={{display:'flex',gap:12,alignItems:'flex-start',height:60}}>
      <Chevron fontSize={16}/>
      <Chevron title="More" aria-label="Fallback" fontSize={20}/>
      <Chevron aria-label="Expand" fontSize={24} primaryFill="#0f6cbd"/>
      <Chevron fontSize={32}/>
      <Chevron title="Default"/>
      <Chevron title={changed?'':'Dynamic'} fontSize={changed?32:20}
        primaryFill={changed?undefined:'#c50f1f'}/>
    </div>
    <button onClick={()=>setChanged(v=>!v)}>Change icon</button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
