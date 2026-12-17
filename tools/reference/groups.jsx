import React from 'react'
import {createRoot} from 'react-dom/client'
import {MenuList,MenuGroup,MenuGroupHeader,MenuItem,MenuDivider,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.commands=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{padding:24,minHeight:360,boxSizing:'border-box'}}>
    <MenuList>
      <MenuGroup>
        <MenuGroupHeader>Edit</MenuGroupHeader>
        <MenuItem onClick={()=>window.commands.push('Cut')}>Cut</MenuItem>
        <MenuItem onClick={()=>window.commands.push('Copy')}>Copy</MenuItem>
      </MenuGroup>
      <MenuDivider/>
      <MenuGroup>
        <MenuGroupHeader>Share</MenuGroupHeader>
        <MenuItem onClick={()=>window.commands.push('Send')}>Send</MenuItem>
        <MenuItem disabled onClick={()=>window.commands.push('Print')}>Print</MenuItem>
      </MenuGroup>
    </MenuList>
  </FluentProvider>)
