import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{boxSizing:'border-box',height:400,display:'flex',flexDirection:'column',alignItems:'start',gap:16,padding:16}}>
    {['primary','secondary','outline','subtle','transparent'].map(appearance=>
      <Button key={appearance} appearance={appearance}>Save</Button>)}
    <Button shape="square">Save</Button>
    <Button shape="circular">Save</Button>
    <Button appearance="primary" disabled>Save</Button>
  </FluentProvider>)
