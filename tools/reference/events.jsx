import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Input, Textarea, Button, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.trace = []
function App(){
  const [value,setValue] = React.useState('')
  function change(event,data){
    window.trace.push(['component',event.nativeEvent.type,event.target.id,event.target.value,data.value])
    if(event.target.id==='name') setValue(data.value)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="form">
      <Input id="name" aria-label="Name" value={value} onChange={change}/>
      <Button onClick={event=>window.trace.push(['save',event.type])}>Save</Button>
      <Button disabled onClick={()=>window.trace.push(['unexpected'])}>Locked</Button>
      <Input id="rejected" aria-label="Rejected" value="Base" onChange={change}/>
      <Textarea id="memo" aria-label="Memo" onChange={change}/>
    </div>
  </FluentProvider>
}
createRoot(document.body).render(<App/>)
