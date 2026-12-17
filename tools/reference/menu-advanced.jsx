import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Menu,MenuList,MenuItem,MenuTrigger,MenuPopover,MenuItemCheckbox,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
import {ChevronDown20Regular} from '@fluentui/react-icons'
window.log=[]
function Fixture(){
  const [values,setValues]=React.useState({View:['Grid']})
  const onCheckedValueChange=(_,d)=>{
    window.log.push([d.name,d.checkedItems])
    if(window.mode==='controlled')setValues({View:d.checkedItems})
  }
  if(window.mode!=='nested')return <MenuList
    {...(window.mode==='local'?{defaultCheckedValues:values}:{checkedValues:values})}
    onCheckedValueChange={onCheckedValueChange}>
    <MenuItemCheckbox name="View" value="Grid">Grid</MenuItemCheckbox>
    <MenuItemCheckbox name="View" value="Guides">Guides</MenuItemCheckbox>
  </MenuList>
  return <Menu>
    <MenuTrigger disableButtonEnhancement><Button>Actions</Button></MenuTrigger>
    <MenuPopover><MenuList>
      <MenuItem icon={<ChevronDown20Regular/>}>Copy</MenuItem>
      <Menu>
        <MenuTrigger disableButtonEnhancement><MenuItem>More</MenuItem></MenuTrigger>
        <MenuPopover><MenuList>
          <MenuItem onClick={()=>window.log.push('Save')}>Save</MenuItem>
          <MenuItem>Print</MenuItem>
        </MenuList></MenuPopover>
      </Menu>
    </MenuList></MenuPopover>
  </Menu>
}
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{padding:16,minHeight:360,boxSizing:'border-box'}}><Fixture/></FluentProvider>)
