import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Checkbox, FluentProvider, Radio, Switch, webDarkTheme, webLightTheme,
  teamsDarkTheme, teamsHighContrastTheme} from '@fluentui/react-components'

const standard = window.dark ? webDarkTheme : webLightTheme
const copper = window.dark ? {
  colorCompoundBrandBackground: '#ffb580',
  colorCompoundBrandBackgroundHover: '#ffc69c',
  colorCompoundBrandBackgroundPressed: '#f39a5c',
  colorCompoundBrandStroke: '#f9b081',
  colorCompoundBrandStrokeHover: '#ffd2a4',
  colorCompoundBrandStrokePressed: '#f19660',
  colorCompoundBrandForeground1: '#ffd5b6',
  colorCompoundBrandForeground1Hover: '#ffe4cd',
  colorCompoundBrandForeground1Pressed: '#ffc393',
  colorNeutralForegroundInverted: '#301506'
} : {
  colorCompoundBrandBackground: '#a64210',
  colorCompoundBrandBackgroundHover: '#903804',
  colorCompoundBrandBackgroundPressed: '#762b04',
  colorCompoundBrandStroke: '#984820',
  colorCompoundBrandStrokeHover: '#823717',
  colorCompoundBrandStrokePressed: '#6a2607',
  colorCompoundBrandForeground1: '#7e350f',
  colorCompoundBrandForeground1Hover: '#692809',
  colorCompoundBrandForeground1Pressed: '#522005',
  colorNeutralForegroundInverted: '#fff8f2'
}

function Row({name}){
  return <div data-row={name} style={{display:'flex',alignItems:'center',gap:12,padding:'0 16px',height:56}}>
    <span style={{width:104}}>{name}</span>
    <Checkbox label="Mail" checked required/>
    <Checkbox label="Some" checked="mixed"/>
    <Switch label="Sync" checked/>
    <Radio label="Daily" value="daily" checked/>
    <Checkbox label="Off"/>
    <Switch label="Idle"/>
    <Checkbox label="Locked" checked disabled/>
    <Switch label="Fixed" checked disabled/>
  </div>
}
function App(){
  const [custom,change]=React.useState(true)
  return <FluentProvider theme={standard}>
    <FluentProvider theme={{...standard,colorBrandBackground:'#714cb6',...(custom?copper:{})}}>
      <Row name="Palette"/>
      <FluentProvider theme={custom?teamsDarkTheme:teamsHighContrastTheme}>
        <Row name="Nested"/>
      </FluentProvider>
    </FluentProvider>
    <Row name="Default"/>
    <div style={{display:'flex',alignItems:'center',height:64,padding:'0 16px'}}>
      <Button onClick={()=>change(!custom)}>Change palette</Button>
    </div>
    <Row name="Standalone"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
