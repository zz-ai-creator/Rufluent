import React from 'react'
import {createRoot} from 'react-dom/client'
import * as Fluent from '@fluentui/react-components'
import catalog from '../../catalog/themes.json'

const names=Object.keys(catalog.typography).map(k=>k[0].toUpperCase()+k.slice(1))
createRoot(document.querySelector('main')).render(
  <Fluent.FluentProvider theme={window.scheme==='dark'?Fluent.webDarkTheme:Fluent.webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:6,padding:16,minHeight:640,boxSizing:'border-box'}}>
    {names.map(name=>React.createElement(Fluent[name],{key:name},name))}
  </Fluent.FluentProvider>)
