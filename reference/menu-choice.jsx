import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,MenuButton,Menu,MenuTrigger,MenuPopover,MenuList,MenuGroup,MenuGroupHeader,MenuDivider,MenuItemCheckbox,MenuItemRadio,MenuItemSwitch} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.changes=[];
function App({dark}){
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:380,padding:32}}>
 <Menu hasCheckmarks defaultCheckedValues={{view:['grid'],mode:['light'],live:['preview']}} onCheckedValueChange={(_,d)=>changes.push([d.name,d.checkedItems])}>
 <MenuTrigger disableButtonEnhancement><MenuButton>View</MenuButton></MenuTrigger>
 <MenuPopover style={{width:196}}><MenuList>
 <MenuGroup><MenuGroupHeader>Show</MenuGroupHeader>
 <MenuItemCheckbox name="view" value="grid">Grid</MenuItemCheckbox>
 <MenuItemCheckbox name="view" value="guides">Guides</MenuItemCheckbox>
 <MenuItemCheckbox name="view" value="ruler" disabled>Ruler</MenuItemCheckbox></MenuGroup>
 <MenuDivider/>
 <MenuGroup><MenuGroupHeader>Appearance</MenuGroupHeader>
 <MenuItemRadio name="mode" value="light">Light</MenuItemRadio>
 <MenuItemRadio name="mode" value="dark">Dark</MenuItemRadio></MenuGroup>
 <MenuDivider/>
 <MenuItemSwitch name="live" value="preview">Live preview</MenuItemSwitch>
 </MenuList></MenuPopover></Menu></FluentProvider>
}
window.renderMenu=dark=>root.render(<App key={String(dark)} dark={dark}/>);
renderMenu(false);
