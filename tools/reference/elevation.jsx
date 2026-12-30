import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Card, Dropdown, FluentProvider, Image, Menu, MenuButton,
  MenuItem, MenuList, MenuPopover, MenuTrigger, Option, Tab, TabList, Toast,
  ToastTitle, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const palette = {
  shadow2: '0 0 2px #b32549, 0 1px 2px #ca6579',
  shadow4: '0 0 2px #27755e, 0 2px 4px #2d966b',
  shadow8: '0 0 2px #5966d5, 0 4px 8px #7687d9',
  shadow16: '0 0 2px #8e3497, 0 8px 16px #a667b4',
  colorStrokeFocus2: '#8d4d12',
  colorNeutralStrokeOnBrand: '#d6a951',
}
const column = {display:'flex',flexDirection:'column',alignItems:'flex-start'}
const row = {display:'flex',gap:32,alignItems:'flex-start'}
function Elevation(){
  const [custom,setCustom] = React.useState(true)
  const theme = window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...theme,...palette}:theme}
    style={{height:'100vh',boxSizing:'border-box',padding:16,...column}}>
    <Button onClick={()=>setCustom(!custom)}>Change palette</Button>
    <div style={{...column,marginTop:16,gap:28}}>
      <div style={row}>
        <Button appearance="primary">Apply</Button>
        <TabList aria-label="Mode" defaultSelectedValue="A"><Tab value="A">Overview</Tab></TabList>
        <TabList aria-label="Format" appearance="filled-circular" defaultSelectedValue="B">
          <Tab value="B">Notes</Tab>
        </TabList>
      </div>
      <div style={row}>
        <Card aria-label="Document" defaultSelected={false}><span>Document</span></Card>
        <Card aria-label="Locked" disabled><span>Locked</span></Card>
        <Image src={window.tile} alt="Tile" width={48} height={40} shadow/>
        <div style={{width:144}} role="group" aria-label="Notice">
          <Toast><ToastTitle>Saved</ToastTitle></Toast>
        </div>
      </div>
      <div style={row}>
        <Dropdown aria-label="City" placeholder="Choose">
          <Option value="Oslo">Oslo</Option><Option value="Rome">Rome</Option>
        </Dropdown>
        <Menu>
          <MenuTrigger disableButtonEnhancement><MenuButton>Actions</MenuButton></MenuTrigger>
          <MenuPopover>
            <MenuList aria-label="Commands"><MenuItem>Copy</MenuItem><MenuItem>Paste</MenuItem></MenuList>
          </MenuPopover>
        </Menu>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Elevation/>)
