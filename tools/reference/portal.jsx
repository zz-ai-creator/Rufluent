import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,Portal,
  PortalMountNodeProvider,BreadcrumbProvider,BreadcrumbButton} from '@fluentui/react-components'

function Page(){
  const [outlet,setOutlet]=React.useState(null)
  const [alt,setAlt]=React.useState(null)
  const [visible,setVisible]=React.useState(true)
  const [override,setOverride]=React.useState(false)
  const [log,setLog]=React.useState('')
  function routed(event){
    if(event.target.closest('button')?.textContent==='Open report'){ const id=event.currentTarget.id; setLog(v=>v+(id==='source'?'S':'D')) }
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12,padding:20}}>
      <div id="source" onClick={routed} style={{display:'flex',gap:12,overflow:'hidden',width:300,height:32}}>
        <Button onClick={()=>setVisible(v=>!v)}>Toggle</Button>
        <Button onClick={()=>setOverride(v=>!v)}>Move</Button>
        <BreadcrumbProvider value={{size:'large'}}>
          <PortalMountNodeProvider value={outlet}>
            {visible&&outlet&&alt&&<Portal mountNode={override?alt:undefined}>
              <BreadcrumbButton onClick={()=>setLog(v=>v+'P')}>Open report</BreadcrumbButton>
            </Portal>}
          </PortalMountNodeProvider>
        </BreadcrumbProvider>
      </div>
      <Button>Middle</Button>
      <div ref={setOutlet} id="outlet" onClick={routed} style={{position:'relative',width:300,height:48}}/>
      <Button>Between</Button>
      <div ref={setAlt} id="alt" onClick={routed} style={{display:'flex',width:300,height:48}}/>
      <Button>After</Button>
      <span id="history">{'History '+log+'.'}</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
