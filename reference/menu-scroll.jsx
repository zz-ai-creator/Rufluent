import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,MenuButton,Menu,MenuTrigger,MenuPopover,MenuList,MenuGroup,MenuGroupHeader,MenuDivider,MenuItemCheckbox,MenuItemRadio,MenuItemSwitch,MenuItem} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.changes=[];
function App({dark}){
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:300,padding:32}}>
 <Menu>
 <MenuTrigger disableButtonEnhancement><MenuButton>View</MenuButton></MenuTrigger>
 <MenuPopover style={{width:180}}><MenuList>
 <Menu hasCheckmarks defaultCheckedValues={{view:[],mode:['day'],live:['preview']}} onCheckedValueChange={(_,d)=>changes.push([d.name,d.checkedItems])}>
 <MenuTrigger disableButtonEnhancement><MenuItem>Panels</MenuItem></MenuTrigger>
 <MenuPopover style={{width:180,maxHeight:190,overflowY:'auto'}}><MenuList>
 <MenuGroup><MenuGroupHeader>Show</MenuGroupHeader>
 <MenuItemCheckbox name="view" value="grid">Grid</MenuItemCheckbox>
 <MenuItemSwitch name="live" value="preview">Live preview</MenuItemSwitch></MenuGroup>
 <MenuDivider/>
 <MenuGroup><MenuGroupHeader>Appearance</MenuGroupHeader>
 <MenuItemRadio name="mode" value="day">Day</MenuItemRadio>
 <MenuItemRadio name="mode" value="night">Night</MenuItemRadio></MenuGroup>
 <MenuDivider/>
 {['Inspector','Timeline','Layers','Assets','Properties','History','Diagnostics'].map(name=><MenuItem key={name} disabled={name==='Diagnostics'}>{name}</MenuItem>)}
 <Menu><MenuTrigger disableButtonEnhancement><MenuItem>More</MenuItem></MenuTrigger>
 <MenuPopover style={{width:180}}><MenuList><MenuItem>Console</MenuItem><MenuItem>Profiler</MenuItem></MenuList></MenuPopover></Menu>
 </MenuList></MenuPopover></Menu>
 <MenuItem>Reset</MenuItem>
 </MenuList></MenuPopover></Menu></FluentProvider>
}
window.renderMenu=dark=>root.render(<App key={String(dark)} dark={dark}/>);
renderMenu(false);
