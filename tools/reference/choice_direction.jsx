import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, Checkbox, Radio, Switch, Select, FluentProvider, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack={display:'flex',flexDirection:'column'}
function Choices(){
  return <div data-group="" style={{...stack,width:300,gap:12}}>
    <Checkbox label="Mail" required/>
    <Checkbox label="Reports" size="large" defaultChecked/>
    <Checkbox label="Shared" checked="mixed"/>
    <Checkbox label="Flags" labelPosition="before" defaultChecked/>
    <Radio label="Draft" value="draft"/>
    <Radio label="Published" value="published" defaultChecked/>
    <Switch label="Sync" required/>
    <Switch label="Backups" defaultChecked/>
    <Switch label="Compact" size="small" defaultChecked/>
    <Switch label="Alerts" labelPosition="before"/>
    <Switch label="Online" labelPosition="above" defaultChecked/>
    <Switch label="Offline" size="small" labelPosition="above"/>
    {['small','medium','large'].map(size=><Select key={size} aria-label={'Format '+size} size={size} defaultValue="pdf">
      <option value="pdf">PDF file</option>
      <option value="txt">Plain text</option>
    </Select>)}
  </div>
}
function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Choices/>
      <div dir="ltr"><Choices/></div>
      <div dir="rtl"><Choices/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
