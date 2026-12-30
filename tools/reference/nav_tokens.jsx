import React from 'react'
import {createRoot} from 'react-dom/client'
import {AppItem,AppItemStatic,FluentProvider,Nav,NavDrawer,NavItem,SplitNavItem,
  webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={
  colorNeutralBackground4:'#d2c4f7',
  colorNeutralBackground4Hover:'#32b4a7',
  colorNeutralBackground4Pressed:'#d68440',
  colorCompoundBrandForeground1:'#bd207a',
}

function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,true)
  const theme=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...theme,...colors}:theme} style={{position:'relative',height:320}}>
    <button style={{position:'absolute',left:32,top:16,width:112,height:32}} onClick={toggle}>Theme</button>
    <div style={{position:'absolute',left:32,top:80,width:240}}>
      <Nav selectedValue="home">
        <AppItem>Calendar</AppItem>
        <AppItemStatic>Workspace</AppItemStatic>
        <NavItem value="home">Home</NavItem>
        <SplitNavItem navItem={{value:'budget'}} actionButton={{'aria-label':'Pin budget'}}>Budget</SplitNavItem>
      </Nav>
    </div>
    <div style={{position:'absolute',left:336,top:80,display:'flex',height:196}}>
      <NavDrawer type="inline" open aria-label="More" selectedValue="profile">
        <NavItem value="profile">Profile</NavItem>
        <NavItem value="settings">Settings</NavItem>
      </NavDrawer>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
