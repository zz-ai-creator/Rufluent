import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Menu, MenuButton, MenuGroup, MenuGroupHeader, MenuItem, MenuList, MenuPopover, MenuTrigger,
  webDarkTheme, webLightTheme} from '@fluentui/react-components'

const tile = <svg aria-hidden="true" width="1em" height="1em" viewBox="0 0 20 20">
  <path fill="currentColor" d="M4 4H16V16H4Z"/>
</svg>
const marker = <svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12">
  <path fill="currentColor" d="M2 2H6V8H10V10H2Z"/>
</svg>

function Sample() {
  const ChildGroup = window.childGroup ? MenuGroup : React.Fragment
  const [mode, change] = React.useState(0)
  const provider = mode === 1 || mode === 2 ? 'rtl' : 'ltr'
  const local = mode === 1 || mode === 3 ? 'rtl' : 'ltr'
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex', flexDirection:'column', alignItems:'center', gap:16,
      padding:24, height:'100vh', boxSizing:'border-box'}}>
    <Button onClick={()=>change((mode+1)%4)}>Next</Button>
    <FluentProvider dir={provider}>
      <div dir={local}>
        <Menu>
          <MenuTrigger disableButtonEnhancement>
            <MenuButton {...(window.triggerDetails ? {icon:tile, menuIcon:marker} : {})}>Actions</MenuButton>
          </MenuTrigger>
          <MenuPopover>
            <MenuList aria-label="Commands">
              <Menu>
                <MenuTrigger disableButtonEnhancement>
                  {window.triggerDetails
                    ? <MenuItem icon={tile} checkmark={marker} subText="דוח שנתי (PDF 12)" secondaryContent="F2">
                        إعادة تسمية ملف المشروع في مساحة العمل المشتركة (2026)
                      </MenuItem>
                    : <MenuItem>Share</MenuItem>}
                </MenuTrigger>
                <MenuPopover>
                  <MenuList aria-label="Share options">
                    <ChildGroup>
                      {window.childHeading && <MenuGroupHeader>إعدادات المشاركة لجميع أعضاء المشروع وفريق الدعم (2026)</MenuGroupHeader>}
                      <MenuItem>Mail</MenuItem>
                      {window.childWrap
                        ? <MenuItem subText="דוח שנתי (PDF 12)" secondaryContent="F4">
                            إرسال نسخة من ملف المشروع إلى فريق العمل المشترك (2026)
                          </MenuItem>
                        : <MenuItem>{window.wrappedMenu ? 'קישור' : 'Link'}</MenuItem>}
                    </ChildGroup>
                  </MenuList>
                </MenuPopover>
              </Menu>
              <MenuItem secondaryContent={window.triggerDetails || window.childWrap ? undefined : 'F2'} subText={window.wrappedMenu ? 'דוח שנתי (PDF 12)' : undefined}>
                {window.wrappedMenu ? 'إعادة تسمية ملف المشروع في مساحة العمل المشتركة (2026)' : 'Rename'}
              </MenuItem>
              <MenuItem disabled>{window.wrappedMenu ? 'מחיקה' : 'Delete'}</MenuItem>
            </MenuList>
          </MenuPopover>
        </Menu>
      </div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
