import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,NavDrawer,NavDrawerBody,SplitNavItem,Menu,MenuTrigger,MenuPopover,MenuList,MenuItem} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.show=({dark,rtl,small})=>{
 window.events=[];
 root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}>
 <NavDrawer open type="inline" density={small?'small':'medium'} style={{width:320,height:360}}>
 <NavDrawerBody>
 <SplitNavItem navItem={{value:"Saved"}} actionButton={{'aria-label':'Save',onClick:()=>events.push('Save')}}
 menuButton={{'aria-label':'More',children:(Component,props)=>
 <Menu><MenuTrigger disableButtonEnhancement><Component {...props}/></MenuTrigger>
 <MenuPopover><MenuList>{['Rename','Duplicate','Archive'].map(x=><MenuItem key={x} onClick={()=>events.push(x)}>{x}</MenuItem>)}</MenuList></MenuPopover></Menu>}}
 toggleButton={{'aria-label':'Pin',onClick:()=>events.push('Pin')}}>Saved</SplitNavItem>
 </NavDrawerBody></NavDrawer></FluentProvider>);
};
