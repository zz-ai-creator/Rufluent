import React from 'react'
import {createRoot} from 'react-dom/client'
import {Field,Input,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,minHeight:480,boxSizing:'border-box'}}>
    <Field orientation={window.orientationMode} label="Name" hint="Public name" required><Input/></Field>
    <Field orientation={window.orientationMode} label="Account" validationMessage="Already taken" hint="Use letters"><Input/></Field>
    <Field orientation={window.orientationMode} label="Alias" validationState="warning" validationMessage="Check spelling"><Input/></Field>
    <Field orientation={window.orientationMode} label="Domain" validationState="success" validationMessage="Available"><Input/></Field>
    <Field orientation={window.orientationMode} label="Note" validationState="none" validationMessage="Optional"><Input/></Field>
  </FluentProvider>)
