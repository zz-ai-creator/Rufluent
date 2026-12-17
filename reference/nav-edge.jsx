import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,NavDrawer,NavDrawerHeader,NavDrawerBody,Hamburger,NavItem,NavCategory,NavCategoryItem,NavSubItemGroup,NavSubItem,SplitNavItem} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.show=({rtl,dark,end,small,mode='split'})=>root.render(
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}
 style={{height:220,display:'flex',justifyContent:end?'end':'start',overflow:'hidden'}}>
 <NavDrawer defaultOpenCategories={mode==="nested"?["1"]:[]} type="inline" open position={end?'end':'start'} density={small?'small':'medium'}>
 <NavDrawerHeader><Hamburger aria-label="Close"/></NavDrawerHeader>
 <NavDrawerBody>
 {mode==="nested"?<NavCategory value="1">
 <NavCategoryItem>Workspace 1</NavCategoryItem>
 <NavSubItemGroup>{Array.from({length:11},(_,i)=><NavSubItem key={i} value={String(i+2)}>Workspace {i+2}</NavSubItem>)}</NavSubItemGroup>
 </NavCategory>:mode==="plain"?Array.from({length:12},(_,i)=><NavItem key={i} value={String(i+1)}>Workspace {i+1}</NavItem>):
 Array.from({length:12},(_,i)=><SplitNavItem key={i} navItem={{value:String(i)}}
 toggleButton={{'aria-label':'Pin'}} toggleButtonTooltip={{content:'Pin workspace '+(i+1)}}>Workspace {i+1}</SplitNavItem>)}
 </NavDrawerBody>
 </NavDrawer></FluentProvider>);
