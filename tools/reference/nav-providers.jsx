import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,NavItem,NavCategoryItem,NavSubItem,NavSubItemGroup} from '@fluentui/react-components'
import {NavProvider,NavCategoryProvider,NavCategoryItemProvider,useNavCategoryItemContext_unstable,useNavContext_unstable} from '@fluentui/react-nav'

function Status(){
  const {open}=useNavCategoryItemContext_unstable()
  return <span>{open?'Files expanded':'Files collapsed'}</span>
}
function Page(){
  const [open,toggle]=React.useReducer(v=>!v,false)
  const context=useNavContext_unstable()
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button onClick={toggle}>Change view</Button>
      <div id="links" style={{display:'flex',flexDirection:'column',width:240}}>
        <NavProvider value={{...context,density:open?'small':'medium',selectedValue:open?'notes':'none',selectedCategoryValue:'files'}}>
          <NavItem value="home">Home</NavItem>
          <NavCategoryProvider value={{value:'files',open}}>
            <NavCategoryItem>Files</NavCategoryItem>
            <NavSubItemGroup><NavSubItem value="notes">Notes</NavSubItem><NavSubItem value="draft">Drafts</NavSubItem></NavSubItemGroup>
          </NavCategoryProvider>
          <NavItem value="settings">Settings</NavItem>
        </NavProvider>
      </div>
      <NavCategoryItemProvider value={{open}}><Status/></NavCategoryItemProvider>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
