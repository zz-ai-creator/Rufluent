import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, SplitNavItem, webDarkTheme, webLightTheme} from '@fluentui/react-components'
import {NavCategoryProvider, NavProvider, useNavContext_unstable} from '@fluentui/react-nav'

function Row({dir,density,category,children}) {
  const context = useNavContext_unstable()
  return <FluentProvider dir={dir}>
    <NavProvider value={{...context,density,selectedValue:'Budget'}}>
      {category ? <NavCategoryProvider value={{value:'files',open:true}}>{children}</NavCategoryProvider> : children}
    </NavProvider>
  </FluentProvider>
}

createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',boxSizing:'border-box',padding:20,display:'flex',flexDirection:'column',gap:12}}>
    <Row dir="ltr" density="medium">
      <SplitNavItem navItem={{value:'Budget'}} actionButton={{'aria-label':'Pin budget'}}>Budget</SplitNavItem>
    </Row>
    <Row dir="rtl" density="medium" category>
      <SplitNavItem navItem={{value:'Drafts',href:'#drafts'}}
        toggleButton={{'aria-label':'Pin drafts'}}>Drafts</SplitNavItem>
    </Row>
    <Row dir="ltr" density="small" category>
      <SplitNavItem navItem={{value:'Reports'}} actionButton={{'aria-label':'Open reports'}}
        toggleButton={{'aria-label':'Pin reports',defaultChecked:true}}>Reports</SplitNavItem>
    </Row>
    <Row dir="rtl" density="small">
      <SplitNavItem navItem={{value:'Calendar'}} actionButton={{'aria-label':'Open calendar'}}
        toggleButton={{'aria-label':'Pin calendar'}}>Calendar</SplitNavItem>
    </Row>
  </FluentProvider>
)
