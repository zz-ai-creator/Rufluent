import React from 'react'
import {createRoot} from 'react-dom/client'
import {Menu,MenuTrigger,MenuPopover,MenuList,MenuItem,SplitButton,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.commands=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:440,boxSizing:'border-box'}}>
    <Menu>
      <MenuTrigger disableButtonEnhancement>{trigger =>
        <SplitButton primaryActionButton={{onClick:()=>window.commands.push('Run')}} menuButton={{...trigger,'aria-label':'More'}}>Run</SplitButton>}
      </MenuTrigger>
      <MenuPopover><MenuList>
        <MenuItem onClick={()=>window.commands.push('Copy')}>Copy</MenuItem>
        <MenuItem onClick={()=>window.commands.push('Save')}>Save</MenuItem>
      </MenuList></MenuPopover>
    </Menu>
    <SplitButton menuButton={{'aria-label':'Small options'}} size="small">Small</SplitButton>
    <SplitButton menuButton={{'aria-label':'Large options'}} size="large">Large</SplitButton>
    {['secondary','primary','outline','subtle','transparent'].map(appearance=>
      <SplitButton menuButton={{'aria-label':appearance+' options'}} key={appearance} appearance={appearance}>{appearance}</SplitButton>)}
    <SplitButton menuButton={{'aria-label':'Disabled options'}} disabled>Disabled</SplitButton>
    <SplitButton menuButton={{'aria-label':'Round options'}} shape="circular">Round</SplitButton>
  </FluentProvider>)
