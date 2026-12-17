import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,Nav,NavDrawerBody,NavItem,NavSectionHeader,NavDivider,NavCategory,NavCategoryItem,NavSubItemGroup,NavSubItem} from '@fluentui/react-components';
import {Home20Regular,Save20Regular,Edit20Regular,Eye20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
function Demo({id,scheme,rtl,small,multiple,drawer}){
 const Body=drawer?NavDrawerBody:React.Fragment;
 const themes=[webLightTheme,webDarkTheme,{...webLightTheme,...variants.studio.tokens}];
 return <FluentProvider key={id} theme={themes[scheme===7?2:scheme]} dir={rtl?'rtl':'ltr'} style={{height:300}}>
 <Nav aria-label="Workspace" style={{position:'absolute',top:20,left:20,width:260}} density={small?'small':'medium'} multiple={multiple}
 defaultSelectedValue="Home" onNavItemSelect={(_,d)=>{events.push(d.value);window.group=d.categoryValue||""}} onNavCategoryItemToggle={(_,d)=>events.push(d.categoryValue)}>
 <Body><NavItem value="Home">Home</NavItem>
 {['Tools','View'].map((name,i)=><NavCategory key={name} value={name}>
 <NavCategoryItem icon={i?<Eye20Regular/>:<Edit20Regular/>}>{name}</NavCategoryItem>
 <NavSubItemGroup>
 {((i?['Output']:['Brush'])).map(v=><NavSubItem key={v} value={v}>{v}</NavSubItem>)}
 </NavSubItemGroup></NavCategory>)}
 <NavItem value="Help">Help</NavItem></Body>
 </Nav></FluentProvider>
}
window.show=o=>{window.group="";window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
