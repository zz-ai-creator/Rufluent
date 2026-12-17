import React from 'react'
import { createRoot } from 'react-dom/client'
import {
  Button, Input, FluentProvider, webLightTheme, webDarkTheme,
  teamsLightTheme, teamsDarkTheme, teamsLightV21Theme, teamsDarkV21Theme,
  teamsHighContrastTheme
} from '@fluentui/react-components'

const scopes = [
  ['Web', webLightTheme, webDarkTheme],
  ['Teams', teamsLightTheme, teamsDarkTheme],
  ['Teams v2.1', teamsLightV21Theme, teamsDarkV21Theme],
  ['High contrast', teamsHighContrastTheme, teamsHighContrastTheme]
]
createRoot(document.querySelector('main')).render(scopes.map(([label,light,dark]) =>
  <FluentProvider key={label} theme={window.dark ? dark : light}
    style={{display:'flex',flexDirection:'column',alignItems:'start',height:112,
      boxSizing:'border-box',padding:16,gap:16}}>
    <Button appearance="primary">{label}</Button>
    <Input aria-label={label+' name'} defaultValue="Alex" style={{width:'100%'}}/>
  </FluentProvider>
))
