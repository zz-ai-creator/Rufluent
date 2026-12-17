import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Dialog,DialogTrigger,DialogSurface,DialogBody,DialogTitle,DialogContent,DialogActions,Button} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Demo({scheme,dark,rtl,mode,start,height,long}){
 return <FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height}}>
 <Dialog modalType={mode} onOpenChange={(_,d)=>events.push(d.open?'Open':d.type)}>
 <DialogTrigger disableButtonEnhancement><Button style={{position:'absolute',top:16,left:16}}>Open</Button></DialogTrigger>
 <DialogSurface><DialogBody>
 <DialogTitle>Save changes?</DialogTitle>
 <DialogContent><div data-text="" style={{whiteSpace:'pre-line'}}>{long?Array.from({length:24},(_,i)=>'Review item '+(i+1)).join('\n'):'Check the workspace settings before saving your changes.'}</div></DialogContent>
 <DialogActions position={start?'start':'end'}>
 <DialogTrigger disableButtonEnhancement><Button appearance="primary" onClick={()=>events.push('Save')}>Save</Button></DialogTrigger>
 <DialogTrigger disableButtonEnhancement><Button onClick={()=>events.push('Cancel')}>Cancel</Button></DialogTrigger>
 </DialogActions>
 </DialogBody></DialogSurface>
 </Dialog></FluentProvider>
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
