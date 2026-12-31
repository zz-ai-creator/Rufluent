import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, ToggleButton, Label, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const theme = {...(window.dark ? webDarkTheme : webLightTheme), fontFamilyBase: '"Inter Variable"'}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={theme} style={{height: '100vh'}}>
    <div style={{display:'flex', alignItems:'center', padding:16, gap:12}}>
      <Button appearance="primary">Create</Button>
      <ToggleButton>Pin</ToggleButton>
      <Button disabled>Delete</Button>
      <Label>Project</Label>
    </div>
  </FluentProvider>
)
