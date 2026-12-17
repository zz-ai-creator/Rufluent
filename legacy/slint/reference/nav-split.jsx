import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Nav,NavCategory,NavCategoryItem,NavSubItemGroup,SplitNavItem} from '@fluentui/react-components';
import {Home20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
window.show=({dark,rtl,small,slots,nested,mode=0,blocked=false,pinned=false})=>{
 window.events??=[];
 const update=patch=>window.show({dark,rtl,small,slots,nested,mode,blocked,pinned,...patch});
 const disabledFocusable=mode===3;
 const item=<SplitNavItem navItem={{value:'Home',icon:nested?undefined:<Home20Regular/>}}
    actionButtonTooltip={nested?{content:'Save file'}:undefined}
    menuButtonTooltip={nested?{content:'More actions'}:undefined}
    toggleButtonTooltip={nested?{content:'Pin file'}:undefined}
    actionButton={slots.includes('a')?{disabledFocusable,disabled:(blocked&&mode===8)||mode===4||mode===7,'aria-label':'Save',onClick:()=>events.push('save')}:undefined}
    menuButton={slots.includes('m')?{disabledFocusable,disabled:(blocked&&mode===9)||mode===5||mode===7,'aria-label':'More',onClick:()=>events.push('more')}:undefined}
    toggleButton={slots.includes('t')?{disabledFocusable,disabled:(blocked&&mode===10)||mode===6||mode===7,checked:mode===11?pinned:mode>0&&mode<=3?mode===2:undefined,'aria-label':'Pin',onClick:()=>events.push('pin')}:undefined}>Home</SplitNavItem>;
 root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:130}}>
  <Nav defaultOpenCategories={["Files"]} style={{position:'absolute',left:20,top:28,width:300}} density={small?'small':'medium'}
    onNavItemSelect={(_,d)=>events.push(d.value)}>
   {nested?<NavCategory value="Files"><NavCategoryItem>Files</NavCategoryItem><NavSubItemGroup>{item}</NavSubItemGroup></NavCategory>:item}
  </Nav>
  {mode>=4&&<button aria-label="After navigation" style={{position:'absolute',opacity:0}}/>}
  {mode>=8&&<div style={{position:'absolute',top:100,left:0,width:100,height:25}}
   onMouseDown={e=>e.preventDefault()} onClick={()=>update(mode===11?{pinned:!pinned}:{blocked:!blocked})}/>}
 </FluentProvider>);
};
