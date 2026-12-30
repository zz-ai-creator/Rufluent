import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webDarkTheme, webLightTheme,
  Combobox, Dropdown, Field, Input, Label, Option, SearchBox, Select, SpinButton, Textarea} from '@fluentui/react-components'

const colors = {
  '--colorNeutralForeground1': '#56237d',
  '--colorNeutralForeground3': '#7f3849',
  '--colorNeutralForeground4': '#1a5b63',
  '--colorNeutralForegroundDisabled': '#946d28',
  '--colorNeutralBackground1': '#fae7fa',
  '--colorNeutralBackground3': '#cfeefa',
  '--colorNeutralStroke1': '#3e7698',
  '--colorNeutralStrokeAccessible': '#5a1f45',
  '--colorNeutralStroke1Hover': '#1a562c',
  '--colorNeutralStrokeAccessibleHover': '#c55814',
  '--colorNeutralStrokeDisabled': '#9a763d',
  '--colorPaletteRedForeground1': '#680742',
  '--colorPaletteRedForeground3': '#78000d',
  '--colorPaletteGreenForeground1': '#087f7d',
  '--colorPaletteDarkOrangeForeground1': '#bd2117',
  '--colorPaletteRedBorder2': '#83212a'
}
const column = {display:'flex',flexDirection:'column',gap:12,width:256}
function Sample({name,children}){
  return <div role="group" aria-label={name} style={{display:'flex',flexDirection:'column'}}>{children}</div>
}
function Form(){
  const [custom,setCustom] = React.useState(true)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',boxSizing:'border-box',padding:16}}>
    <Button onClick={()=>setCustom(!custom)}>Change palette</Button>
    <div style={{display:'flex',gap:16,marginTop:16,...(custom?colors:{})}}>
      <div style={column}>
        <Sample name="Invalid"><Field label="Alias" required hint="Letters only" validationMessage="Enter an alias"><Input placeholder="Name"/></Field></Sample>
        <Sample name="Warning"><Field label="Code" size="small" validationState="warning" validationMessage="Check code"><Input defaultValue="Beta"/></Field></Sample>
        <Sample name="Success"><Field label="Address" size="large" validationState="success" validationMessage="Verified"><Input defaultValue="Home"/></Field></Sample>
        <Sample name="Notes"><Field label="Comments" hint="Two lines"><Textarea placeholder="Notes"/></Field></Sample>
      </div>
      <div style={column}>
        <Sample name="Required"><Label required>Visible label</Label></Sample>
        <Sample name="Locked"><Label required disabled>Locked label</Label></Sample>
        <Sample name="Outline"><Input aria-label="Plain" placeholder="Edit"/></Sample>
        <Sample name="Filled"><Input aria-label="Filled" appearance="filled-darker" defaultValue="Beta"/></Sample>
        <Sample name="Disabled"><Input aria-label="Unavailable" disabled placeholder="Locked"/></Sample>
        <Sample name="Search"><SearchBox aria-label="Find" placeholder="Find"/></Sample>
        <Sample name="Inactive"><SearchBox aria-label="Inactive" disabled placeholder="Search"/></Sample>
        <Sample name="Memo"><Textarea aria-label="Memo" appearance="filled-darker" defaultValue="Home"/></Sample>
      </div>
      <div style={column}>
        <Sample name="Options"><Select aria-label="Local"><option value="a">Alpha</option><option value="b">Beta</option></Select></Sample>
        <Sample name="Fixed"><Select aria-label="Fixed" disabled><option value="a">Alpha</option></Select></Sample>
        <Sample name="Number"><SpinButton aria-label="Amount" defaultValue={2}/></Sample>
        <Sample name="Frozen"><SpinButton aria-label="Frozen" disabled defaultValue={4}/></Sample>
        <Sample name="List"><Dropdown aria-label="Colors" placeholder="Choose"><Option value="A">Amber</Option></Dropdown></Sample>
        <Sample name="Entry"><Combobox aria-label="Place" placeholder="Place"><Option value="B">Blue</Option></Combobox></Sample>
        <Sample name="Area"><Textarea aria-label="Area" disabled placeholder="Unavailable"/></Sample>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Form/>)
