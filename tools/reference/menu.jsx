import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Menu,MenuTrigger,MenuPopover,MenuList,MenuItem,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.events=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',gap:16,padding:16,minHeight:360,alignItems:'flex-start',boxSizing:'border-box'}}>
    <Menu onOpenChange={(_,data)=>window.events.push(data.open)}>
      <MenuTrigger disableButtonEnhancement><Button>Actions</Button></MenuTrigger>
      <MenuPopover>
        <MenuList>
          {['Copy','Paste','Delete'].map(label=>
            <MenuItem key={label} disabled={label==='Paste'} onClick={()=>window.events.push(label)}>{label}</MenuItem>)}
        </MenuList>
      </MenuPopover>
    </Menu>
    <Button>After</Button>
  </FluentProvider>)
