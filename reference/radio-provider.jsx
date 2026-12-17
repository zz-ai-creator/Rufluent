import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Radio,RadioGroup} from '@fluentui/react-components';
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));
window.show=({scheme,reverse,disabled,value,controlled})=>{
 window.changes=[];
 root.render(<FluentProvider theme={themes[scheme]} dir={reverse?'rtl':'ltr'} style={{height:128}}>
 <RadioGroup key={JSON.stringify([scheme,reverse,disabled,value,controlled])} aria-label="Appearance" required disabled={disabled}
 {...(controlled?{value}:{defaultValue:value})} onChange={(_,d)=>changes.push(d.value)}
 style={{position:'absolute',left:16,top:16,width:392,height:96,display:'grid',gridTemplateColumns:'196px 196px',gridTemplateRows:'48px 48px',justifyItems:'start',alignItems:'start'}}>
 {['Day','Night','System','Auto'].map((label,k)=><Radio key={k} label={label} value={label.toLowerCase()} disabled={k===2?true:undefined}/>)}
 </RadioGroup></FluentProvider>);
};
