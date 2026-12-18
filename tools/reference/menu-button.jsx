import React from 'react'
import {createRoot} from 'react-dom/client'
import {Menu,MenuTrigger,MenuPopover,MenuList,MenuItem,MenuButton,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.commands=[]
const icon=<span style={{display:'block',width:20,height:20,background:'currentColor'}}/>
const mark=<span style={{display:'block',width:12,height:12,background:'currentColor'}}/>
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:8,padding:16,minHeight:window.slotCases?280:440,boxSizing:'border-box'}}>
    {window.slotCases ? <>
      <MenuButton>Inferred</MenuButton>
      <MenuButton aria-label="Actions">SlotCaption</MenuButton>
      <MenuButton aria-label="With icon" icon={icon}>With icon</MenuButton>
      <MenuButton aria-label="Only icon" icon={icon}/>
      <MenuButton aria-label="Custom arrow" menuIcon={mark}>Custom arrow</MenuButton>
      <MenuButton aria-label="Only arrow" menuIcon={mark}/>
    </> : <>
    <Menu>
      <MenuTrigger disableButtonEnhancement><MenuButton>Actions</MenuButton></MenuTrigger>
      <MenuPopover><MenuList>
        <MenuItem onClick={()=>window.commands.push('Copy')}>Copy</MenuItem>
        <MenuItem onClick={()=>window.commands.push('Save')}>Save</MenuItem>
      </MenuList></MenuPopover>
    </Menu>
    <MenuButton size="small">Small</MenuButton>
    <MenuButton size="large">Large</MenuButton>
    {['secondary','primary','outline','subtle','transparent'].map(appearance=>
      <MenuButton key={appearance} appearance={appearance} aria-expanded={true}>{appearance}</MenuButton>)}
    <MenuButton disabled>Disabled</MenuButton>
    <MenuButton menuIcon={<span style={{display:'block',width:12,height:12,background:'currentColor'}}/>}>Custom</MenuButton>
    </>}
  </FluentProvider>)
