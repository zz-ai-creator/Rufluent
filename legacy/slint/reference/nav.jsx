import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,Nav,NavItem,NavSectionHeader,NavDivider,NavCategory,NavCategoryItem,NavSubItemGroup,NavSubItem} from '@fluentui/react-components';
import {Home20Regular,Save20Regular,Edit20Regular,Eye20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,small,multiple}){
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:480}}>
 <Nav aria-label="Workspace" style={{position:'absolute',top:20,left:20,width:260}} density={small?'small':'medium'} multiple={multiple}
 defaultSelectedValue="Home" onNavItemSelect={(_,d)=>events.push(d.value)} onNavCategoryItemToggle={(_,d)=>events.push(d.categoryValue)}>
 <NavSectionHeader>Workspace</NavSectionHeader>
 <NavItem value="Home" icon={<Home20Regular/>}>Home</NavItem>
 <NavItem value="Saved" icon={<Save20Regular/>}>Saved</NavItem>
 <NavDivider/>
 {['Tools','View'].map((name,i)=><NavCategory key={name} value={name}>
 <NavCategoryItem icon={i?<Eye20Regular/>:<Edit20Regular/>}>{name}</NavCategoryItem>
 <NavSubItemGroup>
 {((i?['Preview','Output']:['Brush','Pencil'])).map(v=><NavSubItem key={v} value={v}>{v}</NavSubItem>)}
 </NavSubItemGroup></NavCategory>)}
 <NavItem value="Help">Help</NavItem>
 </Nav></FluentProvider>
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
