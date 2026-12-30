import React from 'react'
import {createRoot} from 'react-dom/client'
import {AvatarGroup, AvatarGroupItem, AvatarGroupPopover, Card, Dialog, DialogSurface, FluentProvider,
  InlineDrawer, Menu, MenuItem, MenuList, MenuPopover, MenuTrigger, OverlayDrawer, Popover, PopoverSurface,
  PopoverTrigger, Tooltip, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const palette = {
  colorNeutralForeground1: '#482469',
  colorNeutralBackground1: '#f2eaf7',
  colorNeutralBackground2: '#bcdbe9',
  colorNeutralBackground3: '#7336ad',
  colorNeutralBackgroundStatic: '#163e3e',
  colorNeutralForegroundStaticInverted: '#a1fec6',
  colorBrandBackground: '#90206e',
  colorNeutralForegroundOnBrand: '#ffdc80',
  colorNeutralStroke1: '#8d2819',
  colorNeutralForegroundDisabled: '#367159',
  colorNeutralBackgroundDisabled: '#dfebbc',
  colorNeutralStrokeDisabled: '#138090',
  colorBackgroundOverlay: '#345a76',
}

function Panel({scene}) {
  if (scene==='drawer') return <OverlayDrawer open><button>Overlay</button></OverlayDrawer>
  if (scene==='dialog') return <Dialog open><DialogSurface><button>Dialog</button></DialogSurface></Dialog>
  if (scene==='hint' || scene==='inverse') return <Tooltip visible content="MMMMM" relationship="description"
    appearance={scene==='hint'?'normal':'inverted'}><button>Hint</button></Tooltip>
  if (scene==='Menu') return <Menu open><MenuTrigger><button>File</button></MenuTrigger>
    <MenuPopover><MenuList><MenuItem>Menu</MenuItem></MenuList></MenuPopover></Menu>
  if (['Default','Brand','Inverted'].includes(scene)) return <Popover open
    appearance={scene==='Default'?undefined:scene.toLowerCase()}>
    <PopoverTrigger><button>Show</button></PopoverTrigger>
    <PopoverSurface>{scene}</PopoverSurface>
  </Popover>
  return <>
    <Card>Card</Card>
    <Card appearance="filled-alternative">Alternative</Card>
    <Card disabled defaultSelected={false}>Disabled</Card>
    <Card appearance="outline">Outline</Card>
    <InlineDrawer open separator>Inline</InlineDrawer>
    <AvatarGroup size={56}><AvatarGroupPopover count={12}><AvatarGroupItem name="Alex"/></AvatarGroupPopover></AvatarGroup>
  </>
}

const root=createRoot(document.getElementById('app'))
window.show=(scene,custom)=>{
  const theme=window.dark?webDarkTheme:webLightTheme
  root.render(<FluentProvider theme={custom?{...theme,...palette}:theme}>
    <div style={{padding:120,color:'#284e82'}} key={scene+'-'+custom}><Panel scene={scene}/></div>
  </FluentProvider>)
}
