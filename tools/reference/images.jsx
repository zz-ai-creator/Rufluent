import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,FluentProvider,Image,webDarkTheme,webLightTheme} from '@fluentui/react-components'
const Helper=window.fluent?Button:'button'
const row={display:'flex',alignItems:'center',gap:16}
const square={src:window.bands,width:48,height:48}
function App(){
  const [valid,setValid]=React.useState(true)
  const [log,setLog]=React.useState('Events ')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',boxSizing:'border-box',height:'100vh',padding:16,gap:16}}>
    <div style={row}>
      <Image {...square} alt="Stretched"/>
      <Image {...square} alt="Center" fit="center"/>
      <Image {...square} alt="None" fit="none"/>
      <Image {...square} alt="Contain" fit="contain"/>
      <Image {...square} alt="Cover" fit="cover"/>
      <Image {...square} alt="Border" fit="contain" bordered/>
    </div>
    <div style={row}>
      <Image src={window.bands} alt="Intrinsic"/>
      <Image src={window.bands} alt="Width" width={32}/>
      <Image {...square} alt="Round" shape="rounded"/>
      <Image {...square} alt="Circle" shape="circular"/>
      <Image {...square} alt="Shadow" shadow/>
      <div style={{width:48,height:48}}><Image src={window.bands} alt="Fill" fit="contain"/></div>
    </div>
    <div style={row}>
      <Image id="preview" src={valid?window.bands:'data:image/png;base64,broken'} alt="Preview" width={48} height={32}
        onLoad={()=>setLog(s=>s+'L')} onError={()=>setLog(s=>s+'E')}/>
      <Helper onClick={()=>setValid(v=>!v)}>Switch</Helper><span id="log">{log}</span>
    </div>
  </FluentProvider>
}
createRoot(document.body).render(<App/>)
