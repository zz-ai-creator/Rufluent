import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Textarea, webDarkTheme, webLightTheme} from '@fluentui/react-components'

window.edits=[]
function Example() {
  const [value,setValue]=React.useState('')
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:8,padding:16,minHeight:672,boxSizing:'border-box'}}>
    <Textarea aria-label="Notes" placeholder="Enter notes" value={value}
      onChange={(_,data)=>{window.edits.push(data.value);setValue(data.value)}}/>
    <Textarea aria-label="Small" size="small" defaultValue="Small"/>
    <Textarea aria-label="Large" size="large" defaultValue={'First line\nSecond line'}/>
    <Textarea aria-label="Read only" readOnly defaultValue="Fixed"/>
    <Textarea aria-label="Disabled" disabled placeholder="Disabled"/>
    <Textarea aria-label="Invalid" aria-invalid="true" required defaultValue="Review"/>
    <Textarea aria-label="Dark fill" appearance="filled-darker" resize="vertical" defaultValue="Vertical"/>
    <Textarea aria-label="Light fill" appearance="filled-lighter" resize="horizontal" defaultValue="Horizontal"/>
    <Textarea aria-label="Underline" appearance="underline" resize="both" defaultValue="Both"/>
    <Textarea aria-label="Rejected" value="Locked" onChange={(_,data)=>window.edits.push(data.value)}/>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Example/>)
