import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {FluentProvider,ProgressBar,webDarkTheme,webLightTheme} from '@fluentui/react-components'
const root=createRoot(document.body)
window.renderGoal=value=>flushSync(()=>root.render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{padding:4}}>
    <ProgressBar aria-label="Line goal" max={4} value={value} thickness="large"/>
  </FluentProvider>))
window.renderGoal(1)
