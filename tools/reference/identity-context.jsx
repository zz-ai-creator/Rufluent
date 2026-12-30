import React from 'react'
import {createRoot} from 'react-dom/client'
import {createDOMRenderer,useRenderer_unstable} from '@griffel/react'
import {FluentProvider,webLightTheme,webDarkTheme,Button,IdPrefixProvider,Field,Input,SSRProvider,useIsSSR,RendererProvider} from '@fluentui/react-components'
const a=createDOMRenderer(document)
const b=createDOMRenderer(document)
window.phases=[]
function Phase({name}){
  const ssr=useIsSSR()
  const renderer=useRenderer_unstable()
  const text=name+' '+(ssr?'initial':'ready')+' '+(renderer===a?'A':renderer===b?'B':'default')
  window.phases.push(text)
  return <Button>{text}</Button>
}
function Page(){
  const [flip,toggle]=React.useReducer(v=>!v,false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:8}}>
      <Button onClick={toggle}>Change scope</Button>
      <RendererProvider renderer={flip?b:a}>
        <SSRProvider>
          <Phase name="Outer"/>
          <IdPrefixProvider value={flip?'blue-':'red-'}>
            <Field label="First"><Input/></Field>
            <RendererProvider renderer={a}>
              <IdPrefixProvider value="local-">
                <Field label="Inner"><Input/></Field>
                <Phase name="Inner"/>
              </IdPrefixProvider>
            </RendererProvider>
            <Field label={{children:"Fixed",htmlFor:"explicit"}}><Input id="explicit"/></Field>
            <Phase name="Restored"/>
          </IdPrefixProvider>
        </SSRProvider>
      </RendererProvider>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
