import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Menu, MenuButton, MenuItem, MenuList, MenuPopover, MenuTrigger,
  webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Actions({dir}) {
  return <FluentProvider dir={dir}>
    <div dir={dir === 'ltr' ? 'rtl' : 'ltr'}>
      <Menu>
        <MenuTrigger disableButtonEnhancement><MenuButton>Actions</MenuButton></MenuTrigger>
        <MenuPopover>
          <MenuList aria-label="File actions">
            <MenuItem>مشاركة</MenuItem>
            <MenuItem secondaryContent="F2">שינוי שם</MenuItem>
            <MenuItem disabled>Delete</MenuItem>
          </MenuList>
        </MenuPopover>
      </Menu>
    </div>
  </FluentProvider>
}

function Row() {
  return <div style={{display:'flex', justifyContent:'space-between'}}>
    <Actions dir="ltr"/><Actions dir="rtl"/>
  </div>
}

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex', flexDirection:'column', justifyContent:'space-between',
      boxSizing:'border-box', height:'100vh', padding:'24px 96px'}}>
    <Row/><Row/>
  </FluentProvider>
)
