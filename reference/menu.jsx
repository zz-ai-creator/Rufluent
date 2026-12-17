import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,MenuButton,Menu,MenuTrigger,MenuPopover,MenuList,MenuItem} from '@fluentui/react-components';
window.chosen=[];
const root=createRoot(document.getElementById('root'));
function App({dark}){
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:240,padding:32}}>
  <Menu><MenuTrigger disableButtonEnhancement><MenuButton>Save</MenuButton></MenuTrigger>
  <MenuPopover style={{width:196}}><MenuList>
   {['Save','Save as','Save all','Export'].map((name,i)=><MenuItem key={i} disabled={i===2} onClick={()=>chosen.push(name)}>{name}</MenuItem>)}
  </MenuList></MenuPopover></Menu>
 </FluentProvider>
}
window.renderMenu=dark=>root.render(<App dark={dark}/>);
renderMenu(false);
