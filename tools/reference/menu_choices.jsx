import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Menu,MenuTrigger,MenuButton,MenuPopover,MenuList,MenuItemCheckbox,MenuItemSwitch,
  MenuItemRadio,MenuItemLink,MenuDivider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

window.events=[]
const symbol=<svg width="20" height="20" viewBox="0 0 20 20"><path fill="currentColor" d="M3 8H8V3H12V8H17V12H12V17H8V12H3Z"/></svg>
const extra=(name)=>window.details?{'aria-label':name,icon:symbol,subText:'View setting',secondaryContent:name[0]}:{}
function Sample(){
  const dismiss=window.persistChoices?{persistOnClick:false}:{}
  const Choice=window.switches?MenuItemSwitch:MenuItemCheckbox
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{display:'flex',padding:32,height:'100vh',boxSizing:'border-box',alignItems:'flex-start'}}>
    <Menu persistOnItemClick={window.persistChoices} defaultCheckedValues={{layout:['grid'],extras:['tags']}}
        onCheckedValueChange={(_,d)=>window.events.push(d.name+'='+d.checkedItems.join(',')+';')}>
      <MenuTrigger disableButtonEnhancement><MenuButton>View</MenuButton></MenuTrigger>
      <MenuPopover>
        <MenuList aria-label="View options" hasCheckmarks hasIcons={window.details}>
          <Choice {...dismiss} name="extras" value="tags" {...extra("Tags")}>Tags</Choice>
          {window.persistChoices?<MenuItemSwitch name="extras" value="icons" persistOnClick={false}>Icons</MenuItemSwitch>
            :<Choice name="extras" value="icons">Icons</Choice>}
          {window.persistChoices?<MenuItemLink href="#help" onClick={event=>{event.preventDefault();window.events.push('H')}}>Help</MenuItemLink>
            :<Choice name="extras" value="notes" disabled>Notes</Choice>}
          {window.persistChoices&&<MenuItemLink href="#done" persistOnClick={false} onClick={event=>{event.preventDefault();window.events.push('D')}}>Done</MenuItemLink>}
          <MenuDivider/>
          <MenuItemRadio {...dismiss} name="layout" value="grid">Grid</MenuItemRadio>
          <MenuItemRadio name="layout" value="list" {...extra("List")}>List</MenuItemRadio>
        </MenuList>
      </MenuPopover>
    </Menu>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
