import React from 'react'
import {createRoot} from 'react-dom/client'
import {Field,ProgressBar,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Fields(){
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <Field label="Upload" validationMessage="Interrupted" hint="Retry">
      <ProgressBar value={0.5} aria-describedby="detail"/>
    </Field>
    <Field label="Storage" validationState="warning" validationMessage="Almost full">
      <ProgressBar value={0.75}/>
    </Field>
    <Field label="Download" validationState="success" validationMessage="Done">
      <ProgressBar value={1}/>
    </Field>
    <Field label="Override" validationState="warning">
      <ProgressBar value={0.25} color="brand"/>
    </Field>
    <Field label="Connecting" hint="Waiting">
      <ProgressBar/>
    </Field>
    <span id="detail">Network</span>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Fields/>)
