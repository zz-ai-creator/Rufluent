import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,PresenceGroup} from '@fluentui/react-components'
import {usePresenceGroupChildContext} from './node_modules/@fluentui/react-motion/lib/contexts/PresenceGroupChildContext.js'

const pending=new Map()
let serial=0
function Item({name}){
  const {visible,appear,onExit}=usePresenceGroupChildContext()
  const [instance]=React.useState(()=>++serial)
  React.useLayoutEffect(()=>{if(!visible)pending.set(name,onExit)},[visible,name,onExit])
  const phase=visible?(appear?'enter':'stay'):'exit'
  return <div data-item={name} data-phase={phase} data-instance={instance}
    style={{width:160,height:28,display:'flex',alignItems:'center'}}>{name+' '+phase}</div>
}
function Page(){
  const [keys,set]=React.useState('ABC')
  const index=React.useRef(0)
  function next(){
    const command=['DCA','ABD','-B','-C','D','-A','-B','DE','E','-D'][index.current++]
    if(command.startsWith('-'))pending.get(command.slice(1))()
    else set(command)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:8}}>
      <Button onClick={next}>Advance</Button>
      <PresenceGroup>{Array.from(keys,name=><Item key={name} name={name}/>)}</PresenceGroup>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
