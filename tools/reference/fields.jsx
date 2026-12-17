import React from 'react'
import {createRoot} from 'react-dom/client'
import {Input, Select, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'
const theme = window.dark ? webDarkTheme : webLightTheme
const appearances = ['outline','underline','filled-darker','filled-lighter']
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={theme} style={{height:400,boxSizing:'border-box',background:theme.colorNeutralBackground2,
      display:'flex',flexDirection:'column',padding:16,gap:16}}>
    {appearances.map(appearance=>
      <React.Fragment key={appearance}>
        <Input aria-label={appearance+' input'} appearance={appearance} defaultValue="Alex"/>
        <Select aria-label={appearance+' select'} appearance={appearance}>
          <option>Auto</option><option>Manual</option>
        </Select>
      </React.Fragment>)}
  </FluentProvider>)
