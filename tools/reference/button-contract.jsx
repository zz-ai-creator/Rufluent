import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'
import {ChevronDownRegular} from '@fluentui/react-icons'

window.activations=[]
const record=e=>window.activations.push(e.currentTarget.getAttribute('aria-label')||e.currentTarget.textContent)
const icon=<ChevronDownRegular/>
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{minHeight:'100vh',boxSizing:'border-box',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:8,padding:16}}>
    <Button onClick={record}>Save</Button>
    <Button onClick={record} disabled>Locked</Button>
    <Button onClick={record} disabledFocusable>Pending</Button>
    <Button onClick={record} disabled disabledFocusable>Waiting</Button>
    <Button onClick={record} size="small" icon={icon} aria-label="Small"/>
    <Button onClick={record} icon={icon} aria-label="Medium"/>
    <Button onClick={record} size="large" icon={icon} aria-label="Large"/>
    <Button onClick={record} size="small" icon={icon}>Before</Button>
    <Button onClick={record} size="large" icon={icon} iconPosition="after">After</Button>
    <Button onClick={record} size="small">Small text</Button>
    <Button onClick={record} size="large">Large text</Button>
  </FluentProvider>)
