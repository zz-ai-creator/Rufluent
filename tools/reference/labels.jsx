import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Label, webDarkTheme, webLightTheme} from '@fluentui/react-components'

createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,height:'100vh',boxSizing:'border-box'}}>
    <Label htmlFor="account">Account</Label>
    <Label size="small">Small</Label>
    <Label size="large">Large</Label>
    <Label weight="semibold">Strong</Label>
    <Label required>Required</Label>
    <Label disabled required>Disabled</Label>
    <Label size="small" weight="semibold" required>Compact</Label>
    <Label required="+">Custom</Label>
    <Label required="!" disabled>Override</Label>
    <input id="account" aria-label="Editor" style={{height:28,border:'none',background:'transparent'}}/>
  </FluentProvider>
)
