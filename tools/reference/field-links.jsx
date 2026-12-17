import React from 'react'
import {createRoot} from 'react-dom/client'
import {Checkbox,Field,FluentProvider,webLightTheme} from '@fluentui/react-components'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={webLightTheme}>
    <Field label="Permissions" required hint="Local only" validationMessage="Select access">
      <Checkbox label="Access" aria-describedby="extra"/>
    </Field>
    <Field label="Options" hint="Optional">
      <Checkbox label="Notify"/>
    </Field>
    <span id="extra">Details</span>
  </FluentProvider>)
