import React from 'react'
import {createRoot} from 'react-dom/client'
import {Divider, FluentProvider, Nav, NavDivider, NavItem, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const rail = {display:'flex', flexDirection:'column', boxSizing:'border-box', width:188,
  padding:'14px 6px 9px', overflow:'auto'}
createRoot(document.querySelector('#app')).render(
  <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div style={{display:'flex', boxSizing:'border-box', height:'100vh', padding:8, gap:8}}>
      {[true,false].map(fixed =>
        <nav key={String(fixed)} aria-label={fixed ? 'Navigation separator' : 'Flexible separator'} style={rail}>
          <Nav style={{flex:1, flexShrink:0, gap:3}}>
            <NavItem value={fixed ? 'home':'files'}>{fixed ? 'Home':'Files'}</NavItem>
            <div style={{flex:1}}/>
            <span className="status" style={{padding:'12px 14px'}}>{fixed ? 'Local':'Online'}</span>
            {fixed ? <NavDivider/> : <Divider appearance="strong"/>}
            <NavItem value={fixed ? 'settings':'profile'}>{fixed ? 'Settings':'Profile'}</NavItem>
          </Nav>
        </nav>)}
    </div>
  </FluentProvider>)
