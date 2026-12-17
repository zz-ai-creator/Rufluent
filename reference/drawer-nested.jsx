import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {useRestoreFocusSource,useRestoreFocusTarget,FluentProvider,webLightTheme,Drawer,DrawerHeader,DrawerHeaderTitle,DrawerBody,DrawerFooter,Button} from '@fluentui/react-components';
import {Dismiss20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Layer({inner=false,alert,footer}){
 const source=useRestoreFocusSource(),target=useRestoreFocusTarget();
 const [open,set]=React.useState(false);
 const name=inner?'Inner':'Outer';
 const update=(reason,value)=>{window.events.push(name+reason);set(value)};
 return <>
 <Button {...target} onClick={()=>update('Open',true)}>{inner?'Details':'Open'}</Button>
 <Drawer {...source} type="overlay" position={inner?'end':'start'} open={open} modalType={inner&&alert?'alert':'modal'}
 onOpenChange={(_,d)=>{if(!d.open)update('Dismiss',false)}}>
  <DrawerHeader><DrawerHeaderTitle action={<Button appearance="subtle" aria-label={'Close '+name} icon={<Dismiss20Regular/>} onClick={()=>update('Close',false)}/>}>{name}</DrawerHeaderTitle></DrawerHeader>
  <DrawerBody>{inner?<Button onClick={()=>window.events.push('Inspect')}>Inspect</Button>:<Layer inner alert={alert} footer={footer}/>}</DrawerBody>
  {footer&&<DrawerFooter><Button appearance="primary" onClick={()=>update('Save',false)}>{'Save '+name}</Button></DrawerFooter>}
 </Drawer>
 </>;
}
window.show=o=>{
 window.events=[];
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={o.rtl?'rtl':'ltr'}><Layer key={o.id} {...o}/></FluentProvider>));
};
