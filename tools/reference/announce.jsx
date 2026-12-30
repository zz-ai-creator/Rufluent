import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,AriaLiveAnnouncer,AnnounceProvider,useAnnounce} from '@fluentui/react-components'
function Sender({name}){
  const {announce}=useAnnounce()
  return <button onClick={()=>{
    for(const [text,options] of window.items)announce(text,options)
  }}>{name}</button>
}
const capture={announce:(text,options)=>window.intercept.push([text,options])}
const root=createRoot(document.getElementById('app'))
window.detach=()=>root.unmount()
root.render(<FluentProvider><AriaLiveAnnouncer>
  <Sender name="First"/>
  <AnnounceProvider value={capture}><Sender name="Nested"/></AnnounceProvider>
  <Sender name="Last"/>
</AriaLiveAnnouncer></FluentProvider>)
