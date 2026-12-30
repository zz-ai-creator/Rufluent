import React from 'react'
import {createRoot} from 'react-dom/client'
import {SplitNavItem,Hamburger,AppItem,AppItemStatic,NavDrawer,NavDrawerBody,NavDrawerHeader,NavDrawerFooter,Button,Nav,NavCategory,NavCategoryItem,NavSubItem,NavSubItemGroup,NavItem,NavDivider,NavSectionHeader,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Sample(){
  const [history,record]=React.useState('')
  const selection=window.controlled?{selectedValue:'H'}:{defaultSelectedValue:'H'}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:20,boxSizing:'border-box'}}>
    <Button>Before</Button>
    {window.drawer?<div style={{height:240,flexShrink:0}}>
      <NavDrawer type="inline" open aria-label="Workspace" tabbable={window.tabbable}
          defaultSelectedValue="H" onNavItemSelect={(_,data)=>record(v=>v+data.value)}>
        <NavDrawerHeader>Projects</NavDrawerHeader>
        <NavDrawerBody>
          <NavItem value="H">Home</NavItem>
          <NavItem value="D" disabled>Disabled</NavItem>
          <NavItem value="R">Reports</NavItem>
          <NavItem value="S">Settings</NavItem>
        </NavDrawerBody>
        <NavDrawerFooter><NavItem value="P">Profile</NavItem></NavDrawerFooter>
      </NavDrawer>
    </div>:<nav aria-label="Workspace" style={{width:240}}>
      {window.split?<Nav defaultSelectedValue="H" onNavItemSelect={(_,data)=>record(v=>v+data.value)}>
        <NavItem value="H">Home</NavItem>
        <SplitNavItem navItem={{value:"B"}} actionButton={{"aria-label":"Pin budget",onClick:()=>record(v=>v+"P")}}>Budget</SplitNavItem>
        <NavItem value="S">Settings</NavItem>
      </Nav>:window.apps?<Nav>
        <Hamburger aria-label="Main menu" onClick={()=>record(v=>v+'M')}/>
        <AppItemStatic>Workspace tools</AppItemStatic>
        <AppItem onClick={()=>record(v=>v+'C')}>Calendar</AppItem>
        <AppItem href="#notes" onClick={()=>record(v=>v+'N')}>Notes</AppItem>
      </Nav>:window.categories?<Nav multiple={window.multiple} {...(window.locked?{openCategories:["F"],selectedCategoryValue:"T",selectedValue:"A"}:{defaultSelectedValue:"H"})}
          onNavCategoryItemToggle={(_,data)=>record(v=>v+data.categoryValue)}
          onNavItemSelect={(_,data)=>record(v=>v+data.value)}>
        <NavItem value="H">Home</NavItem>
        <NavCategory value="F">
          <NavCategoryItem>Files</NavCategoryItem>
          <NavSubItemGroup>
            <NavSubItem value="D">Drafts</NavSubItem>
            <NavSubItem value="P">Published</NavSubItem>
          </NavSubItemGroup>
        </NavCategory>
        <NavCategory value="T">
          <NavCategoryItem>Teams</NavCategoryItem>
          <NavSubItemGroup>
            <NavSubItem value="A">All teams</NavSubItem>
          </NavSubItemGroup>
        </NavCategory>
      </Nav>:<Nav density={window.density} {...selection} onNavItemSelect={(_,data)=>record(v=>v+data.value)}>
        <NavSectionHeader>Projects</NavSectionHeader>
        <NavItem value="H">Home</NavItem>
        <NavItem value="D" disabled>Disabled</NavItem>
        <NavItem value="R" href="#reports">Reports</NavItem>
        <NavDivider/>
        <NavItem value="S">Settings</NavItem>
      </Nav>}
    </nav>}
    <Button>After</Button>
    <span id="history">Requests {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
