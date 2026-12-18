import React from 'react'
import {createRoot} from 'react-dom/client'
import {Field,Input,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
function LiveValidation() {
  const [value,setValue]=React.useState('')
  return <Field label="Alias" required hint="Short name"
    validationState={value?'success':'error'}
    validationMessage={value?'Alias accepted':'Enter an alias'}>
    <Input value={value} onChange={(_,data)=>setValue(data.value)}/>
  </Field>
}

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,minHeight:480,boxSizing:'border-box'}}>
    {window.liveValidation ? <LiveValidation/> : <>
    <Field orientation={window.orientationMode} label="Name" hint="Public name" required><Input/></Field>
    <Field orientation={window.orientationMode} label="Account" validationMessage="Already taken" hint="Use letters"><Input/></Field>
    <Field orientation={window.orientationMode} label="Alias" validationState="warning" validationMessage="Check spelling"><Input/></Field>
    <Field orientation={window.orientationMode} label="Domain" validationState="success" validationMessage="Available"><Input/></Field>
    <Field orientation={window.orientationMode} label="Note" validationState="none" validationMessage="Optional"><Input/></Field>
    </>}
  </FluentProvider>)
