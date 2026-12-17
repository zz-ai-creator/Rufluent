import React from 'react'
import {createRoot} from 'react-dom/client'
import {Label,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:240,boxSizing:'border-box'}}>
    <Label size="small">Small</Label>
    <Label>Medium</Label>
    <Label size="large">Large</Label>
    <Label weight="semibold">Semibold</Label>
    <Label required>Required</Label>
    <Label disabled required={{children:"+"}}>Disabled</Label>
    <Label required={{children:'!'}}>Custom</Label>
  </FluentProvider>)
