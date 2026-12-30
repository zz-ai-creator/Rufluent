import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webDarkTheme, webLightTheme, MenuDivider, MenuGroup,
  MenuGroupHeader, MenuItem, MenuItemCheckbox, MenuItemLink, MenuItemRadio, MenuItemSwitch,
  MenuList, MenuSplitGroup} from '@fluentui/react-components'

const colors = {
  '--colorNeutralForeground2': '#52307d',
  '--colorNeutralForeground2Hover': '#71252b',
  '--colorNeutralForeground2Pressed': '#006147',
  '--colorNeutralForeground2BrandSelected': '#972c67',
  '--colorNeutralForeground3': '#245371',
  '--colorNeutralForeground3Hover': '#864308',
  '--colorNeutralForeground3Pressed': '#182194',
  '--colorNeutralForegroundDisabled': '#745661',
  '--colorNeutralBackground1': '#f1f7e1',
  '--colorNeutralBackground1Hover': '#bacefa',
  '--colorNeutralBackground1Pressed': '#f7ceb2',
  '--colorNeutralStroke1': '#002f49',
  '--colorNeutralStroke2': '#a93574',
  '--colorNeutralStrokeAccessible': '#892085',
  '--colorNeutralStrokeAccessibleHover': '#377422',
  '--colorNeutralStrokeAccessiblePressed': '#3522b9',
  '--colorNeutralForegroundInverted': '#fff588',
  '--colorCompoundBrandBackground': '#20668e',
  '--colorCompoundBrandBackgroundHover': '#825192',
  '--colorCompoundBrandBackgroundPressed': '#913244',
}
const icon = <svg width="1em" height="1em" viewBox="0 0 20 20"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>
function Menus(){
  const [custom,setCustom] = React.useState(true)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',boxSizing:'border-box',padding:16}}>
    <Button onClick={()=>setCustom(!custom)}>Change palette</Button>
    <div style={{display:'flex',gap:16,marginTop:16,alignItems:'flex-start',...(custom?colors:{})}}>
      <MenuList style={{width:264}} aria-label="Actions" hasIcons>
        <MenuGroup>
          <MenuGroupHeader>Document</MenuGroupHeader>
          <MenuItem aria-label="Print" icon={icon} subText="Print a copy" secondaryContent="Ctrl+P">Print</MenuItem>
          <MenuItemLink href="#help" aria-label="Help" secondaryContent="F1">Help</MenuItemLink>
          <MenuItem aria-label="Locked" disabled icon={icon} subText="No permission" secondaryContent="F2">Locked</MenuItem>
        </MenuGroup>
        <MenuDivider/>
        <MenuSplitGroup aria-label="Forward options">
          <MenuItem aria-label="Forward">Forward</MenuItem>
          <MenuItem aria-label="More" hasSubmenu>More</MenuItem>
        </MenuSplitGroup>
      </MenuList>
      <MenuList style={{width:264}} aria-label="Preferences" hasCheckmarks
        checkedValues={{extra:['details'],mode:['grid'],sync:['send']}}>
        <MenuItemCheckbox aria-label="Details" name="extra" value="details">Details</MenuItemCheckbox>
        <MenuItemRadio aria-label="Grid" name="mode" value="grid">Grid</MenuItemRadio>
        <MenuItemRadio aria-label="List" name="mode" value="list">List</MenuItemRadio>
        <MenuItemSwitch aria-label="Sync" name="sync" value="send">Sync</MenuItemSwitch>
        <MenuItemSwitch aria-label="Notify" name="sync" value="notify">Notify</MenuItemSwitch>
        <MenuItemSwitch aria-label="Paused" name="sync" value="paused" disabled>Paused</MenuItemSwitch>
      </MenuList>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Menus/>)
