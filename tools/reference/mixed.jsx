import React from 'react'
import {createRoot} from 'react-dom/client'
import {Field,Checkbox,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
window.changes=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,minHeight:360,boxSizing:'border-box'}}>
    <Field label="Permissions" hint="Select all" required validationMessage="Check permissions">
      <Checkbox label="Access" defaultChecked={window.mixed?"mixed":false} onChange={(_,d)=>window.changes.push(d.checked)}/>
    </Field>
    <Checkbox label="Locked" defaultChecked={window.mixed?"mixed":true} disabled/>
    <Checkbox label="Large" defaultChecked={window.mixed?"mixed":true} size="large"/>
    <Checkbox label="Round" defaultChecked={window.mixed?"mixed":true} shape="circular" labelPosition="before"/>
  </FluentProvider>)
