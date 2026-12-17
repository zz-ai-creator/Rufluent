import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {useRestoreFocusSource,useRestoreFocusTarget,FluentProvider,webLightTheme,webDarkTheme,NavDrawer,NavDrawerBody,NavItem,Drawer,DrawerHeader,DrawerHeaderTitle,DrawerHeaderNavigation,DrawerBody,DrawerFooter,Button} from '@fluentui/react-components';
import {Dismiss20Regular,ArrowLeft20Regular,ArrowRight20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,compact,footerless,kind='overlay',mode='modal',label,dynamic}){
 const source=useRestoreFocusSource(),target=useRestoreFocusTarget();
 const [open,set]=React.useState(false);
 const [tail,setTail]=React.useState('absent');
 if(dynamic)window.updateTail=v=>flushSync(()=>setTail(v));
 const act=(name,v)=>()=>{events.push(name);if(v!==undefined)set(v)};
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}
 style={{height:440,display:'flex',background:(dark?webDarkTheme:webLightTheme).colorNeutralBackground3,
 overflow:'hidden'}}>
 <Button {...target} onClick={act('Open',true)}>Open</Button><Button>Outside</Button>
 {kind==='nav'?<NavDrawer type="inline" open={open} aria-label={label}>
 <NavDrawerBody><NavItem value="Browse">Browse</NavItem></NavDrawerBody></NavDrawer>:
 <Drawer {...source} type={kind} {...(kind==='overlay'?{modalType:mode}:{})} aria-label={label} open={open}
 onOpenChange={(_,d)=>{if(!d.open)act('Dismiss',false)()}}>
 <DrawerHeader>
 {!compact&&<DrawerHeaderNavigation><Button appearance="subtle" icon={rtl?<ArrowRight20Regular/>:<ArrowLeft20Regular/>} aria-label="Back" onClick={act('Back')}/></DrawerHeaderNavigation>}
 <DrawerHeaderTitle action={<Button appearance="subtle" aria-label="Close" icon={<Dismiss20Regular/>} onClick={act('Close',false)}/>}>Settings</DrawerHeaderTitle>
 </DrawerHeader>
 <DrawerBody><Button onClick={act('Browse')}>Browse</Button>
 {dynamic&&tail!=='absent'&&<Button disabled={tail==='disabled'} onClick={act('More')}>More</Button>}
 </DrawerBody>
 {!footerless&&<DrawerFooter><Button appearance="primary" onClick={act('Save',false)}>Save</Button>{!compact&&<Button onClick={act('Cancel',false)}>Cancel</Button>}</DrawerFooter>}
 </Drawer>}
 </FluentProvider>
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
