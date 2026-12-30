import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, NavDrawer, NavDrawerHeader, NavDrawerBody,
        NavDrawerFooter, NavItem, webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Samples() {
  const [rtl, setRtl]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',padding:20,boxSizing:'border-box',display:'flex',flexDirection:'column',gap:16}}>
    <div style={{display:'flex'}}><Button onClick={()=>setRtl(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <NavDrawer open type="inline" aria-label="Workspace" defaultSelectedValue="home">
        <NavDrawerHeader>Projects</NavDrawerHeader>
        <NavDrawerBody>
          <NavItem value="home">Home</NavItem>
          <NavItem value="disabled" disabled>Disabled</NavItem>
          <NavItem value="reports">Reports</NavItem>
          <NavItem value="files">Files</NavItem>
        </NavDrawerBody>
        <NavDrawerFooter><NavItem value="profile">Profile</NavItem></NavDrawerFooter>
      </NavDrawer>
      <NavDrawer open type="inline" size="small" position="end" aria-label="Team" defaultSelectedValue="people">
        <NavDrawerHeader>Members</NavDrawerHeader>
        <NavDrawerBody>
          <NavItem value="inbox">Inbox</NavItem>
          <NavItem value="people">People</NavItem>
          <NavItem value="tasks">Tasks</NavItem>
        </NavDrawerBody>
        <NavDrawerFooter><NavItem value="settings">Settings</NavItem></NavDrawerFooter>
      </NavDrawer>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
