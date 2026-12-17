import React from 'react'
import {createRoot} from 'react-dom/client'
import {MenuList,MenuItemCheckbox,MenuItemRadio,MenuItemSwitch,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.events=[]
const items=[
  [MenuItemCheckbox,'View','Grid'],
  [MenuItemCheckbox,'View','Guides'],
  [MenuItemCheckbox,'View','Locked'],
  [MenuItemRadio,'Sort','Name'],
  [MenuItemRadio,'Sort','Date'],
  [MenuItemSwitch,'Settings','Sync']
]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{padding:24,minHeight:360,boxSizing:'border-box'}}>
    <MenuList onCheckedValueChange={(_,data)=>window.events.push([data.name,data.checkedItems])}>
      {items.map(([Item,name,value])=>
        <Item key={value} name={name} value={value} disabled={value==='Locked'}
          onClick={()=>window.events.push(value)}>{value}</Item>)}
    </MenuList>
  </FluentProvider>)
