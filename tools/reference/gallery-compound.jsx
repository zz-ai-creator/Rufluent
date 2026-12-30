import React from 'react'
import {createRoot} from 'react-dom/client'
import {CompoundButton, FluentProvider, MenuButton, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const mark = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M9 3H11V9H17V11H11V17H9V11H3V9H9Z"/>
</svg>

// Subtract the navigation rail, page padding and the card border and padding.
const width = 880 - 220 - 2 * 32 - 2 * 25
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{padding:8, backgroundColor:window.dark ? '#292929' : '#fff'}}>
    <div id="row" style={{display:'flex', gap:12, alignItems:'center', width}}>
      <CompoundButton appearance="primary" icon={mark} secondaryContent="Add one">Increment</CompoundButton>
      <CompoundButton disabledFocusable secondaryContent="Read only">Restricted</CompoundButton>
      <MenuButton aria-expanded="false">More actions</MenuButton>
    </div>
  </FluentProvider>
)
