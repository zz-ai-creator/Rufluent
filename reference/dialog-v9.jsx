import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {useDialogContext_unstable,FluentProvider,webLightTheme,webDarkTheme,Dialog,DialogTrigger,DialogSurface,DialogBody,DialogTitle,DialogContent,DialogActions,Button} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Observer(){
 const open=useDialogContext_unstable(ctx=>ctx.open);
 React.useLayoutEffect(()=>{window.dialogOpen=open},[open]);
 return null;
}
function Demo({dark,rtl,mode,start,controlled,external,keep,prevent,surfaceLabel,description}){
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:420}}>
 <Dialog modalType={mode} open={controlled?external:undefined} unmountOnClose={!keep} onOpenChange={(e,d)=>{events.push(d.open?'Open':d.type);if(prevent)e.preventDefault()}}>
 <DialogTrigger disableButtonEnhancement><Button style={{position:'absolute',top:16,left:16}}>Open</Button></DialogTrigger>
 <DialogSurface aria-label={surfaceLabel} aria-description={description}><DialogBody>{controlled!==undefined&&<Observer/>}
 <DialogTitle>Save changes?</DialogTitle>
 <DialogContent><div data-text="">Your changes will be saved to this workspace.</div></DialogContent>
 <DialogActions position={start?'start':'end'}>
 <DialogTrigger disableButtonEnhancement><Button appearance="primary" onClick={()=>events.push('Save')}>Save</Button></DialogTrigger>
 <DialogTrigger disableButtonEnhancement><Button onClick={()=>events.push('Cancel')}>Cancel</Button></DialogTrigger>
 </DialogActions>
 </DialogBody></DialogSurface>
 </Dialog></FluentProvider>
}
window.update=o=>flushSync(()=>root.render(<Demo {...o}/>));
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
