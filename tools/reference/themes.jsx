import React from 'react'
import {createRoot} from 'react-dom/client'
import * as fluent from '@fluentui/react-components'
const {FluentProvider,Button}=fluent
const keys=['webLight','webDark','teamsLight','teamsDark','teamsLightV21','teamsDarkV21','teamsHighContrast']
function Row({label}){
  return <div className="row"><span>{label}</span><div className="swatch"/>
    <Button>{'Open '+label}</Button><Button appearance="primary">{'Save '+label}</Button>
    <Button disabled>{'Lock '+label}</Button></div>
}
function App(){
  const [dark,setDark]=React.useState(false)
  return <FluentProvider theme={window.dark?fluent.webDarkTheme:fluent.webLightTheme}>
    <Row label="Auto"/>
    {keys.map((key,i)=><FluentProvider key={key} theme={fluent[key+'Theme']}><Row label={'T'+(i+1)}/></FluentProvider>)}
    <FluentProvider theme={dark?fluent.teamsDarkTheme:fluent.teamsLightTheme}>
      <Row label="Active"/>
    </FluentProvider>
    <div className="row"><Button onClick={()=>setDark(!dark)}>Change</Button><span>Outer</span></div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
