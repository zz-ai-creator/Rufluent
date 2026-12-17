import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,MenuButton,Menu,MenuTrigger,MenuPopover,MenuList,MenuItem} from '@fluentui/react-components';
window.chosen=[];
const root=createRoot(document.getElementById('root'));
function App({dark,rtl,edge}){
 const sub=(label,children)=><Menu><MenuTrigger disableButtonEnhancement><MenuItem>{label}</MenuItem></MenuTrigger><MenuPopover style={{width:180}}><MenuList>{children}</MenuList></MenuPopover></Menu>;
 const item=name=><MenuItem onClick={()=>chosen.push(name)}>{name}</MenuItem>;
 return <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:300,padding:32}}>
 <Menu><MenuTrigger disableButtonEnhancement><MenuButton style={{position:"absolute",left:edge!==rtl?512:32,top:32}}>File</MenuButton></MenuTrigger>
 <MenuPopover style={{width:180}}><MenuList>
 {item('Open')}{sub('Export',<>{item('Image')}{sub('Video',<>{item('MP4')}{item('WebM')}</>)}{item('Audio')}</>)}{item('Close')}
 </MenuList></MenuPopover></Menu></FluentProvider>
}
window.renderMenu=(dark,rtl=false,edge=false)=>root.render(<App key={String(dark)+rtl+edge} dark={dark} rtl={rtl} edge={edge}/>);
renderMenu(false);
