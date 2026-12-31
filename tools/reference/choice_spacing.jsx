import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Checkbox,Radio,Switch} from '@fluentui/react-components'

const custom={spacingHorizontalS:'14px',spacingHorizontalXS:'7px',spacingVerticalS:'11px',
  spacingVerticalXS:'6px',lineHeightBase300:'26px',lineHeightBase200:'20px'}
const stack={display:'flex',flexDirection:'column',gap:12,width:300}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:'16px 40px',boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <div style={{display:'flex',gap:12}}>
      <div style={stack}>
        <Checkbox label="Mail"/>
        <Checkbox label="Reports" size="large" defaultChecked/>
        <Checkbox label="Shared" checked="mixed"/>
        <Checkbox label="Flags" labelPosition="before" size="large" defaultChecked/>
        <Radio label="Draft" value="draft"/>
        <Radio label="Published" value="published" labelPosition="below" defaultChecked/>
      </div>
      <div style={stack}>
        <Switch label="Sync" required/>
        <Switch label="Backups" defaultChecked/>
        <Switch label="Compact" size="small" defaultChecked/>
        <Switch label="Alerts" labelPosition="before"/>
        <Switch label="Online" labelPosition="above" defaultChecked/>
        <Switch label="Offline" size="small" labelPosition="above"/>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
