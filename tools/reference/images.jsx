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
function Sizing(){
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
      style={{height:160}}>
    {['flex','block'].map(display=><div key={display} style={{height:80,display:'flex'}}>
    {[{alt:'Intrinsic'},{alt:'Block',block:true,width:32,height:24},
      {alt:'Fit',fit:'contain'},{alt:'Width',width:32,fit:'cover'}].map(props=>
      <div key={props.alt} style={{width:80,height:64,display,alignItems:'flex-start'}}>
        <Image src={window.assets.bands} {...props} alt={display==='block'?'Plain '+props.alt:props.alt}/>
      </div>)}
    </div>)}
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(window.sizing?<Sizing/>:<Demo/>)
