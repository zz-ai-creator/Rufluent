import React from 'react'
import {createRoot} from 'react-dom/client'
import {AvatarGroup,AvatarGroupItem,AvatarGroupPopover,FluentProvider,webLightTheme,webDarkTheme,
  Menu,MenuButton,MenuTrigger,MenuPopover,Popover,PopoverTrigger,PopoverSurface,Tooltip,
  Button,Dialog,DialogSurface,OverlayDrawer} from '@fluentui/react-components'

const theme=window.dark?webDarkTheme:webLightTheme
const custom={...theme,fontFamilyBase:'Arial',
  fontSizeBase100:'11px',lineHeightBase100:'16px',
  fontSizeBase200:'14px',lineHeightBase200:'18px',
  fontSizeBase300:'16px',lineHeightBase300:'24px',
  fontSizeBase400:'18px',lineHeightBase400:'26px',
  fontSizeBase500:'22px',lineHeightBase500:'30px',
  fontSizeBase600:'26px',lineHeightBase600:'34px'}
const row={display:'flex',alignItems:'center',gap:16}
function TypeRow({palette}){
  const [dialog,showDialog]=React.useState(false)
  const [drawer,showDrawer]=React.useState(false)
  return <FluentProvider theme={palette} style={{display:'flex',flexDirection:'column',gap:24,height:208}}>
    <div style={row}>
      {[24,28,32,48,72,120].map((size,i)=>
        <AvatarGroup key={size} size={size} aria-label={'Readers '+size}>
          <AvatarGroupPopover count={i+2}><AvatarGroupItem name="Alex"/></AvatarGroupPopover>
        </AvatarGroup>)}
    </div>
    <div style={row}>
      <Menu>
        <MenuTrigger disableButtonEnhancement><MenuButton>Menu</MenuButton></MenuTrigger>
        <MenuPopover><div>File actions</div></MenuPopover>
      </Menu>
      <Popover positioning="below-start">
        <PopoverTrigger disableButtonEnhancement><Button>Status</Button></PopoverTrigger>
        <PopoverSurface aria-label="Status"><div>File details</div></PopoverSurface>
      </Popover>
      <Tooltip content="Save a copy" relationship="description"><Button>Save</Button></Tooltip>
      <Button onClick={()=>showDialog(true)}>Dialog</Button>
      <Button onClick={()=>showDrawer(true)}>Drawer</Button>
    </div>
    <Dialog open={dialog}><DialogSurface aria-label="Report"><div>Report ready</div></DialogSurface></Dialog>
    <OverlayDrawer open={drawer} aria-label="Files"><div>Project files</div></OverlayDrawer>
  </FluentProvider>
}
createRoot(document.querySelector('#app')).render(
  <FluentProvider theme={theme} style={{height:520,padding:32,gap:40,boxSizing:'border-box',display:'flex',flexDirection:'column'}}>
    <TypeRow palette={theme}/><TypeRow palette={custom}/>
  </FluentProvider>)
