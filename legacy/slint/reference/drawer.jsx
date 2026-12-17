import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {useDrawerContext_unstable,FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Drawer,DrawerHeader,DrawerHeaderTitle,DrawerHeaderNavigation,DrawerBody,DrawerFooter,Button} from '@fluentui/react-components';
import {Dismiss20Regular,ArrowLeft20Regular,ArrowRight20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Observer(){
 const {scrollState}=useDrawerContext_unstable();
 React.useLayoutEffect(()=>{window.placement=scrollState},[scrollState]);
 return null;
}
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Demo({external,size,scheme,dark,rtl,position,overlay,extent}){
 const [internal,set]=React.useState(true);
 const open=external??internal;
 const act=(name,v)=>()=>{events.push(name);if(v!==undefined)set(v)};
 return <FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}
 style={{height:440,display:'flex',background:(scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme).colorNeutralBackground3,
 flexDirection:position==='bottom'?'column':'row',justifyContent:position==='start'?'start':'end',overflow:'hidden'}}>
 <Drawer size={size} type={overlay?'overlay':'inline'} open={open} position={position} separator={!overlay}
 onOpenChange={(_,d)=>{if(!d.open)act('Dismiss',false)()}}>
 <DrawerHeader>
 <DrawerHeaderNavigation><Button appearance="subtle" icon={rtl?<ArrowRight20Regular/>:<ArrowLeft20Regular/>} aria-label="Back" onClick={act('Back')}/></DrawerHeaderNavigation>
 <DrawerHeaderTitle action={<Button appearance="subtle" aria-label="Close" icon={<Dismiss20Regular/>} onClick={act('Close',false)}/>}>Settings</DrawerHeaderTitle>
 </DrawerHeader>
 <DrawerBody><div data-body="" style={{height:extent}}>{extent!=null&&<Observer/>}Choose a workspace</div></DrawerBody>
 <DrawerFooter><Button appearance="primary" onClick={act('Save',false)}>Save</Button><Button onClick={act('Cancel',false)}>Cancel</Button></DrawerFooter>
 </Drawer>
 {!open&&<Button style={{position:'absolute',top:16,left:16}} onClick={act('Open',true)}>Open</Button>}
 </FluentProvider>
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo key={o.id} {...o}/>))};
