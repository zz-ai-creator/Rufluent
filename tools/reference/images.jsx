import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Image,Avatar,Button} from '@fluentui/react-components'

const row={display:'flex',gap:12,alignItems:'center',height:48}
function Demo(){
  const [source,setSource]=React.useState('bands')
  const [status,setStatus]=React.useState('Waiting')
  const fixed={src:window.assets.bands,width:48,height:48}
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
      style={{height:160,padding:16,boxSizing:'border-box'}}>
    <div style={row}>
      <Image {...fixed} src={window.assets.library} alt="Library bands" fit="cover"/>
      <Image {...fixed} src={window.assets[source]} alt="Application bands" fit="cover"
        onLoad={()=>setStatus('Loaded')} onError={()=>setStatus('Failed')}/>
      <Image {...fixed} alt="Contained" fit="contain" bordered/>
      <Image {...fixed} alt="Centered" fit="center" shape="rounded" shadow/>
      <Image {...fixed} alt="Origin" fit="none"/>
      <Image {...fixed} alt="Circle" shape="circular"/>
      <Avatar name="Ada Lovelace" size={48} image={{src:window.assets[source]}}/>
    </div>
    <div style={{...row,marginTop:16,height:32}}>
      <Button onClick={()=>setSource('other')}>Change</Button>
      <Button onClick={()=>setSource('broken')}>Fail</Button>
      <Button onClick={()=>setSource('bands')}>Reset</Button>
      <span id="status">{status}</span>
    </div>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Demo/>)
