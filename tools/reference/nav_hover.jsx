import React from 'react'
import {createRoot} from 'react-dom/client'
import {AppItem, NavItem, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'
import {NavProvider, useNavContext_unstable} from '@fluentui/react-nav'

const column = {display:'flex',flexDirection:'column'}

function Rows({density, children}) {
  const context = useNavContext_unstable()
  return <NavProvider value={{...context,density,selectedValue:'home'}}>
    <div style={{...column,background:window.dark?'#0a0a0a':'#f0f0f0'}}>{children}</div>
  </NavProvider>
}

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...column,height:'100vh',padding:20,gap:12,boxSizing:'border-box'}}>
    <Rows density="medium">
      <AppItem>Calendar</AppItem>
      <NavItem value="home">Home</NavItem>
    </Rows>
    <FluentProvider dir="rtl">
      <Rows density="small">
        <AppItem href="#apps">Apps</AppItem>
        <NavItem href="#settings" value="settings">Settings</NavItem>
      </Rows>
    </FluentProvider>
  </FluentProvider>
)
