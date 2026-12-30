import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  Button, FluentProvider, MenuButton, MenuList, MenuItem, MenuItemLink,
  MenuSplitGroup, MenuItemCheckbox, MenuItemRadio, MenuItemSwitch, webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column'}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
  <path fill="currentColor" d="M4 4H16V16H4Z"/>
</svg>

function Column() {
  return <div data-column="" style={{...stack, gap:16, width:300}}>
    <div style={{...stack, gap:8, alignItems:'flex-start'}}>
      <MenuButton>Actions</MenuButton>
      <MenuButton size="small" icon={icon} appearance="primary">Save</MenuButton>
      <MenuButton icon={icon}>Preview</MenuButton>
      <MenuButton size="large" icon={icon}>Downloads</MenuButton>
      <MenuButton icon={icon} aria-label="Tools"/>
      <MenuButton aria-label="More"/>
      <MenuButton menuIcon={icon} appearance="subtle">Custom</MenuButton>
    </div>
    <MenuList aria-label="Commands" defaultCheckedValues={{extras:['tags'], layout:['grid'], sync:['files']}}>
      <MenuItem>Open</MenuItem>
      <MenuItem icon={icon} subText="To clipboard" secondaryContent="Ctrl+C">Copy</MenuItem>
      <MenuItemLink href="#help" secondaryContent="F1">Help</MenuItemLink>
      <MenuItem disabled secondaryContent="Del">Delete</MenuItem>
      <MenuItem hasSubmenu>Share</MenuItem>
      <MenuItem hasSubmenu submenuIndicator={icon}>Send</MenuItem>
      <MenuItemCheckbox name="extras" value="tags">Tags</MenuItemCheckbox>
      <MenuItemCheckbox name="extras" value="links">Links</MenuItemCheckbox>
      <MenuItemRadio name="layout" value="grid">Grid</MenuItemRadio>
      <MenuItemSwitch name="sync" value="files" subText="Keep in sync">Files</MenuItemSwitch>
      <MenuItemSwitch name="sync" value="photos">Photos</MenuItemSwitch>
      <MenuSplitGroup aria-label="Edit actions">
        <MenuItem>Edit</MenuItem>
        <MenuItem>Rename</MenuItem>
      </MenuSplitGroup>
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
