import React from 'react'
import {createRoot} from 'react-dom/client'
import * as Fluent from '@fluentui/react-components'

const names=Object.keys(Fluent.typographyStyles).map(key=>key[0].toUpperCase()+key.slice(1))
createRoot(document.body).render(
  <Fluent.FluentProvider theme={window.dark ? Fluent.webDarkTheme : Fluent.webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:6,padding:16,boxSizing:'border-box',height:'100vh'}}>
    {names.map(name=>React.createElement(Fluent[name],{key:name,id:name},name))}
    <Fluent.Text id="Text">Text</Fluent.Text>
  </Fluent.FluentProvider>
)
