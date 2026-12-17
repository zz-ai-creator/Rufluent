import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,NavDrawer,NavDrawerBody,NavDrawerFooter,NavCategory,NavCategoryItem,NavSubItemGroup,NavSubItem,NavItem} from '@fluentui/react-components';
import {useNavContext_unstable} from '@fluentui/react-nav';
const root=createRoot(document.getElementById('root'));
function Observe(){
 const {openCategories,selectedValue,selectedCategoryValue}=useNavContext_unstable();
 window.state=()=>[openCategories.join(''),selectedValue,selectedCategoryValue||'',window.log];
 return null;
}
window.show=({multiple,lock,value,group,reverse})=>{
 window.log='';
 const initial=reverse?['B']:['A'];
 window.change=multiple=>{
 root.render(<FluentProvider theme={webLightTheme} style={{height:400,display:"flex"}}>
 <NavDrawer open type="inline" multiple={multiple}
 {...(lock?{openCategories:initial}:{defaultOpenCategories:initial})}
 {...(value?{selectedValue:'One'}:{defaultSelectedValue:'One'})}
 {...(group?{selectedCategoryValue:'A'}:{defaultSelectedCategoryValue:'A'})}
 onNavCategoryItemToggle={(_,d)=>window.log+='T'+d.categoryValue}
 onNavItemSelect={(_,d)=>window.log+='S'+d.value+(d.categoryValue||'')}>
 <Observe/>
 <NavDrawerBody>
 {['A','B'].map((v,i)=><NavCategory key={v} value={v}>
 <NavCategoryItem>{v}</NavCategoryItem>
 <NavSubItemGroup><NavSubItem value={i?'Two':'One'}>{i?'Two':'One'}</NavSubItem></NavSubItemGroup>
 </NavCategory>)}
 <NavItem value="Home">Home</NavItem>
 </NavDrawerBody>
 <NavDrawerFooter><NavItem value="Help">Help</NavItem></NavDrawerFooter>
 </NavDrawer></FluentProvider>);
 };
 window.change(multiple);
};
