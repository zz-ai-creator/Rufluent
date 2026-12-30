import React from 'react'
import {createRoot} from 'react-dom/client'
import {
 Button, FluentProvider, webDarkTheme, webLightTheme, AppItem, AppItemStatic,
 NavItem, NavCategoryItem, NavSectionHeader, NavSubItem, NavSubItemGroup,
} from '@fluentui/react-components'
import {NavProvider, NavCategoryProvider, useNavContext_unstable} from '@fluentui/react-nav'

const stack={display:'flex',flexDirection:'column'}
function Column(){
  const context=useNavContext_unstable()
  const tile=<span style={{width:14,height:14,background:'#4984C7',display:'block'}}/>
  return <div style={{...stack,gap:12,width:300}}>
    {['medium','small'].map(density=><NavProvider key={density} value={{...context,density,selectedValue:density==='medium'?'home':'notes',selectedCategoryValue:'files'}}>
      <div data-group={density} style={{...stack,background:window.dark?'#0a0a0a':'#f0f0f0'}}>
        <AppItemStatic>Workspace</AppItemStatic>
        <AppItem>Calendar</AppItem>
        <AppItem icon={tile} href="#apps">Apps</AppItem>
        <NavSectionHeader>Projects</NavSectionHeader>
        <NavItem value="home">Home</NavItem>
        <NavItem icon={tile} value="favorites">Favorites</NavItem>
        <NavCategoryProvider value={{value:'files',open:true}}>
          <NavCategoryItem>Files</NavCategoryItem>
          <NavSubItemGroup><NavSubItem value="notes">Notes</NavSubItem><NavSubItem value="drafts">Drafts</NavSubItem></NavSubItemGroup>
        </NavCategoryProvider>
        <NavItem href="#settings" value="settings">Settings</NavItem>
      </div>
    </NavProvider>)}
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
