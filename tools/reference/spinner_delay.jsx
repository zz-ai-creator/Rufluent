import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Spinner,webLightTheme} from '@fluentui/react-components'

function Delay(){
  const [shown,setShown]=React.useState(false)
  return <FluentProvider theme={webLightTheme}>
    <button onClick={()=>setShown(v=>!v)}>Toggle</button>
    {shown&&<Spinner label="Saving" delay={250}/>}
    <Spinner aria-label="Checking"/>
    <button onClick={()=>setShown(v=>!v)}>After</button>
  </FluentProvider>
}
createRoot(document.body).render(<Delay/>)
