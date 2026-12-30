import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, Menu, MenuTrigger, MenuPopover, MenuList, MenuItem, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}

const marker = size => <svg aria-hidden="true" width={size} height={size} viewBox="0 0 12 12">
  <path fill="currentColor" d="M2 2H6V8H10V10H2Z"/>
</svg>
const icon = <svg aria-hidden="true" width="1em" height="1em" viewBox="0 0 12 12">
  <path fill="currentColor" d="M2 2H10V10H2Z"/>
</svg>

function Trigger({label, indicator}) {
  return <Menu open={false}>
    <MenuTrigger disableButtonEnhancement><MenuItem hasSubmenu submenuIndicator={indicator}>{label}</MenuItem></MenuTrigger>
    <MenuPopover><MenuList><MenuItem>View</MenuItem></MenuList></MenuPopover>
  </Menu>
}

function Column() {
  return <div data-column="" style={{...stack,width:226}}>
    <MenuList aria-label="File actions">
      <MenuItem hasSubmenu submenuIndicator={marker(12)}>Choose</MenuItem>
      <MenuItem hasSubmenu submenuIndicator={marker('1em')}>Select a different destination folder</MenuItem>
      <MenuItem icon={icon} hasSubmenu subText="Recent locations" submenuIndicator={marker(12)}>Show</MenuItem>
      <MenuItem icon={icon} hasSubmenu subText="Keep original files" secondaryContent="F4"
        submenuIndicator={marker('1em')}>Move to a different workspace</MenuItem>
      <MenuItem submenuIndicator={marker(12)}>History</MenuItem>
      <MenuItem disabled hasSubmenu subText="Administrator only"
        submenuIndicator={marker(12)}>Change sharing permissions</MenuItem>
      <Trigger label="Groups"/>
      <Trigger label="Invite collaborators to this workspace"/>
      <Trigger label="Export" indicator={marker(12)}/>
      <MenuItem>Close</MenuItem>
    </MenuList>
  </div>
}

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,gap:16,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Column/>
      <div dir="ltr"><Column/></div>
      <div dir="rtl"><Column/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
