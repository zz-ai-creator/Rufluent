import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Input, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.edits=[]
function Example() {
  const [value,setValue]=React.useState('')
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:8,padding:16,minHeight:560,boxSizing:'border-box'}}>
    <Input aria-label="Name" placeholder="Enter name" value={value}
      onChange={(_,data)=>{window.edits.push(data.value);setValue(data.value)}}/>
    <Input aria-label="Small" size="small" defaultValue="Small"/>
    <Input aria-label="Large" size="large" defaultValue="Large"/>
    <Input aria-label="Read only" readOnly defaultValue="Fixed"/>
    <Input aria-label="Disabled" disabled placeholder="Disabled"/>
    <Input aria-label="Invalid" aria-invalid="true" required defaultValue="Review"/>
    <Input aria-label="Dark fill" appearance="filled-darker" defaultValue="Darker"/>
    <Input aria-label="Light fill" appearance="filled-lighter" defaultValue="Lighter"/>
    <Input aria-label="Underline" appearance="underline" defaultValue="Underline"/>
    <Input aria-label="Price" contentBefore="$" contentAfter="USD" defaultValue="42"/>
    <Input aria-label="Search" size="small" contentBefore="Find" placeholder="Query"/>
    <Input aria-label="Weight" size="large" contentAfter="kg" defaultValue="75"/>
    <Input aria-label="Rejected" value="Locked" onChange={(_,data)=>window.edits.push(data.value)}/>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Example/>)
