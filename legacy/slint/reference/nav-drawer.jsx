import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,NavDrawer,NavDrawerHeader,NavDrawerBody,NavDrawerFooter,NavItem,SplitNavItem,NavCategory,NavCategoryItem,NavSubItemGroup,NavSubItem,NavSectionHeader,NavDivider,Hamburger,AppItemStatic} from '@fluentui/react-components';
import {Home20Regular,Save20Regular,Edit20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Demo({scheme,dark,rtl,small,end,tabbable,nested,split,slots='amt'}){
 const [open,setOpen]=React.useState(true);
 const [value,setValue]=React.useState('Home');
 const toggle=()=>{events.push(open?'Close':'Open');setOpen(!open)};
 return <FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}
 style={{height:400,display:'flex',justifyContent:end?'end':'start',overflow:'hidden'}}>
 <NavDrawer type="inline" tabbable={tabbable} open={open} position={end?'end':'start'} size={small?'small':undefined}
 density={small?'small':'medium'} separator={small} selectedValue={value}
 onNavItemSelect={(_,d)=>{events.push(d.value);setValue(d.value)}}>
 <NavDrawerHeader><Hamburger aria-label="Close" onClick={toggle}/></NavDrawerHeader>
 <NavDrawerBody>
 <AppItemStatic>Studio</AppItemStatic>
 <NavSectionHeader>Workspace</NavSectionHeader>
 <NavItem value="Home" icon={<Home20Regular/>}>Home</NavItem>
 {split?<SplitNavItem navItem={{value:'Saved',icon:<Save20Regular/>}}
 actionButton={slots.includes('a')?{'aria-label':'Save',onClick:()=>events.push('action')}:undefined}
 menuButton={slots.includes('m')?{'aria-label':'More',onClick:()=>events.push('menu')}:undefined}
 toggleButton={slots.includes('t')?{'aria-label':'Pin',onClick:()=>events.push('toggle')}:undefined}>Saved</SplitNavItem>:
 <NavItem value="Saved" icon={<Save20Regular/>}>Saved</NavItem>}
 {nested&&<NavCategory value="Tools">
 <NavCategoryItem>Tools</NavCategoryItem>
 <NavSubItemGroup><NavSubItem value="Brush">Brush</NavSubItem><NavSubItem value="Pen">Pen</NavSubItem></NavSubItemGroup>
 </NavCategory>}
 <NavDivider/>
 <NavItem value="Edit" icon={<Edit20Regular/>}>Edit</NavItem>
 </NavDrawerBody>
 <NavDrawerFooter><NavItem value="Help">Help</NavItem></NavDrawerFooter>
 </NavDrawer>
 {!open&&<Hamburger aria-label="Open" onClick={toggle} style={{position:'absolute',top:12,[end!==rtl?'right':'left']:12}}/>}
 </FluentProvider>
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo key={o.id} {...o}/>))};
