import {themes} from './gallery-themes.js';
import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,Overflow,OverflowItem,useOverflowMenu,useIsOverflowItemVisible,ToolbarButton,Menu,MenuItem,MenuList,MenuPopover,MenuTrigger} from '@fluentui/react-components';
import {MoreHorizontal20Regular} from '@fluentui/react-icons';
import names from './overflow-long.json';
const root=createRoot(document.getElementById('root'));
function Action({name}){
 const visible=useIsOverflowItemVisible(name);
 return visible?null:<MenuItem onClick={()=>window.picked=name}>{name}</MenuItem>;
}
function More(){
 const {ref,isOverflowing}=useOverflowMenu();
 return isOverflowing?<Menu positioning="below-start"><MenuTrigger disableButtonEnhancement>
 <ToolbarButton ref={ref} aria-label="More" icon={<MoreHorizontal20Regular/>}/></MenuTrigger>
 <MenuPopover style={{width:196,maxHeight:170,overflowY:'auto'}}><MenuList>{names.map(name=><Action name={name} key={name}/>)}</MenuList></MenuPopover></Menu>:null;
}
window.show=scheme=>flushSync(()=>root.render(<FluentProvider theme={themes[scheme]} style={{height:340}}>
 <Overflow padding={10}><div id="strip" style={{position:'absolute',display:'flex',left:16,top:20,width:300,height:32}}>
 {names.map(name=><OverflowItem id={name} key={name}><ToolbarButton style={{flexShrink:0}}>{name}</ToolbarButton></OverflowItem>)}
 <More/></div></Overflow></FluentProvider>));
