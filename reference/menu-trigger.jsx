import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Button,MenuButton,Menu,MenuTrigger,MenuPopover,MenuList,MenuItem,MenuItemLink,MenuSplitGroup} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.show=({dark,context,disabled,arrow,hover,persist,traversal=false,lockedLink=false})=>{
 window.events=[];
 const Trigger=arrow?MenuButton:Button;
 const act=id=>()=>events.push(id);
 root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:280}}>
 {traversal&&<Button style={{position:"absolute",left:32,top:240}}>Previous</Button>}
 <Menu persistOnItemClick={persist} openOnHover={hover} openOnContext={context} positioning={{position:'below',align:'start'}}>
 <MenuTrigger disableButtonEnhancement><Trigger disabled={disabled} style={{position:'absolute',left:32,top:32,width:112}}>Actions</Trigger></MenuTrigger>
 <MenuPopover style={{width:196}}><MenuList>
 <MenuItem onClick={act("new")}>New</MenuItem>
 <MenuSplitGroup><MenuItem onClick={act("save")}>Save</MenuItem><MenuItem persistOnClick={persist?false:undefined} onClick={act("copy")}>Copy</MenuItem></MenuSplitGroup>
 <MenuItem disabled onClick={act("locked")}>Locked</MenuItem>
 <MenuItemLink disabled={lockedLink} href="#guide" onClick={act("guide")}>Guide</MenuItemLink>
 </MenuList></MenuPopover></Menu>
 <Button style={{position:'absolute',left:168,top:32,width:100}}>Next</Button>
 </FluentProvider>);
};
